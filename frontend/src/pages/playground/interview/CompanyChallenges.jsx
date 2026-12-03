// pg-hij (item i): Hire now > Coding tests > Your own challenges (loaded lazily from CompanyCodingTests.jsx). A
// Verified company writes a challenge: the problem, visible tests, hidden tests, languages and a time limit. Nm7
// checks every new or changed challenge before it can be used in a test ("In review" until then). Hidden tests stay
// on Nm7's server: candidates never see them. Shows nothing while the site switch is off (the server says 404).
// English only, like the other company-side cards.
import { useEffect, useState } from 'react';
import { rq } from '../../../lib/company';

const enc = encodeURIComponent;
export const CH_STATUS = { review: 'In review at Nm7', approved: 'Approved: you can use it in a test', sent_back: 'Sent back by Nm7' };
const blankCase = (i, hidden) => ({ name: hidden ? `Hidden test ${i}` : `Sample ${i}`, stdin: '', expected: '' });
const blank = () => ({ title: '', statement: '', languages: ['python'], minutes: 45, samples: [blankCase(1)], hidden: [1, 2, 3].map((i) => blankCase(i, true)) });

/** The body the server takes, from the form (empty starters are left out: the server adds a short one). */
export const toBody = (f) => ({ title: f.title, statement: f.statement, languages: f.languages, minutes: Number(f.minutes), samples: f.samples, hidden: f.hidden });

function Cases({ label, rows, onChange, max, min, hidden }) {
  const set = (i, k, v) => onChange(rows.map((r, j) => (j === i ? { ...r, [k]: v } : r)));
  return (
    <fieldset className="stack g8"><legend className="label">{label}</legend>
      {rows.map((r, i) => (
        <div key={i} className="row g8 pg-actions" data-testid={hidden ? 'ch-hidden' : 'ch-sample'}>
          <label className="pg-field small">Name<input className="input" required maxLength={80} value={r.name} onChange={(e) => set(i, 'name', e.target.value)} /></label>
          <label className="pg-field small">Input<textarea className="input" rows={2} maxLength={10000} value={r.stdin} onChange={(e) => set(i, 'stdin', e.target.value)} /></label>
          <label className="pg-field small">Expected output<textarea className="input" rows={2} required maxLength={10000} value={r.expected} onChange={(e) => set(i, 'expected', e.target.value)} /></label>
          {rows.length > min && <button type="button" className="btn btn-ghost btn-sm" onClick={() => onChange(rows.filter((_, j) => j !== i))}>Remove</button>}
        </div>
      ))}
      {rows.length < max && <div><button type="button" className="btn btn-outline btn-sm" onClick={() => onChange([...rows, blankCase(rows.length + 1, hidden)])}>Add a test</button></div>}
    </fieldset>
  );
}

export default function CompanyChallenges({ c, onChange }) {
  const base = `/api/company/${enc(c.id)}/playground/challenges`;
  const [d, setD] = useState(null);
  const [f, setF] = useState(blank);
  const [editing, setEditing] = useState('');
  const [open, setOpen] = useState(false);
  const [msg, setMsg] = useState('');
  const load = () => rq(base).then(setD, () => setD(null));
  useEffect(() => { load(); }, [base]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return null; // switched off, or not a Verified company
  const lim = d.limits;
  const edit = (ch) => { setEditing(ch.id); setOpen(true); setMsg(''); setF({ title: ch.title, statement: ch.statement, languages: ch.languages, minutes: ch.minutes, samples: ch.samples, hidden: ch.hidden }); };
  const save = async (e) => {
    e.preventDefault(); setMsg('');
    try {
      await rq(editing ? `${base}/${enc(editing)}` : base, { method: editing ? 'PUT' : 'POST', body: toBody(f) });
      setMsg('Saved. Nm7 checks it before you can use it in a test.'); setF(blank()); setEditing(''); setOpen(false); load(); onChange?.();
    } catch (x) { setMsg(x.message); }
  };
  const toggleLang = (k) => setF((x) => ({ ...x, languages: x.languages.includes(k) ? x.languages.filter((l) => l !== k) : [...x.languages, k] }));
  return (
    <div className="stack g8" data-testid="co-challenges">
      <div className="row g8 between" style={{ alignItems: 'center' }}>
        <strong className="small">Your own challenges</strong>
        {!open && <button type="button" className="btn btn-outline btn-sm" onClick={() => { setOpen(true); setEditing(''); setF(blank()); }} data-testid="ch-new">Write a challenge</button>}
      </div>
      <span className="xs muted">Nm7 checks each new or changed challenge before you can use it. Hidden tests stay on Nm7’s server; candidates see only the visible tests.</span>
      {open && (
        <form className="stack g8 pg-pane" onSubmit={save}>
          <label className="pg-field small">Title<input className="input" required minLength={3} maxLength={120} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></label>
          <label className="pg-field small">Problem (what to read, what to print)<textarea className="input" required minLength={20} maxLength={6000} rows={5} value={f.statement} onChange={(e) => setF({ ...f, statement: e.target.value })} /></label>
          <fieldset className="row g8"><legend className="label">Languages</legend>
            {d.languages.map((l) => <label key={l.key} className="small row g4"><input type="checkbox" checked={f.languages.includes(l.key)} onChange={() => toggleLang(l.key)} />{l.label}</label>)}
          </fieldset>
          <label className="pg-field small">Minutes<input className="input" type="number" min={lim.minutes[0]} max={lim.minutes[1]} value={f.minutes} onChange={(e) => setF({ ...f, minutes: e.target.value })} /></label>
          <Cases label="Visible tests (candidates see these)" rows={f.samples} min={1} max={lim.samples} onChange={(samples) => setF({ ...f, samples })} />
          <Cases label="Hidden tests (only Nm7’s server sees these; they give the score)" rows={f.hidden} min={lim.hidden[0]} max={lim.hidden[1]} hidden onChange={(hidden) => setF({ ...f, hidden })} />
          <div className="row g8">
            <button type="submit" className="btn btn-signal btn-sm" disabled={!f.languages.length} data-testid="ch-save">{editing ? 'Save and send for review' : 'Send for review'}</button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setOpen(false); setEditing(''); }}>Cancel</button>
          </div>
        </form>
      )}
      {msg && <span className="small" role="status">{msg}</span>}
      {d.items.length > 0 && (
        <ul className="rd-list">
          {d.items.map((ch) => (
            <li key={ch.id} className="pg-pane stack g4" data-testid="ch-row">
              <span className="small"><strong>{ch.title}</strong> · {CH_STATUS[ch.status] || ch.status} · {ch.languages.join(', ')} · {ch.minutes} min</span>
              {ch.status === 'sent_back' && ch.note && <span className="xs" data-testid="ch-note">Nm7’s note: {ch.note}</span>}
              <div><button type="button" className="btn btn-ghost btn-sm" onClick={() => edit(ch)}>Edit</button></div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
