import io
from datetime import timedelta
import pytest
from django.test import Client
from django.core.files.uploadedfile import SimpleUploadedFile
from pypdf import PdfReader
from api.db import now
from api.schemas import ResumeDraft, QuestionSet, InterviewQuestionSet, StartInterview
from api.services.pdf import export_resume
from api.services import judge, ai, bank, code_bank, resume, interviews
from conftest import register


def post(c, path, data=None):
    return c.post('/api' + path, data or {}, content_type='application/json')


def test_csrf_auth_and_logout(client, mongo):
    assert Client().get('/api/progress').status_code == 401
    c = Client(enforce_csrf_checks=True)
    assert post(c, '/auth/login', {'email': 'candidate@example.com', 'password': 'Bright!Sky927#'}).status_code == 403
    assert mongo.users.find_one()['password_hash'].startswith('pbkdf2_sha256$')
    assert 'password' not in str(client.get('/api/auth/me').json())
    assert client.cookies['skillentra_session']['httponly']
    assert post(client, '/auth/logout').status_code == 200
    assert client.get('/api/auth/me').status_code == 401
    assert mongo.sessions.count_documents({}) == 0


def test_email_case_and_duplicate(client):
    c = Client(enforce_csrf_checks=True)
    t = c.get('/api/auth/csrf').json()['csrfToken']
    result = c.post('/api/auth/login', {'email': 'CANDIDATE@EXAMPLE.COM', 'password': 'Bright!Sky927#'}, content_type='application/json', HTTP_X_CSRFTOKEN=t)
    assert result.status_code == 200
    result = post(client, '/auth/register', {'full_name': 'Other', 'email': 'CANDIDATE@example.com', 'password': 'Bright!Sky927#', 'confirm_password': 'Bright!Sky927#'})
    assert result.status_code == 409


def test_cross_account_ownership(client):
    created = post(client, '/drafts', {'full_name': 'Owner'}).json()
    other = register(Client(enforce_csrf_checks=True), 'other@example.com')
    assert other.get('/api/drafts/' + created['id']).status_code == 404
    assert other.get('/api/drafts/' + created['id'] + '/pdf').status_code == 404


@pytest.mark.parametrize('template', ['classic', 'modern', 'compact', 'executive', 'academic', 'technical', 'minimalist', 'bold', 'elegant', 'entry-level'])
def test_builder_export_and_pdf_analysis(client, template, mongo):
    draft = ResumeDraft(full_name='Naresh Test', role_name='Software Engineer', email='naresh@example.com', phone='+91 9876543210', template=template,
        summary='Junior Python developer with experience building web applications and testing REST services. Focused on practical problem solving, clear communication and reliable software.',
        skills=['Python', 'Django', 'React', 'SQL', 'Git'],
        projects=[{'title': 'Resume platform', 'organization': 'Personal project', 'start': 'Aug 2025', 'end': 'Present',
                   'details': 'Built and tested 12 REST endpoints with validation and automated tests.\nImplemented authentication and project documentation for a web platform used for practice and learning.'}],
        education=[{'title': 'MCA', 'organization': 'Example University', 'details': 'Studied programming, database systems and software engineering.'}],
        optional_sections=[{'id': 'interests-main', 'type': 'interests', 'title': 'Interests', 'content': 'Open-source mentoring'}],
        section_order=['interests-main', 'summary', 'skills', 'experience', 'projects', 'education', 'certifications']).model_dump()
    created = post(client, '/drafts', draft).json()
    response = client.get('/api/drafts/' + created['id'] + '/pdf')
    assert response.status_code == 200
    assert response.content.startswith(b'%PDF')
    text = '\n'.join(p.extract_text() for p in PdfReader(io.BytesIO(response.content)).pages)
    assert 'Naresh Test' in text and 'Software Engineer' in text and 'naresh@example.com' in text and '+91 9876543210' in text
    assert 'Python' in text and 'EDUCATION' in text and 'Open-source mentoring' in text
    assert text.index('Naresh Test') < text.index('Software Engineer')
    assert text.index('INTERESTS') < text.index('SUMMARY') < text.index('SKILLS')
    upload = SimpleUploadedFile('resume.pdf', response.content, content_type='application/pdf')
    analyzed = client.post('/api/resumes', {'resume': upload, 'technology': 'Python', 'use_ai': 'false'})
    assert analyzed.status_code == 200, analyzed.content
    result = analyzed.json()['report']
    assert 0 <= result['score'] <= 100 and len(result['categories']) == 6
    assert 'python' in result['skills'] and result['ai'] is None
    stored = mongo.reports.find_one()
    assert 'text' not in stored and 'pdf' not in stored


