// Admin -> Practice -> Contests (backend app/contests/router.py, "jobs" access; every change goes to the audit log).
//  - The list: every contest with its phase, status, registered and taking-part counts and open copy-check flags.
//    New contest: kind, title, start (IST on this computer's clock) and minutes. The Weekly Coding Contest makes its
//    own draft each week (the automation pass); a draft is never shown to students until it is published.
//  - One contest: its problems (write one, pick one from a past contest by its id, or Import from file: a JSON file the
//    admin keeps outside the repo, since contest problems never live in it), Validate (every reference
//    solution through the code sandbox), the publish gate (every problem checked and validated, else the list of
//    what is missing), Unpublish before the start, Preview (what students see at the start: never hidden tests).
//  - Copy-check flags (after the end): similarity and tab-switch counts are warnings only. Keep or Disqualify, always
//    with a reason (logged). Nothing is disqualified automatically.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { Loading, http, useAction, useApi, when } from './common';
import '../../../styles/me-kit.css';
import '../../../styles/admin-jobs.css';

export const LANG_LABEL = { python: 'Python 3', javascript: 'JavaScript', java: 'Java', cpp: 'C++' };
export const STATUS = { draft: 'Draft (hidden)', published: 'Published', finalising: 'Finalising', final: 'Final' };
export const PHASE = { upcoming: 'Upcoming', live: 'Live', ended: 'Ended', final: 'Final', draft: 'Draft' };
const enc = encodeURIComponent;
/** Kinds whose problems come only from Import from file (the form writes coding problems): C2's Sprint and SQL. */
export const IMPORT_ONLY = ['aptitude', 'sql'];

/** "2026-12-13T20:00" (a datetime-local value, this computer's clock) to ms; NaN when empty. */
export const localToMs = (v) => (v ? new Date(v).getTime() : NaN);

const blankTest = () => ({ stdin: '', expected: '', note: '' });
export const blankProblem = () => ({
  title: '', level: 'easy', points: 3, statement: '', inputFormat: '', outputFormat: '', constraints: '',
  samples: [blankTest()], hidden: [blankTest(), blankTest(), blankTest()], reference: { python: '', javascript: '', java: '', cpp: '' }, explanation: '',
});

/** What the server takes for a problem (drops the read-only fields of the admin view). */
export function problemBody(p) {
  const t = (x) => ({ stdin: x.stdin || '', expected: x.expected || '', note: x.note || '' });
  return {
    title: p.title, level: p.level, points: Number(p.points) || 1, statement: p.statement, inputFormat: p.inputFormat || '',
    outputFormat: p.outputFormat || '', constraints: p.constraints || '', samples: (p.samples || []).map(t), hidden: (p.hidden || []).map(t),
    reference: Object.fromEntries(Object.entries(p.reference || {}).filter(([, v]) => String(v || '').trim())), explanation: p.explanation || '',
  };
}

function NewContest({ kinds, onMade }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [f, setF] = useState({ kind: kinds[0]?.key || 'coding', title: '', start: '', minutes: 90 });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const make = () => run(async () => {
    const r = await http('/api/admin/contests', { method: 'POST', body: { kind: f.kind, title: f.title, startAt: localToMs(f.start), minutes: Number(f.minutes) } });
    onMade(r.contest.id);
  }, 'Contest made (draft)');
  return (
    <details className="card stack g8" data-testid="ad-cn-new">
      <summary><strong>New contest</strong></summary>
      <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
        <label className="small stack g4">Kind
          <select className="input" value={f.kind} onChange={set('kind')}>{kinds.map((k) => <option key={k.key} value={k.key}>{k.label}</option>)}</select>
        </label>
        <label className="small stack g4">Title<input className="input" value={f.title} onChange={set('title')} data-testid="ad-cn-title" /></label>
        <label className="small stack g4">Start<input className="input" type="datetime-local" value={f.start} onChange={set('start')} data-testid="ad-cn-start" /></label>
        <label className="small stack g4">Minutes<input className="input" type="number" min={15} max={600} value={f.minutes} onChange={set('minutes')} style={{ width: 100 }} /></label>
        <button type="button" className="btn btn-signal" disabled={busy || !f.title.trim() || !f.start} onClick={make} data-testid="ad-cn-make">Make draft</button>
      </div>
    </details>
  );
}

