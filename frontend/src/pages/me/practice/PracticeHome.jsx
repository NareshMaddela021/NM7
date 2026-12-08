// Nm7 Practice home (/me/practice): Today's challenge, streak, this week, search, the practice tracks (Coding practice,
// Placement aptitude, SQL & data and Mock company tests; a track whose content is not in yet says Coming soon) and the
// practice tests that were here before (/me/practice/tests), and Daily practice (/me/practice/daily). Tracks with no
// page yet (Contests) stay in ALL_TRACKS but are hidden until they are built (SHOW_UNBUILT); the visible cards are
// numbered 1 to 5 in order.
import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowRight, IcCheck, IcClock, IcSearch } from '../../../components/icons';
import { LEVELS, LEVEL_NAME, PLANNED, PROBLEMS, filterProblems, lastWeek, streak, todaysChallenge } from '../../../lib/coding';
import { useCoding } from '../../../lib/codingStore';
import { SQL_LIVE, SQL_TOPICS, PER_TOPIC as SQL_PER_TOPIC } from '../../../lib/sql';
import { ROADMAPS, roadState, roleById } from '../../../lib/learnPaths';
import { useRoadmaps } from '../../../lib/roadmapStore';
import { quizFor, quizState } from '../../../lib/stepQuiz';
import { countOf } from '../../../lib/format';
import { aptLive, aptTopics, TOTAL_QUESTIONS as APT_TOTAL } from '../../../lib/aptitude';
import '../../../styles/practice.css';

/** Turn on to show the tracks that have no page yet (unbuilt: true) as Coming soon cards again. */
export const SHOW_UNBUILT = false;

export const ALL_TRACKS = [
  { id: 'coding', name: 'Coding practice', line: 'Problems from easy to hard in 20 topics. Write Python, JavaScript, Java or C++ and run the tests right here.', to: '/me/practice/coding' },
  { id: 'aptitude', name: 'Placement aptitude', line: 'Numbers, reasoning, verbal, pseudocode and technical questions like the ones in campus tests.', to: aptLive() ? '/me/practice/aptitude' : undefined, note: `${APT_TOTAL.toLocaleString('en-IN')} questions in ${aptTopics().length} topics, with timed tests` },
  { id: 'contests', name: 'Contests', line: 'Timed contests with a leaderboard.', unbuilt: true },
  { id: 'daily', name: 'Daily practice', line: 'A short set every day across topics, to keep the habit going.', to: '/me/practice/daily', note: '2 aptitude, 1 pseudocode, 1 SQL and 1 coding question a day, about 15 minutes, with a streak' },
  { id: 'sql', name: 'SQL & data', line: 'Write SQL on practice tables and check your answer, right in your browser.', to: SQL_LIVE ? '/me/practice/sql' : undefined, note: `${(SQL_TOPICS.length * SQL_PER_TOPIC).toLocaleString('en-IN')} problems in ${SQL_TOPICS.length} topics, SQLite in your browser` },
  { id: 'mock', name: 'Mock company tests', line: 'Full practice tests in the pattern companies use for hiring.', to: '/me/practice/mock', note: 'Timed sections for numbers, reasoning, English and coding, with a full report' },
];

/** The tracks shown on Practice home, numbered in the order they show. */
export const TRACKS = ALL_TRACKS.filter((t) => SHOW_UNBUILT || !t.unbuilt).map((t, k) => ({ ...t, n: k + 1 }));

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

function Streak({ days, today }) {
  const n = streak(days, today);
  return (
    <section className="px-card" data-testid="px-streak">
      <span className="small muted">Streak</span>
      <span className="px-big">{countOf(n, 'day')}</span>
      <span className="px-days" aria-label="Last 7 days">
        {lastWeek(days, today).map((d) => <span key={d.day} className="px-day" data-on={d.done || undefined} data-today={d.today || undefined} title={`${d.day}${d.done ? ': solved' : ''}`} />)}
      </span>
      <span className="xs muted">Solve one problem a day to keep it going.</span>
    </section>
  );
}

function Week({ week, goal }) {
  const pct = Math.min(100, Math.round((week / Math.max(1, goal)) * 100));
  return (
    <section className="px-card" data-testid="px-week">
      <span className="small muted">This week</span>
      <span className="px-big">{week}<span className="small muted"> / {goal} solved</span></span>
      <span className="px-bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="This week's goal"><span style={{ width: `${pct}%` }} /></span>
      <span className="xs muted">{week >= goal ? 'Goal reached. Well done.' : `${goal - week} more to reach this week’s goal.`}</span>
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

function Track({ t, solvedCount }) {
  if (t.to) {
    const pct = PROBLEMS.length ? Math.round((solvedCount / PROBLEMS.length) * 100) : 0;
    return (
      <Link className="px-card" to={t.to} data-testid={`px-track-${t.id}`}>
        <span className="row g8" style={{ justifyContent: 'space-between' }}><span className="px-num">{t.n}</span><span className="px-tag px-tag-live">Live</span></span>
        <strong className="px-card-title">{t.name}</strong>
        <span className="small muted">{t.line}</span>
        {t.id === 'coding' ? (
          <>
            <span className="px-bar" aria-hidden="true"><span style={{ width: `${pct}%` }} /></span>
            <span className="xs muted">{solvedCount.toLocaleString('en-IN')} of {PROBLEMS.length.toLocaleString('en-IN')} solved · {PLANNED.toLocaleString('en-IN')} problems</span>
          </>
        ) : t.note && <span className="xs muted">{t.note}</span>}
        <span className="lp-go row g4" style={{ fontWeight: 600 }}>Start practising <IcArrowRight size={16} /></span>
      </Link>
    );
  }
  return (
    <div className="px-card" data-testid={`px-track-${t.id}`}>
      <span className="row g8" style={{ justifyContent: 'space-between' }}><span className="px-num">{t.n}</span><span className="px-tag px-tag-soon">Coming soon</span></span>
      <strong className="px-card-title">{t.name}</strong>
      <span className="small muted">{t.line}</span>
    </div>
  );
}

export default function PracticeHome() {
  const c = useCoding();
  const rm = useRoadmaps();
  const solved = useMemo(() => new Set(c.solved), [c.solved]);
  const challenge = todaysChallenge(c.today);
  return (
    <div className="stack g20">
      <MeHead title="Practice" sub="Practice for interviews, tests and contests, all in one place, free." />
      {c.error && <p className="error" role="alert">{c.error}</p>}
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
          {TRACKS.map((t) => <li key={t.id}><Track t={t} solvedCount={c.solved.length} /></li>)}
        </ul>
      </section>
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
