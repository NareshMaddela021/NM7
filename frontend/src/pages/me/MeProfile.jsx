// Job Profile: the customer's master career record. Every resume can start from it, and each builder section
// can be filled from it. Autosaved to the server.
import { Suspense, lazy, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Dialog, Meter, Spinner, useToast } from '../../components/ui';
import PhotoImport from '../builder/PhotoImport';
import { reviewToResume } from '../../lib/photoImport';
import { useMe, activeResume, getMe, setResumeData, blankResume } from '../../lib/customerStore';
import { useJobProfile, setJobProfile, setPrivacy, reloadJobProfile } from '../../lib/profileStore';
import { EXTRA_TITLE, fillResumeFromProfile, mergeIntoProfile, newPid, profileCompleteness, profileToResume, resumeToProfileParts } from '../../lib/jobProfile';
import SummaryWriter from '../builder/SummaryWriter';
import { DECL_FIELDS, EXP_LEVELS, LINK_SLOTS, LINK_WORDS, LINK_WORD_MAX, LISTS, PINFO_FIELDS, fieldError } from '../builder/schema';
import { FieldGrid, LinkFields, SchemaField } from '../builder/Fields';
import { SkillBox } from '../builder/GrowArea';
import { EntryHeader, focusMoved } from '../builder/EntryControls';
import LineEntries from '../builder/LineEntries';
import { moveItem, removeItem, toggleItem } from '../builder/entries';
import { HOBBY_IDEAS, STRENGTH_IDEAS } from '../builder/schema';
import { MeHead } from './MeLayout';
import { LIVE, useAuth } from '../../lib/auth';
import ResumeCard from '../start/ResumeCard'; // PR D1: "Pick up where you left off" (was on Home)
import LinkedInCard from './LinkedInCard'; // PR D1: was on Home

const Understood = lazy(() => import('../start/Understood')); // PR D1: "What Nm7 understood", until closed (was on Home)
const SetupChecklist = lazy(() => import('./SetupChecklist')); // PR D1: the profile setup checklist (was on Home)
import Nm7Id from '../../components/Nm7Id';
import ProfilePhoto from './ProfilePhoto';
import AlwaysAsk from './AlwaysAsk'; // Auto Apply v2 A: the "Always ask me" answers (kept apart from the Job Profile data)
import { ProfileCollege } from './MyCollege';
import { Chip, ScoreRing, Skel, StickyBar, useHashScroll } from './kit';
import { useMyLevel } from './LevelCard';
import LevelBadge from '../../components/LevelBadge';
import '../../styles/me-resume.css';
import LearnProjects from '../../components/LearnProjects';
import { useShownTasks } from '../../lib/roadmapStore';
import { ProfileActivity, ShowActivity } from './ActivityCard'; // practice points: "Show my activity" (off by default)
import { ShowBasicsCert } from './BasicsCertCard'; // Programming basics certificate (off by default)
import { ShowCourseCert } from './CourseCertCard'; // nm7 Courses certificates (off by default)
import MyCourseCerts from './MyCourseCerts'; // PR L3: my course certificates with their verify codes
import { MyContestRecord, ShowContestRating } from './ContestRatingCard'; // Contests C3: rating and badges (off by default)
import { IcBook, IcBriefcase, IcBuilding, IcCap, IcCheck, IcCheckCircle, IcEdit, IcFile, IcFlag, IcGlobe, IcGrid, IcHeart, IcLock, IcMessage, IcShield, IcStar, IcSun, IcUpload, IcUser } from '../../components/icons';

const GitPlaceLesson = lazy(() => import('./courses/GitLinks')); // nm7 Courses G3: under the GitHub link, Show your work (Git course)

const ICONS = { basics: IcUser, summary: IcMessage, exp: IcBriefcase, intern: IcBuilding, proj: IcGrid, learnproj: IcBook, edu: IcCap, certs: IcFile, skills: IcCheckCircle, ach: IcStar, langs: IcGlobe, extra: IcFlag, hobbies: IcSun, strengths: IcHeart, pinfo: IcLock, always: IcLock, decl: IcEdit, privacy: IcShield };