function Tests({ label, list, onChange }) {
  const put = (i, k, v) => onChange(list.map((t, j) => (j === i ? { ...t, [k]: v } : t)));
  return (
    <fieldset className="stack g8" style={{ border: '1px solid var(--border)', borderRadius: 10, padding: 10 }}>
      <legend className="small"><strong>{label}</strong> ({list.length})</legend>
      {list.map((t, i) => (
        <div key={i} className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-start' }}>
          <label className="xs stack g4" style={{ flex: '1 1 200px' }}>Input<textarea className="input" rows={3} value={t.stdin} onChange={(e) => put(i, 'stdin', e.target.value)} style={{ fontFamily: 'var(--mono, "Noto Sans Telugu", monospace)' }} /></label>
          <label className="xs stack g4" style={{ flex: '1 1 200px' }}>Expected output<textarea className="input" rows={3} value={t.expected} onChange={(e) => put(i, 'expected', e.target.value)} style={{ fontFamily: 'var(--mono, "Noto Sans Telugu", monospace)' }} /></label>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => onChange(list.filter((_, j) => j !== i))} aria-label={`Remove ${label} ${i + 1}`}>Remove</button>
        </div>
      ))}
      <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => onChange([...list, blankTest()])}>Add a test</button>
    </fieldset>
  );
}

/** Write or edit a problem. Tests and reference solutions stay on the server; an edit clears its validation. */
export function ProblemForm({ start, onSave, onCancel, busy }) {
  const [p, setP] = useState(() => ({ ...blankProblem(), ...start, reference: { ...blankProblem().reference, ...(start?.reference || {}) } }));
  const set = (k) => (e) => setP({ ...p, [k]: e.target.value });
  return (
    <div className="card stack g12" data-testid="ad-cn-form">
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <label className="small stack g4" style={{ flex: '2 1 240px' }}>Title<input className="input" value={p.title} onChange={set('title')} data-testid="ad-cn-ptitle" /></label>
        <label className="small stack g4">Level
          <select className="input" value={p.level} onChange={set('level')}><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select>
        </label>
        <label className="small stack g4">Points<input className="input" type="number" min={1} max={20} value={p.points} onChange={set('points')} style={{ width: 90 }} /></label>
      </div>
      <label className="small stack g4">Statement<textarea className="input" rows={6} value={p.statement} onChange={set('statement')} /></label>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <label className="small stack g4" style={{ flex: '1 1 220px' }}>Input format<textarea className="input" rows={3} value={p.inputFormat} onChange={set('inputFormat')} /></label>
        <label className="small stack g4" style={{ flex: '1 1 220px' }}>Output format<textarea className="input" rows={3} value={p.outputFormat} onChange={set('outputFormat')} /></label>
        <label className="small stack g4" style={{ flex: '1 1 220px' }}>Limits<textarea className="input" rows={3} value={p.constraints} onChange={set('constraints')} /></label>
      </div>
      <Tests label="Samples (students see these)" list={p.samples} onChange={(samples) => setP({ ...p, samples })} />
      <Tests label="Hidden tests (never shown)" list={p.hidden} onChange={(hidden) => setP({ ...p, hidden })} />
      <fieldset className="stack g8" style={{ border: '1px solid var(--border)', borderRadius: 10, padding: 10 }}>
        <legend className="small"><strong>Reference solutions</strong> (Python needed; every one must pass every test)</legend>
        {Object.keys(LANG_LABEL).map((k) => (
          <label key={k} className="xs stack g4">{LANG_LABEL[k]}
            <textarea className="input" rows={5} value={p.reference[k] || ''} onChange={(e) => setP({ ...p, reference: { ...p.reference, [k]: e.target.value } })} style={{ fontFamily: 'var(--mono, "Noto Sans Telugu", monospace)' }} />
          </label>
        ))}
      </fieldset>
      <label className="small stack g4">Explanation (shown with the solutions after the end)<textarea className="input" rows={4} value={p.explanation} onChange={set('explanation')} /></label>
      <div className="row g8">
        <button type="button" className="btn btn-signal" disabled={busy} onClick={() => onSave(problemBody(p))} data-testid="ad-cn-psave">Save problem</button>
        <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </div>
  );
}

