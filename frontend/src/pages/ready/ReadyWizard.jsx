// "Use this resume": four short steps, then the finished resume. Used by the dashboard (Templates > Ready resumes,
// me/MeTemplates, inside the large preview dialog) and by the public page /ready-resumes/:id (ReadyResumes.jsx).
//   1 Basic details and links   2 College   3 Skills and projects (optional)   4 Hobbies and strengths (optional)
// Every box starts from the person's Job Profile where it has a value. The Job Profile is only READ here (useJobProfile):
// nothing in this flow writes it, and a change made here is for this resume only.
// The result is saved in My resumes (customerStore.addResume, the usual resume save) and shown with Download PDF,
// Download Word (both without opening the builder) and Edit more in builder.
// A guest (not signed in, PR RR) needs no login: the steps end on the same result, and Download PDF / Word make the
// file in the browser with no server call (me/shared downloadGuestResume, at most 10 a day on one device). Nm7 saves
// nothing for a guest; the answers are only in this page. After a download, "Save it free" offers a free account: the
// answers wait in this tab (lib/guestDownloads carry) through sign-up or sign-in (Google too), are saved once into My
// resumes when the person comes back (?create=1), and the tab's copy is cleared.
// Guide text the person did not replace is marked "Sample - replace this" (lib/readySample.js); a download first lists
// it and offers to go back, to leave it out, or to download as it is. The PDF and Word file never carry the marker.
// The weakness answer is kept with the resume's record (`prep`, outside the resume content) for mock interviews only:
// it is never in the resume data, the preview, the PDF or the Word file.
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import PhoneInput from '../../components/PhoneInput';
import { Spinner, useToast } from '../../components/ui';
import { IcAlert, IcArrowLeft, IcArrowRight, IcDownload, IcEdit, IcFile, IcPlus, IcX } from '../../components/icons';
import { useAuth } from '../../lib/auth';
import { addResume, openInBuilder, setResumeData, uniqueName, updateResume, useMe } from '../../lib/customerStore';
import { carry, GUEST_LIMIT_TEXT, guestDownloadsLeft } from '../../lib/guestDownloads';
import { useJobProfile } from '../../lib/profileStore';
import { isPhone } from '../../lib/phone';
import {
  COMMON_HOBBIES, EMAIL_OK, githubOk, hasBrackets, linkedinOk, MAX_HOBBIES, MAX_SKILL_PICKS, MAX_STRENGTHS, objectiveOf,
  READ_NOTE, readyAnswers, readyRecord, sampleName, skillChips, skillKey, sscOnly, summaryOf, websiteOk, WEAKNESS_MAX,
} from '../../lib/readyResumes';
import { sampleParts, withoutSample } from '../../lib/readySample';
import { EXP_LEVELS, STRENGTH_IDEAS } from '../builder/schema';
import ResumePreview from '../builder/ResumePreview';
import { designOf } from '../builder/design';
import { downloadGuestResume, downloadResume } from '../me/shared';
import '../../styles/ready.css';

export const STEPS = 4;
export const STEP_TITLES = ['Basic details and links', 'College', 'Skills and projects', 'Hobbies and strengths'];
/** Where a guest goes to save the resume they just made: sign-up or sign-in, then back here to save it once. */
export const saveLink = (page, id) => `/${page}?next=${encodeURIComponent(`/ready-resumes/${id}?create=1`)}`;

export function Field({ label, hint, error, children }) {
  return (
    <label className="field rr-field">
      <span className="label">{label}</span>
      {children}
      {error ? <span className="error" role="alert">{error}</span> : hint && <span className="help">{hint}</span>}
    </label>
  );
}
export const Input = (p) => <input className="input" {...p} />;
const digits = (v, n) => String(v || '').replace(/\D/g, '').slice(0, n);
const toggle = (list, x, max = 99) => (list.includes(x) ? list.filter((y) => y !== x) : list.length < max ? [...list, x] : list);

