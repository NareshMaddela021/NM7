// Integrations step B: the "Saved password" card (one password for company job sites, kept locked) and the "Chrome
// helper" card (is the Nm7 Apply helper connected, and which version). Each card does its own calls and hands the
// page's new card list back through onCards. The saved password is never part of the page's data: it is fetched only
// after "Confirm it is you" (POST .../unlock, then .../reveal), shown for one minute, and never kept in the browser.
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../components/ui';
import { IcKey, IcSwap } from '../../components/icons';
import { http } from '../../services/http';
import { Chip, MeCard } from './kit';

const API = '/api/me/integrations/site-password';
const SHOW_FOR_MS = 60_000;
const fmtDay = (ms) => (ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '');

export const NOT_THAT = 'This is not your Naukri, LinkedIn or email password. Use it only on company job sites, with your Nm7 application address.';

/** Off: what it is, the consent tick, and "make one for me" or "I will set my own". */
function SaveForm({ c, busy, run, replacing, onDone }) {
  const [agree, setAgree] = useState(false);
  const [mode, setMode] = useState('generate');
  const [pw, setPw] = useState('');
  const [again, setAgain] = useState('');
  const needConsent = !replacing;
  const save = async () => {
    const ok = await run(API, { method: 'POST', body: { consent: needConsent ? agree : true, mode, password: mode === 'set' ? pw : '', passwordConfirm: mode === 'set' ? again : '' } },
      mode === 'set' ? 'Your password is saved' : 'A strong password is saved');
    if (ok) { setPw(''); setAgain(''); if (onDone) onDone(); }
  };
  return (
    <div className="stack g8" data-testid="int-sp-form">
      <div className="row g12" style={{ flexWrap: 'wrap' }} role="radiogroup" aria-label="How to make it">
        <label className="row g8 small"><input type="radio" name="sp-mode" checked={mode === 'generate'} onChange={() => setMode('generate')} data-testid="int-sp-mode-generate" />Make a strong one for me</label>
        <label className="row g8 small"><input type="radio" name="sp-mode" checked={mode === 'set'} onChange={() => setMode('set')} data-testid="int-sp-mode-set" />I will set my own</label>
      </div>
      {mode === 'set' && (
        <div className="stack g8">
          <label className="stack g4 small">New password for company job sites
            <input type="password" autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} minLength={c.minLength || 10} maxLength={64} data-testid="int-sp-new" />
          </label>
          <label className="stack g4 small">Type it again
            <input type="password" autoComplete="new-password" value={again} onChange={(e) => setAgain(e.target.value)} maxLength={64} data-testid="int-sp-again" />
          </label>
          <span className="xs muted">At least {c.minLength || 10} characters, with letters and a number. Not your Nm7 password.</span>
        </div>
      )}
      {needConsent && (
        <label className="row g8" style={{ alignItems: 'flex-start' }}>
          <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} data-testid="int-sp-agree" />
          <span className="xs">{c.consent?.text}</span>
        </label>
      )}
      <button type="button" className="btn btn-primary" style={{ alignSelf: 'flex-start' }} disabled={busy || (needConsent && !agree) || (mode === 'set' && (!pw || !again))} onClick={save} data-testid="int-sp-save">
        {replacing ? 'Save the new password' : 'Save password'}
      </button>
    </div>
  );
}

/** "Confirm it is you": the Nm7 password (and the authenticator code), or a code sent to the email. */
function UnlockForm({ c, busy, setBusy, onUnlocked }) {
  const toast = useToast();
  const [pw, setPw] = useState('');
  const [totp, setTotp] = useState('');
  const [code, setCode] = useState('');
  const [sent, setSent] = useState(false);
  const byEmail = c.reauth === 'email';
  const call = async (path, body) => {
    setBusy(true);
    try { return await http(`${API}/${path}`, { method: 'POST', body }); } catch (e) { toast(e.message || 'That did not work. Please try again.'); return null; } finally { setBusy(false); }
  };
  const unlock = async () => {
    const r = await call('unlock', byEmail ? { code } : { password: pw, totp });
    setPw(''); setTotp(''); setCode('');
    if (r) onUnlocked(r.unlockedUntil);
  };
  return (
    <div className="stack g8" data-testid="int-sp-unlock">
      <span className="small">Confirm it is you to see it, or to let the Chrome helper fill it. It stays unlocked for {c.unlockMinutes || 5} minutes.</span>
      {byEmail ? (
        sent ? (
          <label className="stack g4 small">The 6-digit code we sent to {c.email || 'your email'}
            <input inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} data-testid="int-sp-code" />
          </label>
        ) : (
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} disabled={busy || !c.emailConfirmed} onClick={async () => { if (await call('code')) setSent(true); }} data-testid="int-sp-send-code">Email me a code</button>
        )
      ) : (
        <>
          <label className="stack g4 small">Your Nm7 password
            <input type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} data-testid="int-sp-nm7-password" />
          </label>
          {c.reauth === 'password_totp' && (
            <label className="stack g4 small">Code from your authenticator app
              <input inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={totp} onChange={(e) => setTotp(e.target.value)} data-testid="int-sp-totp" />
            </label>
          )}
        </>
      )}
      {(!byEmail || sent) && (
        <button type="button" className="btn btn-primary" style={{ alignSelf: 'flex-start' }} disabled={busy || (byEmail ? code.length !== 6 : !pw)} onClick={unlock} data-testid="int-sp-unlock-go">
          Unlock for {c.unlockMinutes || 5} minutes
        </button>
      )}
    </div>
  );
}

