// Integrations step E1 (/me/integrations): the Gmail + Google Calendar card, the Outlook mail + calendar card and the
// control centre. The API (GET /api/me/integrations) sends each card with a status; while Admin's switch for a
// provider is off the card is "Coming soon" (drawn by SoonCard in MeIntegrations.jsx). Each card here fetches on its
// own and tells the others when something changed (a window event with the new page), so the shared page file stays
// small. Mail is read-only and only job mail is kept; calendar events are added only when the person taps.
import { useEffect, useState } from 'react';
import { useToast } from '../../components/ui';
import { IcCalendar, IcDownload, IcLink, IcMail, IcTrash } from '../../components/icons';
import { API_BASE, http } from '../../services/http';
import { Chip, MeCard } from './kit';

const API = '/api/me/integrations';
const EVENT = 'nm7:integrations';
const KINDS = ['mail', 'calendar'];
const PROVIDER_NAME = { google: 'Google', microsoft: 'Microsoft' };
const CAL_NAME = { google: 'Google Calendar', microsoft: 'Outlook calendar' };
const fmtAt = (ms) => (ms ? new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : '');

/** Messages for ?error=... after coming back from Google or Microsoft. */
export const BACK_ERRORS = {
  cancelled: 'You did not finish connecting. Nothing was connected.',
  permission: 'The permission Nm7 needs was not ticked, so nothing was connected. Try again and keep it ticked.',
  wrong_person: 'Please sign in to Nm7 with the same account you started from, then try again.',
  bad_state: 'That link did not work. Please start again from this page.',
  expired_state: 'That took too long. Please start again.',
  token: 'Google or Microsoft did not finish the connection. Please try again.',
  not_available: 'This is coming soon.',
};

/** Tells the other cards on the page that the page changed. */
function share(page) {
  if (page?.cards && typeof window !== 'undefined') window.dispatchEvent(new CustomEvent(EVENT, { detail: page }));
}

/** A card's own copy of its data, kept in step with the other cards' changes. */
function useCard(initial) {
  const [c, setC] = useState(initial);
  useEffect(() => setC(initial), [initial]);
  useEffect(() => {
    const on = (e) => { const got = e.detail?.cards?.find((x) => x.key === initial.key); if (got) setC(got); };
    window.addEventListener(EVENT, on);
    return () => window.removeEventListener(EVENT, on);
  }, [initial.key]);
  return [c, setC];
}

function useAct(setC, key) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const act = async (path, opts, done) => {
    setBusy(true);
    try {
      const page = await http(path, opts);
      const got = page?.cards?.find((x) => x.key === key);
      if (got) setC(got);
      share(page);
      if (done) toast(typeof done === 'function' ? done(page) : done);
      return page;
    } catch (e) {
      toast(e.message || 'That did not work. Please try again.');
      return null;
    } finally { setBusy(false); }
  };
  return [busy, act, toast];
}

function query() {
  try { return new URLSearchParams(window.location.search); } catch { return new URLSearchParams(''); }
}

function ConnState({ conn }) {
  if (!conn?.connected) return <Chip tone="neutral">Not connected</Chip>;
  if (conn.status === 'expired') return <Chip tone="warn">Reconnect needed</Chip>;
  if (conn.status === 'error') return <Chip tone="warn">Last sync failed</Chip>;
  return <Chip tone="ok">Connected</Chip>;
}

