// Admin -> Practice -> Company prep (backend app/prep/service.py, "jobs" access, every change audit logged). Every
// company prep pack, also hidden ones: its sections and timing, when the pattern was last checked, and whether it is
// the file's pattern or edited here. Open one to:
//  - Edit the test pattern: each section's name, kind, questions, minutes and nm7 topics (the mock tests follow it),
//    the rounds after the test, the rounds nm7 doesn't run and short notes. Plain text only: no logos or links.
//  - Set the date the pattern was last checked ("Checked today"); students see "Pattern checked by the nm7 team in
//    <month>".
//  - Hide it (gone for students; their checklist ticks stay) or show it, and put a default pack back to the file.
// "Add a pack" (HCL, Tech Mahindra, Deloitte...) starts from the common campus pattern to edit from.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { Loading, http, useAction, useApi } from './common';
import '../../../styles/me-kit.css';
import '../../../styles/prep.css';

const URL = '/api/admin/prep-packs';
const PACK_FIELDS = ['id', 'name', 'company', 'letter', 'role', 'sections', 'rounds', 'notInMock', 'notes', 'lastChecked', 'totalMinutes', 'interview'];
const lines = (v) => String(v || '').split('\n').map((x) => x.trim()).filter(Boolean);
const ids = (v) => String(v || '').split(',').map((x) => x.trim()).filter(Boolean);

/** The pack as the server takes it back (only its own fields; minutes added up again by the server). */
export function packBody(p) {
  const out = {};
  for (const k of PACK_FIELDS) if (p[k] !== undefined) out[k] = p[k];
  out.totalMinutes = (p.sections || []).reduce((n, s) => n + (Number(s.minutes) || 0), 0);
  return out;
}

/** A section's draft with its numbers and lists as the server wants them. */
export function sectionOut(s) {
  const out = { ...s, questions: Number(s.questions) || 0, minutes: Number(s.minutes) || 0, topics: Array.isArray(s.topics) ? s.topics : ids(s.topics) };
  if (s.kind === 'coding') { out.sql = Number(s.sql) || 0; out.sqlTopics = Array.isArray(s.sqlTopics) ? s.sqlTopics : ids(s.sqlTopics); }
  if (s.kind !== 'mcq') { delete out.parts; delete out.hardOnly; }
  return out;
}

function SectionRow({ s, i, set, remove, topicHelp }) {
  const f = (k) => (e) => set(i, { ...s, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });
  const topics = Array.isArray(s.topics) ? s.topics.join(', ') : s.topics;
  return (
    <div className="pp-admin-sec" data-testid={`ad-pp-sec-${i}`}>
      <label className="small stack g4">Section name<input className="input" value={s.name} maxLength={60} onChange={f('name')} data-testid={`ad-pp-sec-name-${i}`} /></label>
      <label className="small stack g4">Questions<input className="input" type="number" min={1} max={200} value={s.questions} onChange={f('questions')} data-testid={`ad-pp-sec-q-${i}`} /></label>
      <label className="small stack g4">Minutes<input className="input" type="number" min={1} max={240} value={s.minutes} onChange={f('minutes')} data-testid={`ad-pp-sec-m-${i}`} /></label>
      <label className="small stack g4">Kind
        <select className="input" value={s.kind} onChange={f('kind')} data-testid={`ad-pp-sec-kind-${i}`}>
          <option value="mcq">Multiple choice</option><option value="coding">Coding / SQL</option><option value="essay">Essay</option><option value="other">Round nm7 doesn’t run</option>
        </select>
      </label>
      {(s.kind === 'mcq' || s.kind === 'coding') && (
        <label className="small stack g4 pp-wide">Topics (ids, comma separated)
          <input className="input" value={topics} onChange={(e) => set(i, { ...s, topics: e.target.value })} data-testid={`ad-pp-sec-topics-${i}`} />
          <span className="xs muted">{topicHelp(s.kind)}</span>
        </label>
      )}
      {s.kind === 'coding' && <label className="small stack g4">SQL questions<input className="input" type="number" min={0} max={s.questions} value={s.sql || 0} onChange={f('sql')} /></label>}
      {s.kind === 'mcq' && <label className="small row g8"><input type="checkbox" checked={!!s.hardOnly} onChange={f('hardOnly')} />Hard questions only</label>}
      {s.parts?.length > 0 && <span className="xs muted pp-wide">Split: {s.parts.map((x) => `${x.count} ${x.topics.join('/')}`).join(', ')} (follows the questions; changing the topics removes the split)</span>}
      <button type="button" className="btn btn-ghost btn-sm" onClick={() => remove(i)} data-testid={`ad-pp-sec-remove-${i}`}>Remove section</button>
    </div>
  );
}

