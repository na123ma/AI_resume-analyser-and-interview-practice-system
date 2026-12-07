# API reference

Base path `/api`, **no trailing slash**. JSON for all bodies except PDF upload. Use the browser/Vite/nginx same-origin proxy. Fetch `/auth/csrf` first, retain cookies, and send its `csrfToken` as `X-CSRFToken` on every POST/PUT/PATCH/DELETE. Registration/login rotate the token and return the new one. Authenticated routes require the `skillentra_session` cookie.

| Method | Path | Body / purpose |
| --- | --- | --- |
| GET | /health | MongoDB connectivity |
| GET | /catalog | Technologies, grouped assessment skills, models configured, runner configuration |
| GET | /auth/csrf | Obtain CSRF token |
| POST | /auth/register | full_name, email, password, confirm_password, leaderboard_opt_in (optional boolean) |
| POST | /auth/login | email, password |
| POST | /auth/logout | Revoke current session |
| GET | /auth/me | Current user |
| PATCH | /auth/me | leaderboard_opt_in |
| DELETE | /auth/me | password; permanently delete own records |
| GET | /resumes | Recent own analysis reports |
| POST | /resumes | Multipart: resume (PDF), technology (optional), use_ai ("true"/"false") |
| GET/DELETE | /resumes/{id} | Read/delete own report |
| GET/POST | /drafts | List/create resume draft |
| GET/PUT/DELETE | /drafts/{id} | Read/update/delete own draft |
| GET | /drafts/{id}/pdf | Download text PDF |
| POST | /interviews | Multipart: resume (required PDF), use_ai, target_role (optional) |
| GET | /interviews/{id} | Session state and completed coaching |
| POST | /interviews/{id}/answers | answer or skip=true, turn (zero-based 0–19); final submission returns coaching |
| POST | /exams | technology (one catalog assessment skill), mode=ranked, use_ai, monitoring_consent, fullscreen |
| GET | /exams/active | Current active exam if any |
| GET | /exams/{id} | Active question/options or completed marks, score, and rank; no answer key or review list |
| POST | /exams/{id}/answers | question_id, option (integer 0–3); saves one answer |
| POST | /exams/{id}/events | event_id (unique nonce), kind: visibility_lost, fullscreen_exit, paste_attempt, copy_attempt, connection_gap, multiple_faces, external_voice, monitoring_unavailable |
| POST | /exams/{id}/heartbeat | Keep alive every 15 seconds |
| POST | /exams/{id}/submit | Freeze and grade saved answers; idempotent |
| GET | /leaderboard?technology=Python | Best eligible ranked scores |
| POST | /coding | language, difficulty, use_ai |
| GET | /coding/{id} | Poll reference validation / read own problem set |
| POST | /coding/{id}/submissions | question_id, source, mode (run/submit) |
| GET | /submissions/{id} | Poll remote execution; hidden case inputs/outputs omitted |
| GET | /progress | Recent records and totals for current account |

Draft fields: `title`, `template` (classic/modern/compact), `full_name`, `email`, `phone`, `location`, `links`, `summary`, `skills` (string array), `education`, `experience`, `projects` (entry arrays), `certifications` (string array). Each entry contains `title`, `organization`, `location`, `start`, `end`, `details` (newline-separated bullets).

Difficulty values: `easy`, `medium`, `hard`. Frontend displays `easy` as Simple.
Skill assessments offer grouped programming, frontend, backend, testing, and SQL/data skill badges. Each selected skill uses one shared 30-question bank to keep rankings comparable. Assessments require full-screen mode and explicit camera/microphone consent. Face counts and speech activity are checked locally; media is not recorded or uploaded. Exiting full screen, multiple visible faces, or sustained speech activity immediately ends the attempt and excludes it from ranking. Speech activity detection does not identify the speaker and may flag any voice. Completed results show marks and rank only.
Interview resumes must be selectable-text PDFs under 5 MB with 1–10 pages. Each interview contains 15–20 questions, normally 18: an introduction, technical questions about skills found in the Skills section, and at least one question for every named project that fits the question limit. The AI question generator receives only Skills, Experience, and Projects sections; Profile and Summary text is excluded. If an AI plan omits a named project or required skill, a local resume-based plan is used. Raw resume text and PDF data are not stored with the interview session. When AI is enabled, the filtered sections and answers are sent to the configured provider.
Completed interview responses include a coaching summary, strengths, improvement areas, and a practice plan. Recommendations are read aloud automatically when speech is available; the written transcript remains accessible. AI-generated coaching is used when available; otherwise, a clearly labeled, supportive practice checklist is returned.
Event kinds: `visibility_lost`, `fullscreen_exit`, `paste_attempt`, `copy_attempt`, `connection_gap`, `multiple_faces`, `external_voice`, `monitoring_unavailable`. Camera frames and microphone samples are analyzed locally and discarded; voice monitoring detects activity, not speaker identity. Client-side checks are deterrents, not proof of misconduct.

Example requests (after keeping a session cookie and CSRF token):

```json
{"technology":"Python","mode":"practice","use_ai":true}
```

```json
{"language":"Python","difficulty":"medium","use_ai":true}
```

Typical responses: 400 validation/input error, 401 sign-in required, 403 CSRF failure, 404 missing/not-owned record, 409 completed/duplicate attempt, 429 rate limit, 503 database/runner unavailable. Error shape: `{"error":"Message","details":["optional validation detail"]}`.

## MongoDB collections

`users`, `sessions`, `limits`, `reports`, `drafts`, `interviews`, `exams`, `coding`, `submissions`.

Indexes are created on first connection. They include unique email, hashed session token, expiring sessions/rate buckets, one active exam per user, and one ranked attempt per user/technology/UTC day/bank version. All resource lookups include the authenticated owner. No raw client MongoDB filter is accepted.