/** One copy-check flag: Keep or Disqualify, always with a reason (the audit log keeps it). */
export function FlagCard({ f, onDecide, busy }) {
  const [reason, setReason] = useState('');
  const [pick, setPick] = useState('keep');
  const ok = reason.trim().length >= 5;
  if (f.state !== 'open') {
    return (
      <li className="well small" data-testid="ad-cn-flag-done">
        Problem {f.problem} · {Math.round((f.similarity || 0) * 100)}% alike · decided: {f.decision} · {f.reason}
      </li>
    );
  }
  return (
    <li className="card stack g8" data-testid="ad-cn-flag">
      <strong className="small">Problem {f.problem} ({LANG_LABEL[f.language] || f.language}): {Math.round((f.similarity || 0) * 100)}% alike after normalising</strong>
      <span className="xs muted">A warning, not proof. Similar answers to short problems happen. Look at both submits before you decide.</span>
      <ul className="small" style={{ margin: 0 }}>{f.people.map((u) => <li key={u.id}>{u.name} · left the tab {u.tabs} times</li>)}</ul>
      <div className="row g8" style={{ flexWrap: 'wrap' }} role="radiogroup" aria-label="Decision">
        <label className="small row g4"><input type="radio" name={`d-${f.id}`} checked={pick === 'keep'} onChange={() => setPick('keep')} />Keep both</label>
        {f.people.map((u) => (
          <label key={u.id} className="small row g4"><input type="radio" name={`d-${f.id}`} checked={pick === `disqualify:${u.id}`} onChange={() => setPick(`disqualify:${u.id}`)} />Disqualify {u.name}</label>
        ))}
        <label className="small row g4"><input type="radio" name={`d-${f.id}`} checked={pick === 'both'} onChange={() => setPick('both')} />Disqualify both</label>
      </div>
      <label className="small stack g4">Reason (kept in the audit log)<input className="input" value={reason} onChange={(e) => setReason(e.target.value)} data-testid="ad-cn-reason" /></label>
      <button type="button" className="btn btn-signal btn-sm" style={{ alignSelf: 'flex-start' }} disabled={busy || !ok} onClick={() => onDecide(f.id, pick, reason.trim())} data-testid="ad-cn-decide">
        {pick === 'keep' ? 'Keep' : 'Disqualify'}
      </button>
    </li>
  );
}

function Preview({ cid }) {
  const st = useApi(`/api/admin/contests/${enc(cid)}/preview`);
  return (
    <Loading st={st}>{(d) => (
      <ol className="stack g8" data-testid="ad-cn-preview">
        {d.problems.map((p) => p && <li key={p.id} className="well small"><strong>{p.letter}. {p.title || `${p.points} points`}</strong>{p.options ? ` · ${p.options.length} options` : ` · ${(p.samples || []).length} samples · ${p.hiddenCount || 0} hidden tests`}<p className="xs" style={{ whiteSpace: 'pre-wrap' }}>{p.statement}</p></li>)}
      </ol>
    )}</Loading>
  );
}

