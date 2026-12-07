import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Award, Check, ChevronLeft, ChevronRight, CircleX, CodeXml, Flame, Play, RotateCcw, Send, ShieldCheck, Trophy, Zap } from 'lucide-react';
import { api } from '../api';
import { Alert, Badge, Button, Heading, Loading, Select, languages } from '../components/UI';
import './Coding.css';

const FALLBACK_SKILL_GROUPS = {
  'Programming languages': ['Python', 'JavaScript', 'TypeScript', 'Java', 'C++', 'C#', 'Go', 'PHP', 'Ruby', 'Rust', 'Kotlin', 'Swift'],
  'Frontend development': ['HTML', 'CSS', 'React', 'Angular', 'Vue', 'Svelte', 'Next.js'],
  'Backend development': ['Django', 'Flask', 'FastAPI', 'Node.js', 'Express', 'Spring Boot', '.NET', 'Laravel', 'ASP.NET', 'REST APIs', 'GraphQL'],
  Testing: ['pytest', 'Jest', 'Vitest', 'Playwright', 'Cypress', 'Selenium', 'JUnit'],
  'SQL and data': ['SQL', 'PostgreSQL', 'MySQL', 'SQLite', 'MongoDB', 'Redis'],
};

const BADGES = [
  { min: 1, title: 'First solve', detail: 'Pass every test on a challenge', Icon: Zap },
  { min: 3, title: 'Problem solver', detail: 'Complete three challenges', Icon: Flame },
  { min: 10, title: 'Lab finisher', detail: 'Complete the full progression', Icon: Trophy },
];

function filename(language) {
  return { Python: 'solution.py', JavaScript: 'solution.js', Java: 'Main.java', 'C++': 'main.cpp' }[language] || 'solution.txt';
}