/** One connection (mail or calendar) on a provider card: the consent tick and Connect, or the state and Disconnect. */
export function Connection({ provider, kind, name, conn, consent, keepDays, paused, busy, onConnect, onDisconnect, onSync }) {
  const [agree, setAgree] = useState(false);
  const [sure, setSure] = useState(false);
  const id = `int-${provider}-${kind}`;
  return (
    <div className="stack g8" style={{ borderTop: '1px solid var(--line)', paddingTop: 10 }} data-testid={id} data-connected={conn?.connected ? 'yes' : 'no'}>
      <span className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <strong className="small">{name}</strong>
        <ConnState conn={conn} />
        {kind === 'mail' && <span className="xs muted">Read-only. Job mail only.</span>}
      </span>
      {conn?.connected ? (
        <>
          <span className="xs muted">
            {conn.account ? `${conn.account} · ` : ''}
            {kind === 'mail' ? (conn.lastSyncAt ? `Last sync ${fmtAt(conn.lastSyncAt)}` : 'Not synced yet') : `Connected ${fmtAt(conn.connectedAt)}`}
            {kind === 'mail' && conn.lastSync ? ` · ${conn.lastSync.stored} job mails kept, ${conn.lastSync.skipped} other mails skipped` : ''}
          </span>
          <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
            {kind === 'mail' && !paused && conn.status !== 'expired' && <button type="button" className="btn btn-outline" disabled={busy} onClick={onSync} data-testid={`${id}-sync`}>Sync now</button>}
            {conn.status === 'expired' && !paused && <button type="button" className="btn btn-primary" disabled={busy} onClick={() => onConnect(true)} data-testid={`${id}-reconnect`}>Reconnect</button>}
            {sure ? (
              <>
                <span className="small">{kind === 'mail' ? `Disconnect ${name}? Its job mails on Nm7 are deleted now.` : `Disconnect ${name}? Events already added stay in your calendar.`}</span>
                <button type="button" className="btn btn-outline" disabled={busy} onClick={() => { setSure(false); onDisconnect(); }} data-testid={`${id}-off-yes`}>Yes, disconnect</button>
                <button type="button" className="link-btn small" onClick={() => setSure(false)}>Keep it</button>
              </>
            ) : <button type="button" className="link-btn small" onClick={() => setSure(true)} data-testid={`${id}-off`}>Disconnect</button>}
          </div>
        </>
      ) : paused ? null : (
        <>
          <label className="row g8" style={{ alignItems: 'flex-start' }}>
            <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} data-testid={`${id}-agree`} />
            <span className="xs">{consent?.text}</span>
          </label>
          <button type="button" className="btn btn-primary" style={{ alignSelf: 'flex-start' }} disabled={busy || !agree} onClick={() => onConnect(agree)} data-testid={`${id}-connect`}>
            Connect {name}
          </button>
          {kind === 'mail' && <span className="xs muted">Job mails are kept {keepDays || 180} days.</span>}
        </>
      )}
    </div>
  );
}

/** Gmail + Google Calendar, or Outlook mail + Outlook calendar. */
export function ProviderCard({ c: initial }) {
  const [c, setC] = useCard(initial);
  const [busy, act, toast] = useAct(setC, initial.key);
  const p = c.key;
  const q = query();
  const justConnected = (q.get('connected') || '').split('-')[0] === p;
  const connect = async (kind, consent) => {
    try {
      const r = await http(`${API}/oauth/${p}/${kind}/start`, { method: 'POST', body: { consent: !!consent } });
      if (r?.url) window.location.assign(r.url);
    } catch (e) { toast(e.message || 'That did not work. Please try again.'); }
  };
  const anyOn = KINDS.some((k) => c.connections?.[k]?.connected);
  return (
    <MeCard icon={p === 'google' ? <IcMail /> : <IcCalendar />} title={c.title} sub={c.line} testid={`int-card-${p}`} data-status={c.status}
      actions={<Chip tone={anyOn ? 'ok' : 'neutral'} testid={`int-${p}-state`}>{anyOn ? 'On' : 'Off'}</Chip>}>
      <div className="stack g8">
        {justConnected && <p className="small" style={{ margin: 0 }} data-testid={`int-${p}-connected`}>Connected. You can disconnect at any time.</p>}
        {c.paused && <p className="small" style={{ margin: 0 }} data-testid={`int-${p}-paused`}>This is paused for now. Nothing is read or added. You can still disconnect.</p>}
        {KINDS.map((k) => (
          <Connection key={k} provider={p} kind={k} name={c.names?.[k] || k} conn={c.connections?.[k]} consent={c.consents?.[k]} keepDays={c.keepDays}
            paused={c.paused} busy={busy} onConnect={(consent) => connect(k, consent)}
            onDisconnect={() => act(`${API}/connections/${p}/${k}`, { method: 'DELETE' }, `${c.names?.[k] || 'It'} is disconnected`)}
            onSync={() => act(`${API}/connections/${p}/mail/sync`, { method: 'POST' }, (page) => `Synced: ${page?.sync?.stored ?? 0} new job mails`)} />
        ))}
        {p === 'microsoft' && c.removeAccessLink && (
          <span className="xs muted">Microsoft has no way for Nm7 to cancel its own access. After you disconnect, you can also remove Nm7 from your Microsoft account: <a href={c.removeAccessLink} target="_blank" rel="noopener noreferrer">Microsoft account permissions</a></span>
        )}
      </div>
    </MeCard>
  );
}