const f = (key, label, type = 'text', extra = {}) => ({ key, label, type, ...extra });
const BASICS = [
  f('name', 'Full name', 'text', { full: true }), f('headline', 'Headline / target role', 'text', { full: true, ph: 'e.g. Data Analyst · SQL · Power BI' }),
  f('email', 'Email', 'email'), f('phone', 'Phone', 'tel'), f('location', 'City'), f('level', 'Experience level', 'select', { options: EXP_LEVELS }),
];
const LINKS = [f('linkedin', 'LinkedIn', 'url', { ph: 'linkedin.com/in/you' }), f('github', 'GitHub', 'url', { ph: 'github.com/you' }), f('portfolio', 'Portfolio / website', 'url', { ph: 'yourname.dev' })];
const SECTIONS = [
  ['basics', 'Basics'], ['summary', 'Summary'], ['exp', 'Experience'], ['intern', 'Internships'], ['proj', 'Projects'], ['learnproj', 'Projects from learning paths'], ['edu', 'Education'],
  ['certs', 'Certifications'], ['skills', 'Skills'], ['ach', 'Achievements'], ['langs', 'Languages'], ['extra', 'Extracurricular'],
  ['hobbies', 'Hobbies'], ['strengths', 'Strengths'], ['pinfo', 'Personal information'], ['always', 'Always ask me'], ['decl', 'Declaration'], ['privacy', 'Privacy'],
];
const LIST_DEF = {
  exp: { schema: LISTS.exp, item: 'Experience', kind: 'exp' },
  intern: { schema: { ...LISTS.exp, blank: { ...LISTS.exp.blank, employmentType: 'Internship' } }, item: 'Internship', kind: 'exp' },
  proj: { schema: LISTS.proj, item: 'Project', kind: 'proj' },
  edu: { schema: LISTS.edu, item: 'Education', kind: 'edu' },
  certs: { schema: LISTS.certs, item: 'Certification', kind: 'certs' },
  ach: { schema: LISTS.ach, item: 'Achievement', kind: 'ach' },
  langs: { schema: LISTS.langs, item: 'Language', kind: 'langs' },
  extra: { schema: LISTS.custom, item: 'Activity', kind: 'custom' },
};

const touch = (x) => ({ ...x, pu: Date.now() });

function Section({ id, title, sub, children, badge }) {
  return (
    <section id={`pf-${id}`} className="mcard pf-section" style={{ scrollMarginTop: 90 }} aria-labelledby={`pf-${id}-h`}>
      <header className="mcard-h">
        {ICONS[id] && <span className="mcard-ic violet" aria-hidden="true">{(() => { const Ic = ICONS[id]; return <Ic />; })()}</span>}
        <span className="mcard-ht"><h2 id={`pf-${id}-h`} className="mcard-title">{title}{badge && <Chip tone="neutral" style={{ marginLeft: 8, verticalAlign: 'middle' }}>{badge}</Chip>}</h2>{sub && <span className="mcard-sub">{sub}</span>}</span>
      </header>
      {children}
    </section>
  );
}

