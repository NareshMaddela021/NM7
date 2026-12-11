// Job Profile, "Always ask me" (Auto Apply v2 phase A): six answers company forms ask again and again and that nm7
// never guesses: total experience, current CTC, expected CTC, notice period, willing to relocate, work authorisation.
// Saved once here (GET / PUT / DELETE /api/me/job-profile/always-ask), kept apart from the rest of the Job Profile
// (never on a share link, never shown to an expert, never in a resume), and always shown for confirmation before a
// company form gets them (the review before sending).
import { useEffect, useState } from 'react';
import { useToast } from '../../components/ui';
import { LIVE, http } from '../../services/http';

const API = '/api/me/job-profile/always-ask';

export const ALWAYS_ASK_OPTIONS = {
  notice: [['immediate', 'Can join immediately'], ['15_days', '15 days'], ['30_days', '30 days'], ['60_days', '60 days'], ['90_days', '90 days'], ['more_90', 'More than 90 days']],
  relocate: [['yes', 'Yes, willing to relocate'], ['no', 'No, not willing to relocate']],
  workAuth: [['india', 'Authorised to work in India, no sponsorship needed'], ['sponsorship', 'Needs a visa or sponsorship to work in India']],
};

const num = (v) => (v === '' || v === null || v === undefined ? null : Number(v));
const str = (v) => (v === null || v === undefined ? '' : String(v));

/** The form values (strings) from the saved answers. */
export function toForm(a = {}) {
  return {
    years: str(a.experience?.years), months: str(a.experience?.months), currentCtc: str(a.currentCtc), expectedCtc: str(a.expectedCtc),
    notice: a.notice || '', relocate: a.relocate || '', workAuth: a.workAuth || '',
  };
}

/** {answers, clear} for the API, and a problem in plain words ('' = fine). Empty fields are cleared, never guessed. */
export function toBody(f) {
  const answers = {};
  const clear = [];
  const years = num(f.years);
  const months = num(f.months);
  if (years === null && months === null) clear.push('experience');
  else {
    if (years === null || !Number.isInteger(years) || years < 0 || years > 50) return { problem: 'Years of experience: a whole number from 0 to 50.' };
    if (months !== null && (!Number.isInteger(months) || months < 0 || months > 11)) return { problem: 'Months: a whole number from 0 to 11.' };
    answers.experience = { years, months: months || 0 };
  }
  const cur = num(f.currentCtc);
  if (cur === null) clear.push('currentCtc');
  else if (!Number.isFinite(cur) || cur < 0 || cur > 500) return { problem: 'Current CTC: lakh a year, from 0 to 500 (0 if you have no salary now).' };
  else answers.currentCtc = cur;
  const exp = num(f.expectedCtc);
  if (exp === null) clear.push('expectedCtc');
  else if (!Number.isFinite(exp) || exp <= 0 || exp > 500) return { problem: 'Expected CTC: lakh a year, more than 0 and up to 500.' };
  else answers.expectedCtc = exp;
  for (const k of ['notice', 'relocate', 'workAuth']) {
    if (f[k]) answers[k] = f[k]; else clear.push(k);
  }
  return { body: { answers, clear: clear.map((k) => k.replace(/[A-Z]/g, (c) => `_${c.toLowerCase()}`)) }, problem: '' };
}

/** The form as drawn (no fetching), so it can be tested on its own. */
export function AlwaysAskForm({ initial, busy, onSave, onClear, updatedAt }) {
  const [f, setF] = useState(() => toForm(initial));
  useEffect(() => { setF(toForm(initial)); }, [initial]);
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }));
  const { problem } = toBody(f);
  const sel = (k, label) => (
    <div className="field" style={{ minWidth: 0 }}>
      <label htmlFor={`aa-${k}`} className="label">{label}</label>
      <select id={`aa-${k}`} className="input" value={f[k]} onChange={set(k)} data-testid={`aa-${k}`}>
        <option value="">Not answered</option>
        {ALWAYS_ASK_OPTIONS[k].map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </div>
  );
  const box = (k, label, extra = {}) => (
    <div className="field" style={{ minWidth: 0 }}>
      <label htmlFor={`aa-${k}`} className="label">{label}</label>
      <input id={`aa-${k}`} className="input" inputMode="decimal" type="number" min="0" value={f[k]} onChange={set(k)} data-testid={`aa-${k}`} {...extra} />
    </div>
  );
  return (
    <div className="stack g12" data-testid="always-ask">
      <p className="small" style={{ margin: 0 }}>Company forms ask these again and again. Answer them once here. nm7 never guesses them: before a form gets them, you see them and confirm.</p>
      <div className="mgrid" style={{ gap: 12, gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 200px), 1fr))' }}>
        {box('years', 'Total experience: years', { step: '1', max: '50' })}
        {box('months', 'and months', { step: '1', max: '11' })}
        {box('currentCtc', 'Current CTC (lakh a year)', { step: '0.1', max: '500' })}
        {box('expectedCtc', 'Expected CTC (lakh a year)', { step: '0.1', max: '500' })}
        {sel('notice', 'Notice period')}
        {sel('relocate', 'Willing to relocate')}
        {sel('workAuth', 'Work authorisation')}
      </div>
      <span className="xs muted">Write 0 years for no work experience, and 0 current CTC if you have no salary now. Leave a box empty to be asked each time. Kept only for you: never on a share link, never shown to an expert, never in a resume.</span>
      {problem && <span className="xs" role="alert" style={{ color: 'var(--danger)' }} data-testid="aa-problem">{problem}</span>}
      <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <button type="button" className="btn btn-primary" disabled={busy || !!problem} onClick={() => onSave(toBody(f).body)} data-testid="aa-save">Save answers</button>
        <button type="button" className="link-btn small" disabled={busy} onClick={onClear} data-testid="aa-clear">Clear all</button>
        {updatedAt ? <span className="xs muted">Last changed {new Date(updatedAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}</span> : null}
      </div>
    </div>
  );
}

/** Closed until the person opens it: the answers (CTC included) are fetched and shown only on that tap, never on
 *  every visit to the Job Profile. */
export default function AlwaysAsk() {
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [st, setSt] = useState(LIVE ? null : { answers: {} });
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open && LIVE) http(API).then(setSt, () => setSt({ answers: {}, failed: true })); }, [open]);
  const run = async (opts, done) => {
    setBusy(true);
    try { setSt(await http(API, opts)); toast(done); } catch (e) { toast(e.message || 'That did not work. Please try again.'); } finally { setBusy(false); }
  };
  if (!open) {
    return (
      <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <span className="small muted" style={{ flex: '1 1 220px' }}>Hidden until you open them, because they include your CTC.</span>
        <button type="button" className="btn btn-outline" onClick={() => setOpen(true)} data-testid="aa-open">Show my answers</button>
      </div>
    );
  }
  if (!st) return <span className="small muted">Loading…</span>;
  if (st.failed) return <span className="small muted" data-testid="aa-failed">We couldn’t load these just now. Please try again later.</span>;
  return (
    <AlwaysAskForm initial={st.answers} busy={busy || !LIVE} updatedAt={st.updatedAt}
      onSave={(body) => run({ method: 'PUT', body }, 'Answers saved')}
      onClear={() => run({ method: 'DELETE' }, 'Answers cleared')} />
  );
}