def test_invalid_and_scanned_pdf_rejected(client):
    assert client.post('/api/resumes', {'resume': SimpleUploadedFile('fake.pdf', b'not a PDF')}).status_code == 400
    from pypdf import PdfWriter
    out = io.BytesIO(); writer = PdfWriter(); writer.add_blank_page(612, 792); writer.write(out)
    r = client.post('/api/resumes', {'resume': SimpleUploadedFile('scan.pdf', out.getvalue())})
    assert r.status_code == 400 and 'OCR' in r.json()['error']


def test_resume_job_description_keyword_match():
    text = 'Python Django PostgreSQL AWS developer'
    baseline = resume.analyze(text, 1)
    report = resume.analyze(text, 1, job_description=(
        'We are looking for an experienced developer to join our growing team. '
        'Required skills include Python, Django, PostgreSQL, and AWS. '
        'You will work with colleagues and help deliver high-quality solutions.'
    ))
    assert report['job_match']['score'] == 100
    assert report['job_match']['matched'] == ['aws', 'django', 'postgresql', 'python']
    assert report['job_match']['missing'] == []
    assert report['job_match']['categories'][0]['score'] == report['job_match']['score']
    assert report['score'] == baseline['score']
    assert report['job_match']['level'] == 'Strong'
    assert resume.analyze('No matching skills', 1, job_description='Python Django')['job_match']['level'] == 'Weak'
    assert resume.analyze('Python developer', 1, job_description='Python Django')['job_match']['level'] == 'Medium'


def exam(c, mode='ranked'):
    r = post(c, '/exams', {'technology': 'Python', 'mode': mode, 'use_ai': False, 'monitoring_consent': True, 'fullscreen': True})
    assert r.status_code == 200, r.content
    return r.json()


def test_exam_no_answer_key_server_grading_and_idempotency(client, mongo):
    result = exam(client)
    assert len(result['questions']) == 30
    assert all('correct' not in q and 'explanation' not in q for q in result['questions'])
    stored = mongo.exams.find_one({'_id': result['id']})
    for q in stored['questions']:
        assert post(client, f"/exams/{result['id']}/answers", {'question_id': q['id'], 'option': q['correct']}).status_code == 200
    done = post(client, f"/exams/{result['id']}/submit", {'score': 0}).json()
    assert done['score'] == 100
    assert done['correct_count'] == 30 and done['rank'] == 1
    assert 'questions' not in done and 'answers' not in done
    assert post(client, f"/exams/{result['id']}/submit").json()['score'] == 100
    assert post(client, f"/exams/{result['id']}/answers", {'question_id': q['id'], 'option': 0}).status_code == 409


def test_expired_exam_cannot_save(client, mongo):
    e = exam(client)
    mongo.exams.update_one({'_id': e['id']}, {'$set': {'deadline': now() - timedelta(seconds=1)}})
    assert post(client, f"/exams/{e['id']}/answers", {'question_id': e['questions'][0]['id'], 'option': 0}).status_code == 409
    done = client.get('/api/exams/' + e['id']).json()
    assert done['status'] == 'completed' and done['score'] == 0 and done['timed_out']


def test_only_one_active_and_ranked_daily_limit(client):
    e = exam(client, 'ranked')
    assert post(client, '/exams', {'technology': 'Java', 'mode': 'ranked', 'monitoring_consent': True, 'fullscreen': True}).status_code == 409
    post(client, f"/exams/{e['id']}/submit")
    assert post(client, '/exams', {'technology': 'Python', 'mode': 'ranked', 'monitoring_consent': True, 'fullscreen': True}).status_code == 409


