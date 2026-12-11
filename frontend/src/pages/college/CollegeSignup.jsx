// /college/signup (PR CL): a placement office starts its college in 4 steps, with the progress list on the left.
//  1 Account: full name, work email, role, mobile (+91; saved with the college, not verified), password twice and
//    the account tick (Terms and Privacy Policy). Signed in already: only role and mobile.
//  2 Email: the existing 6-digit sign-up code (POST /api/auth/signup, /verify-email, /resend). An email that already
//    has an account gets a sign-in reminder instead of a code (sign-up never says who has an account): the person signs
//    in with their password here and the college is added to that same account. .ac.in / .edu.in addresses: the
//    server records the academic domain on the college for the Verified college badge.
//  3 College: name, type, city, final-year students (a band) and the Terms for companies and colleges (required,
//    never ticked for them).
//  4 First group name. "Create my college" uses the existing Start free API (POST /api/me/orgs, with the extra
//    details as `college`), then the existing portal API for the group (POST /api/org/<id>/groups).
//  Done: "<college> is ready", the join code, the Free plan, the dashboard and the bulk invite page.
import { useState } from 'react';
import { Link } from 'react-router-dom';
import PhoneInput from '../../components/PhoneInput';
import SiteFooter from '../../components/SiteFooter';
import { Spinner } from '../../components/ui';
import { IcCheck, IcShield } from '../../components/icons';
import { signIn, signUp, useAuth } from '../../lib/auth';
import {
  accountIssues, BANDS, COLLEGE_TYPES, collegeIssues, groupIssue, hasIssues, isAcademicEmail, mobileDigits, ROLE_TITLES,
} from '../../lib/collegeAuth';
import { usePageMeta } from '../../lib/meta';
import { http } from '../../services/http';
import { CollegePanel } from './CollegeLogin';
import { CodeStep, CollegeTop, Field, useRun } from './parts';
import '../../styles/college-auth.css';

const STEPS = ['Your account', 'Confirm your email', 'Your college', 'First group'];

function Progress({ step }) {
  return (
    <ol className="cl-steps" aria-label="Sign-up steps">
      {STEPS.map((label, i) => {
        const n = i + 1;
        const state = n < step ? 'done' : n === step ? 'now' : '';
        return (
          <li key={label} data-state={state || undefined} aria-current={n === step ? 'step' : undefined}>
            <span className="cl-step-n" aria-hidden="true">{n < step ? <IcCheck size={14} /> : n}</span>
            <span>{label}<span className="sr-only">{n < step ? ' (done)' : ''}</span></span>
          </li>
        );
      })}
    </ol>
  );
}

function Select({ id, label, value, onChange, options, error, placeholder }) {
  return (
    <Field id={id} as="select" label={label} value={value} error={error} onChange={(e) => onChange(e.target.value)}>
      <option value="">{placeholder}</option>
      {options.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
    </Field>
  );
}

/** Step 1. Signed in: only the role and mobile (the account and its email are already there). */
function AccountStep({ user, f, setF, onNext, busy, err }) {
  const [touched, setTouched] = useState(false);
  const all = accountIssues(f);
  const issues = user ? { roleTitle: all.roleTitle, mobile: all.mobile } : all;
  const e_ = (k) => (touched ? issues[k] || '' : '');
  return (
    <form className="stack g16" noValidate onSubmit={(e) => { e.preventDefault(); setTouched(true); if (!hasIssues(issues)) onNext(); }}>
      {user
        ? <p className="small cl-p cl-signed" data-testid="signed-in-as">Signed in as <strong>{user.name}</strong> ({user.email}). Your college will be added to this account.</p>
        : (
          <>
            <Field id="cs-n" label="Full name" autoComplete="name" value={f.name} error={e_('name')} onChange={(e) => setF({ ...f, name: e.target.value })} />
            <Field id="cs-e" label="Work email" type="email" autoComplete="email" value={f.email} error={e_('email')}
              hint="Your college email (.ac.in or .edu.in) gets your college the Verified college badge. Personal email works too." onChange={(e) => setF({ ...f, email: e.target.value })} />
          </>
        )}
      <div className="cl-two">
        <Select id="cs-r" label="Your role" value={f.roleTitle} onChange={(v) => setF({ ...f, roleTitle: v })} options={ROLE_TITLES} error={e_('roleTitle')} placeholder="Choose your role" />
        <PhoneInput id="cs-m" label="Mobile" hint="For Nm7 to reach your placement office" inputStyle={{ height: 46 }} value={f.mobile} error={e_('mobile')} onChange={(v) => setF({ ...f, mobile: v })} />
      </div>
      {!user && (
        <>
          <div className="cl-two">
            <Field id="cs-pw" label="Password" type="password" autoComplete="new-password" value={f.password} error={e_('password')} hint="8+ characters, with letters and a number" onChange={(e) => setF({ ...f, password: e.target.value })} />
            <Field id="cs-pw2" label="Retype password" type="password" autoComplete="new-password" value={f.confirm} error={e_('confirm')} onChange={(e) => setF({ ...f, confirm: e.target.value })} />
          </div>
          <label className="check small" style={{ alignItems: 'flex-start' }}>
            <input type="checkbox" checked={f.agree} onChange={(e) => setF({ ...f, agree: e.target.checked })} aria-describedby="cs-agree-m" />
            <span>I agree to the <Link to="/terms" target="_blank">Terms</Link> and <Link to="/privacy" target="_blank">Privacy Policy</Link> for my Nm7 account.</span>
          </label>
          {e_('agree') && <span id="cs-agree-m" className="error cl-p">{e_('agree')}</span>}
        </>
      )}
      {err && <p role="alert" className="error cl-p">{err}</p>}
      <button type="submit" className="btn btn-ink btn-lg" disabled={busy}>{busy && <Spinner />}Continue</button>
      {!user && <span className="small">Already have an Nm7 account? <Link to="/college/login">Sign in</Link> first, then come back here.</span>}
    </form>
  );
}

/** Step 2, for an email that already has an account: sign in with its password here (no second account). */
function ExistingSignIn({ email, onDone }) {
  const [open, setOpen] = useState(false);
  const [pw, setPw] = useState('');
  const { busy, err, run } = useRun();
  if (!open) {
    return (
      <div className="cl-note small">
        <strong>Already have an Nm7 account with {email}?</strong> We emailed you a sign-in reminder instead of a code.{' '}
        <button type="button" className="link-btn small" onClick={() => setOpen(true)}>Sign in to add your college to it</button>
      </div>
    );
  }
  return (
    <div className="cl-note stack g12" data-testid="existing-signin">
      <strong className="small">Sign in to add your college to your account</strong>
      <Field id="cs-ex-p" label="Password" type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} />
      {err && <p role="alert" className="error cl-p">{err}</p>}
      <span className="row g12" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <button type="button" className="btn btn-outline" disabled={busy || !pw} onClick={() => run(async () => onDone(await signIn(email, pw)))}>{busy && <Spinner />}Sign in</button>
        <Link to={`/forgot-password?email=${encodeURIComponent(email)}`} className="xs">Forgot password?</Link>
      </span>
    </div>
  );
}

