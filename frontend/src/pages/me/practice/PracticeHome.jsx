// Nm7 Practice home (/me/practice): the Today's set strip at the top (Daily practice: "Today's set - N of 5 done -
// Daily practice streak: day N - Continue", or "All done today - Share"), Today's challenge, the Today's challenge
// streak, the weekly goal ("This week: N of 10 solved" / "Goal reached: N solved this week"), search, the practice cards
// (Programming basics, Coding practice, SQL & data, Placement aptitude and Mock company tests, each with my own
// progress; a card whose content is not in yet says Coming soon) and the practice tests that were here before
// (/me/practice/tests). Programming basics carries "New to coding? Start here" and a New tag for its first 14 days,
// and moves to the end as "Revise basics" once I have 20+ coding problems solved or all basics topics done
// (lib/practiceCards.js). Card names follow the Dashboard menu editor (Admin's shortcut names, else its defaults).
// Contests: the Weekly Coding Contest (ContestsHome.jsx), with the 10-minute site notice above the cards when a
// contest I registered for is about to start. Tracks with no page yet (unbuilt: true) stay hidden (SHOW_UNBUILT).
import { Suspense, lazy, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead, useMeMenu } from '../MeLayout';
import { IcArrowRight, IcCheck, IcClock, IcFlame, IcSearch, IcShare } from '../../../components/icons';
import { LEVELS, LEVEL_NAME, PLANNED, PROBLEMS, filterProblems, lastWeek, problemById, streak, todaysChallenge } from '../../../lib/coding';
import { useCoding } from '../../../lib/codingStore';
import { BASICS_TOPICS } from '../../../lib/basics';
import { useBasics } from '../../../lib/basicsStore';
import { SQL_LIVE, SQL_TOPICS, PER_TOPIC as SQL_PER_TOPIC, topicOfId as sqlTopicOfId } from '../../../lib/sql';
import { ROADMAPS, roadState, roleById } from '../../../lib/learnPaths';
import { useRoadmaps } from '../../../lib/roadmapStore';
import { quizFor, quizState } from '../../../lib/stepQuiz';
import { countOf } from '../../../lib/format';
import { aptLive, TOTAL_QUESTIONS as APT_TOTAL } from '../../../lib/aptitude';
import { useAptitude } from '../../../lib/aptitude/store';
import { DAILY_PATH, useDaily } from '../../../lib/daily';
import { historyByTest } from '../../../lib/mock';
import { listTests, mockAvailable } from '../../../lib/mock/api';
import { BASICS_SINCE, BASICS_TO, basicsProgress, cardName, codingSolvedCount, dailyStrip, isNewCard, orderCards, STREAKS, weekGoalText } from '../../../lib/practiceCards';
import { PATH as LEADERBOARD_PATH } from '../../../lib/leaderboard';
import { PROMPT_CHALLENGES_PATH } from '../../../lib/promptChallenges/links';
import LIVE_ROLES_FILE from '../../../content/promptChallenges/roles.json';
import { IcTrophy } from '../../../components/icons';
import CollegeContestsCard from './CollegeContestsCard';
import { ContestNotice } from './ContestsHome';
import '../../../styles/practice.css';

const ShareCardSheet = lazy(() => import('../../../components/ShareCardSheet'));

/** Turn on to show the tracks that have no page yet (unbuilt: true) as Coming soon cards again. */
export const SHOW_UNBUILT = false;

const SQL_TOTAL = SQL_TOPICS.length * SQL_PER_TOPIC;
const LIVE_ROLES = LIVE_ROLES_FILE.roles.filter((r) => r.status === 'live'); // Prompt challenges (lib/promptChallenges)
const COURSE_TO = '/me/courses/sql'; // nm7 Courses (lib/lessons coursePath): SQL, step by step
const en = (n) => n.toLocaleString('en-IN');