function One({ cid, onBack }) {
  const toast = useToast();
  const st = useApi(`/api/admin/contests/${enc(cid)}`);
  const [busy, run] = useAction(toast);
  const [form, setForm] = useState(null); // null | 'new' | problem
  const [pickId, setPickId] = useState('');
  const [preview, setPreview] = useState(false);
  const act = (path, method, body, ok) => run(async () => { await http(`/api/admin/contests/${enc(cid)}${path}`, { method, body }); st.reload(); }, ok);
  // Import from file: {"problems": [...]} in the importer's format (backend app/contests/importer.py), kept outside the
  // repo. The server checks every problem and stores them not validated, so Validate comes next.
  const importFile = (file) => file && run(async () => {
    let data;
    try { data = JSON.parse(await file.text()); } catch { throw new Error('That file is not valid JSON.'); }
    const r = await http(`/api/admin/contests/${enc(cid)}/import`, { method: 'POST', body: { data } });
    st.reload();
    return r;
  }, 'Problems imported. Press Validate next.');
  return (
    <Loading st={st}>{(d) => {
      const c = d.contest;
      const draft = c.status === 'draft';
      const editable = draft || c.phase === 'upcoming';
      return (
        <div className="stack g16" data-testid="ad-cn-one">
          <button type="button" className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} onClick={onBack}>All contests</button>
          <PageHead title={c.title} sub={`${c.when} · ${c.minutes} minutes · ${STATUS[c.status] || c.status} · ${c.registeredCount} registered · ${c.participants} took part`} />
          <div className="row g8" style={{ flexWrap: 'wrap' }}>
            {draft && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => act('/validate', 'POST', undefined, 'Validated')} data-testid="ad-cn-validate">Validate</button>}
            {draft && <button type="button" className="btn btn-signal" disabled={busy || d.issues.length > 0} onClick={() => act('/publish', 'POST', undefined, 'Published')} data-testid="ad-cn-publish">Publish</button>}
            {c.status === 'published' && c.phase === 'upcoming' && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => act('/unpublish', 'POST', undefined, 'Back to draft')}>Unpublish</button>}
            <button type="button" className="btn btn-ghost" onClick={() => setPreview((x) => !x)} data-testid="ad-cn-preview-btn">{preview ? 'Hide preview' : 'Preview as a student'}</button>
          </div>
          {draft && d.issues.length > 0 && (
            <div className="well stack g4" role="status" data-testid="ad-cn-issues">
              <strong className="small">Before it can be published</strong>
              <ul className="small" style={{ margin: 0 }}>{d.issues.map((x) => <li key={x}>{x}</li>)}</ul>
            </div>
          )}
          {preview && <Preview cid={cid} />}
          <section className="stack g8">
            <h2 className="h3">Problems</h2>
            {!d.problems.length && <p className="small muted">No problems yet.</p>}
            <ol className="stack g8" style={{ paddingLeft: 18 }}>
              {d.problems.map((p) => (
                <li key={p.id} className="well small stack g4" data-testid="ad-cn-prob">
                  <span><strong>{p.title}</strong> · {p.source && p.source !== 'coding' ? `${p.source} · ` : ''}{p.level} · {p.points} points · {(p.samples || []).length} samples · {(p.hidden || []).length} hidden · id {p.id}</span>
                  <span data-testid="ad-cn-valid">{p.validated.ok ? `Validated (${Object.keys(p.validated.languages).map((k) => LANG_LABEL[k] || k).join(', ') || p.validated.by})` : `Not validated${p.validated.note ? `: ${p.validated.note}` : ''}`}</span>
                  {Object.entries(p.validated.languages || {}).filter(([, r]) => r.verdict !== 'accepted').map(([k, r]) => <span key={k} className="error xs">{LANG_LABEL[k] || k}: {r.verdict}, {r.passed} of {r.total}</span>)}
                  {p.issues.map((x) => <span key={x} className="error xs">{x}</span>)}
                  {editable && (
                    <span className="row g8">
                      {(p.source || 'coding') === 'coding' && <button type="button" className="btn btn-outline btn-sm" onClick={() => setForm(p)}>Edit</button>}
                      <button type="button" className="btn btn-ghost btn-sm" disabled={busy} onClick={() => act(`/problems/${enc(p.id)}`, 'DELETE', undefined, 'Problem removed')}>Remove</button>
                    </span>
                  )}
                </li>
              ))}
            </ol>
            {editable && !form && (
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
                {!IMPORT_ONLY.includes(c.kind) && <button type="button" className="btn btn-outline" onClick={() => setForm('new')} data-testid="ad-cn-addp">Write a problem</button>}
                <label className="small stack g4">Or pick one from a past contest (its id)<input className="input" value={pickId} onChange={(e) => setPickId(e.target.value)} placeholder="coding-2026-12-13:p1" /></label>
                <button type="button" className="btn btn-ghost" disabled={busy || !pickId.trim()} onClick={() => act('/problems', 'POST', { fromProblem: pickId.trim() }, 'Problem added')}>Pick</button>
                {draft && <label className="btn btn-outline" title="A JSON file you keep outside the repository (it is public)">Import from file<input type="file" accept=".json,application/json" hidden disabled={busy} onChange={(e) => { importFile(e.target.files[0]); e.target.value = ''; }} data-testid="ad-cn-import" /></label>}
              </div>
            )}
            {form && (
              <ProblemForm key={form === 'new' ? 'new' : form.id} start={form === 'new' ? undefined : form} busy={busy} onCancel={() => setForm(null)}
                onSave={(body) => run(async () => {
                  await http(`/api/admin/contests/${enc(cid)}/problems${form === 'new' ? '' : `/${enc(form.id)}`}`, { method: form === 'new' ? 'POST' : 'PUT', body: { problem: body } });
                  setForm(null); st.reload();
                }, 'Problem saved. Press Validate next.')} />
            )}
          </section>
          <section className="stack g8">
            <h2 className="h3">Copy check</h2>
            <span className="xs muted">Runs when the contest ends. Flagged people keep their place until you decide; their activity points wait.</span>
            {!d.flags.length ? <p className="small muted" data-testid="ad-cn-noflags">No flags.</p> : (
              <ul className="stack g8" style={{ listStyle: 'none', padding: 0 }}>
                {d.flags.map((f) => <FlagCard key={f.id} f={f} busy={busy} onDecide={(fid, decision, reason) => run(async () => { await http(`/api/admin/contests/flags/${enc(fid)}`, { method: 'POST', body: { decision, reason } }); st.reload(); }, 'Decision saved')} />)}
              </ul>
            )}
          </section>
        </div>
      );
    }}</Loading>
  );
}

