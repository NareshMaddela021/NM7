// My dashboard Home (PR D1: 6 blocks). 1 Hi and Today's set (and a new person's first step); 2 Placement readiness (one score, its five parts and the
// weakest part as the next step; Level, Resume health, Job match, Skill check and Points under "See details"); 3
// Continue your course; 4 Practice activity (the green squares); 5 Jobs for you (3); 6 Applications and the Auto
// Apply summary. Everything else that was on Home lives on its own page now (the PR lists where): no feature is gone.
// A block or link whose page Admin switched Off (Admin > Setup > Dashboard menu) is left out, so Home never opens a
// page that is Off. /me?pass=1 (the Career Pass link on the pricing page) opens Payments & orders > Upgrade.
import { Suspense, lazy } from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { useMe, APP_STAGES } from '../../lib/customerStore';
import { useExpertOrders } from '../../lib/expertStore';
import { useProfilePhoto } from '../../lib/profilePhoto';
import { useLang } from '../../lib/i18n';
import { IcClock } from '../../components/icons';
import { LIVE, useAuth } from '../../lib/auth';
import JobsForYouCard from './JobsForYouCard';
import AutoSummaryCard from './AutoSummaryCard';
import { stageCount, useBoardSaved } from './savedJobs';
import DailyChip from './practice/DailyChip'; // Daily practice: "Today's set: N/5"
import HomeCourseSkeleton from './courses/HomeCourseSkeleton'; // the course card's skeleton while its chunk and progress load
import { useLinkOff, usePageOff } from './menuContext';
import { GetStarted, PlacementReadiness } from './homeParts';
import '../../styles/me-home.css';

const ActivityCard = lazy(() => import('./ActivityCard')); // practice points: stats and the activity grid, own chunk
const ContinueCourse = lazy(() => import('./courses/LessonLinks')); // nm7 Courses: "Start the SQL course", then "Continue your course", own chunk

export { ScoresExplained } from './homeParts'; // on My progress now

/** Block 6: where the person's applications are, follow-ups due and interviews, with links to My applications,
 * interview practice and Auto Apply (each only while its page is On). */
export function ApplicationsBlock({ apps, saved, t }) {
  const off = usePageOff();
  const linkOff = useLinkOff();
  const followUps = apps.filter((a) => a.status === 'applied' && Date.now() - a.date > 7 * 864e5 && !a.followed);
  const interviews = apps.filter((a) => a.status === 'interview').length;
  const board = !off('jobs');
  return (
    <section className="card stack g12" style={{ flex: '1 1 300px' }} aria-label="Applications" data-testid="home-apps">
      <div className="row between"><strong>Applications</strong><span className="row g12">{!off('auto') && <Link to="/me/auto-apply/v2" className="small" data-testid="home-auto-apply">{t('aa.link')}</Link>}{board && <Link to="/me/jobs" className="small">My applications</Link>}</span></div>
      <div className="row g8">{APP_STAGES.filter(([k]) => k !== 'opened' || stageCount(apps, saved, k) > 0).map(([k, l]) => <span key={k} className="badge b-neutral" data-testid={`home-stage-${k}`}>{l} · {stageCount(apps, saved, k)}</span>)}</div>
      {followUps.length > 0 && <div className="well small"><IcClock size={14} /> {followUps.length} application{followUps.length > 1 ? 's' : ''} sent over a week ago: time to follow up.{board && <> <Link to="/me/jobs">See which</Link></>}</div>}
      <div className="row between g8 small" data-testid="home-interviews">
        <span>Interviews: <strong>{interviews}</strong></span>
        {!linkOff('/me/interviews') && <Link to="/me/interviews" data-testid="home-interviews-go">{interviews ? 'Prepare for your interviews' : 'Practise an interview'}</Link>}
      </div>
    </section>
  );
}

export default function MeHome() {
  const me = useMe();
  const { user } = useAuth();
  const [t] = useLang();
  useExpertOrders();
  const { search } = useLocation();
  const off = usePageOff();
  const linkOff = useLinkOff();
  const first = me.account.name.split(' ')[0];
  const { photo } = useProfilePhoto();
  const boardSaved = useBoardSaved(); // Saved counts the job board's saved jobs too, like My applications (item 19)
  if (/[?&]pass=1/.test(search)) return <Navigate to="/me/orders?tab=upgrade&pass=1" replace />;
  const live = LIVE && !!user;
  return (
    <>
      <section className="stack g12 home-hi" aria-label="Hi" data-testid="home-hi">
        <div className="row g12" style={{ alignItems: 'center' }}>
          {photo && <span className="pph-circle" style={{ width: 52, height: 52 }}><img src={photo} alt="" width={52} height={52} /></span>}
          <div className="stack g4"><span className="kicker">My dashboard</span><h1 className="display me-h1">Hi {first}</h1></div>
        </div>
        {live && !linkOff('/me/practice/daily') && <DailyChip />}
        <GetStarted />
      </section>
      <PlacementReadiness />
      {live && !off('courses') && <Suspense fallback={<HomeCourseSkeleton />}><ContinueCourse /></Suspense>}
      {live && <Suspense fallback={null}><ActivityCard /></Suspense>}
      {!off('findjobs') && <div className="row g16" style={{ alignItems: 'stretch' }}><JobsForYouCard /></div>}
      <div className="row g16" style={{ alignItems: 'stretch' }}>
        <ApplicationsBlock apps={me.apps} saved={boardSaved} t={t} />
        {!off('auto') && <AutoSummaryCard />}
      </div>
    </>
  );
}
