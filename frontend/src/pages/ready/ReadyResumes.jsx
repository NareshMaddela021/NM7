// Ready resumes for freshers. /ready-resumes: search and course chips over the samples (content/readyResumes.json),
// each card shows the sample filled with the made-up Sai Varsha. /ready-resumes/:id: six short steps with the
// person's own details (never the made-up person: empty boxes show grey placeholders), then the finished resume.
// Searches with no result are counted for Admin (the word only, see backend app/ready_searches.py). The list
// (ReadyPicker) and the create step (useReadyCreate) are shared with the dashboard's Ready resumes tab (me/MeTemplates).
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { useToast } from '../../components/ui';
import { IcArrowLeft, IcArrowRight, IcCheck, IcDownload, IcEdit, IcGrid, IcSearch, IcUser } from '../../components/icons';
import { useAuth } from '../../lib/auth';
import { addResume, openInBuilder, uniqueName, useMe } from '../../lib/customerStore';
import { mergeIntoProfile, resumeToProfileParts } from '../../lib/jobProfile';
import { setJobProfile, useJobProfile } from '../../lib/profileStore';
import {
  blankAnswers, COMMON_HOBBIES, demoResume, FILTERS, hasBrackets, MAX_HOBBIES, NO_RESULT, READ_NOTE, readyResume,
  sampleById, sampleName, sscOnly, SEARCH_HINT, searchSamples, SUBTITLE,
} from '../../lib/readyResumes';
import { http } from '../../services/http';
import ResumePreview from '../builder/ResumePreview';
import { InView } from '../builder/ViewSwitch';
import { designOf } from '../builder/design';
import { downloadResume } from '../me/shared';
import '../../styles/ready.css';

const KEEP = 'nm7-ready-answers'; // a guest's answers while they sign in (this tab only)
const STEPS = 6;

/* ---------- the list ---------- */

/** Counts a search with no result once per word, after the person stops typing. */
function useMissLog(q, empty) {
  const sent = useRef(new Set());
  useEffect(() => {
    const w = q.trim().toLowerCase();
    if (!empty || w.length < 2 || sent.current.has(w)) return undefined;
    const t = setTimeout(() => { sent.current.add(w); http('/api/public/ready-resumes/missed', { method: 'POST', body: { q: w } }).catch(() => {}); }, 1500);
    return () => clearTimeout(t);
  }, [q, empty]);
}

export function ReadyList() {
  const nav = useNavigate();
  return (
    <>
      <Header />
      <main id="main" className="container stack g20 rr-page" data-testid="ready-list">
        <div className="stack g8">
          <h1 className="display" style={{ fontSize: 'clamp(30px, 5vw, 44px)' }}>Ready resumes for freshers</h1>
          <p className="lead" style={{ margin: 0 }}>{SUBTITLE}</p>
        </div>
        <ReadyPicker onPick={(s) => nav(`/ready-resumes/${s.id}`)} />
      </main>
      <SiteFooter />
    </>
  );
}

/** The search bar, course chips and sample cards (the public list and the dashboard's Ready resumes tab).
 * onPick(sample) runs on a card tap; preview: the card opens a large preview (the dashboard). */
export function ReadyPicker({ onPick, preview = false }) {
  const [q, setQ] = useState('');
  const [filter, setFilter] = useState('all');
  const found = useMemo(() => searchSamples(q, filter), [q, filter]);
  useMissLog(q, found.length === 0);
  return (
    <>
      <div className="rr-sticky stack g12">
        <label className="rr-search">
          <IcSearch size={18} />
          <span className="sr-only">Search ready resumes</span>
          <input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={SEARCH_HINT} data-testid="ready-search" />
        </label>
        <div className="rr-chips" role="group" aria-label="Course groups">
          {FILTERS.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={filter === k} onClick={() => setFilter(k)}>{l}</button>)}
        </div>
      </div>
      {found.length ? (
        <ul className="rr-grid" aria-live="polite">
          {found.map((s) => (
            <li key={s.id}>
              <button type="button" className="rr-card" onClick={() => onPick(s)} aria-haspopup={preview ? 'dialog' : undefined} data-testid={`ready-${s.id}`}>
                <span className="rr-thumb" aria-hidden="true">
                  <InView height="100%"><div style={{ pointerEvents: 'none' }}><DemoPreview s={s} /></div></InView>
                </span>
                <strong>{sampleName(s)}</strong>
                <span className="small muted">{s.headline}</span>
                <span className="rr-go">{preview ? 'See it large' : 'Use this'} <IcArrowRight size={16} /></span>
              </button>
            </li>
          ))}
        </ul>
      ) : <NoReady />}
    </>
  );
}

