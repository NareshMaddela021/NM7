// /college/login (PR CL): the placement office's sign-in. The same accounts and sign-in as /login (POST
// /api/auth/login; admins still use /admin/login with two-step login), then straight to the college: one college ->
// /org/<id>/dashboard; several -> a one-time picker, remembered on this device per account; none -> "This account is
// not part of a college yet". The colleges come from GET /api/me/orgs (only the signed-in person's own).
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import SiteFooter from '../../components/SiteFooter';
import { Spinner } from '../../components/ui';
import { IcChart, IcClock, IcFile, IcUsers } from '../../components/icons';
import { LIVE, EMAIL_RE, signIn, signOut, useAuth } from '../../lib/auth';
import { collegeDestination, rememberOrg, STAFF_ROLES, orgPath } from '../../lib/collegeAuth';
import { usePageMeta } from '../../lib/meta';
import { http } from '../../services/http';
import { CodeStep, CollegeTop, Field, Google, useRun } from './parts';
import '../../styles/college-auth.css';

const FEATURES = [
  [IcChart, 'Readiness dashboard', 'Aptitude, coding, SQL, resume and interview scores for every student who shares with you.'],
  [IcClock, 'Test hall', 'Timed placement tests from Nm7’s practice banks, with tab-switch flags for a person to review.'],
  [IcUsers, 'Hiring drives', 'Invite companies, share the students who opt in, and track rounds and offers.'],
  [IcFile, 'Reports', 'Readiness reports as PDF and CSV, with NAAC / NIRF-style counts.'],
];
const ROLE_HINTS = [['Owner', 'whole college'], ['Coordinator', 'own departments'], ['Viewer', 'view and print']];