const toLocal = (ms) => {
  if (!ms) return '';
  const d = new Date(ms);
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
};

/** One interview mail with "Add to calendar" for each connected calendar. The time is read from the mail when it
 *  says one; the person checks or picks it. Nothing is added until they tap. */
export function InterviewRow({ iv, calendars, busy, onAdd }) {
  const [when, setWhen] = useState(toLocal(iv.when));
  return (
    <li className="stack g4" style={{ borderTop: '1px solid var(--line)', paddingTop: 8 }} data-testid="int-interview">
      <strong className="small">{iv.company}: {iv.subject || 'Interview'}</strong>
      <span className="xs muted">Mail from {iv.from} · {fmtAt(iv.at)} · <a href={iv.prepLink}>Prepare for it</a></span>
      <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <label className="xs">Date and time <input className="input" type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} data-testid="int-interview-when" style={{ height: 34 }} /></label>
        {calendars.map((p) => (iv.added?.[p] ? (
          <span key={p} className="xs" data-testid={`int-interview-added-${p}`}>Added to {CAL_NAME[p]}{iv.added[p].link ? <> · <a href={iv.added[p].link} target="_blank" rel="noopener noreferrer">Open</a></> : null}</span>
        ) : (
          <button key={p} type="button" className="btn btn-outline" disabled={busy || !when} onClick={() => onAdd(p, when ? new Date(when).getTime() : null)} data-testid={`int-interview-add-${p}`}>Add to {CAL_NAME[p]}</button>
        )))}
      </div>
    </li>
  );
}

/** I12: what is connected, the last sync, the settings, interviews to add, "not selected" mails to confirm, the
 *  activity log as a file, one-tap disconnect, and "Delete all integration data". */
