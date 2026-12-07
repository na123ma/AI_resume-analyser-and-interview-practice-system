import copy
import secrets
from datetime import timedelta
from django.conf import settings
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from ..db import database, now, uid
from ..security import APIError
from ..schemas import QuestionSet
from . import bank
from .ai import generate


TERMINATING_EVENTS = {'fullscreen_exit', 'multiple_faces', 'external_voice', 'monitoring_unavailable'}


def assessment_question_set(skill, use_ai):
    db = database()
    sets = db.assessment_question_sets
    set_id = f'{bank.BANK_VERSION}:{skill}'
    cached = sets.find_one({'_id': set_id})
    if not cached:
        source, notice = 'Built-in skill assessment', ''
        generated = None
        if use_ai:
            generated, source = generate(
                'exam',
                'Create exactly 30 distinct multiple-choice assessment questions for the selected technical skill at medium-to-hard difficulty. Favor applied reasoning over definition recall: interpret realistic code, queries, execution plans, failure symptoms, configuration, or design trade-offs specific to that skill. Aim for roughly 18 medium and 12 hard questions, varying question formats and concepts. Every question must require knowledge of the selected skill to answer and test a different concept. Do not write generic software-engineering advice, repeat one question template with different nouns, ask what is a sound approach, or substitute only the skill name into otherwise identical questions. Each item must have exactly four plausible, technically distinct options, one unambiguous correct option, and a concise accurate explanation. Do not mix in unrelated skills. Return unique question stems.',
                {'selected_skill': skill}, QuestionSet,
            )
        if generated:
            questions = [question.model_dump() for question in generated.questions]
            source = f'AI-generated · {source}'
        else:
            questions = bank.assessment_fallback_questions(skill)
            notice = source if use_ai else 'AI generation disabled; using skill-specific built-in questions.'
            source = 'Skill-specific built-in questions'
        QuestionSet(questions=[{key: value for key, value in question.items() if key != 'id'} for question in questions])
        cached = {'_id': set_id, 'technology': skill, 'source': source, 'notice': notice, 'questions': questions}
        try:
            sets.insert_one(cached)
        except DuplicateKeyError:
            cached = sets.find_one({'_id': set_id})
    result = copy.deepcopy(cached['questions'])
    for question in result:
        correct_answer = question['options'][question['correct']]
        secrets.SystemRandom().shuffle(question['options'])
        question['correct'] = question['options'].index(correct_answer)
        question['id'] = uid()
    secrets.SystemRandom().shuffle(result)
    return result, cached['source'], cached.get('notice', '')


def create_exam(user_id, form):
    db = database()
    old = db.exams.find_one({'user_id': user_id, 'status': 'active'})
    if old:
        if old['deadline'] <= now(): finish(old)
        else: raise APIError('You already have an active assessment. Resume it from this page.', 409)
    if not (form.monitoring_consent and form.fullscreen):
        raise APIError('Skill assessments require camera/microphone consent and full-screen mode.')
    qs, source, notice = assessment_question_set(form.technology, True)
    start = now()
    doc = {'_id': uid(), 'user_id': user_id, 'technology': form.technology, 'mode': form.mode,
           'bank_version': bank.BANK_VERSION, 'source': source, 'notice': notice, 'questions': qs,
           'answers': {}, 'events': [], 'event_count': 0, 'status': 'active', 'score': None,
           'created_at': start, 'deadline': start + timedelta(seconds=settings.EXAM_SECONDS),
           'last_heartbeat': start, 'integrity': 'clear', 'monitoring_consent': form.monitoring_consent}
    if form.mode == 'ranked': doc['rank_key'] = f'{user_id}:{form.technology}:{start.date()}:{bank.BANK_VERSION}'
    try:
        db.exams.insert_one(doc)
    except DuplicateKeyError:
        raise APIError('You have an active assessment or have already taken this ranked technology test today. Practice is still available.', 409)
    return doc


