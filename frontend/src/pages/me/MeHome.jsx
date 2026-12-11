// Dashboard home: one "do this next" card, summary tiles, the current resume, active order, recent activity.
import { Suspense, lazy, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useToast } from '../../components/ui';
import { useMe, activeResume, orderView, openInBuilder, APP_STAGES } from '../../lib/customerStore';
import { useExpertOrders } from '../../lib/expertStore';
import { atsScore } from '../../lib/atsScore';
import { PLANS } from '../../lib/pricing';
import { useProfilePhoto } from '../../lib/profilePhoto';
import { useJobProfile } from '../../lib/profileStore';
import { profileCompleteness } from '../../lib/jobProfile';
import { Kpi } from '../admin/AdminUI';
import { ResumeThumb, downloadResume, countdown, templateName, ago } from './shared';
import HealthCard from './HealthCard';
import LinkedInCard from './LinkedInCard';
import JobsForYouCard from './JobsForYouCard';
import HiringLane from '../jobs/HiringLane';
import AutoSummaryCard from './AutoSummaryCard';
import { HireCard } from './MeHire';
import LevelCard from './LevelCard';
import { http } from '../../services/http';

import PassOffer, { PassActive } from '../../components/PassOffer';
import { useLang } from '../../lib/i18n';
import { IcBriefcase, IcCheckCircle, IcClock, IcMessage, IcTarget } from '../../components/icons';
import { LIVE, useAuth } from '../../lib/auth';
import ResumeCard from '../start/ResumeCard';
import { stageCount, useBoardSaved } from './savedJobs'; // profile setup P1: "Pick up where you left off"
import DailyChip from './practice/DailyChip'; // Daily practice: "Today's set: N/5"
import HomeCourseSkeleton from './courses/HomeCourseSkeleton'; // the course card's skeleton while its chunk and progress load

const Understood = lazy(() => import('../start/Understood')); // Batch P1b: "What Nm7 understood", until closed
const SetupChecklist = lazy(() => import('./SetupChecklist')); // profile setup P2: the checklist, its own chunk
const CollegeAutoApplyCard = lazy(() => import('./CollegeAutoApplyCard')); // a college's default: Auto Apply (approve each) + skill checks
const FirstPick = lazy(() => import('../../components/FirstPick')); // Auto Apply 2.0: the best job and its kit, own chunk
const ActivityCard = lazy(() => import('./ActivityCard')); // practice points: stats and the activity grid, own chunk
const TestHallCard = lazy(() => import('./TestHallCard')); // PR T: tests from my college's test hall, own chunk
const ReadinessCard = lazy(() => import('./ReadinessCard')); // Plan C: My readiness (what my college sees, if I share), own chunk
const HiringDrivesCard = lazy(() => import('./HiringDrivesCard')); // PR H: campus hiring drives I can opt in to, own chunk
const ContinueCourse = lazy(() => import('./courses/LessonLinks')); // nm7 Courses: "Start the SQL course", then "Continue your course", own chunk

/** Skill checks taken, the best score and the "Skill verified" badges, from the person's own results (Vetting V2);
 * nothing until it has loaded. */
function useSkillChecks() {
  const [d, setD] = useState(null);
  useEffect(() => {
    http('/api/me/skill-checks').then((x) => {
      const v2 = Array.isArray(x?.roles); // the old catalog ({ skills }) while vetting is hidden from this person
      const roles = (v2 ? x.roles : x?.skills) || [];
      const done = roles.map((k) => k.last).filter((l) => l?.done);
      const verified = v2 ? roles.filter((k) => k.verified && !k.verified.expired).map((k) => k.role) : [];
      setD({ v2, taken: done.length, best: done.length ? Math.max(...done.map((l) => l.score || 0)) : null, verified });
    }, () => setD({ failed: true }));
  }, []);
  return d;
}