def test_events_deduplicate_and_exclude_flagged_result(client):
    e = exam(client, 'ranked')
    for i in range(3):
        r = post(client, f"/exams/{e['id']}/events", {'event_id': str(i), 'kind': 'visibility_lost'})
        assert r.status_code == 200
        again = post(client, f"/exams/{e['id']}/events", {'event_id': str(i), 'kind': 'visibility_lost'})
        assert again.json()['event_count'] == i + 1
    assert r.json()['status'] == 'completed' and r.json()['integrity'] == 'review_required'
    assert client.get('/api/leaderboard').json()['items'] == []


@pytest.mark.parametrize('kind', ['fullscreen_exit', 'multiple_faces', 'external_voice', 'monitoring_unavailable'])
def test_critical_monitoring_event_terminates_attempt_immediately(client, kind):
    result = exam(client)
    response = post(client, f"/exams/{result['id']}/events", {'event_id': 'critical-event', 'kind': kind})
    assert response.status_code == 200
    assert response.json()['status'] == 'completed'
    assert response.json()['integrity'] == 'review_required'
    assert 'questions' not in response.json() and 'answers' not in response.json()


def test_heartbeat_gap_and_leaderboard_privacy(client, mongo):
    e = exam(client, 'ranked')
    post(client, f"/exams/{e['id']}/submit")
    rows = client.get('/api/leaderboard').json()['items']
    assert len(rows) == 1 and rows[0]['is_you'] and 'email' not in rows[0]
    client.patch('/api/auth/me', {'leaderboard_opt_in': False}, content_type='application/json')
    assert client.get('/api/leaderboard').json()['items'] == []


def test_unknown_option_id_and_payload_validation(client):
    e = exam(client)
    assert post(client, f"/exams/{e['id']}/answers", {'question_id': '$bad.key', 'option': 0}).status_code == 400
    assert post(client, f"/exams/{e['id']}/answers", {'question_id': e['questions'][0]['id'], 'option': True}).status_code == 400
    assert post(client, '/interviews', {'technology': {'$ne': None}}).status_code == 400
    assert post(client, '/interviews', {'technology': 'Django'}).status_code == 400


def test_resume_interview_question_range_and_no_fake_ai_grade(client):
    draft = ResumeDraft(full_name='Naresh Sharma', role_name='Backend Developer',
        summary='Backend developer with experience designing REST services and relational data systems. I built an inventory reconciliation API for a retail operations project and improved reliability through integration tests.',
        skills=['Python', 'Django', 'PostgreSQL', 'pytest'],
        projects=[{'title': 'Inventory reconciliation API', 'organization': 'Portfolio project',
                   'details': 'Built a Django API that reconciled inventory records and reduced manual review. Added pytest integration coverage for duplicate and delayed updates.'}]).model_dump()
    resume_pdf = export_resume(draft)
    response = client.post('/api/interviews', data={
        'target_role': 'Backend Developer', 'use_ai': 'false',
        'resume': SimpleUploadedFile('candidate.pdf', resume_pdf, content_type='application/pdf'),
    })
    assert response.status_code == 200
    r = response.json()
    assert 15 <= r['question_count'] <= 20
    assert r['current_question'].startswith('Hey Naresh,')
    assert 'tell me about yourself' in r['current_question'].lower()
    assert r['question_source'] == 'Resume-based practice questions'
    stored = mongo.interviews.find_one({'_id': r['id']})
    assert 'resume_text' not in stored and 'resume_pdf' not in stored
    assert any('Django' in question or 'PostgreSQL' in question for question in stored['questions'])
    assert any('inventory reconciliation' in question.lower() for question in stored['questions'])
    for i in range(r['question_count']):
        answer = {'turn': i, 'answer': 'I built a project and tested the behavior using repeatable test cases.'}
        if i == 2:
            answer = {'turn': i, 'skip': True}
        r = post(client, f"/interviews/{r['id']}/answers", answer).json()
        assert len(r['turns']) == i + 1
    assert r['status'] == 'completed' and r['score'] is None and r['ai_scored_turns'] == 0
    assert r['turns'][2]['skipped'] and r['turns'][2]['evaluation']['grading'] == 'Skipped'
    assert r['coaching']['improvements'] and r['coaching']['practice_plan']
    assert 'AI unavailable or disabled' in r['coaching_source']
    assert any('skipped topic' in item.lower() for item in r['coaching']['improvements'])
    assert post(client, f"/interviews/{r['id']}/answers", {'turn': r['question_count'] - 1, 'answer': 'another'}).status_code == 409


