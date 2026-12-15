// /me/auto-apply/v2?tab=send — Auto Apply v2 phase B, "Ready to send": every prepared job with its hiring system
// (Workday, Greenhouse, Lever ...), its match % and "All checked" or "N to check". Review opens the check before
// sending: every answer the Chrome helper will fill, each with where it came from (From your profile, From your
// resume, nm7 is not sure, Checked by you). Unsure and risky answers (experience, CTC, notice period, eligibility,
// visa, disability, salary) must be confirmed one by one; the name on the form is the Job Profile's name, never the
// username; the resume is shown with Change; "Everything above is true about me" is never pre-ticked. "Send to the
// helper" stays locked until every answer is checked and the box is ticked (the server refuses it too). Confirmed
// answers are remembered for next time. nm7 never applies itself: the helper fills these exact answers and the
// student presses Submit on the company's site. No pop-up dialogs; nothing scrolls sideways at 390 px.
import { useCallback, useEffect, useState } from 'react';
import { http } from '../../services/http';
import { Chip, Empty, Skel } from './kit';
import { ALWAYS_ASK_OPTIONS } from './AlwaysAsk';
import { SourceChip } from './AppReceipt';

const BASE = '/api/me/auto-apply/v2/send';
const OPTIONS = { notice: ALWAYS_ASK_OPTIONS.notice, relocate: ALWAYS_ASK_OPTIONS.relocate, work_auth: ALWAYS_ASK_OPTIONS.workAuth };
const CAMEL = { current_ctc: 'currentCtc', expected_ctc: 'expectedCtc', work_auth: 'workAuth' };

/** The list's status words for a job. */
export const checkWords = (it) => (it.allChecked ? 'All checked' : `${it.toCheck} to check`);

/** Why "Send to the helper" is locked ('' = it isn't). The server checks the same again. */
export function lockedWhy(d) {
  if (!d) return 'Loading';
  const parts = [];
  if (d.toCheck > 0) parts.push(`${d.toCheck} answer${d.toCheck === 1 ? '' : 's'} still to check`);
  if (!d.truthful) parts.push('tick “Everything above is true about me”');
  return parts.length ? `${parts.join(', and ')}.`.replace(/^./, (c) => c.toUpperCase()) : '';
}

/** The form values for an Always ask me answer, from what is saved. */
export function aaForm(row) {
  const v = row.saved;
  if (row.field === 'experience') return { years: v?.years ?? '', months: v?.months ?? '' };
  return { value: v ?? '' };
}

/** {answer} for the API from the form ({problem} when it isn't right yet). */
export function aaAnswer(field, f) {
  const key = CAMEL[field] || field;
  if (field === 'experience') {
    const years = f.years === '' ? NaN : Number(f.years);
    const months = f.months === '' ? 0 : Number(f.months);
    if (!Number.isInteger(years) || years < 0 || years > 50) return { problem: 'Years: a whole number from 0 to 50 (0 if you are a fresher).' };
    if (!Number.isInteger(months) || months < 0 || months > 11) return { problem: 'Months: a whole number from 0 to 11.' };
    return { answer: { experience: { years, months } } };
  }
  if (field === 'current_ctc' || field === 'expected_ctc') {
    const n = f.value === '' ? NaN : Number(f.value);
    const low = field === 'current_ctc' ? n >= 0 : n > 0;
    if (!Number.isFinite(n) || !low || n > 500) return { problem: field === 'current_ctc' ? 'Lakh a year, from 0 to 500 (0 if you have no salary now).' : 'Lakh a year, more than 0 and up to 500.' };
    return { answer: { [key]: n } };
  }
  if (!f.value) return { problem: 'Pick one.' };
  return { answer: { [key]: f.value } };
}

