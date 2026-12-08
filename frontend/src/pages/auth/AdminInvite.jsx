// Team and access (PR U2): /admin/invite#t=…, the emailed "Make team member" invite. Signed in to their own Nm7
// account, the person sets their own admin password, scans their authenticator app, saves recovery codes and confirms
// a code. Then they sign in at /admin/login (email + password + authenticator) like every admin. The server checks
// everything (backend/app/auth/admin_invite.py): one use, 48 hours, only for that account.
// The token travels after "#" (never sent to a server or kept in its logs); while the person signs in it waits in this
// tab's sessionStorage, and it is removed from the address bar and from storage once used.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Logo, ThemeToggle } from '../../components/Header';
import QrCode from '../../components/QrCode';
import { Spinner, useToast } from '../../components/ui';
import { passwordIssue, useAuth } from '../../lib/auth';
import { http } from '../../services/http';
import { IcCheck, IcKey, IcShield } from '../../components/icons';

export const INVITE_KEY = 'nm7_admin_invite';

/** The invite token from the address (#t=…), else the one this tab kept while the person signed in. */
export function inviteToken(hash = '', store = safeStore()) {
  const m = /[#&]t=([A-Za-z0-9_-]{20,200})/.exec(hash || '');
  if (m) { try { store?.setItem(INVITE_KEY, m[1]); } catch { /* storage off: the address still has it */ } return m[1]; }
  try { return store?.getItem(INVITE_KEY) || ''; } catch { return ''; }
}
export function forgetInvite(store = safeStore()) {
  try { store?.removeItem(INVITE_KEY); } catch { /* nothing kept */ }
}
function safeStore() {
  try { return window.sessionStorage; } catch { return null; }
}

export const api = {
  check: (token) => http('/api/auth/admin/invite/check', { method: 'POST', body: { token } }),
  start: (token, password, passwordConfirm) => http('/api/auth/admin/invite/start', { method: 'POST', body: { token, password, passwordConfirm } }),
  finish: (token, code) => http('/api/auth/admin/invite/finish', { method: 'POST', body: { token, code } }),
};

function Frame({ title, sub, children }) {
  return (
    <>
      <header className="site-header"><div className="bar"><Logo /><ThemeToggle /></div></header>
      <main className="container stack g20" style={{ maxWidth: 560, padding: '40px 16px 64px' }}>
        <div className="stack g4"><h1 className="display" style={{ fontSize: 32 }}>{title}</h1>{sub && <span className="muted">{sub}</span>}</div>
        {children}
      </main>
    </>
  );
}

export function AdminInvite({ calls = api, hash = typeof window !== 'undefined' ? window.location.hash : '' }) {
  const { user } = useAuth();
  const toast = useToast();
  const [token] = useState(() => inviteToken(hash));
  const [info, setInfo] = useState(null); // the check: role, until when, signedInAsInvitee
  const [err, setErr] = useState('');
  const [f, setF] = useState({ password: '', confirm: '' });
  const [setup, setSetup] = useState(null); // { otpauthUri, secret, recoveryCodes }
  const [saved, setSaved] = useState(false);
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);

  useEffect(() => {
    if (typeof window !== 'undefined' && window.location.hash) window.history.replaceState(null, '', window.location.pathname); // the token leaves the address bar
    if (!token) return;
    calls.check(token).then(setInfo, (x) => setErr(x?.message || 'This invite link isn’t valid.'));
  }, [token, user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const run = async (fn) => {
    if (busy) return;
    setBusy(true); setErr('');
    try { await fn(); } catch (x) { setErr(x?.message || 'That didn’t work. Please try again.'); } finally { setBusy(false); }
  };

  if (!token) return <Frame title="Admin invite" sub="This link is incomplete. Open the whole link from the email, or ask the Owner for a new invite." />;
  if (done) {
    return (
      <Frame title="Your admin sign-in is ready" sub={`Sign in with ${done.email}, your new admin password and the code from your authenticator app.`}>
        <div className="ad-auth" data-testid="invite-done">
          <span className="ad-auth-top"><span className="ad-auth-ic"><IcCheck size={22} /></span><span className="ad-auth-kicker">DONE</span></span>
          <span className="small">Your Nm7 account stays as it is. The admin sign-in is separate: it always asks for the password you just set and an authenticator code.</span>
          <Link to="/admin/login" className="btn btn-signal btn-lg">Go to admin sign in</Link>
        </div>
      </Frame>
    );
  }
  if (err && !info) return <Frame title="Admin invite" sub={err} />;
  if (!info) return <Frame title="Admin invite"><div className="row g12 muted" role="status"><Spinner /> Checking the invite…</div></Frame>;
  if (!info.signedInAsInvitee) {
    return (
      <Frame title="Sign in first" sub={`You were invited to the Nm7 team as ${info.roleLabel}. Sign in to your own Nm7 account (the one the invite was sent to), then come back to this page.`}>
        <div className="row g8" data-testid="invite-sign-in">
          <Link to={`/login?next=${encodeURIComponent('/admin/invite')}`} className="btn btn-signal">Sign in</Link>
          {user && <span className="small muted">You’re signed in as {user.name}, which isn’t the invited account.</span>}
        </div>
      </Frame>
    );
  }
  const pwIssue = f.password && passwordIssue(f.password);
  const ready = f.password && !passwordIssue(f.password) && f.confirm === f.password;
  if (!setup) {
    return (
      <Frame title="Set up your admin sign-in" sub={`${info.name}, you were added to the Nm7 team as ${info.roleLabel}${info.accessUntil ? `, until ${info.accessUntil}` : ''}.`}>
        <form className="ad-auth" noValidate data-testid="invite-password" onSubmit={(e) => { e.preventDefault(); if (ready) run(async () => setSetup(await calls.start(token, f.password, f.confirm))); }}>
          <span className="ad-auth-top"><span className="ad-auth-ic"><IcKey size={22} /></span><span className="ad-auth-kicker">STEP 1 OF 2 · ADMIN PASSWORD</span></span>
          <p className="ad-auth-help">Choose a new password for admin only, different from your Nm7 account password. Nobody else will see it.</p>
          <div className="field"><label className="label" htmlFor="ai-p">Admin password</label>
            <input id="ai-p" type="password" autoComplete="new-password" className="input" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} />
            <span className={pwIssue ? 'error' : 'help'}>{pwIssue || '8+ characters, with letters and a number'}</span></div>
          <div className="field"><label className="label" htmlFor="ai-p2">Re-type the password</label>
            <input id="ai-p2" type="password" autoComplete="new-password" className="input" value={f.confirm} onChange={(e) => setF({ ...f, confirm: e.target.value })} />
            {f.confirm && f.confirm !== f.password && <span className="error">Passwords don’t match</span>}</div>
          {err && <p role="alert" className="error" style={{ margin: 0 }}>{err}</p>}
          <button type="submit" className="btn btn-signal btn-lg" disabled={busy || !ready}>{busy && <Spinner />}Continue</button>
        </form>
      </Frame>
    );
  }
  const copyCodes = async () => { try { await navigator.clipboard.writeText(setup.recoveryCodes.join('\n')); toast('Recovery codes copied'); } catch { /* ignore */ } };
  return (
    <Frame title="Set up two-step login" sub="Nothing is saved until you confirm a code from the app.">
      <div className="ad-auth">
        <span className="ad-auth-top"><span className="ad-auth-ic"><IcShield size={22} /></span><span className="ad-auth-kicker">STEP 2 OF 2 · AUTHENTICATOR</span></span>
        <div className="ad-auth-qr">
          <QrCode text={setup.otpauthUri} />
          <span className="stack g8 small" style={{ flex: '1 1 220px' }}>
            <span>Open Google Authenticator, Microsoft Authenticator or Authy and scan this code.</span>
            <span className="muted">Can’t scan? Add the key by hand:</span>
            <code className="ad-auth-secret">{setup.secret}</code>
          </span>
        </div>
        <span className="small">Recovery codes: each works once if you lose your phone. They are shown only now.</span>
        <ol className="mono small ad-auth-codes">{setup.recoveryCodes.map((c) => <li key={c}>{c}</li>)}</ol>
        <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={copyCodes}>Copy codes</button>
        <label className="ad-auth-trust"><input type="checkbox" checked={saved} onChange={(e) => setSaved(e.target.checked)} />I saved them somewhere safe</label>
      </div>
      <form className="ad-auth" noValidate data-testid="invite-code" onSubmit={(e) => { e.preventDefault(); run(async () => { const r = await calls.finish(token, code); forgetInvite(); setDone(r); }); }}>
        <div className="field"><label className="label" htmlFor="ai-c">6-digit code from the app</label>
          <input id="ai-c" className="input mono" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} /></div>
        {err && <p role="alert" className="error" style={{ margin: 0 }}>{err}</p>}
        <button type="submit" className="btn btn-signal btn-lg" disabled={busy || !saved || code.length !== 6}>{busy && <Spinner />}Finish</button>
      </form>
    </Frame>
  );
}

export default AdminInvite;