/** The edit form (pure enough for tests: the save is passed in). */
export function PackForm({ pack, meta, onSave, busy }) {
  const [p, setP] = useState(() => ({ ...pack, sections: pack.sections.map((s) => ({ ...s })) }));
  const [rounds, setRounds] = useState((pack.rounds || []).join('\n'));
  const [notIn, setNotIn] = useState((pack.notInMock || []).join('\n'));
  const [notes, setNotes] = useState((pack.notes || []).join('\n'));
  const set = (k) => (e) => setP({ ...p, [k]: e.target.value });
  const setSec = (i, s) => setP({ ...p, sections: p.sections.map((x, j) => (j === i ? s : x)) });
  const remove = (i) => setP({ ...p, sections: p.sections.filter((_, j) => j !== i) });
  const add = () => setP({ ...p, sections: [...p.sections, { id: `section-${p.sections.length + 1}`, name: 'New section', kind: 'mcq', questions: 10, minutes: 10, topics: ['percentages'] }] });
  const topicHelp = (kind) => (kind === 'mcq' ? meta.topics.map((t) => t.id).join(', ') : `Coding: ${meta.codingTopics.join(', ')}`);
  const total = p.sections.reduce((n, s) => n + (Number(s.minutes) || 0), 0);
  const save = (e) => {
    e.preventDefault();
    onSave(packBody({ ...p, sections: p.sections.map(sectionOut), rounds: lines(rounds), notInMock: lines(notIn), notes: lines(notes) }));
  };
  return (
    <form className="card stack g12" onSubmit={save} aria-label="Edit the pack" data-testid="ad-pp-form">
      <div className="row g8 wrap">
        <label className="small stack g4" style={{ flex: '1 1 180px' }}>Name<input className="input" value={p.name} maxLength={40} onChange={set('name')} data-testid="ad-pp-name" /></label>
        <label className="small stack g4" style={{ flex: '1 1 160px' }}>Company<input className="input" value={p.company} maxLength={40} onChange={set('company')} /></label>
        <label className="small stack g4" style={{ width: 80 }}>Letter<input className="input" value={p.letter} maxLength={1} onChange={set('letter')} /></label>
        <label className="small stack g4" style={{ flex: '2 1 240px' }}>Role<input className="input" value={p.role} maxLength={80} onChange={set('role')} /></label>
      </div>
      <div className="row g8 wrap" style={{ alignItems: 'flex-end' }}>
        <label className="small stack g4">Pattern last checked<input className="input" type="date" max={meta.today} value={p.lastChecked} onChange={set('lastChecked')} data-testid="ad-pp-checked" /></label>
        <button type="button" className="btn btn-outline btn-sm" onClick={() => setP({ ...p, lastChecked: meta.today })} data-testid="ad-pp-checked-today">Checked today</button>
        <span className="xs muted">Students see the month: “Pattern checked by the nm7 team in …”.</span>
      </div>
      <strong className="small">Sections ({total} minutes in all)</strong>
      {p.sections.map((s, i) => <SectionRow key={i} s={s} i={i} set={setSec} remove={remove} topicHelp={topicHelp} />)}
      <button type="button" className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} onClick={add} data-testid="ad-pp-add-sec">Add a section</button>
      <div className="row g8 wrap">
        <label className="small stack g4" style={{ flex: '1 1 220px' }}>Rounds after the test (one per line)<textarea className="input" rows={3} value={rounds} onChange={(e) => setRounds(e.target.value)} /></label>
        <label className="small stack g4" style={{ flex: '1 1 220px' }}>Rounds nm7 doesn’t run (one per line)<textarea className="input" rows={3} value={notIn} onChange={(e) => setNotIn(e.target.value)} /></label>
        <label className="small stack g4" style={{ flex: '1 1 220px' }}>Notes (one per line)<textarea className="input" rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} /></label>
      </div>
      <span className="xs muted">Plain text only: no logos, links or emoji. Every question students get comes from nm7’s own banks.</span>
      <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy} data-testid="ad-pp-save">Save pattern</button>
    </form>
  );
}