function EntryList({ p, k }) {
  const { schema, item, kind } = LIST_DEF[k];
  const list = p[k];
  const setList = (fn) => setJobProfile((x) => ({ ...x, [k]: fn(x[k]) }));
  const setItem = (i, key, v) => setList((l) => l.map((x, j) => (j === i ? touch({ ...x, [key]: v }) : x)));
  return (
    <div className="stack g12">
      {list.length === 0 && <span className="pf-none">Nothing here yet. Add your first {item.toLowerCase()} below.</span>}
      {list.map((obj, i) => {
        const label = `${item} ${i + 1}`;
        return (
          <div key={obj.pid || i} className="pf-entry stack g12 entry-card" data-off={!!obj.off}>
            <EntryHeader list={`pf-${k}`} index={i} count={list.length} label={label} off={!!obj.off}
              onMove={(dir) => { setList((l) => moveItem(l, i, dir)); focusMoved(`pf-${k}`, i + dir, dir); }}
              onToggle={() => setList((l) => toggleItem(l, i).map((x, j) => (j === i ? touch(x) : x)))}
              onRemove={() => setList((l) => removeItem(l, i))} />
            <div className="entry-body">
              <FieldGrid>
                {schema.fields.map((fd, fi) => {
                  const field = <SchemaField key={fd.key} field={fd} idBase={`pf-${k}-${i}`} value={obj[fd.key]} entry={obj} disabled={fd.disabledBy ? !!obj[fd.disabledBy] : false} onChange={(v) => setItem(i, fd.key, v)} />;
                  const titleIdx = kind === 'exp' ? 1 : 0;
                  if (!LINK_SLOTS[kind] || fi !== titleIdx) return field;
                  return [field, <LinkFields key="links" idBase={`pf-${k}-${i}`} links={obj.links} slots={LINK_SLOTS[kind]} words={LINK_WORDS[kind]} max={LINK_WORD_MAX} error={(u) => fieldError('url', u)} onChange={(v) => setItem(i, 'links', v)} />];
                })}
              </FieldGrid>
            </div>
          </div>
        );
      })}
      <button type="button" className="btn btn-outline" style={{ borderStyle: 'dashed', alignSelf: 'flex-start' }} onClick={() => setList((l) => [...l, { ...structuredClone(schema.blank), pid: newPid(), pu: Date.now() }])}>+ Add {item.toLowerCase()}</button>
    </div>
  );
}

const ObjFields = ({ k, fields, p }) => (
  <FieldGrid>{fields.map((fd) => <SchemaField key={fd.key} field={fd} idBase={`pf-${k}`} value={p[k][fd.key]} onChange={(v) => setJobProfile((x) => ({ ...x, [k]: { ...x[k], [fd.key]: v } }))} />)}</FieldGrid>
);

/** Import: an old resume, a LinkedIn PDF, or one of my resumes. Only adds what's missing. onAdded(n): after each
 * import (the quick start counts the step as done). */
