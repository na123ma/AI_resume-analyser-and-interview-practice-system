from ..db import database, now, uid
from ..security import APIError
from . import judge
from .code_bank import get_problems


def create(user_id, form):
    skill = form.skill or form.language
    qs = get_problems(form.language)
    doc = {'_id': uid(), 'user_id': user_id, 'language': form.language, 'skill': skill, 'difficulty': 'progression',
           'questions': qs, 'source': 'Curated challenge bank', 'notice': '', 'status': 'ready', 'validation': [],
           'best_scores': {}, 'created_at': now()}
    database().coding.insert_one(doc)
    return doc


def refresh(doc):
    if doc['status'] != 'validating': return doc
    good, pending = True, False
    if (now() - doc['created_at']).total_seconds() > 180:
        good = False
    else:
        for check in doc['validation']:
            items = judge.poll(check['tokens'])
            if not judge.completed(items): pending = True; continue
            q = next(q for q in doc['questions'] if q['id'] == check['question_id'])
            if not all(judge.passed(item, case) for item, case in zip(items, q['tests'])): good = False
    if pending and good: return doc
    update = {'status': 'ready', 'validation': []}
    if not good:
        update.update({'questions': get_problems(doc['language']), 'source': 'Curated coding bank',
                       'notice': 'The generated reference solutions did not pass validation. A curated set replaced them.'})
    else:
        # Reference solutions are never exposed to the browser or retained after validation.
        update['questions'] = [{k: v for k, v in q.items() if k != 'reference_solution'} for q in doc['questions']]
    database().coding.update_one({'_id': doc['_id'], 'status': 'validating'}, {'$set': update})
    return database().coding.find_one({'_id': doc['_id']})


def expose(doc):
    data = {k: v for k, v in doc.items() if k not in ['user_id', 'validation', 'questions']}
    data['runner_configured'] = judge.configured()
    data['questions'] = [] if doc['status'] == 'validating' else [{
        **{k: q[k] for k in ['id', 'title', 'description', 'constraints', 'starter']},
        'difficulty': q.get('difficulty', 'medium'),
        'example': q['tests'][0], 'test_count': len(q['tests']), 'hidden_test_count': len(q['tests']) - 1,
    } for q in doc['questions']]
    return data


def submit(doc, user_id, form):
    if doc['status'] != 'ready': raise APIError('This problem set is still being validated.', 409)
    q = next((q for q in doc['questions'] if q['id'] == form.question_id), None)
    if not q: raise APIError('Problem not found.', 404)
    cases = q['tests'] if form.mode == 'submit' else q['tests'][:1]
    tokens = judge.submit(form.source, doc['language'], cases)
    entry = {'_id': uid(), 'user_id': user_id, 'session_id': doc['_id'], 'question_id': q['id'],
             'mode': form.mode, 'tokens': tokens, 'tests': cases, 'status': 'pending', 'created_at': now(),
             'source': form.source}
    database().submissions.insert_one(entry)
    return {'id': entry['_id'], 'status': 'pending'}


def submission_result(entry):
    if entry['status'] == 'pending':
        if (now() - entry['created_at']).total_seconds() > 180:
            entry.update({'status': 'unavailable', 'message': 'The runner timed out. No score was recorded.'})
        else:
            items = judge.poll(entry['tokens'])
            if not judge.completed(items): return {'id': entry['_id'], 'status': 'pending'}
            if any(i['status']['id'] in (13, 14) for i in items):
                entry.update({'status': 'unavailable', 'message': 'The runner reported an infrastructure error. No score was recorded.'})
            else:
                results = []
                for i, (item, case) in enumerate(zip(items, entry['tests'])):
                    result = {'case': i + 1, 'public': i == 0, 'passed': judge.passed(item, case), 'status': item['status']['description']}
                    if i == 0:
                        result.update({'stdin': case['stdin'], 'expected': case['expected'], 'stdout': judge.decode(item.get('stdout')),
                                       'error': judge.decode(item.get('compile_output')) or judge.decode(item.get('stderr'))})
                    results.append(result)
                score = round(100 * sum(r['passed'] for r in results) / len(results))
                entry.update({'status': 'completed', 'results': results, 'score': score})
                if entry['mode'] == 'submit':
                    database().coding.update_one({'_id': entry['session_id'], 'user_id': entry['user_id']},
                                                 {'$max': {f"best_scores.{entry['question_id']}": score}})
        database().submissions.update_one({'_id': entry['_id']}, {'$set': {k: entry[k] for k in ['status', 'results', 'score', 'message'] if k in entry}})
    return {k: entry[k] for k in ['_id', 'status', 'score', 'results', 'message', 'mode'] if k in entry}