/** "Get skill verified": a short test and a small task give a badge companies see; the badges so far, if any. */
function SkillVerifyCard({ sk }) {
  const n = sk?.verified?.length || 0;
  return (
    <section className="card stack g8" style={{ flex: '1 1 300px' }} aria-label="Get skill verified" data-testid="home-skill-verify">
      <strong>{n ? `Skill verified: ${n} badge${n > 1 ? 's' : ''}` : 'Get skill verified'}</strong>
      <span className="small">{n ? `Verified: ${sk.verified.join(', ')}. Add another skill to stand out to more companies.` : 'A 15-minute test and a short real-work task. Pass both and companies hiring now see a “Skill verified” badge.'}</span>
      <Link className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start', minHeight: 44 }} to="/me/skill-checks">{n ? 'Verify another skill' : 'Get skill verified'}</Link>
    </section>
  );
}

/**
 * Round P: the person's own numbers as glass widgets (applications, interviews, resume score, skill checks). Each
 * number comes from their account; while one is loading its widget shows a skeleton, never a made-up value.
 */
function MyNumbers({ apps, interviews, tracked, sk }) {
  const tiles = [
    ['Applications', apps, `${tracked} tracked`, '/me/jobs', IcBriefcase],
    ['Interviews', interviews, interviews ? 'Prepare with practice questions' : 'None yet', '/me/practice', IcMessage],
    'readiness',
    sk?.v2
      ? ['Skill checks', sk.taken, sk.verified?.length ? `${sk.verified.length} skill${sk.verified.length > 1 ? 's' : ''} verified` : sk.best != null ? `Best score ${sk.best}/100` : 'Get a skill verified', '/me/skill-checks', IcCheckCircle]
      : ['Skill checks', sk && !sk.failed ? sk.taken : null, sk?.failed ? 'Take a 10-minute check' : sk ? (sk.best != null ? `Best score ${sk.best}%` : 'Take a 10-minute check') : '', '/me/skill-checks', IcCheckCircle],
  ];
  return (
    <div className="me-widgets" data-testid="me-widgets">
      {tiles.map((tile) => (tile === 'readiness' ? <Readiness key="readiness" /> : <Widget key={tile[0]} tile={tile} />))}
    </div>
  );
}

/** One number as a glass widget that opens its page. */
function Widget({ tile: [label, value, sub, to, Ic] }) {
  return (
        <Link key={label} to={to} className="glass me-widget" data-testid={`me-widget-${label.toLowerCase().replace(/[^a-z]+/g, '-')}`}>
          <span className="me-widget-top"><span className="me-widget-ic" aria-hidden="true"><Ic /></span><span className="me-widget-label">{label}</span></span>
          {value == null ? <span className="skeleton" style={{ width: 64, height: 40 }} aria-label="Loading" /> : <strong className="me-widget-num">{value}</strong>}
          <span className="me-widget-sub">{sub}</span>
        </Link>
  );
}

/** Batch C item 20: job readiness is the ONE main score on the dashboard (it already counts the resume score, a role
 * chosen, practice and applications), with its next thing to do (item 25). The other numbers are explained below. */
function Readiness() {
  const [t] = useLang();
  const [r, setR] = useState(null);
  useEffect(() => { http('/api/me/simple/readiness').then(setR, () => setR({ failed: true })); }, []);
  const next = r?.left?.[0];
  return (
    <div className="glass me-widget" data-testid="readiness-card">
      <span className="me-widget-top"><span className="me-widget-ic" aria-hidden="true"><IcTarget /></span><span className="me-widget-label">{t('simple.ready.card')}</span></span>
      {!r ? <span className="skeleton" style={{ width: 64, height: 40 }} aria-label="Loading" /> : <strong className="me-widget-num" data-testid="readiness-score">{r.failed ? '—' : `${r.score}%`}</strong>}
      {next ? <Link to={next.path} className="me-widget-sub" data-testid="readiness-next">{t('simple.ready.next', { thing: t(`simple.ready.item.${next.key}`) })}</Link>
        : <span className="me-widget-sub">{r && !r.failed ? t('simple.ready.done') : ''}</span>}
    </div>
  );
}

