// Org > Student practice > College contests (C4, the collegeContests feature, Campus plan). Coordinators make a
// timed contest for their own students: pick the format (the kinds the server lists), the date, time and length,
// write new problems (the publish gate runs every reference solution against every test) and / or reuse problems
// of past nm7 contests whose results are final, then publish. The results (rank, name, roll, score, solved, time,
// tab switches and full-screen exits) and a CSV show here. The server (app/college/contests.py) decides who may act,
// who may take part (the college's verified, consenting students only) and what of a problem may be seen; create,
// publish and CSV downloads go to the Activity log.
import { useState } from 'react';
import { API_BASE, http } from '../../services/http';
import { Loading, useAction, useApi } from '../admin/live/common';
import { Empty, MeCard } from '../me/kit';
import { savePdf } from '../builder/resumePdf';
import { IcDownload, IcLock, IcPlus, IcTrash, IcTrophy } from '../../components/icons';
import { LEVELS, PHASE_LABEL, PHASE_TONE, STAFF_BASE, STAFF_PRIVACY, emptyProblem, emptyTest, istDay, problemBody, publishError, settingsBody, timeText } from '../../lib/collegeContests';

export function PhaseChip({ phase }) {
  return <span className={`mchip mchip-${PHASE_TONE[phase] || 'neutral'}`} data-testid="cc-phase">{PHASE_LABEL[phase] || phase}</span>;
}

/** The contests table: one row per contest, a button to open it. */
export function ContestList({ contests, onOpen }) {
  if (!contests.length) return <div data-testid="cc-empty"><Empty compact shape="college" tint="college" title="No college contests yet.">Make one for your students with New contest.</Empty></div>;
  return (
    <div className="table-wrap mtable-wrap" tabIndex={0} role="region" aria-label="College contests"><table className="table mtable" data-testid="cc-list">
      <thead><tr><th>Contest</th><th>When (IST)</th><th>Status</th><th>Registered</th><th>Took part</th><th><span className="sr-only">Open</span></th></tr></thead>
      <tbody>{contests.map((c) => (
        <tr key={c.id} data-testid="cc-row">
          <td className="small" data-label="Contest"><span className="stack">{c.title}<span className="xs faint">{c.formatLabel} · {c.minutes} min · {c.problems} problem{c.problems === 1 ? '' : 's'}</span></span></td>
          <td className="small" data-label="When (IST)">{c.when}</td>
          <td className="small" data-label="Status"><PhaseChip phase={c.phase} /></td>
          <td className="small" data-label="Registered">{c.registered}</td>
          <td className="small" data-label="Took part">{c.took}</td>
          <td className="small"><button type="button" className="btn btn-outline og-btn-sm" onClick={() => onOpen(c.id)}>{c.phase === 'draft' ? 'Edit' : ['ended', 'final', 'live'].includes(c.phase) ? 'Results' : 'Open'}</button></td>
        </tr>
      ))}</tbody>
    </table></div>
  );
}