export function ControlCard({ c: initial }) {
  const [c, setC] = useCard(initial);
  const [busy, act] = useAct(setC, 'control');
  const [sure, setSure] = useState(false);
  const [typed, setTyped] = useState('');
  const err = query().get('error');
  const s = c.settings || {};
  const setSetting = (k, v) => act(`${API}/settings`, { method: 'PUT', body: { [k]: v } }, 'Saved');
  const addToCal = async (iv, provider, start) => {
    const r = await act(`${API}/interviews/${encodeURIComponent(iv.id)}/calendar`, { method: 'POST', body: { provider, start } }, `Added to ${CAL_NAME[provider]}`);
    if (r?.interviews) setC((x) => ({ ...x, interviews: r.interviews }));
  };
  const file = (fmt) => `${API_BASE}${API}/activity?format=${fmt}`;
  return (
    <MeCard icon={<IcLink />} title={c.title} sub={c.line} testid="int-card-control" data-status={c.status}>
      <div className="stack g12">
        {err && <p className="small" style={{ margin: 0 }} role="alert" data-testid="int-back-error">{BACK_ERRORS[err] || 'That did not work. Please try again.'}</p>}
        <div className="stack g4" data-testid="int-connected">
          <h3 className="small" style={{ margin: 0 }}>Connected now</h3>
          {(c.connected || []).length === 0 && !c.address?.on ? <span className="small muted">Nothing is connected.</span> : null}
          {c.address?.on && <span className="small">Nm7 application address: {c.address.address}</span>}
          {(c.connected || []).map((x) => (
            <span key={`${x.provider}-${x.kind}`} className="row g8 small" style={{ flexWrap: 'wrap', alignItems: 'center' }} data-testid={`int-connected-${x.provider}-${x.kind}`}>
              <span>{x.name}{x.account ? ` (${x.account})` : ''}</span>
              <ConnState conn={x} />
              {x.kind === 'mail' && <span className="xs muted">{x.lastSyncAt ? `Last sync ${fmtAt(x.lastSyncAt)}` : 'Not synced yet'}</span>}
              <button type="button" className="link-btn small" disabled={busy} onClick={() => act(`${API}/connections/${x.provider}/${x.kind}`, { method: 'DELETE' }, `${x.name} is disconnected`)} data-testid={`int-disconnect-${x.provider}-${x.kind}`}>Disconnect</button>
            </span>
          ))}
          {c.mails ? <span className="xs muted">{c.mails} job mails kept from your mailboxes.</span> : null}
        </div>
        <div className="stack g4" data-testid="int-settings">
          <label className="row g8 small"><input type="checkbox" checked={!!s.trackerSync} disabled={busy} onChange={(e) => setSetting('trackerSync', e.target.checked)} data-testid="int-tracker-sync" />Update my application tracker from job mails</label>
          <span className="xs muted">“Not selected” is never marked for you. You decide below.</span>
          <label className="row g8 small"><input type="checkbox" checked={!!s.calendarAuto} disabled={busy} onChange={(e) => setSetting('calendarAuto', e.target.checked)} data-testid="int-calendar-auto" />Add interviews to my calendar for me (only when the mail gives a clear date and time)</label>
        </div>
        {(c.suggestions || []).length > 0 && (
          <div className="stack g4" data-testid="int-suggestions">
            <h3 className="small" style={{ margin: 0 }}>Mails that say you were not selected</h3>
            {c.suggestions.map((x) => (
              <span key={x.key} className="row g8 small" style={{ flexWrap: 'wrap', alignItems: 'center' }} data-testid="int-suggestion">
                <span>{x.company}{x.role ? `, ${x.role}` : ''}: “{x.subject}”</span>
                <button type="button" className="btn btn-outline" disabled={busy} onClick={() => act(`${API}/tracker/${x.key}/not-selected`, { method: 'POST' }, 'Marked as not selected')} data-testid="int-suggestion-yes">Mark as not selected</button>
                <button type="button" className="link-btn small" disabled={busy} onClick={() => act(`${API}/tracker/${x.key}/dismiss`, { method: 'POST' })}>Not now</button>
              </span>
            ))}
          </div>
        )}
        {(c.interviews || []).length > 0 && (
          <div className="stack g4" data-testid="int-interviews">
            <h3 className="small" style={{ margin: 0 }}>Interviews from your mail</h3>
            {(c.calendars || []).length === 0 && <span className="xs muted">Connect Google Calendar or Outlook calendar to add these with one tap.</span>}
            <ul className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
              {c.interviews.map((iv) => <InterviewRow key={iv.id} iv={iv} calendars={c.calendars || []} busy={busy} onAdd={(p, start) => addToCal(iv, p, start)} />)}
            </ul>
          </div>
        )}
        <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }} data-testid="int-activity">
          <IcDownload aria-hidden="true" />
          <span className="small">Activity log:</span>
          <a className="small" href={file('csv')} download data-testid="int-activity-csv">Download CSV</a>
          <a className="small" href={file('json')} download data-testid="int-activity-json">Download JSON</a>
        </div>
        {sure ? (
          <div className="stack g8" data-testid="int-delete-all-confirm">
            <span className="small">This disconnects everything, cancels Nm7’s access, turns off your Nm7 address and deletes all integration data (job mails, calendar records, the activity log). Your tracker cards stay. Type DELETE to confirm.</span>
            <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
              <input className="input" value={typed} onChange={(e) => setTyped(e.target.value)} aria-label="Type DELETE to confirm" style={{ height: 36, width: 140 }} data-testid="int-delete-all-input" />
              <button type="button" className="btn btn-outline" disabled={busy || typed.trim().toUpperCase() !== 'DELETE'} onClick={async () => { const ok = await act(`${API}/delete-all`, { method: 'POST', body: { confirm: typed } }, 'All integration data is deleted'); if (ok) { setSure(false); setTyped(''); } }} data-testid="int-delete-all-yes">Delete all</button>
              <button type="button" className="link-btn small" onClick={() => { setSure(false); setTyped(''); }}>Cancel</button>
            </div>
          </div>
        ) : (
          <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={() => setSure(true)} data-testid="int-delete-all">
            <IcTrash aria-hidden="true" /> Delete all integration data
          </button>
        )}
      </div>
    </MeCard>
  );
}

export const E1_CARDS = { google: ProviderCard, microsoft: ProviderCard, control: ControlCard };
export const PROVIDERS = PROVIDER_NAME;