function CollegeStep({ c, setC, onNext, onBack }) {
  const [touched, setTouched] = useState(false);
  const issues = collegeIssues(c);
  const e_ = (k) => (touched ? issues[k] || '' : '');
  return (
    <form className="stack g16" noValidate onSubmit={(e) => { e.preventDefault(); setTouched(true); if (!hasIssues(issues)) onNext(); }}>
      <Field id="cs-cn" label="College name" autoComplete="organization" maxLength={120} value={c.name} error={e_('name')} onChange={(e) => setC({ ...c, name: e.target.value })} />
      <div className="cl-two">
        <Select id="cs-ct" label="Type" value={c.type} onChange={(v) => setC({ ...c, type: v })} options={COLLEGE_TYPES} error={e_('type')} placeholder="Choose a type" />
        <Field id="cs-cc" label="City" autoComplete="address-level2" maxLength={60} value={c.city} error={e_('city')} onChange={(e) => setC({ ...c, city: e.target.value })} />
      </div>
      <Select id="cs-cb" label="Final-year students" value={c.band} onChange={(v) => setC({ ...c, band: v })} options={BANDS} error={e_('band')} placeholder="How many?" />
      <label className="check small" style={{ alignItems: 'flex-start' }}>
        <input type="checkbox" checked={c.terms} onChange={(e) => setC({ ...c, terms: e.target.checked })} aria-describedby="cs-terms-m" data-testid="college-terms" />
        <span>I agree to the <Link to="/company-terms" target="_blank">Terms for companies and colleges</Link> on behalf of my college.</span>
      </label>
      {e_('terms') && <span id="cs-terms-m" className="error cl-p">{e_('terms')}</span>}
      <div className="row g8 cl-actions">
        <button type="submit" className="btn btn-ink btn-lg">Continue</button>
        {onBack && <button type="button" className="btn btn-outline btn-lg" onClick={onBack}>Back</button>}
      </div>
    </form>
  );
}

function GroupStep({ name, setName, onCreate, onBack, busy, err }) {
  const [touched, setTouched] = useState(false);
  const issue = groupIssue(name);
  return (
    <form className="stack g16" noValidate onSubmit={(e) => { e.preventDefault(); setTouched(true); if (!issue) onCreate(); }}>
      <p className="small muted cl-p">Students join your college through a group, with its join code. Start with one, for example your final-year batch. You can add more later.</p>
      <Field id="cs-g" label="First group name" maxLength={120} placeholder="Final year 2027" value={name} error={touched ? issue : ''} onChange={(e) => setName(e.target.value)} />
      {err && <p role="alert" className="error cl-p">{err}</p>}
      <div className="row g8 cl-actions">
        <button type="submit" className="btn btn-ink btn-lg" disabled={busy}>{busy && <Spinner />}Create my college</button>
        {onBack && <button type="button" className="btn btn-outline btn-lg" onClick={onBack} disabled={busy}>Back</button>}
      </div>
    </form>
  );
}

