// Shared pieces of /college/login and /college/signup (PR CL): the slim top bar ("Student? Sign in here"), a labelled
// field, one-request-at-a-time, the 6-digit email code step (the existing sign-up code: POST /api/auth/verify-email
// and /resend, 10 minutes, one send a minute) and "Continue with Google" (the same component as /login; it renders
// nothing while the server has no Google client ID).
import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Logo } from '../../components/Header';
import { Spinner } from '../../components/ui';
import { DEMO_CODE, resendCode, verifyEmail } from '../../lib/auth';

export function CollegeTop() {
  return (
    <header className="site-header cl-top" lang="en">
      <div className="bar">
        <Logo />
        <Link to="/login" className="cl-student" data-testid="student-signin">Student? <span>Sign in here</span></Link>
      </div>
    </header>
  );
}

export function Field({ id, label, error, hint, as = 'input', children, ...p }) {
  const Tag = as;
  const msg = error || hint;
  return (
    <div className="field">
      <label htmlFor={id} className="label">{label}</label>
      <Tag id={id} className="input cl-input" aria-invalid={error ? 'true' : undefined} aria-describedby={msg ? `${id}-m` : undefined} {...p}>{children}</Tag>
      {msg && <span id={`${id}-m`} className={error ? 'error' : 'help'}>{msg}</span>}
    </div>
  );
}

/** Runs one request at a time: a second click while it runs does nothing (no double sign-ups). */
export function useRun() {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const flight = useRef(false);
  const run = async (fn) => {
    if (flight.current) return;
    flight.current = true; setBusy(true); setErr('');
    try { await fn(); } catch (x) { setErr(x?.message || 'Something went wrong. Please try again.'); } finally { flight.current = false; setBusy(false); }
  };
  return { busy, err, setErr, run };
}

function useCountdown(start = 60) {
  const [left, setLeft] = useState(start);
  useEffect(() => { if (left <= 0) return undefined; const t = setTimeout(() => setLeft((n) => n - 1), 1000); return () => clearTimeout(t); }, [left]);
  return [left, () => setLeft(start)];
}

/** The 6-digit code emailed to `email`. onDone(user) once confirmed (the person is then signed in). */
export function CodeStep({ email, onDone, onBack, children, intro }) {
  const [code, setCode] = useState('');
  const [info, setInfo] = useState('');
  const { busy, err, run } = useRun();
  const [left, restart] = useCountdown();
  return (
    <form className="stack g16" noValidate onSubmit={(e) => { e.preventDefault(); run(async () => onDone(await verifyEmail(email, code))); }}>
      <p className="small muted cl-p">{intro || <>We sent a 6-digit code to <strong>{email}</strong>. It works for 10 minutes. Check your spam folder too.</>}</p>
      <Field id="cl-code" label="6-digit code" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code}
        onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} style={{ letterSpacing: '0.3em', fontFamily: 'var(--font-mono)' }} />
      {err && <p role="alert" className="error cl-p">{err}</p>}
      {info && <p role="status" className="help cl-p">{info}</p>}
      <button type="submit" className="btn btn-ink btn-lg" disabled={busy || code.length !== 6}>{busy && <Spinner />}Confirm email</button>
      <span className="row g12 small" style={{ flexWrap: 'wrap' }}>
        <button type="button" className="link-btn small" disabled={busy || left > 0}
          onClick={() => run(async () => { setInfo(''); await resendCode(email); restart(); setInfo('A new code is on its way. Check your spam folder too.'); })}>
          {left > 0 ? `Send the code again in ${left} s` : 'Send the code again'}
        </button>
        {onBack && <button type="button" className="link-btn small" onClick={onBack}>Use a different email</button>}
      </span>
      {children}
      {DEMO_CODE && <p className="xs muted cl-p">Preview only: the code is <code>{DEMO_CODE}</code>.</p>}
    </form>
  );
}

const GoogleButtonLazy = lazy(() => import('../../components/GoogleButton'));
export function Google(props) {
  return <Suspense fallback={null}><GoogleButtonLazy {...props} /></Suspense>;
}
