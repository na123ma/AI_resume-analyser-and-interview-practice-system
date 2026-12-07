import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Medal, Trophy } from 'lucide-react';
import { api } from '../api';
import { Alert, Badge, Button, Checkbox, Empty, Heading, Loading, Select, clock, technologies } from '../components/UI';

export default function Leaderboard({ user, setUser, catalog }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const skillOptions = Object.values(catalog?.assessment_skill_groups || {}).flat();
  const requestedSkill = searchParams.get('technology');
  const [skill, setSkill] = useState(requestedSkill || 'Python');
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (requestedSkill && (skillOptions.length === 0 || skillOptions.includes(requestedSkill))) setSkill(requestedSkill);
  }, [catalog, requestedSkill]);

  useEffect(() => {
    setData(null);
    setError('');
    api('/leaderboard?technology=' + encodeURIComponent(skill)).then(setData).catch(e => setError(e.message));
  }, [skill, user.leaderboard_opt_in]);

  async function optIn(value) {
    setSaving(true);
    try {
      const result = await api('/auth/me', { method: 'PATCH', body: { leaderboard_opt_in: value } });
      setUser(result.user);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  const options = skillOptions.length ? skillOptions : technologies;

  return <>
    <Heading eyebrow="GROW THROUGH PRACTICE" title="Skill assessment rankings." action={<Link className="button primary" to="/assessments">Choose a skill</Link>}>
      Compare eligible scores for the same skill. Your result also shows your personal rank after each assessment.
    </Heading>
    <Alert>{error}</Alert>
    <div className="leaderboard-controls">
      <Select label="Assessment skill" options={options} value={options.includes(skill) ? skill : options[0]} onChange={event => {
        setSkill(event.target.value);
        setSearchParams({ technology: event.target.value });
      }} />
      <Checkbox checked={user.leaderboard_opt_in} disabled={saving} onChange={event => optIn(event.target.checked)}>
        Show my name and score on the public leaderboard
      </Checkbox>
    </div>
    <section className="card leaderboard-card">
      <div className="card-heading">
        <div className="inline"><Trophy className="blue" /><h2>{skill} ranking</h2></div>
        <Badge>Best score per person</Badge>
      </div>
      {!data && !error ? <Loading /> : !data?.items.length ? <Empty>
        <Trophy size={36} />
        <h3>No scores yet</h3>
        <p>Complete the {skill} assessment to establish the first eligible ranking.</p>
      </Empty> : <div className="table-scroll">
        <table>
          <thead><tr><th>Rank</th><th>Participant</th><th>Score</th><th>Time</th></tr></thead>
          <tbody>{data.items.map(row => <tr className={row.is_you ? 'you' : ''} key={row.rank}>
            <td><span className={`rank rank-${row.rank}`}>{row.rank <= 3 ? <Medal size={20} /> : '#'} {row.rank}</span></td>
            <td><strong>{row.name}</strong> {row.is_you && <Badge>You</Badge>}</td>
            <td><strong>{row.score}%</strong></td>
            <td>{clock(row.elapsed_seconds)}</td>
          </tr>)}</tbody>
        </table>
      </div>}
      <p className="form-note">{data?.notice}</p>
    </section>
    <section className="card compact-card">
      <h3>Ranking rules</h3>
      <p className="muted">Each skill uses a shared versioned set of 30 questions. Best eligible score ranks first; faster completion breaks ties. Attempts that end during a monitoring check are excluded.</p>
      <p className="small muted">Public names appear only when leaderboard visibility is enabled in your account.</p>
    </section>
  </>;
}