export function LiveContests() {
  const [open, setOpen] = useState(null);
  const st = useApi(open ? null : '/api/admin/contests');
  if (open) return <div className="adx stack g16"><One cid={open} onBack={() => setOpen(null)} /></div>;
  return (
    <div className="adx stack g16">
      <PageHead title="Contests" sub="The Weekly Coding Contest (Sundays 8:00 to 9:30 pm IST) and other contests. A draft stays hidden until it is published; publishing needs every reference solution to pass." />
      <Loading st={st}>{(d) => (
        <div className="stack g12">
          <NewContest kinds={d.kinds} onMade={setOpen} />
          {!d.contests.length ? <p className="small muted">No contests yet. The weekly draft appears on its own.</p> : (
            <div style={{ overflowX: 'auto' }}>
              <table className="table" data-testid="ad-cn-table">
                <thead><tr><th scope="col">Contest</th><th scope="col">Starts</th><th scope="col">Status</th><th scope="col">Problems</th><th scope="col">Registered</th><th scope="col">Took part</th><th scope="col">Open flags</th></tr></thead>
                <tbody>{d.contests.map((c) => (
                  <tr key={c.id}>
                    <td><button type="button" className="btn btn-ghost btn-sm" onClick={() => setOpen(c.id)} data-testid="ad-cn-open">{c.title}</button></td>
                    <td>{when(c.startAt)}</td>
                    <td>{STATUS[c.status] || c.status} · {PHASE[c.phase] || c.phase}</td>
                    <td>{c.problemCount}</td><td>{c.registeredCount}</td><td>{c.participants}</td><td>{c.openFlags}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </div>
      )}</Loading>
    </div>
  );
}