export function DemoPreview({ s }) {
  const d = useMemo(() => demoResume(s), [s]);
  return <ResumePreview decorative data={d} design={designOf(d)} />;
}

function NoReady() {
  return (
    <div className="card stack g12" data-testid="ready-none" style={{ alignItems: 'flex-start' }}>
      <strong>{NO_RESULT}</strong>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <Link className="btn btn-signal btn-lg" to="/builder?start=scratch"><IcEdit size={18} />Start from scratch</Link>
        <Link className="btn btn-outline btn-lg" to="/me/profile"><IcUser size={18} />Use my Job Profile</Link>
      </div>
    </div>
  );
}

/* ---------- the six steps ---------- */

const keep = { get: () => { try { return JSON.parse(sessionStorage.getItem(KEEP) || 'null'); } catch { return null; } }, set: (v) => { try { sessionStorage.setItem(KEEP, JSON.stringify(v)); } catch { /* ignore */ } }, clear: () => { try { sessionStorage.removeItem(KEEP); } catch { /* ignore */ } } };

export function Field({ label, hint, children }) {
  return <label className="field rr-field"><span className="label">{label}</span>{children}{hint && <span className="help">{hint}</span>}</label>;
}
export const Input = (p) => <input className="input" {...p} />;
const Tick = ({ on, onChange, children, testid }) => <label className="rr-tick" data-on={on || undefined}><input type="checkbox" checked={on} onChange={(e) => onChange(e.target.checked)} data-testid={testid} /><span>{children}</span></label>;

/** Makes the resume from a sample and the answers: saved to the account, opened as "Editing now", the Job Profile
 * topped up. A guest's answers are kept in this tab while they sign in (then null comes back). Returns { id, data }. */
export function useReadyCreate() {
  const nav = useNavigate();
  const auth = useAuth();
  const me = useMe();
  const jp = useJobProfile();
  const customer = auth.user?.role === 'customer';
  return (s, ans, nm) => {
    if (!customer) { keep.set({ id: s.id, a: ans, name: nm }); nav(`/login?next=${encodeURIComponent(`/ready-resumes/${s.id}?create=1`)}`); return null; }
    const d = readyResume(s, ans);
    const rid = addResume(uniqueName(nm.trim() || sampleName(s), me.resumes), d);
    openInBuilder(rid);
    if (jp.available && jp.data) setJobProfile((p) => mergeIntoProfile(p, resumeToProfileParts(d)).profile);
    return { id: rid, data: d };
  };
}