function Done({ done, academic }) {
  return (
    <div className="stack g16" data-testid="college-ready">
      <p className="cl-done-h" role="status">{done.name} is ready</p>
      <div className="cl-code">
        <span className="xs muted">Join code for {done.groupName}</span>
        <strong className="mono" data-testid="join-code">{done.code}</strong>
        <span className="xs muted">Students enter it at nm7.si/join, or open the link you send them.</span>
      </div>
      <p className="small cl-p">Your college is on the <strong>Free plan</strong>. See <Link to="/for-orgs">Plans and demo</Link> when you need more.</p>
      {academic && <p className="small cl-p cl-badge"><IcShield size={16} /> We recorded your college email’s domain ({academic}) for the Verified college badge.</p>}
      <div className="row g8 cl-actions">
        <Link to={`/org/${done.orgId}/dashboard`} className="btn btn-ink btn-lg">Go to my college dashboard</Link>
        <Link to={`/org/${done.orgId}/invite-students`} className="btn btn-outline btn-lg">Invite students by email</Link>
      </div>
    </div>
  );
}

export default function CollegeSignup() {
  usePageMeta({ title: 'Start free for your college', description: 'Start your college’s free Nm7 placement dashboard in 4 steps.', noindex: true });
  const { user } = useAuth();
  const [step, setStep] = useState(1);
  const [f, setF] = useState({ name: '', email: '', roleTitle: '', mobile: '', password: '', confirm: '', agree: false });
  const [c, setC] = useState({ name: '', type: 'college', city: '', band: '', terms: false });
  const [group, setGroup] = useState('');
  const [orgId, setOrgId] = useState('');
  const [academic, setAcademic] = useState(null);
  const [done, setDone] = useState(null);
  const { busy, err, setErr, run } = useRun();
  const blocked = user && (user.role === 'admin' || user.role === 'expert');
  const account = user && !blocked;

  const sendCode = () => run(async () => {
    await signUp({ role: 'customer', name: f.name, email: f.email, password: f.password, confirm: f.confirm, agree: f.agree, forCollege: true });
    setStep(2);
  });
  const create = () => run(async () => {
    let id = orgId;
    if (!id) {
      const college = { roleTitle: f.roleTitle, mobile: `+91${mobileDigits(f.mobile)}`, finalYearBand: c.band, termsAccepted: c.terms };
      const r = await http('/api/me/orgs', { method: 'POST', body: { name: c.name.trim(), type: c.type, city: c.city.trim(), college } });
      id = r.orgId; setOrgId(id); setAcademic(r.academicDomain || null);
    }
    // the college exists now; if the group fails, "Create my college" again only makes the group
    const g = await http(`/api/org/${encodeURIComponent(id)}/groups`, { method: 'POST', body: { name: group.trim() } });
    setDone({ orgId: id, name: c.name.trim(), code: g.code, groupName: g.name || group.trim() });
    setStep(5);
  });

  if (blocked) {
    return (
      <Frame step={1}>
        <p className="small cl-p" role="status">You’re signed in with {user.role === 'admin' ? 'an admin' : 'an expert'} account, which can’t start a college. Sign out, then start your college with your work email.</p>
        <Link to="/college/login" className="btn btn-outline" style={{ alignSelf: 'flex-start' }}>College sign in</Link>
      </Frame>
    );
  }
  const title = step === 5 ? 'Your college is ready' : STEPS[step - 1];
  return (
    <Frame step={step} title={title}>
      {step === 1 && <AccountStep user={account ? user : null} f={f} setF={setF} busy={busy} err={err} onNext={() => (account ? setStep(3) : sendCode())} />}
      {step === 2 && (
        <>
          {isAcademicEmail(f.email) && <p className="small cl-p cl-badge" data-testid="academic-note"><IcShield size={16} /> This is a college email address. Once it is confirmed, we record its domain on your college for the Verified college badge.</p>}
          <CodeStep email={f.email} onDone={() => setStep(3)} onBack={() => { setErr(''); setStep(1); }}>
            <ExistingSignIn email={f.email} onDone={() => setStep(3)} />
          </CodeStep>
        </>
      )}
      {step === 3 && <CollegeStep c={c} setC={setC} onNext={() => setStep(4)} onBack={orgId ? null : () => setStep(1)} />}
      {step === 4 && <GroupStep name={group} setName={setGroup} busy={busy} err={err} onCreate={create} onBack={orgId ? null : () => { setErr(''); setStep(3); }} />}
      {step === 5 && done && <Done done={done} academic={academic} />}
    </Frame>
  );
}

function Frame({ step, title = STEPS[0], children }) {
  return (
    <>
      <CollegeTop />
      <main id="main" className="cl-page" lang="en">
        <div className="cl-grid">
          <CollegePanel title="Start free for your college"><Progress step={step} /></CollegePanel>
          <section className="cl-card" aria-labelledby="cs-h">
            <span className="cl-eyebrow">{step <= 4 ? `Step ${step} of 4` : 'Done'}</span>
            <h1 id="cs-h" className="display cl-h">{title}</h1>
            {children}
            {step === 1 && <div className="cl-card-foot small"><span className="muted">Students: <Link to="/signup">create a student account</Link> instead.</span></div>}
          </section>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