function AlwaysInput({ row, busy, onConfirm }) {
  const [f, setF] = useState(() => aaForm(row));
  const { problem, answer } = aaAnswer(row.field, f);
  const id = `snd-${row.key.replace(/[^a-z0-9]/gi, '-')}`;
  let input;
  if (row.field === 'experience') {
    input = (
      <span className="row g8" style={{ flexWrap: 'wrap' }}>
        <label className="xs stack g4">Years<input id={`${id}-y`} className="input snd-num" inputMode="numeric" value={f.years} onChange={(e) => setF({ ...f, years: e.target.value })} data-testid="snd-years" /></label>
        <label className="xs stack g4">Months<input id={`${id}-m`} className="input snd-num" inputMode="numeric" value={f.months} onChange={(e) => setF({ ...f, months: e.target.value })} data-testid="snd-months" /></label>
      </span>
    );
  } else if (OPTIONS[row.field]) {
    input = (
      <select id={id} className="input" aria-label={row.label} value={f.value} onChange={(e) => setF({ value: e.target.value })} data-testid="snd-select">
        <option value="">Pick one</option>
        {OPTIONS[row.field].map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    );
  } else {
    input = <label className="xs stack g4">Lakh a year<input id={id} className="input snd-num" inputMode="decimal" value={f.value} onChange={(e) => setF({ value: e.target.value })} data-testid="snd-ctc" /></label>;
  }
  return (
    <div className="stack g8">
      {input}
      {problem && Object.values(f).some((v) => v !== '' && v != null) && <span className="xs muted" data-testid="snd-problem">{problem}</span>}
      <span className="row g8" style={{ flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-signal btn-sm" disabled={busy || !answer} onClick={() => onConfirm({ key: row.key, answer })} data-testid="snd-confirm">This is right</button>
        <button type="button" className="link-btn xs" disabled={busy} onClick={() => onConfirm({ key: row.key, skip: true })} data-testid="snd-skip">Leave it for me on the company’s page</button>
      </span>
    </div>
  );
}

function TextInput({ row, busy, onConfirm }) {
  const [v, setV] = useState(row.options?.length && !row.options.includes(row.value) ? '' : row.value);
  const id = `snd-${row.key.replace(/[^a-z0-9]/gi, '-')}`;
  return (
    <div className="stack g8">
      {row.options?.length ? (
        <select id={id} className="input" aria-label={row.label} value={v} onChange={(e) => setV(e.target.value)} data-testid="snd-select">
          <option value="">Pick one</option>
          {row.options.map((o) => <option key={o} value={o}>{o}</option>)}
        </select>
      ) : row.kind === 'long' ? (
        <textarea id={id} className="input" aria-label={row.label} rows={5} value={v} onChange={(e) => setV(e.target.value)} data-testid="snd-text" />
      ) : (
        <input id={id} className="input" aria-label={row.label} value={v} onChange={(e) => setV(e.target.value)} data-testid="snd-text" />
      )}
      <span className="row g8" style={{ flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-signal btn-sm" disabled={busy || !String(v).trim()} onClick={() => onConfirm({ key: row.key, value: v })} data-testid="snd-confirm">This is right</button>
        {row.key !== 'name' && <button type="button" className="link-btn xs" disabled={busy} onClick={() => onConfirm({ key: row.key, skip: true })} data-testid="snd-skip">Leave it for me on the company’s page</button>}
      </span>
    </div>
  );
}

function AnswerRow({ row, busy, onConfirm }) {
  const [edit, setEdit] = useState(false);
  const needs = row.must && !row.confirmed;
  const open = needs || edit;
  const done = async (body) => { if (await onConfirm(body)) setEdit(false); };
  return (
    <li className={`snd-row ${needs ? 'snd-needs' : ''}`} data-testid="snd-row" data-key={row.key} data-must={row.must ? '1' : '0'} data-confirmed={row.confirmed ? '1' : '0'}>
      <div className="snd-top">
        <span className="stack g4" style={{ minWidth: 0 }}>
          <span className="xs muted snd-wrap">{row.label}{row.key === 'name' ? ' (from your Job Profile)' : ''}</span>
          <span className={`small snd-wrap ${row.kind === 'long' ? 'snd-long' : ''}`}>{row.value || <span className="muted">Empty: nm7 never guesses this</span>}</span>
        </span>
        <span className="snd-chips">
          <SourceChip source={row.source} />
          {needs && <Chip tone="warn" testid="snd-must">Check this</Chip>}
        </span>
      </div>
      {open ? (
        <>
          {row.kind === 'always' && row.value && !edit && (
            <span className="row g8" style={{ flexWrap: 'wrap' }}>
              <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => done({ key: row.key })} data-testid="snd-keep">Keep “{row.value}”</button>
            </span>
          )}
          {row.kind === 'always' ? <AlwaysInput row={row} busy={busy} onConfirm={done} /> : <TextInput row={row} busy={busy} onConfirm={done} />}
          {edit && <button type="button" className="link-btn xs" style={{ alignSelf: 'flex-start' }} onClick={() => setEdit(false)}>Cancel</button>}
        </>
      ) : (
        <button type="button" className="link-btn xs" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => setEdit(true)} data-testid="snd-change">Change</button>
      )}
    </li>
  );
}

function ResumePick({ d, busy, onPick }) {
  const [open, setOpen] = useState(false);
  return (
    <section className="mcard mcard-tight stack g8" aria-label="Resume" data-testid="snd-resume">
      <div className="snd-top">
        <span className="stack g4" style={{ minWidth: 0 }}>
          <span className="xs muted">Resume the helper attaches</span>
          <strong className="small snd-wrap" data-testid="snd-resume-name">{d.resume.name || 'Your resume'}</strong>
          <span className="xs muted">{d.resume.tailored ? 'Tailored for this job by nm7' : 'One of your own resumes'}</span>
        </span>
        <button type="button" className="btn btn-outline btn-sm" aria-expanded={open} onClick={() => setOpen(!open)} data-testid="snd-resume-change">{open ? 'Close' : 'Change'}</button>
      </div>
      {open && (
        <select className="input" aria-label="Pick a resume" value={d.resume.id} disabled={busy} onChange={(e) => { onPick(e.target.value); setOpen(false); }} data-testid="snd-resume-select">
          <option value="">The tailored resume for this job</option>
          {d.resume.options.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        </select>
      )}
    </section>
  );
}

/** The review as drawn from its data (tests pass `first`; the page loads it). */
export function Review({ id, toast = () => {}, onBack = () => {}, first = null }) {
  const [d, setD] = useState(first);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!first) http(`${BASE}/${id}`).then(setD, (x) => { toast(x.message); onBack(); });
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return <Skel cards={2} />;
  const call = async (path, body) => {
    setBusy(true);
    try {
      const got = await http(`${BASE}/${id}/${path}`, { method: 'POST', body });
      setD(got);
      return got;
    } catch (x) {
      toast(x.message);
      return null;
    } finally { setBusy(false); }
  };
  const confirm = async (body) => {
    const got = await call('confirm', body);
    if (got?.remembered?.length) toast('Checked. Remembered for next time.');
    return !!got;
  };
  const why = lockedWhy(d);
  const needs = d.items.filter((r) => r.must && !r.confirmed);
  const rest = d.items.filter((r) => !(r.must && !r.confirmed));
  return (
    <div className="stack g12" data-testid="snd-review">
      <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={onBack} data-testid="snd-back">Back to Ready to send</button>
      <section className="mcard mcard-tight stack g4">
        <strong className="snd-wrap">{d.job.title}</strong>
        <span className="xs muted snd-wrap">{d.job.company}{d.score != null ? ` · match ${d.score}%` : ''}</span>
        <span className="row g8" style={{ flexWrap: 'wrap' }}><Chip tone="info" testid="snd-system">{d.systemLabel}</Chip>{d.allChecked ? <Chip tone="ok">All checked</Chip> : <Chip tone="warn">{d.toCheck} to check</Chip>}</span>
        <span className="xs muted snd-wrap">These are the answers the Nm7 Apply helper will fill. nm7 never sends anything itself: you press Submit on the company’s site.</span>
      </section>
      {needs.length > 0 && (
        <section className="stack g8" aria-label="To check">
          <strong className="small">Check these first ({needs.length})</strong>
          <ul className="snd-list">{needs.map((r) => <AnswerRow key={r.key} row={r} busy={busy} onConfirm={confirm} />)}</ul>
        </section>
      )}
      <section className="stack g8" aria-label="Everything else">
        <strong className="small">{needs.length ? 'Everything else' : 'Every answer'}</strong>
        <ul className="snd-list">{rest.map((r) => <AnswerRow key={r.key} row={r} busy={busy} onConfirm={confirm} />)}</ul>
      </section>
      {d.left.length > 0 && (
        <section className="aa2-note stack g4" aria-label="Left for you" data-testid="snd-left">
          <strong className="small">You answer these yourself on the company’s page</strong>
          <ul className="xs snd-plain">{d.left.map((x) => <li key={x.text}>{x.text}</li>)}</ul>
        </section>
      )}
      <ResumePick d={d} busy={busy} onPick={(rid) => call('resume', { resumeId: rid })} />
      <section className="mcard mcard-tight stack g8" aria-label="Send to the helper">
        <label className="row g8 snd-truth">
          <input type="checkbox" checked={!!d.truthful} disabled={busy} onChange={(e) => call('truth', { truthful: e.target.checked })} data-testid="snd-truth" />
          <span className="small">Everything above is true about me</span>
        </label>
        {d.submittedAt ? (
          <span className="small snd-wrap" data-testid="snd-done">Locked in for the helper. Open the company’s page in Chrome: the Nm7 Apply helper fills these exact answers. Check the page and press Submit there yourself, then tap I applied.</span>
        ) : (
          <>
            <button type="button" className="btn btn-signal" disabled={busy || !!why} aria-disabled={!!why} onClick={() => call('submit')} data-testid="snd-submit">Send to the helper</button>
            {why && <span className="xs muted" data-testid="snd-why">Locked: {why}</span>}
          </>
        )}
        {d.submittedAt && d.applyUrl && <a className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} href={d.applyUrl} target="_blank" rel="noopener noreferrer">Open the company’s page<span className="sr-only"> (opens in a new tab)</span></a>}
      </section>
    </div>
  );
}

export function SendList({ items, onReview }) {
  if (!items.length) return <Empty compact title="Nothing to send yet" testid="snd-empty">When nm7 prepares a job you apply to on the company’s own site, it comes here so you can check every answer first.</Empty>;
  return (
    <ul className="stack g8 aa2-list" data-testid="snd-list">
      {items.map((it) => (
        <li key={it.id} className="mcard mcard-tight stack g8" data-testid="snd-item">
          <div className="snd-top">
            <span className="stack g4" style={{ minWidth: 0 }}>
              <strong className="snd-wrap">{it.job.title}</strong>
              <span className="xs muted snd-wrap">{it.job.company}{it.score != null ? ` · match ${it.score}%` : ''}</span>
            </span>
            <span className="snd-chips">
              <Chip tone="info">{it.systemLabel}</Chip>
              {it.ready ? <Chip tone="ok" testid="snd-status">Ready for the helper</Chip> : <Chip tone={it.allChecked ? 'ok' : 'warn'} testid="snd-status">{checkWords(it)}</Chip>}
            </span>
          </div>
          <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} onClick={() => onReview(it.id)} data-testid="snd-open">{it.allChecked ? 'Review' : 'Check the answers'}</button>
        </li>
      ))}
    </ul>
  );
}

export default function ReadyToSend({ toast }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState('');
  const load = useCallback(() => http(BASE).then(setD).catch(() => setD({ items: [] })), []);
  useEffect(() => { load(); }, [load]);
  if (open) return <Review id={open} toast={toast} onBack={() => { setOpen(''); load(); }} />;
  if (!d) return <Skel cards={2} />;
  return (
    <div className="stack g12" data-testid="snd">
      <span className="small muted snd-wrap">Check every answer before the Chrome helper fills a company’s form. Answers nm7 is not sure about, and ones about experience, salary, notice period or eligibility, need your check each time.</span>
      <SendList items={d.items} onReview={setOpen} />
    </div>
  );
}
