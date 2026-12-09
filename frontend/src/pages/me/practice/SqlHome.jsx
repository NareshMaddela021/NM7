// SQL Practice (/me/practice/sql?topic=&level=&q=): 10 topics (a list on the left, a scroll row on phones),
// Easy / Medium / Hard chips, search and the problem list. A live topic shows how many of its problems I solved
// ("3/50 solved") and, for the open topic, solved per level (Easy 2/20, Medium 0/20, Hard 0/10); topics whose
// problems are not in yet say Coming soon. nm7 Courses (K3): the open topic's lessons in a See how it works card (only
// live lessons are linked).
import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcSearch } from '../../../components/icons';
import { LEVELS, LEVEL_NAME, levelProgress } from '../../../lib/coding';
import { useCoding } from '../../../lib/codingStore';
import { PLAN, PER_TOPIC, SQL_TOPICS, loadTopic, solvedPerTopic, sqlTopicById } from '../../../lib/sql';
import { LevelProgress, ProblemList } from './PracticeHome';
import { TopicLessons } from '../courses/LessonLinks';
import '../../../styles/practice.css';

const CHIPS = [['all', 'All'], ...LEVELS.map((l) => [l, LEVEL_NAME[l]])];

export default function SqlHome() {
  const [params, setParams] = useSearchParams();
  const c = useCoding();
  const solved = useMemo(() => new Set(c.solved), [c.solved]);
  const done = useMemo(() => solvedPerTopic(c.solved), [c.solved]);
  const topic = sqlTopicById(params.get('topic')) || SQL_TOPICS.find((t) => t.live) || SQL_TOPICS[0];
  const level = CHIPS.some(([k]) => k === params.get('level')) ? params.get('level') : 'all';
  const q = params.get('q') || '';
  const set = (k, v) => setParams((p) => { const n = new URLSearchParams(p); if (v && v !== 'all') n.set(k, v); else n.delete(k); return n; }, { replace: true });
  const [problems, setProblems] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let on = true;
    setProblems(null); setFailed(false);
    if (topic.live) loadTopic(topic.id).then((x) => on && setProblems(x), () => on && setFailed(true));
    return () => { on = false; };
  }, [topic.id, topic.live]);
  const list = useMemo(() => {
    const words = q.trim().toLowerCase();
    return (problems || []).filter((p) => (level === 'all' || p.level === level) && (!words || `${p.code} ${p.title} ${p.text}`.toLowerCase().includes(words)));
  }, [problems, level, q]);
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="SQL & data" sub={`${(SQL_TOPICS.length * PER_TOPIC).toLocaleString('en-IN')} problems in ${SQL_TOPICS.length} topics. Write SQL on practice tables (food delivery, UPI, cricket, placements and more) and check it in your browser with SQLite.`} />
      <div className="px-layout">
        <nav className="px-topics" aria-label="Topics">
          <ol>
            {SQL_TOPICS.map((t) => (
              <li key={t.id}>
                <button type="button" aria-current={t.id === topic.id ? 'true' : undefined} onClick={() => set('topic', t.id)} data-testid={`sq-topic-${t.id}`}>
                  <span>{t.n}. {t.name}</span>
                  <span className="xs muted" data-testid={`sq-topic-done-${t.id}`}>{t.live ? `${done[t.id]}/${PER_TOPIC} solved` : 'Soon'}</span>
                </button>
              </li>
            ))}
          </ol>
        </nav>
        <section className="stack g16" aria-labelledby="sq-h-topic">
          <div className="stack g4">
            <h2 className="mcard-title" id="sq-h-topic">{topic.n}. {topic.name}</h2>
            <span className="small muted">{topic.line} {PER_TOPIC} problems: {PLAN.easy} Easy, {PLAN.medium} Medium, {PLAN.hard} Hard.</span>
          </div>
          <TopicLessons topic={topic.id} />
          {!topic.live ? (
            <div className="px-soon" data-testid="sq-soon"><strong>Coming soon</strong></div>
          ) : failed ? (
            <p className="px-note bad" role="alert">The problems did not load. Check your connection and try again.</p>
          ) : !problems ? (
            <p className="muted" role="status">Loading the problems...</p>
          ) : (
            <>
              <LevelProgress prog={levelProgress(problems, solved)} testid="sq-level-progress" />
              <div className="px-chips" role="group" aria-label="Level">
                {CHIPS.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={level === k} onClick={() => set('level', k)} data-testid={`sq-chip-${k}`}>{l}</button>)}
              </div>
              <label className="px-search"><IcSearch size={18} /><input className="input" type="search" value={q} onChange={(e) => set('q', e.target.value)} placeholder={`Search ${topic.name}`} aria-label="Search problems in this topic" /></label>
              {list.length ? <ProblemList problems={list} solved={solved} base="/me/practice/sql" /> : <span className="small muted" aria-live="polite">No problem matches. Try another word or level.</span>}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
