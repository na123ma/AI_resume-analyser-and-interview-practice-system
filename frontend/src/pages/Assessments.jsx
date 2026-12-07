import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useParams, Link } from 'react-router-dom';
import { AlertTriangle, ArrowLeft, ArrowRight, Camera, Check, Clock, Maximize, ShieldCheck, Trophy, VideoOff } from 'lucide-react';
import { FaceDetector, FilesetResolver } from '@mediapipe/tasks-vision';
import { api } from '../api';
import { Alert, Badge, Button, Checkbox, Heading, Loading, Stats, clock } from '../components/UI';
import './Assessments.css';

const DEFAULT_SKILL_GROUPS = {
  'Programming languages': ['Python', 'JavaScript', 'TypeScript', 'Java', 'C++', 'C#', 'Go', 'PHP', 'Ruby', 'Rust', 'Kotlin', 'Swift'],
  'Frontend development': ['HTML', 'CSS', 'React', 'Angular', 'Vue', 'Svelte', 'Next.js'],
  'Backend development': ['Django', 'Flask', 'FastAPI', 'Node.js', 'Express', 'Spring Boot', '.NET', 'Laravel', 'ASP.NET', 'REST APIs', 'GraphQL'],
  Testing: ['pytest', 'Jest', 'Vitest', 'Playwright', 'Cypress', 'Selenium', 'JUnit'],
  'SQL and data': ['SQL', 'PostgreSQL', 'MySQL', 'SQLite', 'MongoDB', 'Redis'],
};

const FACE_ASSETS = '/assessment-assets';

async function openLocalMonitor() {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error('Camera and microphone access requires a secure browser context.');
  if (!document.documentElement.requestFullscreen && !document.fullscreenElement) throw new Error('This browser does not support full-screen assessments.');
  const fullscreenRequest = document.fullscreenElement ? Promise.resolve() : document.documentElement.requestFullscreen();
  const mediaRequest = navigator.mediaDevices.getUserMedia({
    video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } },
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  });
  let media;
  let detector;
  try {
    await fullscreenRequest;
    media = await mediaRequest;
    const fileset = await FilesetResolver.forVisionTasks(`${FACE_ASSETS}/mediapipe/wasm`);
    detector = await FaceDetector.createFromOptions(fileset, {
      baseOptions: { modelAssetPath: `${FACE_ASSETS}/blaze_face_short_range.tflite`, delegate: 'CPU' },
      runningMode: 'VIDEO',
      minDetectionConfidence: 0.65,
    });
    const probe = document.createElement('video');
    probe.muted = true;
    probe.playsInline = true;
    const ready = new Promise((resolve, reject) => {
      probe.onloadeddata = resolve;
      probe.onerror = reject;
    });
    probe.srcObject = media;
    await probe.play();
    if (probe.readyState < 2) await ready;
    const detections = detector.detectForVideo(probe, performance.now()).detections;
    probe.pause();
    probe.srcObject = null;
    probe.remove();
    if (detections.length > 1) throw new Error('More than one face is visible. Make sure only you are in camera view, then try again.');
    return { media, detector };
  } catch (error) {
    media?.getTracks().forEach(track => track.stop());
    detector?.close();
    if (document.fullscreenElement) await document.exitFullscreen().catch(() => {});
    throw error;
  }
}