export function ReadyFlow() {
  const { id } = useParams();
  const s = sampleById(id);
  const [params] = useSearchParams();
  const nav = useNavigate();
  const toast = useToast();
  const auth = useAuth();
  const me = useMe();
  const make = useReadyCreate();
  const customer = auth.user?.role === 'customer';
  const account = customer ? me.account || {} : {};
  const [a, setA] = useState(() => (s ? blankAnswers(s, account) : null));
  const [step, setStep] = useState(1);
  const [resumeName, setResumeName] = useState(s ? sampleName(s) : '');
  const [made, setMade] = useState(null); // { id, data } once created
  const top = useRef();

  // the account's name, email and phone arrive after a cold start: fill boxes that are still empty
  useEffect(() => { if (customer && a) setA((x) => ({ ...x, name: x.name || account.name || '', email: x.email || account.email || '', phone: x.phone || account.phone || '' })); }, [customer, account.name, account.email]); // eslint-disable-line react-hooks/exhaustive-deps
  // back from signing in: make the resume with the answers kept in this tab
  useEffect(() => {
    const k = keep.get();
    if (!customer || !s || params.get('create') !== '1' || !k || k.id !== s.id) return;
    keep.clear(); setA(k.a); setResumeName(k.name); create(k.a, k.name);
  }, [customer]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { top.current?.focus({ preventScroll: true }); window.scrollTo?.(0, 0); }, [step, made]);

  if (!s) return <><Header /><main id="main" className="container stack g16 rr-page"><h1 className="display">This ready resume isn’t here</h1><NoReady /></main><SiteFooter /></>;

  const set = (patch) => setA((x) => ({ ...x, ...patch }));
  const setIn = (k, patch) => setA((x) => ({ ...x, [k]: { ...x[k], ...patch } }));
  const tech = !!s.github;
  const data = readyResume(s, a);

  function create(ans = a, nm = resumeName) {
    const m = make(s, ans, nm);
    if (m) setMade(m);
  }

  if (made) {
    return (
      <>
        <Header />
        <main id="main" className="container stack g16 rr-page" data-testid="ready-done">
          <h1 className="display h2" tabIndex={-1} ref={top}>Your resume is ready</h1>
          <p className="rr-note" role="note">{READ_NOTE}</p>
          <div className="row g8 rr-actions">
            <button type="button" className="btn btn-signal btn-lg" onClick={async () => { if (await downloadResume(made.data, 'pdf', undefined, undefined, made.id)) toast('PDF ready'); }}><IcDownload size={18} />Download PDF</button>
            <button type="button" className="btn btn-outline btn-lg" onClick={() => nav('/builder', { state: { open: 'build' } })}><IcEdit size={18} />Edit in builder</button>
            <button type="button" className="btn btn-outline btn-lg" onClick={() => nav('/builder', { state: { open: 'templates' } })}><IcGrid size={18} />Change template</button>
          </div>
          <div className="rr-full"><ResumePreview data={made.data} design={designOf(made.data)} /></div>
        </main>
        <SiteFooter />
      </>
    );
  }

  const unfilled = (step === 5 && [a.project.on && [a.project.title, ...a.project.lines], a.intern.on && [a.intern.role, ...a.intern.lines]].flat(2).filter(Boolean).some(hasBrackets));
  const blocked = (step === 1 && (!a.course.trim() || !a.spec.trim())) || (step === 2 && !a.name.trim()) || unfilled;
  const hobbyList = [...new Set([...(s.hobbies || []), ...COMMON_HOBBIES])];
  const certList = s.certificates || [];
  const toggle = (list, x, max = 99) => (list.includes(x) ? list.filter((y) => y !== x) : list.length < max ? [...list, x] : list);

  return (
    <>
      <Header />
      <main id="main" className="container rr-page rr-flow" data-testid="ready-flow">
        <form className="stack g16 rr-step" onSubmit={(e) => { e.preventDefault(); if (blocked) return; if (step < STEPS) setStep(step + 1); else create(); }}>
          <span className="small muted" data-testid="ready-step">Step {step} of {STEPS} · {sampleName(s)}</span>
          {step === 1 && <>
            <h1 className="h2" tabIndex={-1} ref={top}>Your course</h1>
            <Field label="Degree"><Input value={a.course} onChange={(e) => set({ course: e.target.value })} placeholder="For example: B.Com" /></Field>
            <Field label="Specialization"><Input value={a.spec} onChange={(e) => set({ spec: e.target.value })} placeholder="For example: Accounting & Finance" /></Field>
          </>}
          {step === 2 && <>
            <h1 className="h2" tabIndex={-1} ref={top}>About you</h1>
            <Field label="Full name"><Input value={a.name} onChange={(e) => set({ name: e.target.value })} autoComplete="name" placeholder="Your full name" required data-testid="ready-name" /></Field>
            <Field label="Phone"><span className="rr-phone"><span>+91</span><Input value={a.phone.replace(/^\+91\s*/, '')} onChange={(e) => set({ phone: e.target.value.replace(/[^\d ]/g, '').slice(0, 11) })} inputMode="tel" autoComplete="tel-national" placeholder="XXXXX XXXXX" /></span></Field>
            <Field label="Email"><Input type="email" value={a.email} onChange={(e) => set({ email: e.target.value })} autoComplete="email" placeholder="you@example.com" /></Field>
            <Field label="City"><Input value={a.city} onChange={(e) => set({ city: e.target.value })} autoComplete="address-level2" placeholder="For example: Guntur" /></Field>
          </>}
          {step === 3 && <>
            <h1 className="h2" tabIndex={-1} ref={top}>Your college</h1>
            <Field label="College"><Input value={a.college} onChange={(e) => set({ college: e.target.value })} placeholder="College name" /></Field>
            <Field label="University"><Input value={a.university} onChange={(e) => set({ university: e.target.value })} placeholder="University name" /></Field>
            <div className="rr-two">
              <Field label="Start year"><Input value={a.from} onChange={(e) => set({ from: e.target.value.replace(/\D/g, '').slice(0, 4) })} inputMode="numeric" placeholder="2022" /></Field>
              {!a.studying && <Field label="End year"><Input value={a.to} onChange={(e) => set({ to: e.target.value.replace(/\D/g, '').slice(0, 4) })} inputMode="numeric" placeholder="2025" /></Field>}
            </div>
            <Tick on={a.studying} onChange={(v) => set({ studying: v })}>Still studying</Tick>
            <Field label="CGPA or % (optional)"><Input value={a.grade} onChange={(e) => set({ grade: e.target.value })} placeholder="For example: CGPA 8.2/10 or 78%" /></Field>
          </>}
          {step === 4 && <>
            <h1 className="h2" tabIndex={-1} ref={top}>School</h1>
            {!sscOnly(s) && <fieldset className="rr-set"><legend>Class 12</legend>
              <Field label="Stream"><Input list="rr-streams" value={a.c12.stream} onChange={(e) => setIn('c12', { stream: e.target.value })} placeholder={(s.class12Streams || [])[0] || 'Stream'} /></Field>
              <datalist id="rr-streams">{(s.class12Streams || []).map((x) => <option key={x} value={x} />)}</datalist>
              <div className="rr-three">
                <Field label="Board"><Input value={a.c12.board} onChange={(e) => setIn('c12', { board: e.target.value })} placeholder="State Board / CBSE" /></Field>
                <Field label="Year"><Input value={a.c12.year} onChange={(e) => setIn('c12', { year: e.target.value.replace(/\D/g, '').slice(0, 4) })} inputMode="numeric" placeholder="2022" /></Field>
                <Field label="%"><Input value={a.c12.pct} onChange={(e) => setIn('c12', { pct: e.target.value.replace(/[^\d.]/g, '').slice(0, 5) })} inputMode="decimal" placeholder="85" /></Field>
              </div>
            </fieldset>}
            <fieldset className="rr-set"><legend>{sscOnly(s) ? 'SSC (Class 10)' : 'Class 10'}</legend>
              <div className="rr-three">
                <Field label="Board"><Input value={a.c10.board} onChange={(e) => setIn('c10', { board: e.target.value })} placeholder="State Board / CBSE" /></Field>
                <Field label="Year"><Input value={a.c10.year} onChange={(e) => setIn('c10', { year: e.target.value.replace(/\D/g, '').slice(0, 4) })} inputMode="numeric" placeholder="2020" /></Field>
                <Field label="%"><Input value={a.c10.pct} onChange={(e) => setIn('c10', { pct: e.target.value.replace(/[^\d.]/g, '').slice(0, 5) })} inputMode="decimal" placeholder="90" /></Field>
              </div>
            </fieldset>
            <button type="button" className="btn btn-ghost btn-lg" onClick={() => { setA((x) => ({ ...x, c12: { ...x.c12, skip: true }, c10: { ...x.c10, skip: true } })); setStep(5); }} data-testid="ready-skip">Skip this step</button>
          </>}
          {step === 5 && <>
            <h1 className="h2" tabIndex={-1} ref={top}>Tick what’s true for you</h1>
            <Tick on={a.intern.on} onChange={(v) => setIn('intern', { on: v })} testid="ready-intern">{s.internshipLabel || 'I did an internship'}</Tick>
            {a.intern.on && <div className="rr-more stack g12">
              <Field label="Role"><Input value={a.intern.role} onChange={(e) => setIn('intern', { role: e.target.value })} placeholder="For example: Accounts Intern" /></Field>
              <Field label="Company"><Input value={a.intern.company} onChange={(e) => setIn('intern', { company: e.target.value })} placeholder="Company name" /></Field>
              <div className="rr-three">
                <Field label="City"><Input value={a.intern.city} onChange={(e) => setIn('intern', { city: e.target.value })} placeholder="City" /></Field>
                <Field label="From"><Input type="month" value={a.intern.from} onChange={(e) => setIn('intern', { from: e.target.value })} /></Field>
                <Field label="To"><Input type="month" value={a.intern.to} onChange={(e) => setIn('intern', { to: e.target.value })} /></Field>
              </div>
              <Field label="What you did (one line each)"><textarea className="input" rows={4} value={a.intern.lines.join('\n')} onChange={(e) => setIn('intern', { lines: e.target.value.split('\n') })} /></Field>
            </div>}
            <Tick on={a.project.on} onChange={(v) => setIn('project', { on: v })} testid="ready-project">{s.projectLabel || 'I did a college project'}</Tick>
            {a.project.on && <div className="rr-more stack g12">
              <Field label={s.projectLabel ? 'Title' : 'Project title'} hint="A suggested title: change it to your own."><Input value={a.project.title} onChange={(e) => setIn('project', { title: e.target.value })} /></Field>
              <Field label="What you did (one line each)"><textarea className="input" rows={4} value={a.project.lines.join('\n')} onChange={(e) => setIn('project', { lines: e.target.value.split('\n') })} /></Field>
            </div>}
            {s.miniProject && <>
              <Tick on={a.mini.on} onChange={(v) => setIn('mini', { on: v })}>I did a mini project</Tick>
              {a.mini.on && <div className="rr-more stack g12">
                <Field label="Mini project title"><Input value={a.mini.title} onChange={(e) => setIn('mini', { title: e.target.value })} placeholder="For example: Digital voltmeter with an LCD display" /></Field>
                <Field label="What you did (one line each)"><textarea className="input" rows={3} value={a.mini.lines.join('\n')} onChange={(e) => setIn('mini', { lines: e.target.value.split('\n') })} /></Field>
              </div>}
            </>}
            <fieldset className="rr-set"><legend>Certificates</legend>
              {certList.map((c) => <Tick key={c} on={a.certs.includes(c)} onChange={() => set({ certs: toggle(a.certs, c) })}>{c}</Tick>)}
              <Field label="Other"><Input value={a.certOther} onChange={(e) => set({ certOther: e.target.value })} placeholder="Another certificate" /></Field>
            </fieldset>
            <Tick on={a.ach.on} onChange={(v) => setIn('ach', { on: v })}>I won a prize or was in a club</Tick>
            {a.ach.on && <Field label="One line"><Input value={a.ach.text} onChange={(e) => setIn('ach', { text: e.target.value })} placeholder="For example: 2nd prize, college quiz (2024)" /></Field>}
            <fieldset className="rr-set"><legend>Hobbies (pick 2 to {MAX_HOBBIES})</legend>
              <div className="rr-chips rr-wrap">{hobbyList.map((h) => <button key={h} type="button" className="chip" aria-pressed={a.hobbies.includes(h)} onClick={() => set({ hobbies: toggle(a.hobbies, h, MAX_HOBBIES) })}>{h}</button>)}</div>
              <HobbyInput onAdd={(h) => set({ hobbies: toggle(a.hobbies.filter((x) => x !== h), h, MAX_HOBBIES) })} full={a.hobbies.length >= MAX_HOBBIES} />
              {a.hobbies.filter((h) => !hobbyList.includes(h)).map((h) => <button key={h} type="button" className="chip" aria-pressed onClick={() => set({ hobbies: a.hobbies.filter((x) => x !== h) })}>{h}</button>)}
            </fieldset>
            {unfilled && <p className="error" role="alert">Replace the words in [square brackets] with your own, or untick that part.</p>}
          </>}
          {step === 6 && <>
            <h1 className="h2" tabIndex={-1} ref={top}>Links (optional)</h1>
            <Field label="LinkedIn"><Input value={a.linkedin} onChange={(e) => set({ linkedin: e.target.value })} placeholder="linkedin.com/in/your-name" /></Field>
            {s.link && <Field label={s.link}><Input value={a.link || ''} onChange={(e) => set({ link: e.target.value })} placeholder="behance.net/your-name" /></Field>}
            {tech && <Field label="GitHub"><Input value={a.github} onChange={(e) => set({ github: e.target.value })} placeholder="github.com/your-name" /></Field>}
            <Field label="Resume name" hint="Only you see this name. You can rename it later."><Input value={resumeName} onChange={(e) => setResumeName(e.target.value)} maxLength={60} data-testid="ready-resume-name" /></Field>
            {!customer && <p className="small muted" style={{ margin: 0 }}>Sign in or make a free account to save it. Your answers are kept in this tab.</p>}
          </>}
          <div className="row g8 rr-nav">
            <button type="button" className="btn btn-outline btn-lg" onClick={() => (step === 1 ? nav('/ready-resumes') : setStep(step - 1))} data-testid="ready-back"><IcArrowLeft size={18} />Back</button>
            <button type="submit" className="btn btn-signal btn-lg" disabled={blocked} data-testid="ready-next">{step < STEPS ? <>Next<IcArrowRight size={18} /></> : <><IcCheck size={18} />Create my resume</>}</button>
          </div>
        </form>
        <aside className="rr-live" aria-label="Your resume so far">
          <span className="small muted">Your resume so far</span>
          <div className="rr-live-page"><ResumePreview hints data={data} design={designOf(data)} /></div>
        </aside>
      </main>
    </>
  );
}

function HobbyInput({ onAdd, full }) {
  const [v, setV] = useState('');
  const add = () => { const t = v.trim(); if (t) { onAdd(t); setV(''); } };
  return (
    <span className="row g8">
      <input className="input" value={v} disabled={full} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add(); } }} placeholder={full ? `${MAX_HOBBIES} picked` : 'Or type your own'} aria-label="Type a hobby" />
      <button type="button" className="btn btn-outline" disabled={full || !v.trim()} onClick={add}>Add</button>
    </span>
  );
}
