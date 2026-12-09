// Coding practice (/me/practice/coding?topic=&level=&q=): 20 topics (a list on the left, a scroll row on phones),
// Easy / Medium / Hard chips, search, solved per level, and the problem list. Topics without problems yet say so.
// A topic with live DSA, visually lessons shows See how it works (nm7 Courses D3).
import { useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcSearch } from '../../../components/icons';
import { LEVELS, LEVEL_NAME, PLAN, PLAN_PER_TOPIC, PLANNED, TOPICS, filterProblems, levelProgress, topicById } from '../../../lib/coding';
import { useCoding } from '../../../lib/codingStore';
import { LevelProgress, ProblemList } from './PracticeHome';
import { TopicLessons } from '../courses/LessonLinks';
import '../../../styles/practice.css';

const CHIPS = [['all', 'All'], ...LEVELS.map((l) => [l, LEVEL_NAME[l]])];

export default function CodingHome() {
  const [params, setParams] = useSearchParams();
  const c = useCoding();
  const solved = useMemo(() => new Set(c.solved), [c.solved]);
  const topic = topicById(params.get('topic')) || TOPICS.find((t) => t.live) || TOPICS[0];
  const level = CHIPS.some(([k]) => k === params.get('level')) ? params.get('level') : 'all';
  const q = params.get('q') || '';
  const set = (k, v) => setParams((p) => { const n = new URLSearchParams(p); if (v && v !== 'all') n.set(k, v); else n.delete(k); return n; }, { replace: true });
  const list = useMemo(() => filterProblems({ topic: topic.id, level, q }), [topic.id, level, q]);
  const prog = levelProgress(topic.problems, solved);
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="Coding practice" sub={`${PLANNED.toLocaleString('en-IN')} problems in ${TOPICS.length} topics, from easy to hard. Write Python, JavaScript, Java or C++ and run the tests right here.`} />
      <p className="small muted" data-testid="px-basics-link">New to coding? Start with <Link to="/me/practice/basics">Programming basics</Link>.</p>
      <div className="px-layout">
        <nav className="px-topics" aria-label="Topics">
          <ol>
            {TOPICS.map((t) => {
              const done = t.problems.filter((p) => solved.has(p.id)).length;
              return (
                <li key={t.id}>
                  <button type="button" aria-current={t.id === topic.id ? 'true' : undefined} onClick={() => set('topic', t.id)} data-testid={`px-topic-${t.id}`}>
                    <span>{t.n}. {t.name}</span>
                    <span className="xs muted">{t.live ? `${done}/${t.problems.length}` : 'Soon'}</span>
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>
        <section className="stack g16" aria-labelledby="px-h-topic">
          <div className="stack g4">
            <h2 className="mcard-title" id="px-h-topic">{topic.n}. {topic.name}</h2>
            <span className="small muted">{PLAN_PER_TOPIC} problems: {PLAN.easy} Easy, {PLAN.medium} Medium, {PLAN.hard} Hard</span>
          </div>
          <TopicLessons topic={topic.id} course="dsa" />
          {topic.live ? (
            <>
              <LevelProgress prog={prog} testid="px-level-progress" />
              <div className="px-chips" role="group" aria-label="Level">
                {CHIPS.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={level === k} onClick={() => set('level', k)} data-testid={`px-chip-${k}`}>{l}</button>)}
              </div>
              <label className="px-search"><IcSearch size={18} /><input className="input" type="search" value={q} onChange={(e) => set('q', e.target.value)} placeholder={`Search ${topic.name}`} aria-label="Search problems in this topic" /></label>
              {list.length ? <ProblemList problems={list} solved={solved} /> : <span className="small muted" aria-live="polite">No problem matches. Try another word or level.</span>}
            </>
          ) : (
            <div className="px-soon" data-testid="px-soon">
              <strong>Coming soon ({PLAN_PER_TOPIC} problems: {PLAN.easy} Easy, {PLAN.medium} Medium, {PLAN.hard} Hard)</strong>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
