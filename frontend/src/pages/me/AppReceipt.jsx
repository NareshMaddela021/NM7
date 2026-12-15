// My applications (/me/jobs), Auto Apply v2 phase B: the proof receipt of an application the student checked in
// "Ready to send" before the Chrome helper filled it. Opened on tap (nothing fetched before): the answers sent, each with
// where it came from, the hiring system and the resume, the timeline (prepared, checked, filled, Submit pressed, then
// each step), the optional screenshot the helper took (only with its own tick; kept for a set time, deletable here, in
// Download my data, erased with the account), and Mark as interview or rejected (the tracker's own move).
// GET /api/me/auto-apply/v2/receipt/{key}, GET / DELETE .../screenshot. Nothing scrolls sideways at 390 px.
import { useState } from 'react';
import { API_BASE, http } from '../../services/http';
import { Chip } from './kit';
import { fmtDay } from './shared';

const BASE = '/api/me/auto-apply/v2/receipt';

/** Where an answer came from: the words on its chip, and the chip's tone. */
export const SOURCES = {
  profile: ['From your profile', 'info'],
  resume: ['From your resume', 'neutral'],
  unsure: ['nm7 is not sure', 'warn'],
  checked: ['Checked by you', 'ok'],
};

export function SourceChip({ source }) {
  const [words, tone] = SOURCES[source] || SOURCES.resume;
  return <Chip tone={tone} testid="src-chip" data-source={source}>{words}</Chip>;
}

/** The receipt as drawn (no fetching), so it can be tested on its own. */
export function ReceiptView({ r, busy, shotUrl, onShowShot, onDeleteShot, onMark }) {
  return (
    <div className="stack g8 rcpt" data-testid="receipt">
      <span className="xs muted rcpt-wrap">
        Sent through {r.system || 'the company site'}{r.resumeName ? ` with ${r.resumeName}` : ''}. You pressed Submit on the company’s site yourself.
      </span>
      <section className="stack g4" aria-label="Answers sent">
        <strong className="small">Answers sent</strong>
        <ul className="rcpt-list">
          {r.answers.map((x, i) => (
            <li key={`${x.label}-${i}`} className="rcpt-row" data-testid="receipt-answer">
              <span className="stack g4" style={{ minWidth: 0 }}>
                <span className="xs muted rcpt-wrap">{x.label}</span>
                <span className="small rcpt-wrap">{x.value}</span>
              </span>
              <SourceChip source={x.source} />
            </li>
          ))}
        </ul>
        {r.coverNote && <details className="xs"><summary>Cover note</summary><p className="rcpt-wrap" style={{ whiteSpace: 'pre-line' }}>{r.coverNote}</p></details>}
      </section>
      {r.timeline?.length > 0 && (
        <section className="stack g4" aria-label="Timeline">
          <strong className="small">Timeline</strong>
          <ol className="app-steps xs" data-testid="receipt-timeline">{r.timeline.map((s, i) => <li key={i}>{s.label} · {fmtDay(s.at)}</li>)}</ol>
        </section>
      )}
      <section className="stack g4" aria-label="Screenshot">
        <strong className="small">Screenshot of the filled form</strong>
        {r.screenshot ? (
          <>
            <span className="xs muted rcpt-wrap">Taken by the Chrome helper on {fmtDay(r.screenshot.at)}. Kept {r.screenshotDays} days, only for you.</span>
            {shotUrl ? <img src={shotUrl} alt={`The filled application form for ${r.company}`} className="rcpt-shot" data-testid="receipt-shot" /> : (
              <button type="button" className="link-btn xs" style={{ textAlign: 'left' }} disabled={busy} onClick={onShowShot} data-testid="receipt-show-shot">Show the screenshot</button>
            )}
            <button type="button" className="link-btn xs" style={{ textAlign: 'left' }} disabled={busy} onClick={onDeleteShot} data-testid="receipt-delete-shot">Delete the screenshot</button>
          </>
        ) : <span className="xs muted rcpt-wrap" data-testid="receipt-no-shot">None. The Chrome helper can save one when you tick its box after it fills the form.</span>}
      </section>
      {r.canMark && (
        <span className="row g8" style={{ flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-outline btn-sm" disabled={busy || r.status === 'interview'} onClick={() => onMark('interview')} data-testid="receipt-interview">Mark as interview</button>
          <button type="button" className="btn btn-outline btn-sm" disabled={busy || r.status === 'rejected'} onClick={() => onMark('rejected')} data-testid="receipt-rejected">Mark as rejected</button>
        </span>
      )}
    </div>
  );
}

export default function AppReceipt({ a, toast, onMark }) {
  const [open, setOpen] = useState(false);
  const [r, setR] = useState(null);
  const [busy, setBusy] = useState(false);
  const [shotUrl, setShotUrl] = useState('');
  const key = encodeURIComponent(a.id);
  const toggle = async () => {
    if (open) { setOpen(false); return; }
    setOpen(true);
    if (r) return;
    setBusy(true);
    try { setR(await http(`${BASE}/${key}`)); } catch (x) { toast(x.message); setOpen(false); } finally { setBusy(false); }
  };
  const showShot = async () => {
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE}${BASE}/${key}/screenshot`, { credentials: 'include' });
      if (!res.ok) throw new Error('The screenshot couldn’t be opened. Try again in a minute.');
      setShotUrl(URL.createObjectURL(await res.blob()));
    } catch (x) { toast(x.message); } finally { setBusy(false); }
  };
  const deleteShot = async () => {
    setBusy(true);
    try { setR(await http(`${BASE}/${key}/screenshot`, { method: 'DELETE' })); setShotUrl(''); toast('Screenshot deleted'); } catch (x) { toast(x.message); } finally { setBusy(false); }
  };
  const mark = (status) => { onMark(status); setR((x) => (x ? { ...x, status } : x)); };
  return (
    <div className="stack g4">
      <button type="button" className="link-btn xs" style={{ textAlign: 'left' }} aria-expanded={open} onClick={toggle} data-testid="app-receipt">{open ? 'Hide the receipt' : 'Proof receipt'}</button>
      {open && (r ? <ReceiptView r={r} busy={busy} shotUrl={shotUrl} onShowShot={showShot} onDeleteShot={deleteShot} onMark={mark} /> : <span className="xs muted">Loading</span>)}
    </div>
  );
}