/** Step checks: { field: message } for what stops Next. Steps 3 and 4 are optional. */
export function stepErrors(step, a) {
  const e = {};
  if (step === 1) {
    if (!a.name.trim()) e.name = 'Enter your full name';
    if (!EMAIL_OK.test(a.email.trim())) e.email = 'Enter an email like name@example.com';
    if (!isPhone(a.phone)) e.phone = 'Enter a 10-digit mobile number';
    if (!a.linkedin.trim()) e.linkedin = 'Add your LinkedIn profile link';
    else if (!linkedinOk(a.linkedin)) e.linkedin = 'Use your profile link: linkedin.com/in/your-name';
    if (!githubOk(a.github)) e.github = 'Use your profile link: github.com/your-name';
    if (!websiteOk(a.portfolio)) e.portfolio = 'Check this web address';
  }
  if (step === 2) {
    if (!a.college.trim()) e.college = 'Enter your college';
    if (!a.degree.trim()) e.degree = 'Enter your degree';
    if (a.from && a.to && +a.to < +a.from) e.to = 'The end year is before the start year';
  }
  return e;
}

function Chips({ label, items, picked, onToggle, max, testid }) {
  return (
    <div className="rr-chips rr-wrap" role="group" aria-label={label} data-testid={testid}>
      {items.map((x) => {
        const on = picked(x);
        return <button key={x} type="button" className="chip" aria-pressed={on} disabled={!on && max} onClick={() => onToggle(x)}>{x}</button>;
      })}
    </div>
  );
}

function AddOwn({ label, placeholder, onAdd, full, testid }) {
  const [v, setV] = useState('');
  const add = () => { const x = v.trim(); if (x) { onAdd(x); setV(''); } };
  return (
    <span className="row g8">
      <input className="input" value={v} disabled={full} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add(); } }} placeholder={placeholder} aria-label={label} data-testid={testid} />
      <button type="button" className="btn btn-outline" disabled={full || !v.trim()} onClick={add}><IcPlus size={16} />Add</button>
    </span>
  );
}

function SampleBadge() {
  return <span className="badge rr-sample" data-testid="sample-badge">Sample - replace this</span>;
}

/**
 * s: the sample. onExit(): leave the flow (the dialog closes / the list opens). live: show the resume beside the form
 * (the public page). A signed-in person's resume is saved in My resumes; a guest downloads with no login and Nm7 saves
 * nothing (their answers are carried in this tab only if they choose "Save it free").
 */