export const ALL_TRACKS = [
  { id: 'basics', name: 'Programming basics', tag: 'New to coding? Start here', line: 'Start from the very first line of Python: output, variables, if and else, loops, lists and functions, one small step at a time.', to: BASICS_TO },
  { id: 'coding', name: 'Coding practice', line: 'Problems from easy to hard in 20 topics. Write Python, JavaScript, Java or C++ and run the tests right here.', to: '/me/practice/coding' },
  { id: 'sql', name: 'SQL & data', line: 'Write SQL on practice tables and check your answer, right in your browser.', to: SQL_LIVE ? '/me/practice/sql' : undefined, course: { text: 'New to SQL? Take the course', to: COURSE_TO } },
  { id: 'aptitude', name: 'Placement aptitude', line: 'Numbers, reasoning, verbal, pseudocode and technical questions like the ones in campus tests.', to: aptLive() ? '/me/practice/aptitude' : undefined },
  { id: 'contests', name: 'Contests', line: 'A free coding contest every Sunday, 8:00 to 9:30 pm IST, with a live leaderboard.', to: '/me/practice/contests' },
  { id: 'mock', name: 'Mock company tests', line: 'Full practice tests in the pattern companies use for hiring.', to: '/me/practice/mock' },
  { id: 'excel', name: 'Excel', line: 'Write real formulas on small sheets: references, functions and lookups, checked cell by cell.', to: '/me/practice/excel', course: { text: 'New to Excel? Take the course', to: '/me/courses/excel' } },
  { id: 'prompts', name: 'Prompt practice', line: 'Choose the better prompt, add the missing instruction, fix a weak one. Short tasks, checked on nm7.', to: '/me/practice/prompts', course: { text: 'New to AI? Take the course', to: '/me/courses/ai' } }, // Courses I2
  { id: 'prompt-challenges', name: 'Prompt challenges', line: 'Write prompts for real work tasks, see the exact token count and check them against a checklist. No AI needed.', to: PROMPT_CHALLENGES_PATH },
];

/** The tracks shown on Practice home, in their default order (before "Revise basics" may move basics to the end). */
export const TRACKS = ALL_TRACKS.filter((t) => SHOW_UNBUILT || !t.unbuilt);

export function Level({ level }) {
  return <span className={`px-lv px-lv-${level}`}>{LEVEL_NAME[level]}</span>;
}

function Today({ problem, solved }) {
  if (!problem) return null;
  return (
    <section className="px-card" data-testid="px-today">
      <span className="row g8 small muted"><IcClock size={16} />Today’s challenge · 10 min</span>
      <strong className="px-card-title">{problem.title}</strong>
      <span className="row g8"><Level level={problem.level} />{solved && <span className="px-solved"><IcCheck size={14} />Solved</span>}</span>
      <Link className="btn btn-signal px-go" to={`/me/practice/coding/${problem.id}`}>{solved ? 'Solve again' : 'Solve now'}<IcArrowRight size={16} /></Link>
    </section>
  );
}

/** The Coding streak: days in a row with a coding or SQL problem solved (the coding store's days). */
export function Streak({ days, today }) {
  const n = streak(days, today);
  return (
    <section className="px-card" data-testid="px-streak" title={STREAKS.challenge.hint}>
      <span className="row g8 small muted" data-testid="px-streak-name"><IcFlame size={16} />{STREAKS.challenge.name}</span>
      <span className="px-big">{countOf(n, 'day')}</span>
      <span className="px-days" aria-label="Last 7 days">
        {lastWeek(days, today).map((d) => <span key={d.day} className="px-day" data-on={d.done || undefined} data-today={d.today || undefined} title={`${d.day}${d.done ? ': solved' : ''}`} />)}
      </span>
      <span className="xs muted" data-testid="px-streak-hint">{STREAKS.challenge.hint}</span>
    </section>
  );
}

/** The weekly goal: "This week: N of 10 solved", or "Goal reached: N solved this week" once N reaches the goal. */
export function Week({ week, goal }) {
  const pct = Math.min(100, Math.round((week / Math.max(1, goal)) * 100));
  return (
    <section className="px-card" data-testid="px-week">
      <span className="small muted">Weekly goal</span>
      <strong className="px-card-title" data-testid="px-week-text">{weekGoalText(week, goal)}</strong>
      <span className="px-bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="This week's goal"><span style={{ width: `${pct}%` }} /></span>
      <span className="xs muted">{week >= goal ? 'Well done.' : `${goal - week} more to reach this week’s goal.`}</span>
    </section>
  );
}