export default function Assessments({ catalog }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const skillGroups = catalog?.assessment_skill_groups || DEFAULT_SKILL_GROUPS;
  const [skill, setSkill] = useState('Python');
  const [monitorConsent, setMonitorConsent] = useState(false);
  const [exam, setExam] = useState(null);
  const [active, setActive] = useState(null);
  const [answers, setAnswers] = useState({});
  const [index, setIndex] = useState(0);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [remaining, setRemaining] = useState(1800);
  const [fullscreen, setFullscreen] = useState(!!document.fullscreenElement);
  const [monitoringReady, setMonitoringReady] = useState(false);
  const [cameraStream, setCameraStream] = useState(null);
  const offset = useRef(0);
  const submitting = useRef(false);
  const terminationSent = useRef(false);
  const lastEvent = useRef({});
  const camera = useRef(null);
  const stream = useRef(null);
  const detector = useRef(null);
  const audioContext = useRef(null);
  const monitorFrame = useRef(0);
  const voiceTimer = useRef(0);

  function accept(data) {
    offset.current = new Date(data.server_now).getTime() - Date.now();
    setExam(data);
  }

  const sendEvent = useCallback((kind, message = '') => {
    const timestamp = Date.now();
    if (timestamp - (lastEvent.current[kind] || 0) < 1500) return;
    lastEvent.current[kind] = timestamp;
    if (['fullscreen_exit', 'multiple_faces', 'external_voice', 'monitoring_unavailable'].includes(kind)) {
      if (terminationSent.current) return;
      terminationSent.current = true;
      setBusy(true);
      if (message) setError(message);
      stopMonitoring();
    }
    if (!id) return;
    api(`/exams/${id}/events`, { method: 'POST', body: { kind, event_id: crypto.randomUUID() } })
      .then(data => { accept(data); setBusy(false); })
      .catch(e => { setBusy(false); setError(e.message); });
  }, [id]);

  function stopMonitoring() {
    cancelAnimationFrame(monitorFrame.current);
    clearInterval(voiceTimer.current);
    audioContext.current?.close().catch(() => {});
    audioContext.current = null;
    stream.current?.getTracks().forEach(track => track.stop());
    stream.current = null;
    detector.current?.close();
    detector.current = null;
    setCameraStream(null);
    setMonitoringReady(false);
  }

  useEffect(() => {
    setError('');
    setExam(null);
    setIndex(0);
    setAnswers({});
    submitting.current = false;
    terminationSent.current = false;
    if (id) {
      api('/exams/' + id).then(data => {
        accept(data);
        setAnswers(data.answers || {});
      }).catch(e => setError(e.message));
    } else {
      api('/exams/active').then(data => setActive(data.exam)).catch(e => setError(e.message));
    }
  }, [id]);

  async function submit() {
    if (submitting.current || !id) return;
    submitting.current = true;
    setBusy(true);
    setError('');
    try { accept(await api(`/exams/${id}/submit`, { method: 'POST' })); }
    catch (e) { submitting.current = false; setError(e.message); }
    finally { setBusy(false); }
  }

  useEffect(() => {
    if (exam?.status !== 'active') {
      if (exam?.status === 'completed') {
        stopMonitoring();
        if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      }
      return;
    }
    const tick = () => {
      const seconds = Math.max(0, (new Date(exam.deadline).getTime() - Date.now() - offset.current) / 1000);
      setRemaining(seconds);
      if (seconds <= 0) submit();
    };
    tick();
    const timer = setInterval(tick, 1000);
    const heartbeat = setInterval(() => api(`/exams/${id}/heartbeat`, { method: 'POST' }).then(accept).catch(e => setError(e.message)), 15000);
    return () => { clearInterval(timer); clearInterval(heartbeat); };
  }, [id, exam?.status, exam?.deadline]);

  useEffect(() => {
    if (exam?.status !== 'active' || !monitoringReady || !cameraStream || !detector.current) return;
    let activeMonitor = true;
    let consecutiveMultipleFaces = 0;
    let lastFaceScan = 0;
    let voiceStartedAt = 0;
    if (camera.current) {
      camera.current.srcObject = cameraStream;
      camera.current.play().catch(error => {
        if (!activeMonitor || error?.name === 'AbortError') return;
        sendEvent('monitoring_unavailable', 'Camera monitoring stopped. This attempt is ending.');
      });
    }

    const scanFaces = timestamp => {
      if (!activeMonitor) return;
      if (timestamp - lastFaceScan > 350 && camera.current?.readyState >= 2) {
        lastFaceScan = timestamp;
        try {
          const faces = detector.current.detectForVideo(camera.current, timestamp).detections.length;
          consecutiveMultipleFaces = faces > 1 ? consecutiveMultipleFaces + 1 : 0;
          if (consecutiveMultipleFaces >= 3) {
            sendEvent('multiple_faces', 'More than one face was detected. This assessment is ending.');
            return;
          }
        } catch {
          sendEvent('monitoring_unavailable', 'Face monitoring became unavailable. This assessment is ending.');
          return;
        }
      }
      monitorFrame.current = requestAnimationFrame(scanFaces);
    };
    monitorFrame.current = requestAnimationFrame(scanFaces);

    try {
      const context = new AudioContext();
      audioContext.current = context;
      const source = context.createMediaStreamSource(cameraStream);
      const highPass = context.createBiquadFilter();
      highPass.type = 'highpass';
      highPass.frequency.value = 140;
      const lowPass = context.createBiquadFilter();
      lowPass.type = 'lowpass';
      lowPass.frequency.value = 3800;
      const analyser = context.createAnalyser();
      analyser.fftSize = 1024;
      source.connect(highPass);
      highPass.connect(lowPass);
      lowPass.connect(analyser);
      const samples = new Float32Array(analyser.fftSize);
      voiceTimer.current = setInterval(() => {
        if (!activeMonitor) return;
        analyser.getFloatTimeDomainData(samples);
        const rms = Math.sqrt(samples.reduce((sum, sample) => sum + sample * sample, 0) / samples.length);
        if (rms > 0.045) {
          if (!voiceStartedAt) voiceStartedAt = Date.now();
          if (Date.now() - voiceStartedAt > 1800) {
            sendEvent('external_voice', 'Speech activity was detected during the assessment. This attempt is ending. The system does not identify who spoke.');
            voiceStartedAt = 0;
          }
        } else if (rms < 0.025) {
          voiceStartedAt = 0;
        }
      }, 200);
    } catch {
      sendEvent('monitoring_unavailable', 'Microphone monitoring became unavailable. This assessment is ending.');
    }

    const visibility = () => { if (document.hidden) sendEvent('visibility_lost'); };
    const fullscreenChange = () => {
      const isFullscreen = !!document.fullscreenElement;
      setFullscreen(isFullscreen);
      if (!isFullscreen) sendEvent('fullscreen_exit', 'Full-screen mode was exited. This assessment is ending.');
    };
    const paste = event => { event.preventDefault(); sendEvent('paste_attempt'); };
    const copy = event => { event.preventDefault(); sendEvent('copy_attempt'); };
    const contextMenu = event => event.preventDefault();
    const unload = event => { event.preventDefault(); event.returnValue = ''; };
    document.addEventListener('visibilitychange', visibility);
    document.addEventListener('fullscreenchange', fullscreenChange);
    document.addEventListener('paste', paste);
    document.addEventListener('copy', copy);
    document.addEventListener('contextmenu', contextMenu);
    window.addEventListener('beforeunload', unload);
    return () => {
      activeMonitor = false;
      cancelAnimationFrame(monitorFrame.current);
      clearInterval(voiceTimer.current);
      document.removeEventListener('visibilitychange', visibility);
      document.removeEventListener('fullscreenchange', fullscreenChange);
      document.removeEventListener('paste', paste);
      document.removeEventListener('copy', copy);
      document.removeEventListener('contextmenu', contextMenu);
      window.removeEventListener('beforeunload', unload);
      if (camera.current) camera.current.srcObject = null;
      audioContext.current?.close().catch(() => {});
      audioContext.current = null;
    };
  }, [exam?.status, monitoringReady, cameraStream, sendEvent]);

  async function prepareMonitoring() {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('Camera and microphone access requires a secure browser context.');
    if (!document.documentElement.requestFullscreen && !document.fullscreenElement) throw new Error('This browser does not support full-screen assessments.');
    if (!document.fullscreenElement) await document.documentElement.requestFullscreen();
    const media = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } },
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    try {
      const fileset = await FilesetResolver.forVisionTasks('/assessment-assets/mediapipe/wasm');
      const faceDetector = await FaceDetector.createFromOptions(fileset, {
        baseOptions: { modelAssetPath: '/assessment-assets/blaze_face_short_range.tflite', delegate: 'CPU' },
        runningMode: 'VIDEO', minDetectionConfidence: 0.65,
      });
      const probe = document.createElement('video');
      probe.muted = true;
      probe.playsInline = true;
      const loaded = new Promise((resolve, reject) => { probe.onloadeddata = resolve; probe.onerror = reject; });
      probe.srcObject = media;
      await probe.play();
      if (probe.readyState < 2) await loaded;
      const faces = faceDetector.detectForVideo(probe, performance.now()).detections.length;
      probe.pause();
      probe.srcObject = null;
      probe.remove();
      if (faces > 1) {
        faceDetector.close();
        throw new Error('More than one face is visible. Make sure only you are in camera view.');
      }
      return { media, faceDetector };
    } catch (error) {
      media.getTracks().forEach(track => track.stop());
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      throw error;
    }
  }

  async function start() {
    if (!skill) { setError('Choose a skill badge first.'); return; }
    if (!monitorConsent) { setError('Accept the assessment monitoring notice before starting.'); return; }
    setBusy(true);
    setError('');
    let monitor;
    try {
      monitor = await prepareMonitoring();
      stream.current = monitor.media;
      detector.current = monitor.faceDetector;
      setCameraStream(monitor.media);
      setMonitoringReady(true);
      const data = await api('/exams', { method: 'POST', body: {
        technology: skill, mode: 'ranked', use_ai: true, monitoring_consent: true, fullscreen: !!document.fullscreenElement,
      } });
      accept(data);
      navigate('/assessments/' + data.id);
    } catch (e) {
      if (monitor) stopMonitoring();
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function resumeMonitoring() {
    setBusy(true);
    setError('');
    try {
      const monitor = await prepareMonitoring();
      stream.current = monitor.media;
      detector.current = monitor.faceDetector;
      terminationSent.current = false;
      setCameraStream(monitor.media);
      setMonitoringReady(true);
    } catch (e) {
      setError(e.message);
      sendEvent('monitoring_unavailable', 'Required camera and face monitoring could not be restored. This assessment is ending.');
    } finally {
      setBusy(false);
    }
  }

  async function answer(option) {
    setSaving(true);
    setError('');
    const question = exam.questions[index];
    try {
      await api(`/exams/${id}/answers`, { method: 'POST', body: { question_id: question.id, option } });
      setAnswers(current => ({ ...current, [question.id]: option }));
    } catch (e) {
      setError('Answer not saved: ' + e.message);
    } finally {
      setSaving(false);
    }
  }

  useEffect(() => () => stopMonitoring(), []);

  const question = exam?.questions?.[index];
  const answeredCount = Object.keys(answers).length;

  return <>
    <Heading eyebrow="SKILL ASSESSMENT" title={exam?.status === 'completed' ? 'Your marks and rank' : exam?.status === 'active' ? 'Assessment in progress' : 'Choose a skill to assess'}>
      {exam?.status === 'active' ? `Complete your ${exam.technology} assessment. Your answers save as you go.` : 'Choose a skill and take a focused 30-question assessment.'}
    </Heading>
    <Alert>{error}</Alert>
    {!id ? <>
      {active?.status === 'active' && <div className="alert info"><span>You have an active {active.technology} assessment.</span><Link to={'/assessments/' + active.id}>Resume assessment</Link></div>}
      <div className="assessment-setup">
        <section className="card assessment-picker">
          <div className="card-heading"><div><p className="eyebrow">BUILD YOUR BASELINE</p><h2>Choose your skill</h2></div><Badge>{skill || 'Select a skill'}</Badge></div>
          <div className="assessment-skill-groups">
            {Object.entries(skillGroups).map(([group, skills]) => <section className="assessment-skill-group" key={group}>
              <div className="assessment-skill-group-heading"><h3>{group}</h3><span>{skills.length} skills</span></div>
              <div className="assessment-skill-badges" role="group" aria-label={group}>
                {skills.map(item => <button type="button" className={`assessment-skill-badge ${skill === item ? 'selected' : ''}`} key={item} aria-pressed={skill === item} onClick={() => setSkill(item)}>{item}</button>)}
              </div>
            </section>)}
          </div>
          <p className="assessment-skill-selection" aria-live="polite"><Check size={16} /> Ready to assess: <strong>{skill}</strong></p>
          <div className="assessment-facts" aria-label="Assessment format">
            <div><strong>30</strong><span>questions</span></div><div><strong>30</strong><span>minutes</span></div><div><strong>4</strong><span>choices each</span></div>
          </div>
          <Checkbox checked={monitorConsent} onChange={event => setMonitorConsent(event.target.checked)}>
            I agree to the full-screen camera and microphone checks for this ranked assessment.
          </Checkbox>
          <p className="assessment-consent-copy">Camera frames are processed locally to count visible faces; speech activity is checked locally. Audio and video are not recorded or uploaded. Speech monitoring detects activity, not speaker identity, and may flag any voice. Exiting full screen, multiple visible faces, or sustained speech activity ends this assessment and removes it from ranking.</p>
          <p className="small muted">Only the selected skill is sent to the configured AI provider. Your profile and personal details are not sent.</p>
          <Button className="assessment-start" busy={busy} disabled={!monitorConsent || !!active?.status && active.status === 'active'} onClick={start}>
            <ShieldCheck size={18} />{busy ? 'Preparing monitored assessment…' : `Start ${skill} assessment`}
          </Button>
        </section>
        <aside className="assessment-guide">
          <div className="assessment-guide-mark"><ShieldCheck size={22} /></div>
          <p className="eyebrow">RANKED ASSESSMENT</p>
          <h2>Show what<br />you know.</h2>
          <p className="assessment-guide-intro">A consistent, timed challenge built around one technical skill.</p>
          <ul className="assessment-guide-list">
            <li><Check size={16} /> Shared question set for fair rankings</li>
            <li><Check size={16} /> Answers save automatically</li>
            <li><Check size={16} /> Results show marks, not the answer key</li>
            <li><Check size={16} /> Local camera and microphone checks</li>
          </ul>
          <div className="assessment-guide-foot"><span className="assessment-live-dot" /> Monitoring begins after your consent</div>
        </aside>
      </div>
    </> : !exam ? <Loading /> : exam.status === 'completed' ? <>
      <Stats items={[
        { label: 'Marks', value: `${exam.correct_count || 0}/${exam.question_count || 30}` },
        { label: 'Score', value: `${exam.score}%` },
        { label: 'Rank', value: exam.rank ? `#${exam.rank}` : 'Not ranked' },
        { label: 'Time', value: clock(exam.elapsed_seconds) },
      ]} />
      {exam.integrity !== 'clear' && <Alert type="warning">This assessment ended after a monitoring event and is not included in the leaderboard. No answer key is shown.</Alert>}
      {exam.timed_out && <Alert type="info">Time expired. Your saved answers were graded.</Alert>}
      <section className="card assessment-result-card">
        <h2>{exam.integrity === 'clear' ? 'Assessment complete' : 'Assessment ended'}</h2>
        <p className="muted">Your result shows your marks and rank only. Correct answers and the question list are not displayed.</p>
        <div className="assessment-result-actions">
          <Button onClick={() => navigate('/assessments')}>Take another skill assessment</Button>
          <Link className="button secondary" to={`/leaderboard?technology=${encodeURIComponent(exam.technology)}`}>View {exam.technology} ranking</Link>
        </div>
      </section>
    </> : !monitoringReady ? <section className="card assessment-resume-gate">
      <Badge>{exam.technology}</Badge>
      <h2>Restore assessment monitoring</h2>
      <p className="muted">This active assessment is paused until full-screen, camera, microphone, and local checks are restored.</p>
      <Button busy={busy} onClick={resumeMonitoring}><Maximize size={18} /> Resume in full screen</Button>
    </section> : <div className={`assessment-layout ${fullscreen ? 'is-fullscreen' : ''}`}>
      <main className="card assessment-main">
        <div className="assessment-header">
          <div className="assessment-identity"><span className="assessment-session-icon"><ShieldCheck size={17} /></span><div><strong>{exam.technology}</strong><small>Ranked skill assessment</small></div></div>
          <span className={`timer ${remaining < 60 ? 'urgent' : ''}`}><Clock size={17} />{clock(remaining)}</span>
        </div>
        {exam.notice && <Alert type="info">{exam.notice}</Alert>}
        <div className="assessment-monitor">
          <video ref={camera} autoPlay muted playsInline />
          <div className="assessment-monitor-status"><span className="assessment-live-dot" />Secure session active</div>
          <span className="assessment-monitor-label"><Camera size={14} /> Camera check</span>
        </div>
        <div className="assessment-question-meta"><p className="assessment-question-count">QUESTION <strong>{String(index + 1).padStart(2, '0')}</strong> <span>/ {String(exam.question_count || 30).padStart(2, '0')}</span></p><span className="assessment-save-status"><Check size={14} /> {saving ? 'Saving response' : answers[question?.id] !== undefined ? 'Response saved' : 'Choose one answer'}</span></div>
        <div className="assessment-progress" role="progressbar" aria-label="Assessment progress" aria-valuemin={0} aria-valuemax={exam.question_count || 30} aria-valuenow={answeredCount}><span style={{ width: `${(answeredCount / (exam.question_count || 30)) * 100}%` }} /></div>
        <h2 className="question-text">{question?.question}</h2>
        <div className="assessment-options">
          {question?.options.map((option, optionIndex) => <label className={`assessment-option ${answers[question.id] === optionIndex ? 'selected' : ''}`} key={optionIndex}>
            <input type="radio" name={question.id} checked={answers[question.id] === optionIndex} onChange={() => answer(optionIndex)} disabled={saving || busy || !fullscreen || !monitoringReady} />
            <span className="assessment-option-letter">{'ABCD'[optionIndex]}</span>
            <span className="assessment-option-text">{option}</span>
            {answers[question.id] === optionIndex && <Check size={18} />}
          </label>)}
        </div>
        <div className="exam-bottom">
          <Button variant="secondary" disabled={index === 0 || saving || busy} onClick={() => setIndex(current => current - 1)}><ArrowLeft size={17} /> Previous</Button>
          <span className="small muted" role="status">{saving ? 'Saving answer…' : `${answeredCount} of ${exam.question_count || 30} answered`}</span>
          <Button variant="secondary" disabled={index >= exam.questions.length - 1 || saving || busy} onClick={() => setIndex(current => current + 1)}>Next <ArrowRight size={17} /></Button>
        </div>
      </main>
      <aside className="card assessment-sidebar">
        <div className="assessment-nav-heading"><div><p className="eyebrow">YOUR PROGRESS</p><h3>Question map</h3></div><strong>{answeredCount}<span>/{exam.question_count || 30}</span></strong></div>
        <div className="assessment-nav-grid">
          {exam.questions.map((item, itemIndex) => <button type="button" className={`${itemIndex === index ? 'current' : ''} ${answers[item.id] !== undefined ? 'answered' : ''}`} key={item.id} onClick={() => setIndex(itemIndex)} aria-label={`Go to question ${itemIndex + 1}`} disabled={saving || busy}>{itemIndex + 1}</button>)}
        </div>
        <div className="assessment-map-legend" aria-label="Question map legend">
          <span><i className="current" />Current</span><span><i className="answered" />Answered</span><span><i />Unanswered</span>
        </div>
        <p className="small muted">{answeredCount} of {exam.question_count || 30} answered</p>
        <p className="assessment-monitor-note"><ShieldCheck size={17} /> Monitoring active · {exam.event_count}/{exam.violation_limit} events</p>
        <Button className="full" busy={busy} disabled={saving || !monitoringReady || !fullscreen} onClick={() => { if (window.confirm('Submit your saved answers and finish this assessment? Your result will show marks and rank only.')) submit(); }}>Finish assessment</Button>
        <p className="form-note">Unanswered questions receive no marks. The assessment ends if required monitoring stops.</p>
      </aside>
    </div>}
  </>;
}