def test_interview_question_plan_requires_self_introduction():
    questions = [f'Question {index}: describe a project and its outcome in detail.' for index in range(15)]
    with pytest.raises(ValueError, match='self-introduction'):
        InterviewQuestionSet(questions=questions)


def test_interview_questions_use_skills_projects_and_ignore_profile():
    text = '\n'.join([
        'Naresh Sharma', 'PROFILE', 'Expert React and Java developer seeking a role.',
        'SKILLS', 'Python, HTML, CSS',
        'PROJECTS', 'Inventory reconciliation API - Portfolio project',
        '- Built a Django API with audit logging.',
        'Expense dashboard - Analytics project',
        '- Created a dashboard for weekly sales reports.',
        'EXPERIENCE', 'Developed a Python API and tested duplicate and invalid requests.',
    ])
    sections = interviews.interview_resume_sections(text)
    skills = interviews.resume_skills(sections)
    projects = interviews.resume_project_names(sections['projects'])
    questions = interviews.resume_questions(sections, StartInterview(target_role='Web Developer', use_ai=False), 'Naresh')
    InterviewQuestionSet(questions=questions)
    assert skills == ['Python', 'HTML', 'CSS']
    assert len(questions) == 18 and questions[0].startswith('Hey Naresh,')
    assert all(skill in ' '.join(questions) for skill in skills)
    assert projects == ['Inventory reconciliation API', 'Expense dashboard']
    assert all(project.lower() in ' '.join(questions).lower() for project in projects)
    assert 'React' not in str(sections) and 'Java developer' not in str(sections)


def test_interview_ai_receives_only_skills_experience_and_projects(monkeypatch, mongo):
    text = '\n'.join([
        'Naresh Sharma', 'PROFILE', 'Expert React and C++ developer seeking a role.',
        'SUMMARY', 'Experienced Java architect with broad leadership skills.',
        'SKILLS', 'Python, HTML, CSS',
        'PROJECTS', 'Inventory reconciliation API - Portfolio project',
        '- Built a Django API with audit logging.',
        'Expense dashboard - Analytics project',
        '- Created a dashboard for weekly sales reports.',
        'EXPERIENCE', 'Developed a Python API and tested duplicate and invalid requests.',
    ])
    questions = ['Tell me about yourself and your experience in detail.']
    questions.extend(f'Question {index}: explain a listed skill, project decision, and result in detail.' for index in range(1, 18))
    generated = InterviewQuestionSet(questions=questions)
    captured = {}

    def fake_generate(task, instruction, data, schema):
        captured.update(data)
        return generated, 'test provider'

    monkeypatch.setattr(interviews, 'generate', fake_generate)
    session = interviews.create_interview('test-user', StartInterview(target_role='Web Developer', use_ai=True), text)
    assert session['question_count'] == 18
    assert session['current_question'].startswith('Hey Naresh,')
    assert captured['detected_technical_skills'] == ['Python', 'HTML', 'CSS']
    assert captured['project_names_to_cover'] == ['Inventory reconciliation API', 'Expense dashboard']
    assert set(captured) == {'skills', 'experience', 'projects', 'detected_technical_skills', 'project_names_to_cover', 'candidate_first_name', 'target_role', 'requested_question_count'}
    assert 'React' not in str(captured) and 'C++' not in str(captured) and 'architect' not in str(captured)
    assert session['question_source'] == 'Resume-based practice questions'
    assert all(name.lower() in ' '.join(session['questions']).lower() for name in captured['project_names_to_cover'])