function Search({ solved }) {
  const [q, setQ] = useState('');
  const found = useMemo(() => (q.trim() ? filterProblems({ q }).slice(0, 8) : []), [q]);
  return (
    <div className="stack g8">
      <label className="px-search"><IcSearch size={18} /><input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search problems, for example: prime, digits, factorial" aria-label="Search practice problems" data-testid="px-search" /></label>
      {q.trim() && (
        <div aria-live="polite">
          {found.length ? <ProblemList problems={found} solved={solved} /> : <span className="small muted">No problem found. Try a shorter word.</span>}
        </div>
      )}
    </div>
  );
}

/** Solved per level for a topic: Easy x/20, Medium x/20, Hard x/10, each with a bar. prog is lib/coding levelProgress(). */
export function LevelProgress({ prog, testid }) {
  return (
    <div className="px-levels" data-testid={testid}>
      {LEVELS.map((l) => {
        const p = prog[l];
        const pct = p.total ? Math.round((p.done / p.total) * 100) : 0;
        return (
          <div key={l} className="px-level" data-testid={testid ? `${testid}-${l}` : undefined}>
            <span className="small px-level-head"><strong className={`px-lv px-lv-${l}`}>{LEVEL_NAME[l]}</strong><span>{p.done}/{p.total}</span></span>
            <span className="px-bar" aria-hidden="true"><span style={{ width: `${pct}%` }} /></span>
          </div>
        );
      })}
    </div>
  );
}

export function ProblemList({ problems, solved, base = '/me/practice/coding' }) {
  return (
    <ul className="px-list" data-testid="px-problems">
      {problems.map((p) => (
        <li key={p.id}>
          <Link className="px-row" to={`${base}/${p.id}`} data-testid={`px-p-${p.id}`}>
            <span className="px-id">{p.code || p.id}</span>
            <span style={{ minWidth: 0 }}>{p.title}</span>
            <Level level={p.level} />
            {solved.has(p.id) ? <span className="px-solved"><IcCheck size={14} />Solved</span> : <span />}
          </Link>
        </li>
      ))}
    </ul>
  );
}

/** The learning path I worked on last: its current step and that step's practice score. */
export function FromPath({ progress }) {
  const p = progress.find((x) => ROADMAPS[x.slug]);
  if (!p) {
    return (
      <section className="px-card" data-testid="px-path">
        <span className="small muted">From your learning path</span>
        <strong className="px-card-title">Pick a learning path</strong>
        <span className="small muted">Follow a step-by-step roadmap for a job role, with practice questions for every step.</span>
        <Link className="btn btn-outline px-go" to="/me/learn" style={{ alignSelf: 'flex-start' }}>See learning paths<IcArrowRight size={16} /></Link>
      </section>
    );
  }
  const road = ROADMAPS[p.slug];
  const st = roadState(road, p);
  const step = road.steps.find((s) => s.id === st.next?.stepId) || road.steps[road.steps.length - 1];
  const q = quizState(p, step.id);
  const has = !!quizFor(p.slug, step.id)?.questions.length;
  return (
    <section className="px-card" data-testid="px-path">
      <span className="small muted">From your learning path · {roleById(p.slug)?.name || road.title}</span>
      <strong className="px-card-title">Step {step.n}: {step.title}</strong>
      <span className="small">
        {has ? <>Practice score: {q.best ? `${q.best.score} of ${q.best.total}` : 'not tried yet'}{q.passed && <span className="px-solved" style={{ marginLeft: 8 }}><IcCheck size={14} />Passed</span>}</> : `${st.pct}% of the path done`}
      </span>
      <Link className="btn btn-outline px-go" to={`/me/learn/${p.slug}`} style={{ alignSelf: 'flex-start' }}>{has && !q.passed ? 'Practise this step' : 'Continue the path'}<IcArrowRight size={16} /></Link>
    </section>
  );
}

/** The Today's set strip: "Today's set - N of 5 done - Daily practice streak: day N - Continue", or "All done today - Share" (the Share card
 * sheet from the share prompts). d: GET /api/me/daily, or null while loading or signed out. */