export default function CodingLab({ catalog }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const skillGroups = catalog?.assessment_skill_groups || FALLBACK_SKILL_GROUPS;
  const [skill, setSkill] = useState('Python');
  const [language, setLanguage] = useState('Python');
  const [session, setSession] = useState(null);
  const [index, setIndex] = useState(0);
  const [sources, setSources] = useState({});
  const [submission, setSubmission] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const editor = useRef(null);

  useEffect(() => {
    setSession(null);
    setError('');
    setIndex(0);
    setSubmission(null);
    if (!id) return;
    try {
      setSources(JSON.parse(sessionStorage.getItem('code:' + id) || '{}'));
      const last = sessionStorage.getItem('submission:' + id);
      if (last) setSubmission({ id: last, status: 'pending' });
    } catch {
      setSources({});
    }
    api('/coding/' + id).then(setSession).catch(e => setError(e.message));
  }, [id]);

  useEffect(() => {
    if (session?.status !== 'validating') return;
    const interval = setInterval(() => api('/coding/' + id).then(setSession).catch(e => setError(e.message)), 3000);
    return () => clearInterval(interval);
  }, [id, session?.status]);

  useEffect(() => {
    if (submission?.status !== 'pending') return;
    let alive = true;
    const check = () => api('/submissions/' + submission.id).then(data => {
      if (!alive) return;
      setSubmission(data);
      if (data.status !== 'pending') {
        sessionStorage.removeItem('submission:' + id);
        api('/coding/' + id).then(setSession).catch(e => setError(e.message));
      }
    }).catch(e => { if (alive) setError(e.message); });
    check();
    const interval = setInterval(check, 2500);
    return () => { alive = false; clearInterval(interval); };
  }, [submission?.id, submission?.status, id]);

  async function start() {
    setBusy(true);
    setError('');
    try {
      const created = await api('/coding', { method: 'POST', body: { skill, language, difficulty: 'progression' } });
      navigate('/coding/' + created.id);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const question = session?.questions?.[index];
  const source = question ? sources[question.id] ?? question.starter : '';
  const bestScores = session?.best_scores || {};
  const solvedCount = Object.values(bestScores).filter(score => score === 100).length;
  const running = busy || submission?.status === 'pending';
  const passedCount = submission?.results?.filter(result => result.passed).length || 0;

  function edit(value) {
    if (!question) return;
    const next = { ...sources, [question.id]: value };
    setSources(next);
    try { sessionStorage.setItem('code:' + id, JSON.stringify(next)); } catch { /* Keep the draft in memory if storage is unavailable. */ }
  }

  function indent(event) {
    if (event.key !== 'Tab') return;
    event.preventDefault();
    const startAt = event.target.selectionStart;
    const endAt = event.target.selectionEnd;
    edit(source.slice(0, startAt) + '  ' + source.slice(endAt));
    requestAnimationFrame(() => editor.current?.setSelectionRange(startAt + 2, startAt + 2));
  }

  async function run(mode) {
    if (!question) return;
    setBusy(true);
    setError('');
    setSubmission(null);
    try {
      const created = await api(`/coding/${id}/submissions`, { method: 'POST', body: { question_id: question.id, source, mode } });
      setSubmission(created);
      sessionStorage.setItem('submission:' + id, created.id);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return <>
    <Heading eyebrow="CODING ARENA" title={id ? 'Solve. Test. Level up.' : 'Your next solve starts here'} action={session?.status === 'ready' && <Button variant="secondary" onClick={() => navigate('/coding')}><RotateCcw size={16} /> New run</Button>}>
      Choose a practice track and execution language, then work through ten curated algorithm challenges from easy to hard.
    </Heading>
    <Alert>{error}</Alert>
    {!id ? <div className="coding-home">
      <section className="coding-setup card">
        <div className="coding-section-heading">
          <div><p className="eyebrow">01 / PICK YOUR TRACK</p><h2>Choose a skill to train</h2></div>
          <span className="coding-setup-mark"><CodeXml size={21} /></span>
        </div>
        <div className="coding-skill-groups">
          {Object.entries(skillGroups).map(([group, skills]) => <section className="coding-skill-group" key={group}>
            <h3>{group}<span>{skills.length}</span></h3>
            <div className="coding-skill-options" role="group" aria-label={group}>
              {skills.map(item => <button key={item} type="button" className={skill === item ? 'selected' : ''} aria-pressed={skill === item} onClick={() => setSkill(item)}>{item}</button>)}
            </div>
          </section>)}
        </div>
        <div className="coding-launch-row">
          <Select label="Execution language" options={languages} value={language} onChange={event => setLanguage(event.target.value)} />
          <Button busy={busy} onClick={start}><Zap size={17} /> Start 10-challenge run</Button>
        </div>
        <p className="coding-generation-note"><ShieldCheck size={15} /> The lab uses a curated challenge bank. Your selected track is saved with the run; challenges use standard input and output.</p>
      </section>
      <aside className="coding-journey">
        <div className="coding-journey-icon"><Trophy size={22} /></div>
        <p className="eyebrow">THE CHALLENGE PATH</p>
        <h2>Build your<br />streak.</h2>
        <p className="coding-journey-copy">Ten problems. Real test cases. One skill pushed further with every solve.</p>
        <div className="coding-level-path">
          <div><span className="coding-level-dot easy">1</span><strong>Warm up</strong><small>3 easy challenges</small></div>
          <div><span className="coding-level-dot medium">2</span><strong>Find your rhythm</strong><small>4 medium challenges</small></div>
          <div><span className="coding-level-dot hard">3</span><strong>Take on the hard set</strong><small>3 hard challenges</small></div>
        </div>
        <div className="coding-journey-foot"><ShieldCheck size={16} /> 5–7 test cases per challenge, including hidden cases</div>
      </aside>
    </div> : !session ? <Loading /> : session.status === 'validating' ? <section className="card coding-validation"><Loading>Testing generated reference solutions against their cases…</Loading><p className="muted center">Unverified generated challenges won’t enter your run.</p></section> : <>
      {session.notice && <Alert type="info">{session.notice}</Alert>}
      {!session.runner_configured && <Alert type="warning">Run sample and Submit are unavailable until an isolated Judge0 endpoint is configured. Set JUDGE0_URL in backend/.env and restart the backend.</Alert>}
      <div className="coding-run-header">
        <div className="coding-run-identity"><span><CodeXml size={19} /></span><div><strong>{session.skill || session.language} track</strong><small>{session.language} execution · Progressive difficulty</small></div></div>
        <div className="coding-run-progress"><span>{solvedCount}<small> / 10 solved</small></span><div><i style={{ width: `${solvedCount * 10}%` }} /></div></div>
        <Button variant="secondary" onClick={() => navigate('/coding')}><RotateCcw size={16} /> New run</Button>
      </div>
      <div className="coding-achievements" aria-label="Earned challenge badges">
        <span className="coding-achievement-label"><Award size={15} /> MILESTONES</span>
        {BADGES.map(({ min, title, detail, Icon }) => <span key={title} className={`coding-achievement ${solvedCount >= min ? 'unlocked' : ''}`} title={detail}><Icon size={15} />{title}</span>)}
      </div>
      {session.status === 'ready' && question && <>
        <nav className="coding-challenge-map" aria-label="Challenges">
          <div className="coding-map-heading"><span>YOUR RUN</span><strong>{String(index + 1).padStart(2, '0')} <i>/ 10</i></strong></div>
          <div className="coding-challenge-steps">{session.questions.map((item, itemIndex) => <button key={item.id} type="button" className={`step-${item.difficulty} ${itemIndex === index ? 'current' : ''} ${bestScores[item.id] === 100 ? 'solved' : ''}`} onClick={() => { setIndex(itemIndex); setSubmission(null); }} disabled={running} aria-label={`Challenge ${itemIndex + 1}: ${item.difficulty}${bestScores[item.id] === 100 ? ', solved' : ''}`} aria-current={itemIndex === index ? 'step' : undefined}><span>{bestScores[item.id] === 100 ? <Check size={15} /> : itemIndex + 1}</span></button>)}</div>
          <div className="coding-challenge-labels"><span>Easy</span><span>Medium</span><span>Hard</span></div>
        </nav>
        <div className="coding-workbench">
          <section className="coding-problem-panel">
            <div className="coding-problem-top"><Badge>CHALLENGE {String(index + 1).padStart(2, '0')}</Badge><Badge tone={question.difficulty === 'hard' ? 'warning' : question.difficulty === 'easy' ? 'success' : ''}>{question.difficulty}</Badge><span className="coding-best-score">Best <strong>{bestScores[question.id] ?? 0}%</strong></span></div>
            <h2>{question.title}</h2>
            <p className="coding-problem-description">{question.description}</p>
            <h3>Constraints</h3><p className="coding-constraints">{question.constraints}</p>
            <div className="coding-sample-block"><h3>Sample input</h3><pre>{question.example.stdin || '(empty input)'}</pre><h3>Expected output</h3><pre>{question.example.expected || '(empty output)'}</pre></div>
            <div className="coding-test-count"><Check size={15} /> {question.test_count} test cases · {question.hidden_test_count} hidden</div>
            <div className="coding-problem-nav"><Button variant="secondary" disabled={index === 0 || running} onClick={() => { setIndex(value => value - 1); setSubmission(null); }}><ChevronLeft size={16} /> Previous</Button><Button variant="secondary" disabled={index === session.questions.length - 1 || running} onClick={() => { setIndex(value => value + 1); setSubmission(null); }}>Next <ChevronRight size={16} /></Button></div>
          </section>
          <section className="coding-editor-panel">
            <div className="coding-editor-bar"><span><i />{filename(session.language)}</span><button type="button" className="icon-button" onClick={() => { if (window.confirm('Reset this solution to the starter code?')) edit(question.starter); }} title="Reset starter code" aria-label="Reset starter code"><RotateCcw size={16} /></button></div>
            <textarea ref={editor} className="coding-editor" spellCheck="false" aria-label="Code editor" value={source} maxLength={20000} onKeyDown={indent} onChange={event => edit(event.target.value)} />
            <div className="coding-editor-actions"><span>Draft saved in this tab</span>{!session.runner_configured && <span className="coding-runner-blocked"><ShieldCheck size={14} /> Judge0 required</span>}<Button variant="secondary" title={!session.runner_configured ? 'Configure JUDGE0_URL to enable code execution' : 'Run against the public sample'} disabled={!session.runner_configured || running} onClick={() => run('run')}><Play size={16} /> Run sample</Button><Button busy={running} title={!session.runner_configured ? 'Configure JUDGE0_URL to enable code execution' : 'Submit against all test cases'} disabled={!session.runner_configured || running} onClick={() => run('submit')}><Send size={16} /> Submit</Button></div>
            <div className="coding-results" aria-live="polite">
              <div className="coding-results-heading"><h3>Test results</h3>{submission?.status === 'completed' && <strong>{passedCount}/{submission.results.length} passed</strong>}</div>
              {!submission ? <p className="muted">Run your code to see the sample result. Submit to run the full test suite.</p> : submission.status === 'pending' ? <Loading>Running in the isolated judge…</Loading> : submission.status === 'unavailable' ? <Alert type="warning">{submission.message}</Alert> : <>
                <Badge tone={submission.score === 100 ? 'success' : 'warning'}>{submission.mode === 'run' ? 'Sample run' : 'Submission'} · {submission.score}% passed</Badge>
                <div className="coding-case-list">{submission.results.map(result => <details key={result.case} className={result.passed ? 'passed' : 'failed'}><summary><span>{result.passed ? <Check size={15} /> : <CircleX size={15} />}</span>Test {String(result.case).padStart(2, '0')}<small>{result.public ? 'Sample' : 'Hidden case'}</small><strong>{result.passed ? 'Passed' : result.status}</strong></summary>{result.public ? <div className="coding-case-output"><span>Output</span><pre>{result.stdout || '(no output)'}</pre><span>Expected</span><pre>{result.expected || '(empty output)'}</pre>{result.error && <pre className="error-output">{result.error}</pre>}</div> : <p className="coding-hidden-case">Hidden input and expected output are kept private.</p>}</details>)}</div>
              </>}
            </div>
          </section>
        </div>
      </>}
    </>}
  </>;
}