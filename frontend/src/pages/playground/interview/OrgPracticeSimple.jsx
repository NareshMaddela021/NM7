// pg-hij (item j): Org > Coding practice, for colleges WITHOUT the Drives plan (with Drives, Org > Drives has the
// full coding sets screen). Pick one of Nm7's ready practice sets, share it with your groups, and see simple counts
// (students, started, done, average score). No own sets and no drive-day round here: those come with Drives. The
// server checks the plan, the scope and the role; viewers only look. English only, like the other org pages.
import { useEffect, useState } from 'react';
import { http } from '../../../services/http';
import '../../../styles/rounds.css';

const enc = encodeURIComponent;

/** "3 of 40 students done · average 72" */
export function countsLine(c) {
  const avg = c.average != null ? ` · average score ${c.average}` : '';
  return `${c.done} of ${c.students} students done · ${c.started} started${avg}`;
}

export default function OrgPracticeSimple({ orgId, groups, canManage }) {
  const base = `/api/org/${enc(orgId)}/playground/sets`;
  const [ready, setReady] = useState(null);
  const [sets, setSets] = useState(null);
  const [pick, setPick] = useState('');
  const [gids, setGids] = useState(() => groups.map((g) => g.id));
  const [msg, setMsg] = useState('');
  const load = () => http(`${base}/simple`).then((r) => setSets(r.sets), () => setSets([]));
  useEffect(() => {
    load();
    http(`${base}/ready`).then((r) => { setReady(r.sets); setPick((x) => x || r.sets[0]?.id || ''); }, () => setReady([]));
  }, [base]); // eslint-disable-line react-hooks/exhaustive-deps
  const share = async (e) => {
    e.preventDefault(); setMsg('');
    try { await http(`${base}/ready`, { method: 'POST', body: { problem: pick, groupIds: gids } }); setMsg('Shared. Students in these groups see it in My coding tests.'); load(); } catch (x) { setMsg(x.message); }
  };
  const toggle = (id) => setGids((x) => (x.includes(id) ? x.filter((g) => g !== id) : [...x, id]));
  const chosen = (ready || []).find((r) => r.id === pick);
  return (
    <section className="mcard stack g12" aria-label="Coding practice" data-testid="org-practice-simple">
      <strong className="mcard-title">Coding practice for your students</strong>
      <span className="small muted">Share one of Nm7’s ready practice sets. Students code in Nm7’s editor with a timer, and hidden tests on Nm7’s server give the score. You see simple counts, not their code. Your own sets and drive-day coding rounds come with the Drives plan.</span>
      {canManage && ready && ready.length > 0 && groups.length > 0 && (
        <form className="stack g8" onSubmit={share}>
          <label className="pg-field small">Practice set
            <select className="input" value={pick} onChange={(e) => setPick(e.target.value)} data-testid="ops-pick">{ready.map((r) => <option key={r.id} value={r.id}>{r.title} ({r.minutes} min)</option>)}</select>
          </label>
          {chosen && <span className="xs muted">{chosen.languages.map((l) => l.label).join(', ')}{chosen.skills.length ? ` · good for ${chosen.skills.join(', ')}` : ''}</span>}
          <fieldset className="row g8"><legend className="label">Groups</legend>
            {groups.map((g) => <label key={g.id} className="small row g4"><input type="checkbox" checked={gids.includes(g.id)} onChange={() => toggle(g.id)} />{g.name}</label>)}
          </fieldset>
          <div className="row g8"><button type="submit" className="btn btn-signal" disabled={!pick || !gids.length} data-testid="ops-share">Share with students</button><span className="small" aria-live="polite">{msg}</span></div>
        </form>
      )}
      {groups.length === 0 && <p className="small muted">Make a group first; then you can share practice sets with it.</p>}
      {sets && !sets.length && <p className="small muted">No practice sets shared yet.</p>}
      <ul className="rd-list">
        {(sets || []).map((s) => (
          <li key={s.id} className="pg-pane stack g4" data-testid="ops-set">
            <strong className="small">{s.title} · {s.minutes} min</strong>
            <span className="xs muted">{s.groups.filter(Boolean).join(', ')}</span>
            <span className="small">{countsLine(s.counts)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