function Sites({ sites, busy, run }) {
  const [host, setHost] = useState('');
  return (
    <div className="stack g8" data-testid="int-sp-sites">
      <strong className="small">Sites where you used it</strong>
      {sites?.length ? (
        <ul className="stack g4" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
          {sites.map((s) => (
            <li key={s.host} className="row g8 small" style={{ alignItems: 'center', flexWrap: 'wrap' }} data-testid="int-sp-site">
              <code>{s.host}</code>
              <span className="xs muted">{s.via === 'helper' ? 'filled by the helper' : 'added by you'} · {fmtDay(s.at)}</span>
              <button type="button" className="link-btn xs" disabled={busy} onClick={() => run(`${API}/sites/${encodeURIComponent(s.host)}`, { method: 'DELETE' })}>Remove</button>
            </li>
          ))}
        </ul>
      ) : <span className="xs muted" data-testid="int-sp-sites-empty">None yet. The Chrome helper adds a site when it fills the password there, or add one yourself.</span>}
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <input aria-label="Site address" placeholder="company.wd3.myworkdayjobs.com" value={host} onChange={(e) => setHost(e.target.value)} maxLength={253} data-testid="int-sp-site-input" />
        <button type="button" className="btn btn-outline" disabled={busy || !host.trim()} onClick={async () => { if (await run(`${API}/sites`, { method: 'POST', body: { host } })) setHost(''); }} data-testid="int-sp-site-add">Add</button>
      </div>
    </div>
  );
}

/** Card 2: the saved password for company job sites. */
export function SitePasswordCard({ c, onCards }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [until, setUntil] = useState(c.unlockedUntil || null);
  const [shown, setShown] = useState('');
  const [replace, setReplace] = useState(false);
  const [sure, setSure] = useState('');
  const timer = useRef(null);
  useEffect(() => { setUntil(c.unlockedUntil || null); }, [c.unlockedUntil]);
  useEffect(() => () => clearTimeout(timer.current), []);
  const open = !!until && until > Date.now();
  const run = async (path, opts, done) => {
    setBusy(true);
    try { const d = await http(path, opts); if (d?.cards) onCards(d.cards); if (done) toast(done); return true; } catch (e) { toast(e.message || 'That did not work. Please try again.'); return false; } finally { setBusy(false); }
  };
  const hide = () => { clearTimeout(timer.current); setShown(''); };
  const reveal = async () => {
    setBusy(true);
    try {
      const r = await http(`${API}/reveal`, { method: 'POST' });
      setShown(r.password);
      clearTimeout(timer.current);
      timer.current = setTimeout(() => setShown(''), SHOW_FOR_MS);
    } catch (e) { if (e.code === 'reauth_needed') setUntil(null); toast(e.message || 'That did not work. Please try again.'); } finally { setBusy(false); }
  };
  const copy = async () => { try { await navigator.clipboard.writeText(shown); toast('Password copied'); } catch { toast('Select it and copy it yourself.'); } };
  const saved = c.status === 'on';
  return (
    <MeCard icon={<IcKey />} title={c.title} sub={c.line} testid="int-card-site_password" data-status={c.status}
      actions={<Chip tone={saved ? 'ok' : 'neutral'} testid="int-sp-state">{saved ? 'Saved' : 'Off'}</Chip>}>
      <div className="stack g12">
        <p className="small" style={{ margin: 0 }} data-testid="int-sp-not-that"><strong>{NOT_THAT}</strong></p>
        {!saved ? <SaveForm c={c} busy={busy} run={run} /> : (
          <>
            <span className="small" data-testid="int-sp-saved">{c.source === 'you' ? 'Set by you' : 'Made by Nm7'} on {fmtDay(c.updatedAt)}. Kept locked: only you can see it.</span>
            {shown ? (
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <code className="small" style={{ wordBreak: 'break-all' }} data-testid="int-sp-shown">{shown}</code>
                <button type="button" className="btn btn-outline" onClick={copy} data-testid="int-sp-copy">Copy</button>
                <button type="button" className="link-btn small" onClick={hide} data-testid="int-sp-hide">Hide</button>
              </div>
            ) : open ? (
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="small" data-testid="int-sp-open">Unlocked until {new Date(until).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })}. The Chrome helper can fill it now.</span>
                <button type="button" className="btn btn-outline" disabled={busy} onClick={reveal} data-testid="int-sp-reveal">Show password</button>
                <button type="button" className="link-btn small" disabled={busy} onClick={async () => { hide(); setUntil(null); await run(`${API}/lock`, { method: 'POST' }, 'Locked'); }} data-testid="int-sp-lock">Lock now</button>
              </div>
            ) : <UnlockForm c={c} busy={busy} setBusy={setBusy} onUnlocked={setUntil} />}
            <Sites sites={c.sites} busy={busy} run={run} />
            {replace ? (
              <div className="stack g8">
                <span className="small">Your old password stops being kept here. Change it on each site where you used it.</span>
                <SaveForm c={c} busy={busy} run={run} replacing onDone={() => { hide(); setReplace(false); }} />
                <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={() => setReplace(false)}>Cancel</button>
              </div>
            ) : sure === 'delete' ? (
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="small">Delete it now? Nm7 forgets it and the sites list at once.</span>
                <button type="button" className="btn btn-outline" disabled={busy} onClick={async () => { hide(); setSure(''); await run(API, { method: 'DELETE' }, 'Your saved password is deleted'); }} data-testid="int-sp-delete-yes">Yes, delete</button>
                <button type="button" className="link-btn small" onClick={() => setSure('')}>Keep it</button>
              </div>
            ) : (
              <div className="row g12" style={{ flexWrap: 'wrap' }}>
                <button type="button" className="link-btn small" onClick={() => setReplace(true)} data-testid="int-sp-replace">Make a new one or set my own</button>
                <button type="button" className="link-btn small" onClick={() => setSure('delete')} data-testid="int-sp-delete">Delete</button>
              </div>
            )}
          </>
        )}
      </div>
    </MeCard>
  );
}