function Importer({ p, onAdded }) {
  const me = useMe();
  const toast = useToast();
  const [busy, setBusy] = useState('');
  const [pick, setPick] = useState('');
  const files = { resume: useRef(), linkedin: useRef() };
  const [snap, setSnap] = useState(false); // "Import from photos" open
  const merge = (data, what) => {
    const { profile, added } = mergeIntoProfile(p, resumeToProfileParts(data));
    setJobProfile(profile);
    toast(added ? `Added ${added} item${added === 1 ? '' : 's'} from ${what} — check each section` : `Nothing new in ${what}`);
    onAdded?.(added);
  };
  const fromFile = async (file, mode) => {
    if (!file) return;
    setBusy(mode);
    try {
      const { importResume } = await import('../../lib/import/index');
      const R = await importResume(file, mode, () => {});
      merge(R.data, file.name);
    } catch (e) { toast(e?.message || 'We couldn’t read that file. Try another copy.'); } finally { setBusy(''); }
  };
  return (
    <section className="mcard mcard-accent" aria-labelledby="pf-import-h">
      <header className="mcard-h"><span className="mcard-ic" aria-hidden="true"><IcUpload /></span><span className="mcard-ht"><h2 id="pf-import-h" className="mcard-title">Fill your profile faster</h2><span className="mcard-sub">We only add what your profile doesn’t have yet — nothing you typed is overwritten.</span></span></header>
      <div className="pf-import">
        {[['resume', 'Upload my old resume (PDF or Word)'], ['linkedin', 'Upload my LinkedIn PDF']].map(([mode, label]) => (
          <label key={mode} className="btn btn-outline pf-import-btn" style={{ cursor: 'pointer' }}>
            {busy === mode ? <Spinner /> : null}{label}
            <input ref={files[mode]} type="file" accept=".pdf,.docx,application/pdf" className="sr-only" aria-label={label} disabled={!!busy} onChange={(e) => { const fl = e.target.files?.[0]; e.target.value = ''; fromFile(fl, mode); }} />
          </label>
        ))}
        <button type="button" className="btn btn-outline pf-import-btn" onClick={() => setSnap(true)}>Import from photos</button>
      </div>
      {snap && (
        <Dialog wide showTitle title="Import from photos" onClose={() => setSnap(false)}>
          <PhotoImport embedded title="Import from photos" doneLabel="Add to my Job Profile" onBack={() => setSnap(false)}
            onDone={(review) => { merge(reviewToResume(review, blankResume()), 'your photos'); setSnap(false); }} />
        </Dialog>
      )}
      {me.resumes?.length > 0 && (
        <form className="sh-slug" onSubmit={(e) => { e.preventDefault(); const r = me.resumes.find((x) => x.id === pick); if (r) merge(r.data, `“${r.name}”`); }}>
          <div className="field" style={{ flex: '1 1 220px' }}>
            <label htmlFor="pf-copy" className="label">Copy from one of my resumes</label>
            <select id="pf-copy" className="input" value={pick} onChange={(e) => setPick(e.target.value)}>
              <option value="">Choose a resume…</option>
              {me.resumes.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
            </select>
          </div>
          <button type="submit" className="btn btn-outline" disabled={!pick}>Copy into profile</button>
        </form>
      )}
    </section>
  );
}

/** "Fill your profile faster" on its own: the quick start's last step (pages/start/QuickStart.jsx). */
export function FillFaster({ onAdded }) {
  const pr = useJobProfile();
  if (pr.loading || (!pr.data && pr.available && !pr.error)) return <Skel cards={1} lines={2} label="Loading your Job Profile…" />;
  if (!pr.data) return <p className="small muted" role="status">{pr.error || 'This isn’t available right now. Skip it for now and fill it in later from your Job Profile.'}</p>;
  return <Importer p={pr.data} onAdded={onAdded} />;
}

const HASH_IDS = Object.fromEntries(SECTIONS.map(([id]) => [id, `pf-${id}`]));

export default function MeProfile() {
  const { user } = useAuth();
  const pr = useJobProfile();
  const lv = useMyLevel(); // Vetting V1: the level chip next to the completeness
  const toast = useToast();
  const shown = useShownTasks(); // "Projects from learning paths": read only, never saved into the Job Profile
  useHashScroll(!!pr.data, HASH_IDS); // a setup step's /me/profile#skills or #edu opens at that section (Batch C item 22)
  if (pr.loading || (!pr.data && pr.available && !pr.error)) return <><MeHead title="Job Profile" /><Skel cards={2} lines={4} label="Loading your Job Profile…" /></>;
  if (!pr.available) {
    return (
      <>
        <MeHead title="Job Profile" />
        <div className="mcard mcard-warn" role="status"><strong>Your Job Profile is being switched on.</strong><span className="small muted">Our server is being updated — please try again a little later. Your resumes and orders work as usual.</span>
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={reloadJobProfile}>Try again</button></div>
      </>
    );
  }
  if (pr.error) return <><MeHead title="Job Profile" /><div className="mcard mcard-bad" role="alert"><strong>We couldn’t load your Job Profile.</strong><span className="small muted">{pr.error}</span><button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={reloadJobProfile}>Try again</button></div></>;
  const p = pr.data;
  const { pct, missing } = profileCompleteness(p);
  const fillResume = () => {
    const r = activeResume(getMe());
    if (!r) return;
    const next = fillResumeFromProfile(r.data, p);
    setResumeData(r.id, next);
    toast(`Filled your contact details into “${r.name}”`);
  };
  const setSummary = (i, patch) => setJobProfile((x) => ({ ...x, summaries: x.summaries.map((s, j) => (j === i ? { ...s, ...patch } : s)) }));
  return (
    <>
      <MeHead title="Job Profile" sub="Your master career record. Start any resume from it, or fill a section of a resume with one click." right={<span className="xs muted" aria-live="polite">{pr.saving ? 'Saving…' : 'All changes saved'}</span>} />
      <Nm7Id compact />
      {LIVE && user && <ResumeCard user={user} role={user.activeRole === 'student' ? 'student' : 'jobseeker'} />}
      {LIVE && <Suspense fallback={null}><Understood /></Suspense>}
      {LIVE && <Suspense fallback={null}><SetupChecklist /></Suspense>}
      <section className="mcard pf-hero" aria-label="Profile completeness">
        <ScoreRing value={pct} label="Profile complete" sub="%" size={120} good={80} fair={40} />
        <div className="mstack" style={{ gap: 8, flex: '1 1 260px' }}>
          <strong className="pf-hero-title">Profile complete: {pct}%</strong>
          {lv.d && lv.d !== 'failed' && <span className="mrow" style={{ gap: 8, alignItems: 'center' }} data-testid="pf-level"><LevelBadge level={lv.d.level} label={lv.d.label} readyNow={lv.d.readyNow} /><Link to="/me" className="small">What raises my level</Link></span>}
          <Meter value={pct} color={pct >= 80 ? 'var(--success)' : pct >= 40 ? 'var(--warning)' : 'var(--text3)'} label="Profile complete" />
          {missing.length > 0 ? <span className="mrow pf-missing" style={{ gap: 6 }}><span className="mitem-meta">Missing:</span>{missing.map((x) => <Chip key={x} tone="warn">{x}</Chip>)}</span> : <Chip tone="ok">Everything is filled in</Chip>}
          <div className="mrow" style={{ gap: 8 }}>
            <Link to="/me/builder" state={{ open: 'start' }} className="btn btn-signal">Start a resume from it</Link>
            <button type="button" className="btn btn-outline" onClick={fillResume}>Fill these into my resume</button>
          </div>
          <span className="xs faint">“Fill these into my resume” copies your name, contact details and links into the resume you’re editing.</span>
        </div>
      </section>
      <ProfileCollege />
      <div className="row g16" style={{ alignItems: 'stretch' }}><LinkedInCard /></div>
      <div className="pf-layout">
      <nav aria-label="Profile sections" className="pf-nav">
        <span className="mkicker pf-nav-h">Sections</span>
        {SECTIONS.map(([id, l]) => <a key={id} href={`#pf-${id}`} className="pf-nav-link" onClick={(e) => { e.preventDefault(); document.getElementById(`pf-${id}`)?.scrollIntoView({ behavior: 'smooth' }); }}>{l}</a>)}
      </nav>
      <div className="mstack pf-main">
      <Importer p={p} />

      <Section id="basics" title="Basics">
        <div className="pf-basics-top"><ProfilePhoto name={p.personal?.name || ''} /><div className="pf-basics-fields"><ObjFields k="personal" fields={BASICS} p={p} /></div></div>
        <ObjFields k="links" fields={LINKS} p={p} />
        <Suspense fallback={null}><GitPlaceLesson place="profile" /></Suspense>
      </Section>

      <Section id="summary" title="Summary" sub="Keep 2–3 versions for different roles. The first one that’s on is used for new resumes.">
        <div className="pf-entry stack g8" aria-label="About me">
          <strong>About me</strong>
          <SummaryWriter resume={profileToResume(p)} note={p.about || ''} onNote={(v) => setJobProfile((x) => ({ ...x, about: v }))}
            value={(p.summaries.find((s) => !s.off) || p.summaries[0])?.text || ''}
            onUse={(t) => setJobProfile((x) => { const i = Math.max(0, x.summaries.findIndex((s) => !s.off)); return { ...x, summaries: x.summaries.map((s, j) => (j === i ? { ...s, text: t } : s)) }; })} />
        </div>
        {p.summaries.map((s, i) => (
          <div key={s.id} className="pf-entry stack g8 entry-card" data-off={!!s.off}>
            <EntryHeader list="pf-summary" index={i} count={p.summaries.length} label={`Summary ${i + 1}`} title={s.name || `Summary ${i + 1}`} off={!!s.off}
              onMove={(dir) => { setJobProfile((x) => ({ ...x, summaries: moveItem(x.summaries, i, dir) })); focusMoved('pf-summary', i + dir, dir); }}
              onToggle={() => setJobProfile((x) => ({ ...x, summaries: toggleItem(x.summaries, i) }))}
              onRemove={p.summaries.length > 1 ? () => setJobProfile((x) => ({ ...x, summaries: removeItem(x.summaries, i) })) : null} />
            <div className="entry-body stack g8">
              <div className="field"><label htmlFor={`pf-sum-n-${i}`} className="label">Name of this version</label><input id={`pf-sum-n-${i}`} className="input" maxLength={40} value={s.name} placeholder="e.g. Data roles" onChange={(e) => setSummary(i, { name: e.target.value })} /></div>
              <div className="field"><label htmlFor={`pf-sum-${i}`} className="label">Summary</label><textarea id={`pf-sum-${i}`} className="input" rows={4} value={s.text} onChange={(e) => setSummary(i, { text: e.target.value })} /></div>
            </div>
          </div>
        ))}
        {p.summaries.length < 3 && <button type="button" className="btn btn-outline" style={{ borderStyle: 'dashed', alignSelf: 'flex-start' }} onClick={() => setJobProfile((x) => ({ ...x, summaries: [...x.summaries, { id: newPid(), name: `Version ${x.summaries.length + 1}`, text: '' }] }))}>+ Add a summary version</button>}
      </Section>

      <Section id="exp" title="Experience" sub="Jobs, most recent first."><EntryList p={p} k="exp" /></Section>
      <Section id="intern" title="Internships" sub="They go into a resume’s Experience section."><EntryList p={p} k="intern" /></Section>
      <Section id="proj" title="Projects"><EntryList p={p} k="proj" /></Section>
      <Section id="learnproj" title="Projects from learning paths" sub="Hands-on tasks you finished with proof and chose to show. Your expert sees them only if you share your Job Profile below.">
        <LearnProjects items={shown.items} filePath={(fid) => `/api/me/roadmap-proofs/file/${fid}`}
          empty={<span className="small muted" data-testid="learn-projects-empty">{shown.loading ? 'Loading…' : <>Nothing here yet. In <Link to="/me/learn">Learning paths</Link>, finish a hands-on task with proof and tick “Show on my Job Profile”.</>}</span>} />
      </Section>
      <Section id="edu" title="Education"><EntryList p={p} k="edu" /></Section>
      <Section id="certs" title="Certifications"><EntryList p={p} k="certs" /></Section>
      <Section id="skills" title="Skills" sub="Grouped like on your resume. Separate items with commas.">
        {p.skillGroups.map((g, gi) => (
          <div key={g.pid || g.id} className="pf-entry stack g8 entry-card" data-off={!!g.off}>
            <EntryHeader list="pf-skills" index={gi} count={p.skillGroups.length} label={`Skills category ${gi + 1}`} title={g.label || `Category ${gi + 1}`} off={!!g.off}
              onMove={(dir) => { setJobProfile((x) => ({ ...x, skillGroups: moveItem(x.skillGroups, gi, dir) })); focusMoved('pf-skills', gi + dir, dir); }}
              onToggle={() => setJobProfile((x) => ({ ...x, skillGroups: toggleItem(x.skillGroups, gi) }))}
              onRemove={() => setJobProfile((x) => ({ ...x, skillGroups: removeItem(x.skillGroups, gi) }))} />
            <div className="entry-body row g8">
              <div className="field" style={{ flex: '1 1 160px' }}><label htmlFor={`pf-sg-l-${gi}`} className="label">Category</label><input id={`pf-sg-l-${gi}`} className="input" value={g.label} onChange={(e) => setJobProfile((x) => ({ ...x, skillGroups: x.skillGroups.map((y, j) => (j === gi ? touch({ ...y, label: e.target.value }) : y)) }))} /></div>
              <div className="field" style={{ flex: '3 1 260px' }}><label htmlFor={`pf-sg-${gi}`} className="label">Skills</label><SkillBox id={`pf-sg-${gi}`} label={g.label || 'Skills'} value={g.value} placeholder="Python, SQL, Excel" onChange={(v) => setJobProfile((x) => ({ ...x, skillGroups: x.skillGroups.map((y, j) => (j === gi ? touch({ ...y, value: v }) : y)) }))} /></div>
            </div>
          </div>
        ))}
        <button type="button" className="btn btn-outline" style={{ borderStyle: 'dashed', alignSelf: 'flex-start' }} onClick={() => setJobProfile((x) => ({ ...x, skillGroups: [...x.skillGroups, { id: `g_${Date.now()}`, label: '', value: '', pid: newPid(), pu: Date.now() }] }))}>+ Add a category</button>
      </Section>
      <Section id="ach" title="Achievements"><EntryList p={p} k="ach" /></Section>
      <Section id="langs" title="Languages"><EntryList p={p} k="langs" /></Section>
      <Section id="extra" title="Extracurricular" sub={`Clubs, volunteering, positions of responsibility. Goes into a resume’s “${EXTRA_TITLE}” section.`}><EntryList p={p} k="extra" /></Section>
      <Section id="hobbies" title="Hobbies"><LineEntries d={p} setD={setJobProfile} k="hobbies" item="Hobby" ideas={HOBBY_IDEAS} placeholder="e.g. Playing cricket" /></Section>
      <Section id="strengths" title="Strengths"><LineEntries d={p} setD={setJobProfile} k="strengths" item="Strength" ideas={STRENGTH_IDEAS} placeholder="e.g. Team player" /></Section>
      <Section id="pinfo" title="Personal information" badge="Private" sub="Only used on resumes where you switch on “Personal Information”. Never sent to experts unless you allow it below."><ObjFields k="pinfo" fields={PINFO_FIELDS} p={p} /></Section>
      <Section id="always" title="Always ask me" badge="Private" sub="Experience, CTC, notice period, relocation and work authorisation. Saved once, never guessed, always shown to you to confirm."><AlwaysAsk /></Section>
      <Section id="decl" title="Declaration"><ObjFields k="decl" fields={DECL_FIELDS} p={p} /></Section>
      <Section id="privacy" title="Privacy" sub="Experts only see what you allow here.">
        <label className="sh-check"><input type="checkbox" role="switch" checked={pr.privacy.experts} onChange={(e) => setPrivacy({ experts: e.target.checked, ...(e.target.checked ? {} : { personal: false }) })} />Let my expert see my Job Profile while they work on my order</label>
        <label className="sh-check" style={{ paddingLeft: 28, opacity: pr.privacy.experts ? 1 : 0.5 }}><input type="checkbox" role="switch" disabled={!pr.privacy.experts} checked={pr.privacy.personal} onChange={(e) => setPrivacy({ personal: e.target.checked })} />…including my personal information</label>
        <ShowActivity on={!!pr.privacy.activity} onChange={(v) => setPrivacy({ activity: v })}><ProfileActivity /></ShowActivity>
        <ShowBasicsCert on={!!pr.privacy.basicsCert} onChange={(v) => setPrivacy({ basicsCert: v })} />
        <ShowCourseCert on={!!pr.privacy.courseCert} onChange={(v) => setPrivacy({ courseCert: v })} />
        <ShowContestRating on={!!pr.privacy.contestRating} onChange={(v) => setPrivacy({ contestRating: v })}><MyContestRecord /></ShowContestRating>
      </Section>
      <MyCourseCerts showOn={!!pr.privacy.courseCert} hideEmpty testid="pf-course-certs" />
      </div>
      </div>
      <StickyBar label="Job Profile">
        <span className="pf-saved" aria-hidden="true">{pr.saving ? 'Saving…' : <><IcCheck size={14} /> Saved</>}</span>
        <Link to="/me/builder" state={{ open: 'start' }} className="btn btn-signal pf-sticky-only">Make a resume</Link>
      </StickyBar>
    </>
  );
}