/** One main score (job readiness) on the dashboard; the others are explained here, with their numbers (Batch C item
 * 20). The Job Profile's "Profile complete" is the only profile number: the builder calls its meter "Sections filled". */
export function ScoresExplained({ score, profilePct }) {
  return (
    <details className="card-sm" data-testid="scores-explained">
      <summary className="small"><strong>What do the scores mean?</strong></summary>
      <ul className="small stack g4" style={{ margin: '8px 0 0', paddingLeft: 18 }}>
        <li><strong>Job readiness</strong> (the main score above): your whole job search, not only the resume: the resume score, a job role chosen, practice and applications.</li>
        <li><strong>Resume score (ATS){score != null && <>: {score}/100</>}</strong>: how well hiring systems can read your current resume. 60 and up is ready to send; 80 and up is strong. <Link to="/me/ats">See the tips</Link></li>
        <li><strong>Profile complete{profilePct != null && <>: {profilePct}%</>}</strong>: how much of your Job Profile is filled in. The builder’s “Sections filled” is the same idea for one resume. A full resume can still score low if hiring systems can’t read it well.</li>
      </ul>
    </details>
  );
}

export default function MeHome() {
  const me = useMe();
  const { user } = useAuth();
  const [t] = useLang();
  useExpertOrders();
  const nav = useNavigate();
  const toast = useToast();
  const r = activeResume(me);
  const score = atsScore(r.data).score;
  const orders = me.orders.map(orderView);
  const live = orders.filter((o) => o.live);
  const next = live.find((o) => o.action) || orders.find((o) => o.action);
  const apps = me.apps.filter((a) => ['applied', 'interview'].includes(a.status));
  const first = me.account.name.split(' ')[0];
  const { photo } = useProfilePhoto();
  const followUps = me.apps.filter((a) => a.status === 'applied' && Date.now() - a.date > 7 * 864e5 && !a.followed);
  const edit = () => { openInBuilder(r.id); nav('/me/builder', { state: { open: 'build' } }); };
  const jp = useJobProfile();
  const setUp = jp.available && jp.data && profileCompleteness(jp.data).pct < 40; // new users: the Job Profile first
  const sk = useSkillChecks();
  const [setupOpen, setSetupOpen] = useState(false); // the setup card is the next step (Batch C item 25)
  const ink = setupOpen ? 'card' : 'card-ink'; // then the banners below are plain cards, not a second "do this next"
  const boardSaved = useBoardSaved(); // Saved counts the job board's saved jobs too, like the Applications page (item 19)
  const dl = async (f) => { if (await downloadResume(r.data, f)) toast(f === 'pdf' ? 'PDF ready' : 'Word file ready'); };

  return (
    <>
      <div className="row g12" style={{ alignItems: 'center' }}>
        {photo && <span className="pph-circle" style={{ width: 52, height: 52 }}><img src={photo} alt="" width={52} height={52} /></span>}
        <div className="stack g4"><span className="kicker">My dashboard</span><h1 className="display me-h1">Hi {first}</h1></div>
      </div>
      {LIVE && user && <DailyChip />}
      {LIVE && user && <ResumeCard user={user} role="jobseeker" />}
      {LIVE && user && <Suspense fallback={null}><Understood /></Suspense>}
      {LIVE && user && <Suspense fallback={null}><SetupChecklist onShown={setSetupOpen} /></Suspense>}
      {LIVE && user && <Suspense fallback={null}><FirstPick /></Suspense>}
      <MyNumbers apps={apps.length} interviews={me.apps.filter((a) => a.status === 'interview').length} tracked={me.apps.length} sk={sk} />
      <ScoresExplained score={score} profilePct={jp.data ? profileCompleteness(jp.data).pct : null} />
      {LIVE && user && <Suspense fallback={null}><ActivityCard /></Suspense>}
      {LIVE && user && <Suspense fallback={null}><TestHallCard /></Suspense>}
      {LIVE && user && <Suspense fallback={null}><ReadinessCard /></Suspense>}
      {LIVE && user && <Suspense fallback={null}><HiringDrivesCard /></Suspense>}
      {LIVE && user && <Suspense fallback={<HomeCourseSkeleton />}><ContinueCourse /></Suspense>}
      <PassActive />
      {typeof window !== 'undefined' && /[?&]pass=1/.test(window.location.search) && <PassOffer />}

      {next?.action ? (
        <div className="card-ink row between g16">
          <div className="stack g4">
            <span className="mono" style={{ opacity: 0.75, fontSize: 12 }}>DO THIS NEXT · {next.id}</span>
            <strong style={{ fontFamily: 'var(--font-display)', fontSize: 22, fontWeight: 600 }}>{next.action.text}</strong>
            {next.live && next.deadline && <span className="small" style={{ opacity: 0.8 }}>{countdown(next.deadline).late ? 'Past the deadline — an automatic refund starts if nothing arrives.' : `Delivery promise: ${countdown(next.deadline).text}`}</span>}
          </div>
          <Link to={next.action.to} className="btn btn-signal btn-lg">{next.action.cta}</Link>
        </div>
      ) : me.orders.length === 0 && score < 60 && setUp ? (
        <div className={`${ink} row between g16`}>
          <div className="stack g4"><span className="mono" style={{ opacity: 0.75, fontSize: 12 }}>GET STARTED</span><strong style={{ fontFamily: 'var(--font-display)', fontSize: 22, fontWeight: 600 }}>Set up your Job Profile (3 min)</strong><span className="small" style={{ opacity: 0.8 }}>Fill it once — every resume and cover letter starts from it.</span></div>
          <span className="row g8"><Link to="/me/profile" className="btn btn-signal btn-lg">Set up my Job Profile</Link><button type="button" className="btn btn-outline btn-lg" style={{ background: 'transparent', color: 'inherit' }} onClick={edit}>Open the builder</button></span>
        </div>
      ) : me.orders.length === 0 && score < 60 ? (
        <div className={`${ink} row between g16`}>
          <div className="stack g4"><span className="mono" style={{ opacity: 0.75, fontSize: 12 }}>GET STARTED</span><strong style={{ fontFamily: 'var(--font-display)', fontSize: 22, fontWeight: 600 }}>Build your resume — or upload your old one and we’ll rebuild it</strong></div>
          <span className="row g8"><button type="button" className="btn btn-signal btn-lg" onClick={edit}>Open the builder</button><Link to="/" className="btn btn-outline btn-lg" style={{ background: 'transparent', color: 'inherit' }}>Free scan</Link></span>
        </div>
      ) : score < 60 ? (
        // "ready" only from a score of 60 (fix round item 16): below it, the next thing is the fixes
        <div className={`${ink} row between g16`} data-testid="me-banner" data-state="fix">
          <div className="stack g4"><span className="mono" style={{ opacity: 0.75, fontSize: 12 }}>DO THIS NEXT</span><strong style={{ fontFamily: 'var(--font-display)', fontSize: 22, fontWeight: 600 }}>Your resume scores {score}/100. Fix a few things to reach 60, then apply.</strong></div>
          <button type="button" className="btn btn-signal btn-lg" onClick={edit}>Fix my resume</button>
        </div>
      ) : (
        <div className={`${ink} row between g16`} data-testid="me-banner" data-state="ready">
          <strong style={{ fontFamily: 'var(--font-display)', fontSize: 22, fontWeight: 600 }}>Your resume is ready. Time to apply.</strong>
          <Link to="/me/jobs" className="btn btn-signal btn-lg">Track applications</Link>
        </div>
      )}

      <LevelCard />

      {LIVE && user && <Suspense fallback={null}><CollegeAutoApplyCard /></Suspense>}

      <HealthCard />

      <HiringLane />

      <div className="row g16" style={{ alignItems: 'stretch' }}><JobsForYouCard /></div>

      <div className="row g16" style={{ alignItems: 'stretch' }}><HireCard />{sk?.v2 && <SkillVerifyCard sk={sk} />}</div>

      <div className="kpis">
        <Kpi label="Active order" value={live[0] ? live[0].id : '—'} sub={live[0] ? `${live[0].label} · ${countdown(live[0].deadline).text}` : 'No order in progress'} />
        <Kpi label="My resumes" value={me.resumes.length} sub={`Editing “${r.name}”`} />
      </div>

      <div className="row g16" style={{ alignItems: 'stretch' }}>
        <section className="card row g16" style={{ flex: '3 1 440px', alignItems: 'flex-start' }} aria-label="Current resume">
          <ResumeThumb data={r.data} width={140} label={`Preview of ${r.name} resume`} />
          <div className="stack g8" style={{ flex: 1, minWidth: 200 }}>
            <span className="xs muted">CURRENT RESUME</span>
            <strong style={{ fontSize: 18 }}>{r.name}</strong>
            <span className="small muted">{templateName(r.data)} template · edited {ago(r.updated)}</span>
            <span className="small">ATS <strong>{score}</strong>/100</span>
            <div className="row g8" style={{ marginTop: 4 }}>
              <button type="button" className="btn btn-ink" onClick={edit}>Edit</button>
              <button type="button" className="btn btn-outline" onClick={() => dl('pdf')}>PDF</button>
              <button type="button" className="btn btn-outline" onClick={() => dl('docx')}>Word</button>
              <Link to="/me/share" className="btn btn-ghost">Share</Link>
            </div>
            <Link to="/me/resumes" className="small">All resumes and versions</Link>
          </div>
        </section>

        <section className="card stack g12" style={{ flex: '2 1 300px' }} aria-label="Orders">
          <div className="row between"><strong>My orders</strong><Link to="/me/orders" className="small">All</Link></div>
          {orders.slice(0, 3).map((o) => (
            <Link key={o.id} to={`/me/orders/${o.id}`} className="well row between g8" style={{ textDecoration: 'none', color: 'inherit' }}>
              <span className="small"><strong>{o.id}</strong> · {PLANS[o.plan].name}</span>
              <span className={`badge b-${o.tone}`}>{o.label}</span>
            </Link>
          ))}
          {me.orders.every((o) => o.plan !== 'launch') && <Link to="/me/upgrade" className="small">Add a LinkedIn makeover or mentor call</Link>}
        </section>
      </div>

      <div className="row g16" style={{ alignItems: 'stretch' }}>
        <section className="card stack g12" style={{ flex: '1 1 300px' }} aria-label="Applications">
          <div className="row between"><strong>Applications</strong><span className="row g12"><Link to="/me/auto-apply/v2" className="small" data-testid="home-auto-apply">{t('aa.link')}</Link><Link to="/me/jobs" className="small">Board</Link></span></div>
          <div className="row g8">{APP_STAGES.filter(([k]) => k !== 'opened' || stageCount(me.apps, boardSaved, k) > 0).map(([k, l]) => <span key={k} className="badge b-neutral" data-testid={`home-stage-${k}`}>{l} · {stageCount(me.apps, boardSaved, k)}</span>)}</div>
          {followUps.length > 0 && <div className="well small"><IcClock size={14} /> {followUps.length} application{followUps.length > 1 ? 's' : ''} sent over a week ago — time to follow up. <Link to="/me/jobs">See which</Link></div>}
        </section>
        <AutoSummaryCard />
        <LinkedInCard />
        <section className="card stack g12" style={{ flex: '1 1 300px' }} aria-label="Share link">
          <div className="row between"><strong>Share link</strong><Link to="/me/share" className="small">Settings</Link></div>
          {me.share.on ? <><span className="small mono">nm7.si/r/{me.share.slug}</span><span className="small muted">Viewed <strong>{me.share.views.filter((t) => Date.now() - t < 7 * 864e5).length}</strong> times this week</span></> : <span className="small muted">Off — turn it on to share your resume as a link.</span>}
        </section>
      </div>
    </>
  );
}