/** "1.2.0" vs "1.10.0", by number. */
export function olderThan(v, latest) {
  const a = String(v || '').split('.').map((x) => Number(x) || 0);
  const b = String(latest || '').split('.').map((x) => Number(x) || 0);
  for (let i = 0; i < Math.max(a.length, b.length); i += 1) if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) < (b[i] || 0);
  return false;
}

/** Card 3: the Chrome helper. Connected browsers and their helper version (from pairing), or "Get the helper". */
export function ChromeHelperCard({ c }) {
  const on = c.status === 'on';
  const old = (c.devices || []).some((d) => d.version && olderThan(d.version, c.latest));
  const get = c.storeUrl
    ? <a className="btn btn-primary" href={c.storeUrl} target="_blank" rel="noopener noreferrer" data-testid="int-helper-get">Get the helper</a>
    : <Link className="btn btn-primary" to={c.pairPath || '/me/auto-apply/v2?tab=ready'} data-testid="int-helper-get">Get the helper</Link>;
  return (
    <MeCard icon={<IcSwap />} title={c.title} sub={c.line} testid="int-card-chrome_helper" data-status={c.status}
      actions={<Chip tone={on ? 'ok' : 'neutral'} testid="int-helper-state">{on ? 'Connected' : 'Not connected'}</Chip>}>
      {on ? (
        <div className="stack g8">
          <ul className="stack g4" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {c.devices.map((d, i) => (
              <li key={i} className="small" data-testid="int-helper-device">{d.device} · {d.version ? `version ${d.version}` : 'version not known yet'}{d.lastUsed ? ` · last used ${fmtDay(d.lastUsed)}` : ''}</li>
            ))}
          </ul>
          {old && <span className="small" data-testid="int-helper-old">Version {c.latest} can fill your saved password on company sign-up pages. Chrome updates the helper by itself; after that, sign this browser out in the helper and connect it again.</span>}
          <Link className="small" to={c.pairPath || '/me/auto-apply/v2?tab=ready'}>Manage connected browsers</Link>
        </div>
      ) : (
        <div className="stack g8">
          <span className="small">The helper fills company forms and sign-up pages on your screen. You check everything and press the button yourself.</span>
          {c.canPair ? get : <span className="small muted" data-testid="int-helper-needs-v2">The helper works with Auto Apply 2.0.</span>}
        </div>
      )}
    </MeCard>
  );
}