/** Title, format, date, start time and length. */
export function SettingsForm({ formats, limits, initial, busy, onSave, onCancel, saveText = 'Create draft' }) {
  const [f, setF] = useState(initial || { title: '', format: formats[0]?.key || 'coding', day: istDay(7), time: '18:00', minutes: formats[0]?.minutes || 90 });
  const set = (patch) => setF((x) => ({ ...x, ...patch }));
  return (
    <form className="stack g12" data-testid="cc-settings" onSubmit={(e) => { e.preventDefault(); onSave(settingsBody(f)); }}>
      <label className="field"><span className="label">Title</span><input className="input" value={f.title} maxLength={80} required onChange={(e) => set({ title: e.target.value })} data-testid="cc-title" placeholder="Mid-semester coding contest" /></label>
      <div className="row g12" style={{ flexWrap: 'wrap' }}>
        <label className="field"><span className="label">Format</span><select className="input" value={f.format} onChange={(e) => set({ format: e.target.value })} data-testid="cc-format">{formats.map((x) => <option key={x.key} value={x.key}>{x.label}</option>)}</select></label>
        <label className="field"><span className="label">Date</span><input className="input" type="date" value={f.day} required onChange={(e) => set({ day: e.target.value })} data-testid="cc-day" /></label>
        <label className="field"><span className="label">Start time (IST)</span><input className="input" type="time" value={f.time} required onChange={(e) => set({ time: e.target.value })} data-testid="cc-time" /></label>
        <label className="field"><span className="label">Length (minutes)</span><input className="input" type="number" min={limits.minMinutes} max={limits.maxMinutes} step={5} value={f.minutes} required onChange={(e) => set({ minutes: e.target.value })} data-testid="cc-minutes" /></label>
      </div>
      <p className="xs muted">{limits.minMinutes} to {limits.maxMinutes} minutes. A contest must start at least {limits.leadMinutes} minutes after you publish it.</p>
      <div className="row g8">
        <button type="submit" className="btn btn-primary og-btn-sm" disabled={busy} data-testid="cc-save">{saveText}</button>
        {onCancel && <button type="button" className="btn btn-ghost og-btn-sm" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}

function Tests({ label, tests, onChange, min = 1, max = 5, testid }) {
  const put = (i, patch) => onChange(tests.map((t, j) => (j === i ? { ...t, ...patch } : t)));
  return (
    <fieldset className="stack g8" data-testid={testid}>
      <legend className="label">{label}</legend>
      {tests.map((t, i) => (
        <div key={i} className="row g8 cc-test">
          <label className="field" style={{ flex: 1 }}><span className="xs muted">Input {i + 1}</span><textarea className="input mono" rows={2} value={t.stdin} onChange={(e) => put(i, { stdin: e.target.value })} /></label>
          <label className="field" style={{ flex: 1 }}><span className="xs muted">Expected output {i + 1}</span><textarea className="input mono" rows={2} value={t.expected} onChange={(e) => put(i, { expected: e.target.value })} /></label>
          {tests.length > min && <button type="button" className="btn btn-ghost og-btn-sm" aria-label={`Remove test ${i + 1}`} onClick={() => onChange(tests.filter((_, j) => j !== i))}><IcTrash size={16} /></button>}
        </div>
      ))}
      {tests.length < max && <button type="button" className="btn btn-outline og-btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => onChange([...tests, emptyTest()])}><IcPlus size={16} /> Add a test</button>}
    </fieldset>
  );
}

/** A new coding problem: statement, samples, hidden tests, a Python reference solution and the explanation. */
export function ProblemForm({ busy, onSave, onCancel }) {
  const [f, setF] = useState(emptyProblem);
  const set = (patch) => setF((x) => ({ ...x, ...patch }));
  return (
    <form className="stack g12 cc-problem" data-testid="cc-problem-form" onSubmit={(e) => { e.preventDefault(); onSave(problemBody(f)); }}>
      <label className="field"><span className="label">Title</span><input className="input" value={f.title} maxLength={120} required onChange={(e) => set({ title: e.target.value })} data-testid="cc-p-title" /></label>
      <label className="field"><span className="label">Statement</span><textarea className="input" rows={5} value={f.statement} maxLength={8000} required onChange={(e) => set({ statement: e.target.value })} data-testid="cc-p-statement" /></label>
      <div className="row g12" style={{ flexWrap: 'wrap' }}>
        <label className="field"><span className="label">Input format</span><input className="input" value={f.inputFormat} onChange={(e) => set({ inputFormat: e.target.value })} /></label>
        <label className="field"><span className="label">Output format</span><input className="input" value={f.outputFormat} onChange={(e) => set({ outputFormat: e.target.value })} /></label>
        <label className="field"><span className="label">Level</span><select className="input" value={f.level} onChange={(e) => set({ level: e.target.value })}>{LEVELS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
        <label className="field"><span className="label">Points</span><input className="input" type="number" min={1} max={20} value={f.points} onChange={(e) => set({ points: e.target.value })} /></label>
      </div>
      <Tests label="Sample tests (students see these)" tests={f.samples} onChange={(samples) => set({ samples })} testid="cc-p-samples" />
      <Tests label="Hidden tests (never shown; 3 or more)" tests={f.hidden} onChange={(hidden) => set({ hidden })} min={3} max={40} testid="cc-p-hidden" />
      <label className="field"><span className="label">Reference solution (Python, reads input and prints output)</span><textarea className="input mono" rows={6} value={f.reference.python} onChange={(e) => set({ reference: { ...f.reference, python: e.target.value } })} data-testid="cc-p-ref" /></label>
      <label className="field"><span className="label">Explanation (shown after the contest)</span><textarea className="input" rows={3} value={f.explanation} onChange={(e) => set({ explanation: e.target.value })} data-testid="cc-p-explanation" /></label>
      <p className="xs muted">Before you can publish, the reference solution is run against every sample and hidden test, and must pass all of them.</p>
      <div className="row g8">
        <button type="submit" className="btn btn-primary og-btn-sm" disabled={busy} data-testid="cc-p-save">Add problem</button>
        <button type="button" className="btn btn-ghost og-btn-sm" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

/** Problems of finished nm7 contests (results final): reuse one, copied on the server. */
export function PoolPicker({ base, format, busy, onPick, onClose }) {
  const st = useApi(`${base}/pool?format=${encodeURIComponent(format)}`);
  return (
    <div className="stack g8" data-testid="cc-pool">
      <p className="xs muted">Problems from past nm7 contests whose results are final. Problems of upcoming contests are never listed. Students may have seen these problems and their solutions before.</p>
      <Loading st={st}>{(d) => (!d.items.length ? <p className="small muted" data-testid="cc-pool-empty">No past nm7 problems for this format yet.</p> : (
        <ul className="stack g8">{d.items.map((p) => (
          <li key={p.id} className="row g8 cc-pool-item" data-testid="cc-pool-item">
            <span className="stack" style={{ flex: 1 }}><strong className="small">{p.title}</strong><span className="xs faint">{p.contest} · {p.level} · {p.points} points</span></span>
            <button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={() => onPick(p.id)}>Use</button>
          </li>
        ))}</ul>
      ))}</Loading>
      <button type="button" className="btn btn-ghost og-btn-sm" style={{ alignSelf: 'flex-start' }} onClick={onClose}>Close</button>
    </div>
  );
}

/** The results table (rank, name, roll, score, solved, time, honesty counters). */
export function ResultsTable({ rows }) {
  if (!rows.length) return <div data-testid="cc-results-empty"><Empty compact shape="college" tint="college" title="No results yet.">Results show here once students submit.</Empty></div>;
  return (
    <div className="table-wrap mtable-wrap" tabIndex={0} role="region" aria-label="Contest results: scroll sideways to see all columns"><table className="table mtable" data-testid="cc-results">
      <thead><tr><th>Rank</th><th>Name</th><th>Score</th><th>Solved</th><th>Time</th><th>Tab switches</th><th>Full-screen exits</th></tr></thead>
      <tbody>{rows.map((r, i) => (
        <tr key={`${r.rank}-${r.roll}-${i}`} data-testid="cc-result">
          <td className="small" data-label="Rank">{r.rank}</td>
          <td className="small" data-label="Name"><span className="stack">{r.name}<span className="xs faint">{[r.roll, r.branch, r.group].filter(Boolean).join(' · ')}</span></span></td>
          <td className="small" data-label="Score">{r.score}</td>
          <td className="small" data-label="Solved">{r.solved}</td>
          <td className="small" data-label="Time">{timeText(r.time)}</td>
          <td className="small" data-label="Tab switches">{r.tabSwitches}</td>
          <td className="small" data-label="Full-screen exits">{r.fullscreenExits}</td>
        </tr>
      ))}</tbody>
    </table></div>
  );
}

function Results({ base, id, toast }) {
  const st = useApi(`${base}/${encodeURIComponent(id)}/results`);
  const [busy, run] = useAction(toast);
  const csv = () => run(async () => {
    const res = await fetch(`${API_BASE}${base}/${encodeURIComponent(id)}/results.csv`, { credentials: 'include' });
    if (!res.ok) throw new Error((await res.json().catch(() => null))?.error?.message || 'The CSV couldn’t be made.');
    await savePdf(await res.blob(), `college_contest_${id.slice(0, 8)}.csv`);
  }, 'CSV downloaded');
  return (
    <Loading st={st}>{(d) => (
      <div className="stack g12">
        <div className="row g8" style={{ justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <span className="small muted">{d.registered} registered · {d.took} took part{d.phase === 'live' ? ' · live, the table updates as students submit' : ''}</span>
          <button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={csv} data-testid="cc-csv"><IcDownload size={16} /> Download CSV</button>
        </div>
        <ResultsTable rows={d.rows} />
      </div>
    )}</Loading>
  );
}

/** One contest: the problems and publish while a draft; the results once it has started. */
export function ContestEditor({ base, id, toast, onBack, onChanged }) {
  const st = useApi(`${base}/${encodeURIComponent(id)}`);
  const [busy, run] = useAction(toast);
  const [mode, setMode] = useState(null); // 'write' | 'pool'
  const [error, setError] = useState('');
  const act = (fn, ok) => run(async () => { await fn(); st.reload(); onChanged(); setMode(null); }, ok);
  const publish = (problems) => run(async () => {
    setError('');
    try { await http(`${base}/${encodeURIComponent(id)}/publish`, { method: 'POST' }); } catch (e) { setError(publishError(e, problems)); st.reload(); return; }
    st.reload(); onChanged();
  }, null);
  return (
    <Loading st={st}>{(c) => (
      <div className="stack g12" data-testid="cc-editor">
        <div className="row g8" style={{ justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <span className="stack"><strong>{c.title}</strong><span className="xs muted">{c.formatLabel} · {c.when} · {c.minutes} min</span></span>
          <span className="row g8"><PhaseChip phase={c.phase} /><button type="button" className="btn btn-ghost og-btn-sm" onClick={onBack}>All contests</button></span>
        </div>
        {c.phase === 'draft' ? (
          <>
            <ol className="stack g8" data-testid="cc-problems">
              {c.problemList.map((p) => (
                <li key={p.id} className="row g8 cc-prob" data-testid="cc-prob">
                  <strong className="small">{p.letter}</strong>
                  <span className="stack" style={{ flex: 1 }}><span className="small">{p.title}</span><span className="xs faint">{p.level} · {p.points} points · {p.hiddenCount} hidden tests{p.copied ? ` · from ${p.from}` : ''}</span></span>
                  <button type="button" className="btn btn-ghost og-btn-sm" disabled={busy} aria-label={`Remove problem ${p.letter}`} onClick={() => act(() => http(`${base}/${encodeURIComponent(id)}/problems/${encodeURIComponent(p.id)}`, { method: 'DELETE' }), 'Problem removed')}><IcTrash size={16} /></button>
                </li>
              ))}
              {!c.problemList.length && <li className="small muted">No problems yet. Write one, or reuse a problem from a past nm7 contest.</li>}
            </ol>
            {mode === 'write' && <ProblemForm busy={busy} onCancel={() => setMode(null)} onSave={(body) => act(() => http(`${base}/${encodeURIComponent(id)}/problems`, { method: 'POST', body }), 'Problem added')} />}
            {mode === 'pool' && <PoolPicker base={base} format={c.format} busy={busy} onClose={() => setMode(null)} onPick={(pid) => act(() => http(`${base}/${encodeURIComponent(id)}/problems/copy`, { method: 'POST', body: { pid } }), 'Problem added')} />}
            {!mode && (
              <div className="row g8" style={{ flexWrap: 'wrap' }}>
                {c.writable && <button type="button" className="btn btn-outline og-btn-sm" onClick={() => setMode('write')} data-testid="cc-write"><IcPlus size={16} /> Write a problem</button>}
                <button type="button" className="btn btn-outline og-btn-sm" onClick={() => setMode('pool')} data-testid="cc-reuse">Reuse a past nm7 problem</button>
                <button type="button" className="btn btn-primary og-btn-sm" disabled={busy || !c.problemList.length} onClick={() => publish(c.problemList)} data-testid="cc-publish">Check and publish</button>
                <button type="button" className="btn btn-ghost og-btn-sm" disabled={busy} onClick={() => run(async () => { await http(`${base}/${encodeURIComponent(id)}`, { method: 'DELETE' }); onChanged(); onBack(); }, 'Draft deleted')}>Delete draft</button>
              </div>
            )}
            {error && <p className="error small" role="alert" data-testid="cc-publish-error">{error}</p>}
          </>
        ) : c.phase === 'upcoming' ? (
          <p className="small muted" data-testid="cc-upcoming">Published. {c.registered} student{c.registered === 1 ? '' : 's'} registered so far. Problems stay hidden from students until the start.</p>
        ) : <Results base={base} id={id} toast={toast} />}
      </div>
    )}</Loading>
  );
}

/** The College contests section of the Student practice page. */
export default function CollegeContests({ orgId, toast }) {
  const base = STAFF_BASE(orgId);
  const st = useApi(base);
  const [busy, run] = useAction(toast);
  const [open, setOpen] = useState(null);
  const [creating, setCreating] = useState(false);
  return (
    <MeCard title="College contests" icon={<IcTrophy />} testid="cc-section" sub="Timed contests for your students only, with your own problems or past nm7 ones."
      actions={!open && !creating && <button type="button" className="btn btn-outline og-btn-sm" onClick={() => setCreating(true)} data-testid="cc-new"><IcPlus size={16} /> New contest</button>}>
      <p className="small sp-privacy" data-testid="cc-privacy"><IcLock size={14} /> {STAFF_PRIVACY}</p>
      <Loading st={st}>{(d) => {
        if (creating) {
          return <SettingsForm formats={d.formats} limits={d.limits} busy={busy} onCancel={() => setCreating(false)} onSave={(body) => run(async () => { const c = await http(base, { method: 'POST', body }); setCreating(false); st.reload(); setOpen(c.id); }, 'Draft created')} />;
        }
        if (open) return <ContestEditor base={base} id={open} toast={toast} onBack={() => setOpen(null)} onChanged={st.reload} />;
        return <ContestList contests={d.contests} onOpen={setOpen} />;
      }}</Loading>
    </MeCard>
  );
}