function AddPack({ onDone }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [f, setF] = useState({ id: '', name: '', company: '', role: '' });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = (e) => { e.preventDefault(); run(async () => { const r = await http(URL, { method: 'POST', body: f }); onDone(r.id); }, 'Pack added'); };
  return (
    <form className="card row g8 wrap" style={{ alignItems: 'flex-end' }} onSubmit={save} aria-label="Add a pack" data-testid="ad-pp-new">
      <label className="small stack g4">Id<input className="input" required pattern="[a-z0-9-]+" maxLength={40} value={f.id} onChange={set('id')} placeholder="hcl" data-testid="ad-pp-new-id" /></label>
      <label className="small stack g4">Name<input className="input" required minLength={2} maxLength={40} value={f.name} onChange={set('name')} placeholder="HCL" data-testid="ad-pp-new-name" /></label>
      <label className="small stack g4">Company<input className="input" required minLength={2} maxLength={40} value={f.company} onChange={set('company')} data-testid="ad-pp-new-company" /></label>
      <label className="small stack g4" style={{ flex: '1 1 200px' }}>Role<input className="input" required minLength={2} maxLength={80} value={f.role} onChange={set('role')} data-testid="ad-pp-new-role" /></label>
      <button type="submit" className="btn btn-signal" disabled={busy} data-testid="ad-pp-new-save">Add a pack</button>
    </form>
  );
}

export function LivePrepPacks() {
  const st = useApi(URL);
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [open, setOpen] = useState(null);
  const [adding, setAdding] = useState(false);
  const put = (id, body, ok) => run(async () => { await http(`${URL}/${encodeURIComponent(id)}`, { method: 'PUT', body }); st.reload(); }, ok);
  return (
    <div className="adx stack g16">
      <PageHead title="Company prep" sub="Company prep packs: test patterns students prepare with (the mocks follow them), when each pattern was last checked, hide or add packs. Not affiliated with these companies: names and a letter only, no logos." />
      <Loading st={st}>{(d) => {
        const pack = open && d.packs.find((p) => p.id === open);
        if (pack) {
          return (
            <div className="stack g12" data-testid="ad-pp-one">
              <button type="button" className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => setOpen(null)}>All packs</button>
              <div className="row g8 wrap" style={{ alignItems: 'center' }}>
                <strong>{pack.name}</strong>
                {pack.hidden && <span className="mchip mchip-neutral">Hidden from students</span>}
                <span className="xs muted">{pack.custom ? 'Added in Admin' : pack.edited ? 'Edited here' : 'The file’s pattern'}</span>
                <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => put(pack.id, { hidden: !pack.hidden }, pack.hidden ? 'Pack shown' : 'Pack hidden')} data-testid="ad-pp-hide">{pack.hidden ? 'Show to students' : 'Hide from students'}</button>
                {pack.edited && !pack.custom && <button type="button" className="btn btn-ghost btn-sm" disabled={busy} onClick={() => put(pack.id, { reset: true }, 'Back to the file’s pattern')} data-testid="ad-pp-reset">Put the file’s pattern back</button>}
              </div>
              <PackForm key={`${pack.id}-${pack.updatedAt}`} pack={pack} meta={d} busy={busy} onSave={(body) => put(pack.id, { pack: body }, 'Pattern saved')} />
            </div>
          );
        }
        return (
          <div className="stack g12">
            {adding ? <AddPack onDone={(id) => { setAdding(false); st.reload(); setOpen(id); }} />
              : d.packs.length < d.maxPacks && <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => setAdding(true)} data-testid="ad-pp-add">Add a pack</button>}
            <div style={{ overflowX: 'auto' }}>
              <table className="table" data-testid="ad-pp-table">
                <thead><tr><th scope="col">Pack</th><th scope="col">Sections</th><th scope="col">Time</th><th scope="col">Last checked</th><th scope="col">State</th></tr></thead>
                <tbody>{d.packs.map((p) => (
                  <tr key={p.id} data-testid={`ad-pp-row-${p.id}`}>
                    <td><button type="button" className="btn btn-ghost btn-sm" onClick={() => setOpen(p.id)} data-testid={`ad-pp-open-${p.id}`}>{p.name}</button></td>
                    <td>{p.sections.length}</td>
                    <td>{p.totalMinutes} min</td>
                    <td>{p.checkedMonth}</td>
                    <td className="small">{[p.hidden && 'Hidden', p.custom ? 'Added in Admin' : p.edited && 'Edited'].filter(Boolean).join(' · ') || 'Live'}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          </div>
        );
      }}</Loading>
    </div>
  );
}