def finish(exam):
    db = database()
    timestamp = now()
    # An atomic status transition freezes autosaves and ensures one grader wins.
    frozen = db.exams.find_one_and_update({'_id': exam['_id'], 'status': 'active'},
        {'$set': {'status': 'grading', 'submitted_at': timestamp}}, return_document=ReturnDocument.AFTER)
    if not frozen:
        frozen = db.exams.find_one({'_id': exam['_id']})
        if frozen['status'] == 'completed': return frozen
    # Recovery is deterministic if a worker stopped after the transition to grading.
    correct = sum(frozen['answers'].get(q['id']) == q['correct'] for q in frozen['questions'])
    gap = (min(frozen['submitted_at'], frozen['deadline']) - frozen['last_heartbeat']).total_seconds() > 45
    terminating_event = any(event['kind'] in TERMINATING_EVENTS for event in frozen['events'])
    flagged = frozen['mode'] == 'ranked' and (terminating_event or frozen['event_count'] >= settings.MAX_EXAM_EVENTS or gap)
    result = {'status': 'completed', 'score': round(correct / len(frozen['questions']) * 100),
              'correct_count': correct, 'integrity': 'review_required' if flagged else 'clear',
              'elapsed_seconds': max(1, min(settings.EXAM_SECONDS, int((frozen['submitted_at'] - frozen['created_at']).total_seconds()))),
              'timed_out': frozen['submitted_at'] >= frozen['deadline'], 'heartbeat_gap': gap}
    db.exams.update_one({'_id': frozen['_id'], 'status': 'grading'}, {'$set': result})
    return db.exams.find_one({'_id': frozen['_id']})


def expose(exam):
    if exam['status'] == 'grading' or (exam['status'] == 'active' and exam['deadline'] <= now()):
        exam = finish(exam)
    data = {k: v for k, v in exam.items() if k not in ['user_id', 'rank_key']}
    data['question_count'] = len(exam['questions'])
    if exam['status'] != 'completed':
        data['questions'] = [{k: q[k] for k in ['id', 'question', 'options']} for q in exam['questions']]
    else:
        data.pop('questions', None)
        data.pop('answers', None)
        data['rank'] = assessment_rank(exam) if exam['mode'] == 'ranked' and exam['integrity'] == 'clear' else None
    data['server_now'] = now()
    data['violation_limit'] = settings.MAX_EXAM_EVENTS
    return data


def save_answer(exam, form):
    if not any(q['id'] == form.question_id for q in exam['questions']): raise APIError('Unknown question.')
    result = database().exams.update_one({'_id': exam['_id'], 'status': 'active', 'deadline': {'$gt': now()}},
                                         {'$set': {f'answers.{form.question_id}': form.option}})
    if not result.matched_count: raise APIError('This assessment has ended. Submit it to see the result.', 409)


def record_event(exam, event):
    if exam['mode'] != 'ranked': return exam
    # The caller supplies only a kind and a nonce. The server owns the clock and count.
    updated = database().exams.find_one_and_update(
        {'_id': exam['_id'], 'status': 'active', 'deadline': {'$gt': now()}, 'events.event_id': {'$ne': event.event_id}},
        {'$push': {'events': {'$each': [{'event_id': event.event_id, 'kind': event.kind, 'at': now()}], '$slice': -50}},
         '$inc': {'event_count': 1}}, return_document=ReturnDocument.AFTER)
    if updated and (event.kind in TERMINATING_EVENTS or updated['event_count'] >= settings.MAX_EXAM_EVENTS):
        return finish(updated)
    return updated or database().exams.find_one({'_id': exam['_id']})


def assessment_rank(exam):
    rows = database().exams.aggregate([
        {'$match': {'technology': exam['technology'], 'mode': 'ranked', 'status': 'completed', 'integrity': 'clear'}},
        {'$sort': {'score': -1, 'elapsed_seconds': 1, 'submitted_at': 1}},
        {'$group': {'_id': '$user_id', 'best': {'$first': '$$ROOT'}}},
        {'$sort': {'best.score': -1, 'best.elapsed_seconds': 1, 'best.submitted_at': 1}},
    ])
    for rank, row in enumerate(rows, start=1):
        if row['_id'] == exam['user_id']:
            return rank
    return None
