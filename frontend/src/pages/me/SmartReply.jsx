// Integrations, step E2 (I9): "Draft a reply" for a company's mail in the Replies inbox, and its card on
// /me/integrations. Nm7 writes a short draft from the person's resume and what they type; they edit it and tap Send.
// Only that tap sends it: from their Nm7 application address, to the address that wrote, as a reply to that mail.
// There is no auto-send setting. Dates, times and salary come only from what the person types.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcMessage } from '../../components/icons';
import { http } from '../../services/http';
import { Chip, MeCard } from './kit';

const API = '/api/me/integrations/smart-reply';

/** The smart-reply state for the Replies view (null while loading, or when it isn't there). */
export function useSmartReply() {
  const [s, setS] = useState(null);
  useEffect(() => { http(API).then(setS, () => setS(null)); }, []);
  return [s, setS];
}

/** Can this inbox row get a "Draft a reply"? Only email replies (a company wrote first), while the feature is on. */
export const canDraft = (smart, e) => !!smart && smart.status !== 'soon' && e?.source === 'email';

/** The draft box under one email reply. */
export function SmartReplyBox({ e, smart, onSmart, initial = null }) {
  const [open, setOpen] = useState(!!initial);
  const [notes, setNotes] = useState('');
  const [agree, setAgree] = useState(false);
  const [draft, setDraft] = useState(initial);
  const [body, setBody] = useState(initial?.body || '');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [sent, setSent] = useState(null);
  if (!canDraft(smart, e)) return null;
  if (sent || e.answered) {
    return <p className="xs muted" style={{ margin: 0 }} data-testid="sr-sent">{sent ? `Your reply was sent to ${sent.to}.` : 'You answered this mail from Nm7.'}</p>;
  }
  const run = async (fn) => {
    setBusy(true); setError('');
    try { await fn(); } catch (x) { setError(x?.message || 'That did not work. Please try again.'); } finally { setBusy(false); }
  };
  const make = () => run(async () => {
    const d = (await http(`${API}/${encodeURIComponent(e.id)}/draft`, { method: 'POST', body: { notes, consent: agree } })).draft;
    setDraft(d); setBody(d.body);
    if (!smart.hasConsent) onSmart?.({ ...smart, hasConsent: true, status: 'on' });
  });
  const send = () => run(async () => {
    const r = (await http(`${API}/drafts/${encodeURIComponent(draft.id)}/send`, { method: 'POST', body: { body } })).sent;
    setSent(r);
    onSmart?.({ ...smart, sentToday: r.sentToday });
  });
  const discard = () => run(async () => { await http(`${API}/drafts/${encodeURIComponent(draft.id)}`, { method: 'DELETE' }); setDraft(null); setBody(''); setOpen(false); });
  if (!open) {
    return <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={() => setOpen(true)} data-testid="sr-open">Draft a reply</button>;
  }
  return (
    <div className="stack g8" data-testid="sr-box" style={{ borderTop: '1px solid var(--line)', paddingTop: 8 }}>
      {!draft ? (
        <>
          <label className="stack g4">
            <span className="small">What do you want to say? (optional)</span>
            <textarea className="input" rows={2} maxLength={600} value={notes} onChange={(x) => setNotes(x.target.value)} placeholder="For example: I am free on Monday after 2 PM." data-testid="sr-notes" />
            <span className="xs muted">Only what you type here can add a date, a time or a salary. Nm7 never agrees to one for you.</span>
          </label>
          {!smart.hasConsent && (
            <label className="row g8" style={{ alignItems: 'flex-start' }}>
              <input type="checkbox" checked={agree} onChange={(x) => setAgree(x.target.checked)} data-testid="sr-agree" />
              <span className="xs">{smart.consent?.text}</span>
            </label>
          )}
          <div className="row g8" style={{ flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-primary btn-sm" disabled={busy || (!smart.hasConsent && !agree)} onClick={make} data-testid="sr-make">Make a draft</button>
            <button type="button" className="link-btn small" onClick={() => setOpen(false)}>Cancel</button>
          </div>
        </>
      ) : (
        <>
          <span className="xs muted aa2-wrap" data-testid="sr-to">To {draft.toName ? `${draft.toName} ` : ''}&lt;{draft.to}&gt; · {draft.subject}</span>
          {draft.note && <span className="xs aa2-wrap" data-testid="sr-note">{draft.note}</span>}
          <label className="stack g4">
            <span className="small">Your reply (change anything you like)</span>
            <textarea className="input" rows={8} maxLength={4000} value={body} onChange={(x) => setBody(x.target.value)} data-testid="sr-body" />
          </label>
          <span className="xs muted">Nothing is sent until you tap Send. It goes from your Nm7 address to {draft.to} only. {smart.perDay ? `You can send ${smart.perDay} replies a day.` : ''}</span>
          <div className="row g8" style={{ flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-primary btn-sm" disabled={busy || body.trim().length < 2} onClick={send} data-testid="sr-send">Send</button>
            <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={discard} data-testid="sr-discard">Throw away</button>
          </div>
        </>
      )}
      {error && <span className="small" role="alert" style={{ color: 'var(--danger)' }} data-testid="sr-error">{error}</span>}
    </div>
  );
}

/** The card on /me/integrations: what it does, today's count, and turning it off (drafts and records deleted). */
export function SmartReplyCard({ c, onChanged }) {
  const [sure, setSure] = useState(false);
  const [busy, setBusy] = useState(false);
  const [state, setState] = useState(c);
  const on = state.status === 'on';
  const off = async () => {
    setBusy(true);
    try { setState({ ...state, ...(await http(API, { method: 'DELETE' })) }); onChanged?.(); } catch { /* the card stays as it was */ } finally { setBusy(false); setSure(false); }
  };
  return (
    <MeCard icon={<IcMessage />} title={c.title} sub={c.line} testid="int-card-smart_reply" data-status={state.status}
      actions={<Chip tone={on ? 'ok' : 'neutral'} testid="sr-state">{on ? 'On' : 'Off'}</Chip>}>
      <div className="stack g8">
        <p className="small" style={{ margin: 0 }}>Open a company’s mail in your <Link to="/me/auto-apply/v2?tab=replies" data-testid="sr-replies-link">Replies</Link> and tap Draft a reply. You check it and tap Send. Nm7 never sends anything by itself and never writes to a company that didn’t write to you first.</p>
        {on ? (
          <>
            <span className="xs muted" data-testid="sr-count">Sent today: {state.sentToday} of {state.perDay}. Drafts and sent replies are kept {state.keepDays || 180} days.</span>
            {sure ? (
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="small">Your drafts and the record of sent replies are deleted now.</span>
                <button type="button" className="btn btn-outline" disabled={busy} onClick={off} data-testid="sr-off-yes">Yes, turn off</button>
                <button type="button" className="link-btn small" onClick={() => setSure(false)}>Keep it on</button>
              </div>
            ) : <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={() => setSure(true)} data-testid="sr-off">Turn off</button>}
          </>
        ) : <span className="xs muted" data-testid="sr-first">The first time, you tick a box to agree.</span>}
      </div>
    </MeCard>
  );
}