export function DailyStrip({ d }) {
  const [share, setShare] = useState(false);
  const s = dailyStrip(d);
  if (s.state === 'done') {
    return (
      <section className="px-card px-strip" data-testid="px-strip" data-state="done">
        <span className="px-strip-text"><IcCheck size={16} /><strong>All done today</strong></span>
        <span className="px-strip-sep" aria-hidden="true">-</span>
        <button type="button" className="btn btn-outline px-strip-go" onClick={() => setShare(true)} data-testid="px-strip-share"><IcShare size={16} />Share</button>
        {share && <Suspense fallback={null}><ShareCardSheet what={{ kind: 'daily' }} onClose={() => setShare(false)} /></Suspense>}
      </section>
    );
  }
  return (
    <section className="px-card px-strip" data-testid="px-strip" data-state={s.state}>
      <strong className="px-strip-text">Today’s set</strong>
      <span className="px-strip-sep" aria-hidden="true">-</span>
      {s.state === 'todo' ? (
        <>
          <span data-testid="px-strip-done">{s.done} of {s.total} done</span>
          <span className="px-strip-sep" aria-hidden="true">-</span>
          <span className="px-strip-day" data-testid="px-strip-day" title={STREAKS.daily.hint}><IcFlame size={16} />{STREAKS.daily.name}: day {s.day}</span>
        </>
      ) : <span className="muted">5 short questions, about 15 min</span>}
      <span className="px-strip-sep" aria-hidden="true">-</span>
      <Link className="btn btn-signal px-strip-go" to={DAILY_PATH} data-testid="px-strip-go">Continue<IcArrowRight size={16} /></Link>
    </section>
  );
}

/** One practice card. `progress`: my own progress line; `pct`: a bar (coding). */
function Track({ t }) {
  const top = (t.tag || t.isNew) && (
    <span className="row g8 wrap">
      {t.isNew && <span className="px-tag px-tag-new" data-testid={`px-new-${t.id}`}>New</span>}
      {t.tag && <span className="px-tag" data-testid={`px-tag-${t.id}`}>{t.tag}</span>}
    </span>
  );
  if (t.to && t.course) {
    // a card with a second way in (SQL: the course): the card's link, then the course link next to it (links never nest)
    return (
      <div className="stack g4 px-track-pair">
        <Track t={{ ...t, course: null }} />
        <Link className="small px-course-link" to={t.course.to} data-testid={`px-course-${t.id}`}>{t.course.text}<IcArrowRight size={14} /></Link>
      </div>
    );
  }
  if (t.to) {
    return (
      <Link className="px-card" to={t.to} data-testid={`px-track-${t.id}`} data-revise={t.revise || undefined}>
        {top}
        <strong className="px-card-title">{t.name}</strong>
        <span className="small muted">{t.line}</span>
        {t.pct !== undefined && <span className="px-bar" aria-hidden="true"><span style={{ width: `${t.pct}%` }} /></span>}
        {t.progress && <span className="xs muted" data-testid={`px-progress-${t.id}`}>{t.progress}</span>}
        <span className="lp-go row g4" style={{ fontWeight: 600 }}>{t.revise ? 'Revise' : 'Start practising'} <IcArrowRight size={16} /></span>
      </Link>
    );
  }
  return (
    <div className="px-card" data-testid={`px-track-${t.id}`}>
      <span className="row g8"><span className="px-tag px-tag-soon">Coming soon</span></span>
      <strong className="px-card-title">{t.name}</strong>
      <span className="small muted">{t.line}</span>
    </div>
  );
}

/** My best mock test score in % (null: none finished), from GET /api/me/mock (live only). */
function useBestMock() {
  const [best, setBest] = useState(null);
  useEffect(() => {
    if (!mockAvailable()) return undefined;
    let on = true;
    listTests().then((r) => {
      const pcts = historyByTest(r?.attempts).map((g) => g.best?.pct).filter((n) => Number.isFinite(n));
      if (on) setBest(pcts.length ? Math.max(...pcts) : null);
    }, () => {});
    return () => { on = false; };
  }, []);
  return best;
}