@pytest.mark.parametrize('language', ['Python', 'JavaScript', 'Java', 'C++'])
@pytest.mark.parametrize('difficulty', ['easy', 'medium', 'hard'])
def test_coding_exactly_ten_progressive_questions_and_hidden_cases_private(client, language, difficulty):
    result = post(client, '/coding', {'language': language, 'difficulty': difficulty, 'use_ai': True}).json()
    assert result['source'] == 'Curated challenge bank'
    assert len(result['questions']) == 10
    assert [q['difficulty'] for q in result['questions']] == ['easy'] * 3 + ['medium'] * 4 + ['hard'] * 3
    for q in result['questions']:
        assert 'tests' not in q and 'reference_solution' not in q and 4 <= q['hidden_test_count'] <= 6
        assert q['test_count'] == q['hidden_test_count'] + 1
    r = post(client, f"/coding/{result['id']}/submissions", {'question_id': result['questions'][0]['id'], 'source': 'print(1)'})
    assert r.status_code == 503


def test_code_execution_scoring_and_hidden_output(client, mongo, monkeypatch):
    monkeypatch.setenv('JUDGE0_URL', 'http://isolated-judge.example')
    monkeypatch.setattr(judge, 'submit', lambda source, language, tests: [str(i) for i in range(len(tests))])
    d = post(client, '/coding', {'language': 'Python', 'difficulty': 'easy', 'use_ai': False}).json()
    r = post(client, f"/coding/{d['id']}/submissions", {'question_id': d['questions'][0]['id'], 'source': 'untrusted program', 'mode': 'submit'}).json()
    cases = mongo.submissions.find_one({'_id': r['id']})['tests']
    monkeypatch.setattr(judge, 'poll', lambda tokens: [{'status': {'id': 3, 'description': 'Accepted'}, 'stdout': judge.encode(t['expected'])} for t in cases])
    result = client.get('/api/submissions/' + r['id']).json()
    assert result['score'] == 100 and result['status'] == 'completed'
    assert 'stdout' in result['results'][0]
    assert all('stdout' not in x and 'stdin' not in x and 'expected' not in x for x in result['results'][1:])
    best = client.get('/api/coding/' + d['id']).json()['best_scores']
    assert best[d['questions'][0]['id']] == 100


def test_ai_failure_and_schema_invalid_fallback(monkeypatch):
    monkeypatch.setenv('AI_PROVIDER', 'ollama')
    class Response:
        def raise_for_status(self): pass
        def json(self): return {'message': {'content': '{"questions": []}'}}
    monkeypatch.setattr('httpx.Client.post', lambda *a, **kw: Response())
    result, notice = ai.generate('exam', 'Generate questions', {}, QuestionSet)
    assert result is None and 'unavailable' in notice


def test_account_deletion_removes_data(client, mongo):
    post(client, '/drafts', {'full_name': 'Test'})
    r = client.delete('/api/auth/me', {'password': 'Bright!Sky927#'}, content_type='application/json')
    assert r.status_code == 200
    assert mongo.users.count_documents({}) == mongo.drafts.count_documents({}) == mongo.sessions.count_documents({}) == 0


def test_curated_bank_schema():
    for tech in bank.ASSESSMENT_SKILLS:
        rows = bank.assessment_fallback_questions(tech)
        assert len(rows) == 30 and len({row['question'] for row in rows}) == 30
        QuestionSet.model_validate({'questions': [{k: v for k, v in q.items() if k != 'id'} for q in rows]})
        if tech == 'Python':
            assert not any('sound approach' in row['question'].casefold() for row in rows)
        if tech == 'MongoDB':
            assert not any('sound approach' in row['question'].casefold() for row in rows)
            assert not any('bug report without clear steps' in row['question'].casefold() for row in rows)
