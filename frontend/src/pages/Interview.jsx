import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { BriefcaseBusiness, FileUp, Mic, MicOff, Send, SkipForward, Video, VideoOff, Volume2 } from 'lucide-react';
import { api } from '../api';
import { Alert, AIConsent, Badge, Button, Field, Heading, Loading, Stats } from '../components/UI';
import './Interview.css';

export default function Interview({ catalog }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [targetRole, setTargetRole] = useState('');
  const [resumeFile, setResumeFile] = useState(null);
  const [useAI, setUseAI] = useState(true);
  const [session, setSession] = useState(null);
  const [answer, setAnswer] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [camera, setCamera] = useState(false);
  const [voice, setVoice] = useState(true);
  const recognition = useRef(null);
  const video = useRef(null);
  const stream = useRef(null);
  const spoken = useRef('');
  const spokenCoaching = useRef('');
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  useEffect(() => {
    setSession(null);
    setAnswer('');
    setError('');
    if (id) api('/interviews/' + id).then(setSession).catch(e => setError(e.message));
  }, [id]);

  useEffect(() => {
    if (!id || session?.status !== 'evaluating') return;
    const timer = setInterval(() => api('/interviews/' + id).then(setSession).catch(e => setError(e.message)), 3000);
    return () => clearInterval(timer);
  }, [id, session?.status]);

  useEffect(() => () => {
    recognition.current?.abort();
    window.speechSynthesis?.cancel();
    stream.current?.getTracks().forEach(track => track.stop());
  }, []);

  useEffect(() => {
    if (camera && video.current) video.current.srcObject = stream.current;
  }, [camera]);

  function speak(text) {
    if (!window.speechSynthesis) {
      setError('Speech playback is unavailable in this browser. You can still read and answer each question.');
      return;
    }
    recognition.current?.stop();
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = 'en-IN';
    utterance.rate = 0.96;
    utterance.onstart = () => setSpeaking(true);
    utterance.onend = utterance.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utterance);
  }

  function coachingNarration(coaching) {
    return [
      'Thanks for completing the interview. Here are a few supportive suggestions for your next conversation.',
      coaching.summary,
      'A strength to keep building on.', ...coaching.strengths,
      'A few areas you could strengthen.', ...coaching.improvements,
      'A gentle practice plan for next time.', ...coaching.practice_plan,
    ].join(' ');
  }

  function speakCoaching() {
    if (speaking) {
      window.speechSynthesis?.cancel();
      setSpeaking(false);
      return;
    }
    if (!session?.coaching) return;
    speak(coachingNarration(session.coaching));
  }

  useEffect(() => {
    if (session?.status === 'active' && voice && spoken.current !== session.current_question) {
      spoken.current = session.current_question;
      speak(session.current_question);
    }
    if (session?.status === 'completed') {
      window.speechSynthesis?.cancel();
      stream.current?.getTracks().forEach(track => track.stop());
      setCamera(false);
      setSpeaking(false);
      const coachingKey = session.id || id;
      if (session.coaching && spokenCoaching.current !== coachingKey) {
        spokenCoaching.current = coachingKey;
        speak(coachingNarration(session.coaching));
      }
    }
  }, [id, session?.coaching, session?.current_question, session?.id, session?.status, voice]);

  function listen() {
    setError('');
    if (listening) {
      recognition.current?.stop();
      return;
    }
    if (!Recognition) {
      setError('Voice input is unavailable. Use Chrome or Edge, or type your answer below.');
      return;
    }
    window.speechSynthesis?.cancel();
    setSpeaking(false);
    const recorder = new Recognition();
    recorder.lang = 'en-IN';
    recorder.continuous = true;
    recorder.interimResults = true;
    const base = answer.trim();
    recorder.onresult = event => {
      const words = Array.from(event.results).map(result => result[0].transcript).join(' ');
      setAnswer((base ? base + ' ' : '') + words);
    };
    recorder.onstart = () => setListening(true);
    recorder.onend = () => setListening(false);
    recorder.onerror = event => {
      setListening(false);
      setError(event.error === 'not-allowed' ? 'Microphone permission was denied. Allow access or type your answer.' : 'Voice input stopped. Your transcript is still editable.');
    };
    recognition.current = recorder;
    try { recorder.start(); } catch { setError('Could not start the microphone. Try again.'); }
  }

  async function toggleCamera() {
    if (camera) {
      stream.current?.getTracks().forEach(track => track.stop());
      setCamera(false);
      return;
    }
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      setCamera(true);
    } catch {
      setError('Camera access is unavailable. You can continue without a camera.');
    }
  }

  async function start() {
    if (!resumeFile) {
      setError('Upload your resume PDF to build a role-specific interview.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const body = new FormData();
      body.append('resume', resumeFile);
      body.append('target_role', targetRole);
      body.append('use_ai', String(useAI));
      const result = await api('/interviews', { method: 'POST', body });
      setSession(result);
      navigate('/interview/' + result.id);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function send(event) {
    event.preventDefault();
    recognition.current?.stop();
    window.speechSynthesis?.cancel();
    setBusy(true);
    setError('');
    try {
      const result = await api(`/interviews/${id}/answers`, { method: 'POST', body: { answer, turn: session.turns.length } });
      setSession(result);
      setAnswer('');
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function skipQuestion() {
    if (answer.trim() && !window.confirm('Skip this question and discard your current answer?')) return;
    recognition.current?.stop();
    window.speechSynthesis?.cancel();
    setSpeaking(false);
    setBusy(true);
    setError('');
    try {
      const result = await api(`/interviews/${id}/answers`, { method: 'POST', body: { turn: session.turns.length, skip: true } });
      setSession(result);
      setAnswer('');
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return <>
    <Heading eyebrow="PRACTICE YOUR ANSWERS. FIND YOUR VOICE." title={session?.status === 'completed' ? 'One interview closer to confident.' : 'Practice a resume-based interview.'}>
      Upload your resume to prepare realistic questions about your skills, projects, and experience.
    </Heading>
    <Alert>{error}</Alert>
    {!session && !id ? <div className="setup-grid interview-setup-grid">
      <section className="card setup-card interview-setup-card">
        <h2>Start with your resume</h2>
        <p className="muted">Upload a text-based PDF. Your interview will open with an introduction question and continue with questions about your listed projects and skills.</p>
        <Field label="Resume (PDF)">
          <input type="file" accept="application/pdf,.pdf" onChange={event => setResumeFile(event.target.files?.[0] || null)} />
        </Field>
        {resumeFile && <p className="interview-file-name" role="status">{resumeFile.name} · {(resumeFile.size / 1024 / 1024).toFixed(1)} MB</p>}
        <Field label="Role you’re applying for">
          <input value={targetRole} maxLength={120} onChange={event => setTargetRole(event.target.value)} placeholder="e.g. Backend Developer" />
        </Field>
        <AIConsent checked={useAI} onChange={setUseAI} context="your resume text and interview answers" provider={catalog?.ai?.interview?.provider} />
        <Button busy={busy} disabled={!resumeFile} onClick={start}>
          <FileUp size={18} />{busy ? 'Analyzing your resume…' : 'Analyze resume & start'}
        </Button>
        <p className="small muted interview-privacy-note">The PDF is read to prepare your session and is not stored. With AI enabled, extracted resume text and your answers are sent to the configured provider.</p>
      </section>
      <section className="interview-intro-panel">
        <div className="interview-intro-copy">
          <p className="eyebrow">REAL-WORLD PRACTICE</p>
          <h2>Questions from your experience, not a question bank.</h2>
          <p>Practice introducing yourself, explaining your contributions, discussing decisions, and reflecting on outcomes.</p>
          <div className="interview-promise"><BriefcaseBusiness size={18} /><span>Eighteen technical and project questions tailored to your resume</span></div>
        </div>
        <img className="interview-portrait" src="/ai-interviewer.jpg" alt="AI interviewer portrait" />
      </section>
    </div> : !session ? <Loading /> : session.status === 'completed' ? <>
      {session.coaching && <section className="card interview-coaching">
        <div className="interview-coaching-header">
          <div>
            <p className="eyebrow">POST-INTERVIEW COACHING</p>
            <h2>Your next steps</h2>
          </div>
          <Badge>{session.coaching_source}</Badge>
        </div>
        <Button type="button" variant="secondary" onClick={speakCoaching} aria-pressed={speaking}>
          <Volume2 size={18} />{speaking ? 'Stop speaking' : 'Listen again'}
        </Button>
        <p className="small muted" role="status" aria-live="polite">{speaking ? 'Your interviewer is sharing your feedback aloud.' : 'Your interviewer will share supportive feedback aloud. You can listen again or open the transcript.'}</p>
        <details className="review-detail interview-coaching-transcript">
          <summary>Open written transcript</summary>
          <p className="interview-coaching-summary">{session.coaching.summary}</p>
          <div className="interview-coaching-grid">
            <div>
              <h3>Strengths to keep</h3>
              <ul>{session.coaching.strengths.map((item, index) => <li key={index}>{item}</li>)}</ul>
            </div>
            <div>
              <h3>Areas to improve</h3>
              <ul>{session.coaching.improvements.map((item, index) => <li key={index}>{item}</li>)}</ul>
            </div>
          </div>
          <div className="interview-practice-plan">
            <h3>Practice plan</h3>
            <ol>{session.coaching.practice_plan.map((item, index) => <li key={index}>{item}</li>)}</ol>
          </div>
        </details>
      </section>}
      <Stats items={[
        { label: 'Overall feedback score', value: session.score == null ? 'Not graded' : `${session.score}/100` },
        { label: 'Questions answered', value: session.turns.filter(turn => !turn.skipped).length },
        { label: 'Questions skipped', value: session.turns.filter(turn => turn.skipped).length },
        { label: 'AI-graded answers', value: `${session.ai_scored_turns || 0}/${session.question_count || session.turns.length}` },
      ]} />
      <Alert type="info">{session.ai_scored_turns > 0 && session.ai_scored_turns === session.turns.filter(turn => !turn.skipped).length ? 'AI feedback is a practice estimate, not a hiring decision.' : 'An overall score, when available, covers only AI-graded answers. Checklist feedback does not verify technical correctness.'}</Alert>
      <section className="card">
        <h2>Your interview review</h2>
        {session.turns.map((turn, index) => <details className="review-detail" key={index} open={index === 0}>
          <summary>{index + 1}. {turn.question}</summary>
          {turn.skipped ? <p className="answer-quote muted">You skipped this question. No answer was submitted or scored.</p> : <p className="answer-quote">{turn.answer}</p>}
          <Badge>{turn.evaluation.grading}</Badge>
          <h3>Feedback</h3>
          <p>{turn.evaluation.feedback}</p>
          <h3>{turn.skipped ? 'What to review' : 'A stronger answer'}</h3>
          <p>{turn.evaluation.ideal_answer}</p>
          {!turn.skipped && <p className="small muted">Technical: {turn.evaluation.technical ?? 'Not graded'} · Clarity: {turn.evaluation.clarity ?? 'Not scored'} · Examples: {turn.evaluation.examples ?? 'Not scored'}</p>}
        </details>)}
        <Button onClick={() => navigate('/interview')}>Practice again</Button>
      </section>
    </> : <div className="interview-grid">
      <section className="card interview-stage">
        <div className="stage-top">
          <Badge>{session.target_role || 'Resume-based interview'}</Badge>
          <span className="small muted">Question {session.turns.length + 1} of {session.question_count || 18}</span>
        </div>
        <div className={`interview-video-frame ${speaking || busy ? 'active' : ''}`}>
          <img src="/ai-interviewer.jpg" alt="AI interviewer" />
          <div className="interview-video-caption">
            <strong>AI Interviewer</strong>
            <span>{busy ? 'Reviewing your answer' : speaking ? 'Speaking' : 'Ready to hear your answer'}</span>
          </div>
        </div>
        <p className="eyebrow">{busy ? 'REVIEWING YOUR ANSWER' : speaking ? 'YOUR INTERVIEWER IS SPEAKING' : 'YOUR INTERVIEWER'}</p>
        <h2>{session.current_question}</h2>
        <Badge>{session.question_source}</Badge>
        <div className="actions centered">
          <Button variant="secondary" onClick={() => speak(session.current_question)} disabled={busy}><Volume2 size={18} /> Replay question</Button>
          <label className="checkbox"><input type="checkbox" checked={voice} onChange={event => { setVoice(event.target.checked); if (!event.target.checked) window.speechSynthesis?.cancel(); }} /> Spoken questions</label>
        </div>
        {session.turns.length > 0 && <div className="inline-feedback">
          <strong>Feedback on your previous answer</strong>
          <p>{session.turns.at(-1).evaluation.feedback}</p>
          <Badge>{session.turns.at(-1).evaluation.grading}</Badge>
        </div>}
      </section>
      <section className="card interview-response">
        <div className="camera-preview">{camera ? <video ref={video} autoPlay muted playsInline /> : <>
          <VideoOff size={26} /><span>Camera is off</span><small>Optional · private self-preview</small>
        </>}</div>
        <Button variant="ghost" onClick={toggleCamera}>{camera ? <VideoOff size={17} /> : <Video size={17} />}{camera ? 'Turn camera off' : 'Enable camera'}</Button>
        <form onSubmit={send}>
          <label className="field">
            <span>Your answer</span>
            <textarea rows={8} value={answer} maxLength={6000} onChange={event => setAnswer(event.target.value)} placeholder="Talk through your approach or type your answer here…" required disabled={busy} />
          </label>
          <div className="actions">
            <Button type="button" variant={listening ? 'danger' : 'secondary'} onClick={listen} disabled={busy}>{listening ? <MicOff size={18} /> : <Mic size={18} />}{listening ? 'Stop microphone' : 'Speak answer'}</Button>
            <Button type="button" variant="ghost" onClick={skipQuestion} disabled={busy || session.status !== 'active'}><SkipForward size={18} /> Skip question</Button>
            <Button busy={busy} disabled={!answer.trim() || session.status !== 'active'}><Send size={17} />{session.turns.length + 1 >= (session.question_count || 18) ? 'Finish interview' : 'Send answer'}</Button>
          </div>
          <p className="form-note" role="status">{listening ? 'Listening… Stop the microphone when you finish.' : 'Check your transcript before sending.'}</p>
        </form>
      </section>
    </div>}
  </>;
}