/** The cards with names, tags and my progress, in order. Pure apart from its inputs (tested through the page). */
export function practiceCards({ menu, solved = [], aptSolved = 0, bestMock = null, today, basicsTopics = BASICS_TOPICS, checkpoints = {} }) {
  const basics = basicsProgress(basicsTopics, solved, checkpoints);
  const codingSolved = codingSolvedCount(solved, (id) => !!problemById(id), basics.ids);
  const sqlSolved = new Set(solved.filter((id) => sqlTopicOfId(id))).size;
  const codingTotal = PROBLEMS.length; // Coding practice only: Programming basics problems are a list of their own
  const extra = {
    basics: { isNew: isNewCard(BASICS_SINCE, today), progress: `${basics.topicsDone} of ${basics.topicsTotal} topics done · ${en(basics.solved)} of ${en(basics.total)} problems solved` },
    coding: { pct: codingTotal ? Math.round((codingSolved / codingTotal) * 100) : 0, progress: `${en(codingSolved)} of ${en(codingTotal)} solved · ${en(PLANNED)} problems` },
    sql: { progress: `${en(sqlSolved)} of ${en(SQL_TOTAL)} solved` },
    excel: { progress: 'Easy, Medium and Hard tasks on a live sheet' },
    'prompt-challenges': { progress: `${LIVE_ROLES.length} roles, 50 challenges each; reach 90 for 10 points` },
    aptitude: { progress: `${en(aptSolved)} of ${en(APT_TOTAL)} solved` },
    contests: { progress: 'Weekly Coding Contest: 4 problems, 90 minutes' },
    prompts: { progress: '60 tasks in 3 kinds, 2 points each' },
    mock: { progress: bestMock === null ? 'No test taken yet' : `Best score ${bestMock}%` },
  };
  const cards = TRACKS.map((t) => ({ ...t, ...(t.to ? extra[t.id] : {}), name: cardName(menu, t.to || '', t.name) }));
  return orderCards(cards, { codingSolved, basicsAllDone: basics.allDone });
}

export default function PracticeHome() {
  const c = useCoding();
  const rm = useRoadmaps();
  const apt = useAptitude();
  const daily = useDaily();
  const bestMock = useBestMock();
  const menu = useMeMenu();
  const solved = useMemo(() => new Set(c.solved), [c.solved]);
  const challenge = todaysChallenge(c.today);
  const aptSolved = Object.values(apt.topics || {}).reduce((n, t) => n + (Number(t?.solved) || 0), 0);
  const pb = useBasics();
  const cards = practiceCards({ menu, solved: c.solved, aptSolved, bestMock, today: c.today, checkpoints: pb.checkpoints });
  return (
    <div className="stack g20">
      <MeHead title="Practice" sub="Practice for interviews, tests and contests, all in one place, free." />
      {c.error && <p className="error" role="alert">{c.error}</p>}
      <ContestNotice />
      <DailyStrip d={daily.data} />
      <div className="px-top">
        <Today problem={challenge} solved={challenge ? solved.has(challenge.id) : false} />
        <Streak days={c.days} today={c.today} />
        <Week week={c.week} goal={c.goal} />
      </div>
      <Search solved={solved} />
      <FromPath progress={rm.progress} />
      <section className="stack g12" aria-labelledby="px-h-tracks">
        <h2 className="mcard-title" id="px-h-tracks">Practice tracks</h2>
        <ul className="px-grid">
          {cards.map((t) => <li key={t.id}><Track t={t} /></li>)}
        </ul>
      </section>
      <section className="px-card" data-testid="px-leaderboard">
        <span className="row g8 small muted"><IcTrophy size={16} />Leaderboard</span>
        <strong className="px-card-title">How do you rank in your college?</strong>
        <span className="small muted">This week, this month and all time, by branch and year, and how your college does against others. Only if you choose to be shown.</span>
        <Link className="btn btn-outline px-go" to={LEADERBOARD_PATH} style={{ alignSelf: 'flex-start' }}>Open the leaderboard<IcArrowRight size={16} /></Link>
      </section>
      <CollegeContestsCard />
      <section className="px-card" data-testid="px-tests">
        <strong className="px-card-title">Quick practice tests</strong>
        <span className="small muted">Aptitude, English and basic coding questions, with the reason after every answer. Free and unlimited.</span>
        <Link className="btn btn-outline px-go" to="/me/practice/tests" style={{ alignSelf: 'flex-start' }}>Open practice tests<IcArrowRight size={16} /></Link>
      </section>
      <section className="px-card" data-testid="px-essay">
        <strong className="px-card-title">Written English</strong>
        <span className="small muted">Essay topics like the written-English round of campus tests, with AI feedback on structure, grammar, vocabulary and relevance. 3 AI checks a day.</span>
        <Link className="btn btn-outline px-go" to="/me/practice/aptitude/essay" style={{ alignSelf: 'flex-start' }}>Write an essay<IcArrowRight size={16} /></Link>
      </section>
    </div>
  );
}