export default function ReadyWizard({ s, onExit, live = false }) {
  const nav = useNavigate();
  const toast = useToast();
  const auth = useAuth();
  const me = useMe();
  const jp = useJobProfile(); // read only: this flow never writes the Job Profile
  const [params] = useSearchParams();
  const customer = auth.user?.role === 'customer';
  const guest = !auth.user; // no login needed: nothing is saved, the file is made in the browser
  const waiting = customer && (jp.loading || me.loading);
  const [a, setA] = useState(null);
  const [step, setStep] = useState(1);
  const [tried, setTried] = useState(0); // the step whose Next was pressed (errors show from then on)
  const [made, setMade] = useState(null); // { id } once saved in My resumes
  const [ask, setAsk] = useState(null); // 'pdf' | 'docx' while the sample warning is open
  const [busy, setBusy] = useState('');
  const [got, setGot] = useState(false); // a guest's file was saved: "Save it free" shows
  const [notNow, setNotNow] = useState(false);
  const [limit, setLimit] = useState(false);
  const top = useRef();
  const fromProfile = customer && !!jp.data;
  const title = sampleName(s); // before the first render returns: the save on coming back from sign-up uses it

  // the answers start once the Job Profile (and the account) are in; back from signing in: the kept answers
  useEffect(() => {
    if (a || waiting) return;
    const k = carry.get();
    // back from sign-up / sign-in with the resume made as a guest: saved once, and the tab's copy cleared first
    if (customer && params.get('create') === '1' && k?.id === s.id) { carry.clear(); setA(k.a); save(k.a); return; }
    setA(readyAnswers(s, customer ? jp.data : null, customer ? me.account || {} : {}));
  }, [waiting, customer]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { top.current?.focus({ preventScroll: true }); }, [step, made]);

  const rec = useMemo(() => (a ? readyRecord(s, a) : null), [s, a]);
  if (!a || !rec) return <div className="row g8 rr-wait" role="status"><Spinner />Getting your details from your Job Profile</div>;

  const set = (patch) => setA((x) => ({ ...x, ...patch }));
  const setIn = (k, patch) => setA((x) => ({ ...x, [k]: { ...x[k], ...patch } }));
  const errs = tried === step ? stepErrors(step, a) : {};

  function save(ans = a) {
    const r = readyRecord(s, ans);
    if (guest) { setMade({ guest: true }); setStep(STEPS + 1); return; } // nothing saved: the result, to download
    if (!customer) { carry.set(s.id, ans); nav(saveLink('login', s.id)); return; }
    if (made) { // back to the steps and done again: the same resume changes
      setResumeData(made.id, r.data);
      updateResume(made.id, { prep: r.prep });
    } else {
      const id = addResume(uniqueName(title, me.resumes || []), r.data, r.prep ? { prep: r.prep } : {});
      setMade({ id });
    }
    setStep(STEPS + 1);
  }
  const next = (e) => {
    e?.preventDefault();
    if (Object.keys(stepErrors(step, a)).length) { setTried(step); return; }
    setTried(0);
    if (step < STEPS) setStep(step + 1); else save();
  };
  const back = () => (step === 1 ? onExit?.() : setStep(step - 1));

  /* ---------- the result ---------- */
  if (step > STEPS && made) {
    const parts = sampleParts(rec.data);
    const download = async (format, data = rec.data) => {
      setAsk(null); setBusy(format);
      try {
        if (made.guest) {
          const r = await downloadGuestResume(data, format);
          if (r === 'limit') setLimit(true);
          if (r === 'saved') { setGot(true); toast(format === 'docx' ? 'Word file ready' : 'PDF ready'); }
        } else if (await downloadResume(data, format, undefined, undefined, made.id)) toast(format === 'docx' ? 'Word file ready' : 'PDF ready');
      } finally { setBusy(''); }
    };
    const toSave = (page) => { carry.set(s.id, a); nav(saveLink(page, s.id)); };
    const tryDownload = (format) => {
      if (made.guest && guestDownloadsLeft() <= 0) { setLimit(true); return; }
      if (parts.length) setAsk(format); else download(format);
    };
    return (
      <div className="stack g16" data-testid="ready-done">
        <h2 className="h2" tabIndex={-1} ref={top}>Your resume is ready</h2>
        {made.guest
          ? <p className="small muted" style={{ margin: 0 }} data-testid="ready-not-saved">Nothing was saved, because you are not signed in. Your answers are only in this page: download your PDF or Word file before you close it.</p>
          : <p className="small muted" style={{ margin: 0 }}>Saved in My resumes. Your Job Profile is not changed.</p>}
        <p className="rr-note" role="note">{READ_NOTE}</p>
        {parts.length > 0 && !ask && (
          <p className="rr-warn small" data-testid="ready-sample-left"><IcAlert size={16} /> Still sample text: {parts.map((x) => x.label).join(', ')}. It is marked “Sample - replace this” below.</p>
        )}
        {ask && (
          <div className="rr-warn stack g8" role="alertdialog" aria-labelledby="rr-ask-h" data-testid="ready-sample-ask">
            <strong id="rr-ask-h">These parts are still sample text, not about you</strong>
            <ul style={{ margin: 0, paddingLeft: 18 }}>{parts.map((x) => <li key={`${x.kind}${x.index}`}>{x.label}</li>)}</ul>
            <div className="row g8 rr-actions">
              <button type="button" className="btn btn-ink" onClick={() => { setAsk(null); setStep(3); }} data-testid="ready-ask-back"><IcArrowLeft size={16} />Go back and replace</button>
              <button type="button" className="btn btn-outline" onClick={() => download(ask, withoutSample(rec.data))} data-testid="ready-ask-without">Download without them</button>
              <button type="button" className="btn btn-ghost" onClick={() => download(ask)} data-testid="ready-ask-anyway">Download as it is</button>
            </div>
          </div>
        )}
        <div className="row g8 rr-actions">
          <button type="button" className="btn btn-signal btn-lg" disabled={!!busy} onClick={() => tryDownload('pdf')} data-testid="ready-pdf">{busy === 'pdf' ? <Spinner /> : <IcDownload size={18} />}Download PDF</button>
          <button type="button" className="btn btn-outline btn-lg" disabled={!!busy} onClick={() => tryDownload('docx')} data-testid="ready-docx">{busy === 'docx' ? <Spinner /> : <IcFile size={18} />}Download Word</button>
          {!made.guest && <button type="button" className="btn btn-outline btn-lg" onClick={() => { openInBuilder(made.id); onExit?.(); nav('/builder', { state: { open: 'build' } }); }} data-testid="ready-builder"><IcEdit size={18} />Edit more in builder</button>}
          <button type="button" className="btn btn-ghost btn-lg" onClick={() => setStep(1)} data-testid="ready-change">Change my answers</button>
        </div>
        {limit && <p className="rr-warn small" role="alert" data-testid="ready-guest-limit">{GUEST_LIMIT_TEXT} <Link to={saveLink('signup', s.id)} onClick={() => carry.set(s.id, a)}>Create free account</Link></p>}
        {made.guest && got && !notNow && (
          <section className="card stack g8 rr-save" aria-labelledby="rr-save-h" data-testid="ready-save-box">
            <h3 className="h3" id="rr-save-h" style={{ margin: 0, fontSize: 20 }}>Save it free</h3>
            <p className="small" style={{ margin: 0 }}>Create a free account and this resume goes into My resumes, so you can edit it and download it again any time. Downloads stay free.</p>
            <div className="row g8 rr-actions">
              <button type="button" className="btn btn-signal" onClick={() => toSave('signup')} data-testid="ready-save-join">Create free account</button>
              <button type="button" className="btn btn-ghost" onClick={() => setNotNow(true)} data-testid="ready-save-later">Not now</button>
            </div>
            <span className="xs muted">Already have an account? <Link to={saveLink('login', s.id)} onClick={() => carry.set(s.id, a)} data-testid="ready-save-signin">Sign in</Link> and it is saved there.</span>
          </section>
        )}
        {rec.prep && !made.guest && <p className="xs muted" style={{ margin: 0 }} data-testid="ready-weakness-kept">Your weakness answer is kept with this resume for mock interview practice only. It is never printed.</p>}
        <div className="rr-full" data-testid="ready-result"><ResumePreview data={rec.data} design={designOf(rec.data)} marks /></div>
      </div>
    );
  }

  /* ---------- the four steps ---------- */
  const chipsAll = skillChips(s);
  const objective = objectiveOf(s, a);
  const ownSummary = a.summaryFrom === 'profile' && a.profileSummary != null; // the Job Profile summary: not sample text
  const summaryText = ownSummary ? a.profileEdit ?? a.profileSummary : a.summary == null ? objective : a.summary;
  const summarySample = ownSummary ? hasBrackets(summaryText) : a.summary == null || summaryOf(s, a) === objective.trim() || hasBrackets(summaryText);
  const suggest = a.skillsSuggest || [];
  const picked = a.skillsPicked || [];
  const pickFull = picked.length >= MAX_SKILL_PICKS;
  const certList = [...new Set([...(s.certificates || []).filter((c) => !hasBrackets(c)), ...a.certs])];
  const hobbyList = [...new Set([...(s.hobbies || []), ...COMMON_HOBBIES, ...a.hobbies])];
  const strengthList = [...new Set([...STRENGTH_IDEAS, ...a.strengths])];
  const ssc = sscOnly(s);
  const optional = step >= 3;

  const form = (
    <form className="stack g16 rr-step" onSubmit={next} noValidate data-testid="ready-steps">
      <span className="small muted" data-testid="ready-step">Step {step} of {STEPS}{optional ? ' (optional)' : ''} · {title}</span>
      <ol className="rr-dots" aria-hidden="true">{STEP_TITLES.map((x, i) => <li key={x} data-on={i + 1 <= step || undefined} />)}</ol>
      <h2 className="h2" tabIndex={-1} ref={top}>{STEP_TITLES[step - 1]}</h2>
      {step === 1 && <>
        <p className="small muted" style={{ margin: 0 }} data-testid="ready-from-profile">
          {fromProfile ? 'Filled in from your Job Profile. Changes here are for this resume only: your Job Profile stays as it is.' : guest ? 'Your details for this resume. No login needed: they stay in this page, and Nm7 saves nothing.' : 'Your details for this resume.'}
        </p>
        <Field label="Full name" error={errs.name}><Input value={a.name} onChange={(e) => set({ name: e.target.value })} autoComplete="name" placeholder="Your full name" data-testid="ready-name" /></Field>
        <Field label="Email" error={errs.email}><Input type="email" value={a.email} onChange={(e) => set({ email: e.target.value })} autoComplete="email" placeholder="you@example.com" data-testid="ready-email" /></Field>
        <PhoneInput id="rr-phone" label="Phone" value={a.phone} onChange={(v) => set({ phone: v })} required error={errs.phone || ''} fieldClass="field rr-field" testid="ready-phone" />
        <div className="rr-two">
          <Field label="City"><Input value={a.city} onChange={(e) => set({ city: e.target.value })} autoComplete="address-level2" placeholder="For example: Guntur" data-testid="ready-city" /></Field>
          <Field label="Experience level">
            <select className="input" value={a.level} onChange={(e) => set({ level: e.target.value })} data-testid="ready-level">{EXP_LEVELS.map((x) => <option key={x} value={x}>{x}</option>)}</select>
          </Field>
        </div>
        <Field label="LinkedIn" hint="Your profile link, like linkedin.com/in/your-name" error={errs.linkedin}><Input value={a.linkedin} onChange={(e) => set({ linkedin: e.target.value })} inputMode="url" placeholder="linkedin.com/in/your-name" data-testid="ready-linkedin" /></Field>
        <Field label="GitHub (optional)" error={errs.github}><Input value={a.github} onChange={(e) => set({ github: e.target.value })} inputMode="url" placeholder="github.com/your-name" data-testid="ready-github" /></Field>
        <Field label="Portfolio or website (optional)" error={errs.portfolio}><Input value={a.portfolio} onChange={(e) => set({ portfolio: e.target.value })} inputMode="url" placeholder="your-name.dev" data-testid="ready-portfolio" /></Field>
      </>}
      {step === 2 && <>
        <Field label="College" error={errs.college}><Input value={a.college} onChange={(e) => set({ college: e.target.value })} placeholder="College name" data-testid="ready-college" /></Field>
        <div className="rr-two">
          <Field label="Degree" error={errs.degree}><Input value={a.degree} onChange={(e) => set({ degree: e.target.value })} placeholder="For example: B.Com" data-testid="ready-degree" /></Field>
          <Field label="Branch"><Input value={a.branch} onChange={(e) => set({ branch: e.target.value })} placeholder="For example: Accounting & Finance" data-testid="ready-branch" /></Field>
        </div>
        <div className="rr-three">
          <Field label="Start year"><Input value={a.from} onChange={(e) => set({ from: digits(e.target.value, 4) })} inputMode="numeric" placeholder="2022" data-testid="ready-from" /></Field>
          <Field label={a.expected ? 'Expected end year' : 'End year'} error={errs.to}><Input value={a.to} onChange={(e) => set({ to: digits(e.target.value, 4) })} inputMode="numeric" placeholder="2026" data-testid="ready-to" /></Field>
          <Field label="CGPA or %"><Input value={a.grade} onChange={(e) => set({ grade: e.target.value })} placeholder="8.2 CGPA or 78%" data-testid="ready-grade" /></Field>
        </div>
        <label className="rr-tick" data-on={a.expected || undefined}><input type="checkbox" checked={a.expected} onChange={(e) => set({ expected: e.target.checked })} /><span>Still studying (the end year is expected)</span></label>
        {a.schoolSkip ? (
          <div className="row between g8 rr-set" data-testid="ready-school-skipped">
            <span className="small">School marks are left out.</span>
            <button type="button" className="btn btn-outline" onClick={() => set({ schoolSkip: false })}>Add them</button>
          </div>
        ) : <>
          {!ssc && <fieldset className="rr-set"><legend>Class 12 (optional)</legend>
            <div className="rr-three">
              <Field label="Board"><Input value={a.c12.board} onChange={(e) => setIn('c12', { board: e.target.value })} placeholder="State Board / CBSE" /></Field>
              <Field label="Year"><Input value={a.c12.year} onChange={(e) => setIn('c12', { year: digits(e.target.value, 4) })} inputMode="numeric" placeholder="2022" /></Field>
              <Field label="%"><Input value={a.c12.pct} onChange={(e) => setIn('c12', { pct: e.target.value.replace(/[^\d.]/g, '').slice(0, 5) })} inputMode="decimal" placeholder="85" /></Field>
            </div>
          </fieldset>}
          <fieldset className="rr-set"><legend>{ssc ? 'SSC (Class 10)' : 'Class 10'} (optional)</legend>
            <div className="rr-three">
              <Field label="Board"><Input value={a.c10.board} onChange={(e) => setIn('c10', { board: e.target.value })} placeholder="State Board / CBSE" /></Field>
              <Field label="Year"><Input value={a.c10.year} onChange={(e) => setIn('c10', { year: digits(e.target.value, 4) })} inputMode="numeric" placeholder="2020" /></Field>
              <Field label="%"><Input value={a.c10.pct} onChange={(e) => setIn('c10', { pct: e.target.value.replace(/[^\d.]/g, '').slice(0, 5) })} inputMode="decimal" placeholder="90" /></Field>
            </div>
          </fieldset>
          <button type="button" className="btn btn-ghost" onClick={() => set({ schoolSkip: true })} data-testid="ready-skip-school">Skip school marks</button>
        </>}
      </>}
      {step === 3 && <>
        <fieldset className="rr-set"><legend>Skills</legend>
          <span className="small muted">Tap a skill to remove it. Keep only what you can talk about in an interview.</span>
          {chipsAll.map((g) => (
            <div key={g.label} className="stack g4">
              <span className="small strong">{g.label}</span>
              <Chips label={g.label} items={g.items} picked={(x) => !a.skillsOff.includes(skillKey(g.label, x))} onToggle={(x) => set({ skillsOff: toggle(a.skillsOff, skillKey(g.label, x)) })} testid="ready-skill-chips" />
            </div>
          ))}
          {suggest.length > 0 && (
            <div className="stack g4" data-testid="ready-profile-skills">
              <span className="small strong">From your Job Profile</span>
              <span className="small muted">Tick the ones that fit this resume (up to {MAX_SKILL_PICKS}). They print under Other skills.</span>
              <Chips label="Skills from your Job Profile" items={suggest} picked={(x) => picked.includes(x)} onToggle={(x) => set({ skillsPicked: toggle(picked, x, MAX_SKILL_PICKS) })} max={pickFull} testid="ready-profile-skill-chips" />
              {pickFull && <span className="small muted" role="status" data-testid="ready-skill-limit">You have picked {MAX_SKILL_PICKS}. Untick one to pick another.</span>}
            </div>
          )}
          {a.skillsOwn.length > 0 && <div className="rr-chips rr-wrap" role="group" aria-label="Your own skills">{a.skillsOwn.map((x) => <button key={x} type="button" className="chip" aria-pressed onClick={() => set({ skillsOwn: a.skillsOwn.filter((y) => y !== x) })} aria-label={`Remove ${x}`}>{x}<IcX size={14} /></button>)}</div>}
          <AddOwn label="Add a skill" placeholder="Add your own skill" onAdd={(x) => set({ skillsOwn: [...new Set([...a.skillsOwn, x])] })} testid="ready-skill-add" />
        </fieldset>
        <fieldset className="rr-set"><legend>Your project or internship</legend>
          <div className="segmented" role="radiogroup" aria-label="Project or internship">
            {[['project', 'Project'], ['internship', 'Internship']].map(([k, l]) => <button key={k} type="button" role="radio" aria-checked={a.work.kind === k} onClick={() => setIn('work', { kind: k })}>{l}</button>)}
          </div>
          <Field label="Title" hint={a.work.title.trim() ? '' : 'Leave it empty to keep the sample project as a guide. It is marked “Sample - replace this”.'}>
            <Input value={a.work.title} onChange={(e) => setIn('work', { title: e.target.value })} placeholder={a.work.kind === 'internship' ? 'For example: Accounts Intern, R K Rao & Associates' : 'For example: Sales dashboard in Excel'} data-testid="ready-work-title" />
          </Field>
          <Field label="What you did, in one line"><Input value={a.work.line} onChange={(e) => setIn('work', { line: e.target.value })} placeholder="One line about what you did and what came of it" data-testid="ready-work-line" /></Field>
        </fieldset>
        <Field label={<>Career objective {summarySample && <SampleBadge />}</>} hint={ownSummary ? 'Your Job Profile summary. Changes here are for this resume only.' : summarySample ? 'This is the template’s text. Change it to your own words, or keep it and edit it later.' : ''}>
          <textarea className="input" rows={5} value={summaryText} onChange={(e) => set(ownSummary ? { profileEdit: e.target.value } : { summary: e.target.value })} data-testid="ready-summary" />
        </Field>
        {a.profileSummary != null && (
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={() => set({ summaryFrom: ownSummary ? 'template' : 'profile' })} data-testid="ready-summary-switch">
            {ownSummary ? 'Use the template objective' : 'Use my Job Profile summary instead'}
          </button>
        )}
        <fieldset className="rr-set"><legend>Certifications you have</legend>
          <Chips label="Certifications" items={certList} picked={(x) => a.certs.includes(x)} onToggle={(x) => set({ certs: toggle(a.certs, x) })} testid="ready-cert-chips" />
          <AddOwn label="Add a certification" placeholder="Add another certification" onAdd={(x) => set({ certs: [...new Set([...a.certs, x])] })} />
        </fieldset>
      </>}
      {step === 4 && <>
        <fieldset className="rr-set"><legend>Hobbies (up to {MAX_HOBBIES})</legend>
          <Chips label="Hobbies" items={hobbyList} picked={(x) => a.hobbies.includes(x)} onToggle={(x) => set({ hobbies: toggle(a.hobbies, x, MAX_HOBBIES) })} max={a.hobbies.length >= MAX_HOBBIES} testid="ready-hobby-chips" />
          <AddOwn label="Add a hobby" placeholder={a.hobbies.length >= MAX_HOBBIES ? `${MAX_HOBBIES} picked` : 'Add your own hobby'} full={a.hobbies.length >= MAX_HOBBIES} onAdd={(x) => set({ hobbies: toggle(a.hobbies.filter((y) => y !== x), x, MAX_HOBBIES) })} />
        </fieldset>
        <fieldset className="rr-set"><legend>Strengths (up to {MAX_STRENGTHS})</legend>
          <Chips label="Strengths" items={strengthList} picked={(x) => a.strengths.includes(x)} onToggle={(x) => set({ strengths: toggle(a.strengths, x, MAX_STRENGTHS) })} max={a.strengths.length >= MAX_STRENGTHS} testid="ready-strength-chips" />
          <AddOwn label="Add a strength" placeholder={a.strengths.length >= MAX_STRENGTHS ? `${MAX_STRENGTHS} picked` : 'Add your own strength'} full={a.strengths.length >= MAX_STRENGTHS} onAdd={(x) => set({ strengths: toggle(a.strengths.filter((y) => y !== x), x, MAX_STRENGTHS) })} testid="ready-strength-add" />
        </fieldset>
        <Field label="Your weakness and how you are improving it (optional)" hint={guest ? 'Never printed on your resume, PDF or Word file. Kept only if you save this resume to a free account, for your mock interview practice.' : 'Kept with this resume only for your mock interview practice. It is never printed on your resume, PDF or Word file.'}>
          <textarea className="input" rows={3} maxLength={WEAKNESS_MAX} value={a.weakness} onChange={(e) => set({ weakness: e.target.value })} placeholder="For example: I get nervous speaking in a group, so I now present in every class project." data-testid="ready-weakness" />
        </Field>
        {guest && <p className="small muted" style={{ margin: 0 }} data-testid="ready-guest-note">No login needed: download your PDF or Word file on the next screen. Nothing is saved unless you create a free account.</p>}
        {!guest && !customer && <p className="small muted" style={{ margin: 0 }}>Sign in or make a free account to save it. Your answers are kept in this tab.</p>}
      </>}
      <div className="row g8 rr-nav">
        <button type="button" className="btn btn-outline btn-lg" onClick={back} data-testid="ready-back"><IcArrowLeft size={18} />Back</button>
        {optional && step < STEPS && <button type="button" className="btn btn-ghost btn-lg" onClick={() => setStep(step + 1)} data-testid="ready-skip">Skip</button>}
        <button type="submit" className="btn btn-signal btn-lg" data-testid="ready-next">{step < STEPS ? <>Next<IcArrowRight size={18} /></> : 'See my resume'}</button>
      </div>
    </form>
  );
  if (!live) return form;
  return (
    <div className="rr-flow">
      {form}
      <aside className="rr-live" aria-label="Your resume so far">
        <span className="small muted">Your resume so far</span>
        <div className="rr-live-page"><ResumePreview hints marks data={rec.data} design={designOf(rec.data)} /></div>
      </aside>
    </div>
  );
}