/** The dark panel beside the sign-in card (also used by /college/signup). */
export function CollegePanel({ title = 'Your placement office, in one place', children }) {
  return (
    <section className="cl-panel" aria-labelledby="cl-panel-h">
      <span className="cl-kicker">Nm7 for colleges</span>
      <h2 id="cl-panel-h" className="cl-panel-h">{title}</h2>
      {children || (
        <ul className="cl-feats">
          {FEATURES.map(([Ic, name, text]) => (
            <li key={name}><span className="cl-feat-ic" aria-hidden="true"><Ic size={18} /></span><span><strong>{name}</strong><span>{text}</span></span></li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** Several colleges: choose one; the choice is remembered on this device for this account. */
function Picker({ orgs, user, onPick }) {
  return (
    <div className="stack g12" data-testid="college-picker">
      <p className="small muted cl-p">You help run more than one college. Choose one. We’ll remember it on this device.</p>
      <ul className="cl-picks">
        {orgs.map((o) => (
          <li key={o.orgId}>
            <button type="button" className="cl-pick" onClick={() => { rememberOrg(user.id, o.orgId); onPick(orgPath(o)); }}>
              <span className="cl-pick-av" aria-hidden="true">{(o.orgName || '?').trim().charAt(0).toUpperCase()}</span>
              <span className="cl-pick-name">{o.orgName}</span>
              <span className="mchip mchip-neutral">{STAFF_ROLES[o.role]}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function NoCollege({ user, onSignOut }) {
  return (
    <div className="stack g12" data-testid="no-college">
      <p className="cl-none-h" role="status">This account is not part of a college yet</p>
      <p className="small muted cl-p">You’re signed in as {user.email}. Start your college for free, or ask your college’s Owner to invite you: the invite comes by email with a link to join.</p>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <Link to="/college/signup" className="btn btn-ink">Start free for your college</Link>
        <Link to="/login" className="btn btn-outline">Student sign in</Link>
      </div>
      <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={onSignOut}>Sign out and use another account</button>
    </div>
  );
}

export default function CollegeLogin() {
  usePageMeta({ title: 'College sign in', description: 'Sign in to your college’s Nm7 placement dashboard.', noindex: true });
  const nav = useNavigate();
  const { user, ready } = useAuth();
  const [view, setView] = useState({ kind: 'form' }); // form | checking | pick {orgs} | none | verify {email}
  const [f, setF] = useState({ email: '', password: '' });
  const [emailErr, setEmailErr] = useState('');
  const [adminHint, setAdminHint] = useState(false);
  const { busy, err, setErr, run } = useRun();
  const asked = useRef(false);

  const route = useCallback(async (u) => {
    setView({ kind: 'checking' });
    try {
      const d = collegeDestination(await http('/api/me/orgs'), u.id);
      if (d.go) nav(d.go, { replace: true });
      else if (d.pick) setView({ kind: 'pick', orgs: d.pick, user: u });
      else setView({ kind: 'none', user: u });
    } catch (e) {
      setView({ kind: 'form' });
      setErr(e?.message || 'We couldn’t load your colleges. Please try again.');
    }
  }, [nav, setErr]);

  // already signed in (a person, not an admin): go to their college at once
  useEffect(() => {
    if (!ready || !user || user.role === 'admin' || asked.current || view.kind !== 'form') return;
    asked.current = true;
    if (user.rolesPending) nav('/welcome?next=%2Fcollege%2Flogin', { replace: true }); // a new Google account
    else route(user);
  }, [ready, user, route, view.kind, nav]);

  // a new account made with Google first gives the sign-up tick on "What would you like to do?", then comes back
  const afterGoogle = (u) => {
    if (u.isNew || u.rolesPending) { nav('/welcome?next=%2Fcollege%2Flogin', { replace: true }); return; }
    if (asked.current) return; // already on its way
    asked.current = true;
    route(u);
  };
  const submit = (form) => {
    const fd = new FormData(form); // read from the form: browser autofill may not fire change events
    const email = String(fd.get('email') || '').trim();
    const password = String(fd.get('password') || '');
    setF({ email, password }); setEmailErr(''); setAdminHint(false);
    if (!EMAIL_RE.test(email)) { setEmailErr(email ? 'Enter a valid email address, like name@college.ac.in' : 'Enter your work email'); return; }
    if (!password) { setErr('Enter your password'); return; }
    run(async () => {
      asked.current = true; // this sign-in routes by itself (not the "already signed in" check)
      try { await route(await signIn(email, password)); } catch (e) {
        asked.current = false;
        if (e?.code === 'email_not_verified') { setView({ kind: 'verify', email }); return; }
        if (e?.code === 'use_admin_login') setAdminHint(true);
        throw e;
      }
    });
  };

  const card = {
    checking: { title: 'Opening your college', body: <div className="row g8 muted" role="status"><Spinner /> Finding your college…</div> },
    pick: { title: 'Choose your college', body: view.kind === 'pick' && <Picker orgs={view.orgs} user={view.user} onPick={(to) => nav(to, { replace: true })} /> },
    none: { title: 'No college on this account', body: view.kind === 'none' && <NoCollege user={view.user} onSignOut={async () => { await signOut(); asked.current = false; setView({ kind: 'form' }); }} /> },
    verify: { title: 'Confirm your email', body: view.kind === 'verify' && <CodeStep email={view.email} onDone={(u) => { asked.current = true; route(u); }} onBack={() => setView({ kind: 'form' })} intro={<>Please confirm your email first. We sent a 6-digit code to <strong>{view.email}</strong>. It works for 10 minutes.</>} /> },
  }[view.kind];

  return (
    <>
      <CollegeTop />
      <main id="main" className="cl-page" lang="en">
        <div className="cl-grid">
          <CollegePanel />
          <section className="cl-card" aria-labelledby="cl-h">
            <span className="cl-eyebrow">College sign in</span>
            <h1 id="cl-h" className="display cl-h">{card ? card.title : 'Sign in to your college dashboard'}</h1>
            {card ? card.body : (
              <>
                {LIVE && <Google mode="signin" next="/college/login" onDone={afterGoogle} />}
                <form className="stack g16" noValidate onSubmit={(e) => { e.preventDefault(); submit(e.currentTarget); }}>
                  <Field id="cl-e" name="email" label="Work email" type="email" autoComplete="email" value={f.email} error={emailErr}
                    onChange={(e) => { setF({ ...f, email: e.target.value }); setEmailErr(''); }} />
                  <div className="stack g4">
                    <Field id="cl-p" name="password" label="Password" type="password" autoComplete="current-password" value={f.password}
                      onChange={(e) => setF({ ...f, password: e.target.value })} />
                    <Link to={`/forgot-password${f.email ? `?email=${encodeURIComponent(f.email)}` : ''}`} className="xs cl-forgot">Forgot password?</Link>
                  </div>
                  {err && <p role="alert" className="error cl-p">{err}{adminHint && <> <Link to="/admin/login">Go to admin sign in</Link></>}</p>}
                  <button type="submit" className="btn btn-ink btn-lg" disabled={busy}>{busy && <Spinner />}Sign in</button>
                </form>
                <ul className="cl-roles" aria-label="Who signs in here">
                  {ROLE_HINTS.map(([r, what]) => <li key={r}><strong>{r}</strong><span>{what}</span></li>)}
                </ul>
              </>
            )}
            <div className="cl-card-foot small">
              <span>New college? <Link to="/college/signup">Start free</Link></span>
              <span className="muted">Got an invite email? Open its link to join.</span>
            </div>
          </section>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
