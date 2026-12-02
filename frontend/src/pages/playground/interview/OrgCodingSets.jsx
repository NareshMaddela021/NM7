// Code playground STEP D: Org > Drives > Coding sets (loaded lazily from Drives.jsx). A coordinator makes a practice
// set (students practise any time) or a drive-day coding round (a fixed window: it opens and closes for everyone at
// the same time), picks one problem, the languages, a time limit and the groups. Results show each student's state
// and score, only for active members who gave the group consent (the server's college sharing rules); never their
// code. Viewers only look. English only, like the rest of the organization pages.
import { useEffect, useState } from 'react';
import { http } from '../../../services/http';
import '../../../styles/rounds.css';

const enc = encodeURIComponent;
const when = (ms) => (ms ? new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '');
const STATE = { not_started: 'Not started', started: 'In progress', over: 'Time is up', queued: 'Being checked', running: 'Being checked', review: 'A person will check it', done: 'Done' };

function Results({ base, id }) {
  const [r, setR] = useState(null);
  useEffect(() => { http(`${base}/${enc(id)}/results`).then(setR, () => setR({ rows: [], counts: {} })); }, [base, id]);
  if (!r) return <p className="small muted" role="status">Loading…</p>;
  return (
    <div className="rd-wrap" data-testid="org-set-results">
      <p className="small">{r.counts.done || 0} of {r.counts.students || 0} students done{r.counts.average != null ? ` · average score ${r.counts.average}` : ''}</p>
      <table className="rd-table">
        <thead><tr><th scope="col">Student</th><th scope="col">Roll</th><th scope="col">Group</th><th scope="col">State</th><th scope="col">Score</th></tr></thead>
        <tbody>{r.rows.map((x) => <tr key={x.id}><td>{x.name}</td><td>{x.roll}</td><td>{x.group}</td><td>{STATE[x.status] || x.status}{x.timedOut ? ' (time ran out)' : ''}</td><td>{x.score ?? ''}</td></tr>)}</tbody>
      </table>
    </div>
  );
}

export default function OrgCodingSets({ orgId, groups, canManage }) {
  const base = `/api/org/${enc(orgId)}/playground/sets`;
  const [sets, setSets] = useState(null);
  const [problems, setProblems] = useState([]);
  const [open, setOpen] = useState('');
  const [msg, setMsg] = useState('');
  const [f, setF] = useState({ title: '', kind: 'college', problem: '', minutes: 45, groupIds: groups.map((g) => g.id), opensAt: '', closesAt: '' });
  const load = () => http(base).then(setSets, () => setSets([]));
  useEffect(() => {
    load();
    if (canManage) http('/api/me/playground/rounds/problems').then((r) => { setProblems(r.problems); setF((x) => ({ ...x, problem: x.problem || r.problems[0]?.id || '' })); }, () => {});
  }, [base, canManage]); // eslint-disable-line react-hooks/exhaustive-deps
  const make = async (e) => {
    e.preventDefault(); setMsg('');
    const body = { title: f.title, kind: f.kind, problem: f.problem, minutes: Number(f.minutes), groupIds: f.groupIds };
    if (f.kind === 'drive') Object.assign(body, { opensAt: new Date(f.opensAt).toISOString(), closesAt: new Date(f.closesAt).toISOString() });
    try { await http(base, { method: 'POST', body }); setMsg('Saved. Students in these groups see it in My coding tests.'); setF({ ...f, title: '' }); load(); } catch (x) { setMsg(x.message); }
  };
  const toggle = (id) => setF((x) => ({ ...x, groupIds: x.groupIds.includes(id) ? x.groupIds.filter((g) => g !== id) : [...x.groupIds, id] }));
  return (
    <section className="mcard stack g12" aria-label="Coding sets" data-testid="org-coding-sets">
      <strong className="mcard-title">Coding practice and drive-day coding rounds</strong>
      <span className="small muted">Students code in Nm7’s editor with a timer; hidden tests on Nm7’s server give the score. You see each student’s score, not their code.</span>
      {canManage && (
        <form className="stack g8" onSubmit={make}>
          <div className="row g8 pg-actions">
            <label className="pg-field small">Name<input className="input" required maxLength={80} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></label>
            <label className="pg-field small">Kind
              <select className="input" value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value })}><option value="college">Practice set</option><option value="drive">Drive-day round (fixed window)</option></select>
            </label>
            <label className="pg-field small">Problem
              <select className="input" value={f.problem} onChange={(e) => setF({ ...f, problem: e.target.value })}>{problems.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</select>
            </label>
            <label className="pg-field small">Minutes<input className="input" type="number" min={5} max={180} value={f.minutes} onChange={(e) => setF({ ...f, minutes: e.target.value })} /></label>
          </div>
          {f.kind === 'drive' && (
            <div className="row g8 pg-actions">
              <label className="pg-field small">Opens<input className="input" type="datetime-local" required value={f.opensAt} onChange={(e) => setF({ ...f, opensAt: e.target.value })} /></label>
              <label className="pg-field small">Closes<input className="input" type="datetime-local" required value={f.closesAt} onChange={(e) => setF({ ...f, closesAt: e.target.value })} /></label>
            </div>
          )}
          <fieldset className="row g8"><legend className="label">Groups</legend>
            {groups.map((g) => <label key={g.id} className="small row g4"><input type="checkbox" checked={f.groupIds.includes(g.id)} onChange={() => toggle(g.id)} />{g.name}</label>)}
          </fieldset>
          <div className="row g8"><button type="submit" className="btn btn-signal" disabled={!f.problem || !f.groupIds.length}>Make the set</button><span className="small" aria-live="polite">{msg}</span></div>
        </form>
      )}
      {sets && !sets.length && <p className="small muted">No coding sets yet.</p>}
      <ul className="rd-list">
        {(sets || []).map((s) => (
          <li key={s.id} className="pg-pane stack g8">
            <button type="button" className="btn btn-ghost" onClick={() => setOpen(open === s.id ? '' : s.id)} data-testid="org-set">
              <strong>{s.title}</strong> · {s.kind === 'drive' ? `Drive-day round ${when(s.opensAt)} to ${when(s.closesAt)}` : 'Practice set'} · {s.problem} · {s.minutes} min
            </button>
            {open === s.id && <Results base={base} id={s.id} />}
          </li>
        ))}
      </ul>
    </section>
  );
}
