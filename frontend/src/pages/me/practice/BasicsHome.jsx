// Programming basics (/me/practice/basics?topic=&level=&q=): 25 topics for people new to coding, the same list,
// filters and "X of Y solved" as Coding practice, each problem on the same problem page and engine. Per topic: its
// problems (Type it, Fix it, Change it, Write it, easy to harder) and a 5-question checkpoint that gives the topic
// badge; all 25 badges give the Programming basics certificate (shown on the Job Profile only if turned on there).
import { useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcCap, IcCheck, IcSearch, IcStar } from '../../../components/icons';
import { LEVELS, LEVEL_NAME, filterProblems, levelProgress } from '../../../lib/coding';
import { BASICS_BASE, BASICS_PROBLEMS, BASICS_TOPICS, BASICS_TOTAL, TYPE_NAME, badgesOf, basicsTopicById } from '../../../lib/basics';
import { useCoding } from '../../../lib/codingStore';
import { useBasics } from '../../../lib/basicsStore';
import { LevelProgress, ProblemList } from './PracticeHome';
import { CHECKPOINT_NOTE } from './problem/BasicsParts';
import '../../../styles/practice.css';

const CHIPS = [['all', 'All'], ...LEVELS.map((l) => [l, LEVEL_NAME[l]])];

/** "Programming basics certificate": earned, or N of 25 badges. */
export function Certificate({ badges, cert }) {
  return (
    <section className="px-card" data-testid="pb-cert">
      <span className="row g8 small muted"><IcCap size={16} />Programming basics certificate</span>
      {badges.certificate
        ? <>
          <strong className="px-card-title" data-testid="pb-cert-earned">Earned: all {badges.total} topic badges</strong>
          <span className="small muted">{cert?.showOnJobProfile ? 'It is shown on your Job Profile.' : 'Only you see it. To show it on your Job Profile, turn it on in Job Profile > Privacy.'} <Link to="/me/profile#privacy">Job Profile</Link></span>
        </>
        : <>
          <strong className="px-card-title" data-testid="pb-cert-count">{badges.count} of {badges.total} topic badges</strong>
          <span className="small muted">Pass each topic’s checkpoint to get its badge. All {badges.total} give the certificate.</span>
        </>}
    </section>
  );
}

export default function BasicsHome() {
  const [params, setParams] = useSearchParams();
  const c = useCoding();
  const b = useBasics();
  const solved = useMemo(() => new Set(c.solved), [c.solved]);
  const topic = basicsTopicById(params.get('topic')) || BASICS_TOPICS[0];
  const level = CHIPS.some(([k]) => k === params.get('level')) ? params.get('level') : 'all';
  const q = params.get('q') || '';
  const set = (k, v) => setParams((p) => { const n = new URLSearchParams(p); if (v && v !== 'all') n.set(k, v); else n.delete(k); return n; }, { replace: true });
  const list = useMemo(() => filterProblems({ topic: topic.id, level, q, list: BASICS_PROBLEMS }), [topic.id, level, q]);
  const prog = levelProgress(topic.problems, solved);
  const badges = badgesOf(b.checkpoints);
  const cp = b.checkpoints[topic.id];
  const doneAll = BASICS_PROBLEMS.filter((p) => solved.has(p.id)).length;
  const types = Object.entries(TYPE_NAME).map(([k, name]) => [name, topic.problems.filter((p) => p.type === k).length]).filter(([, n]) => n);
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="Programming basics" sub={`New to coding? Start here. ${BASICS_TOTAL} short problems in ${BASICS_TOPICS.length} topics, in Python, from your first print() to classes. ${doneAll} of ${BASICS_TOTAL} solved.`} />
      <Certificate badges={badges} cert={b.certificate} />
      <div className="px-layout">
        <nav className="px-topics" aria-label="Topics">
          <ol>
            {BASICS_TOPICS.map((t) => {
              const done = t.problems.filter((p) => solved.has(p.id)).length;
              return (
                <li key={t.id}>
                  <button type="button" aria-current={t.id === topic.id ? 'true' : undefined} onClick={() => set('topic', t.id)} data-testid={`px-topic-${t.id}`}>
                    <span>{t.n}. {t.name}</span>
                    <span className="xs muted row g4">{b.checkpoints[t.id]?.passed && <IcStar size={12} label="Badge" />}{t.live ? `${done}/${t.problems.length}` : 'Soon'}</span>
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>
        <section className="stack g16" aria-labelledby="px-h-topic">
          <div className="stack g4">
            <h2 className="mcard-title" id="px-h-topic">{topic.n}. {topic.name}</h2>
            <span className="small muted" data-testid="pb-topic-count">{topic.count} problems: {types.map(([n, k]) => `${k} ${n}`).join(', ')}</span>
          </div>
          {topic.live ? (
            <>
              <LevelProgress prog={prog} testid="px-level-progress" />
              <div className="px-chips" role="group" aria-label="Level">
                {CHIPS.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={level === k} onClick={() => set('level', k)} data-testid={`px-chip-${k}`}>{l}</button>)}
              </div>
              <label className="px-search"><IcSearch size={18} /><input className="input" type="search" value={q} onChange={(e) => set('q', e.target.value)} placeholder={`Search ${topic.name}`} aria-label="Search problems in this topic" /></label>
              {list.length ? <ProblemList problems={list} solved={solved} base={BASICS_BASE} /> : <span className="small muted" aria-live="polite">No problem matches. Try another word or level.</span>}
              <section className="px-card" data-testid="pb-checkpoint-card">
                <span className="row g8 small muted"><IcStar size={16} />Checkpoint</span>
                <strong className="px-card-title">{cp?.passed ? <span className="row g8"><IcCheck size={16} />Badge earned</span> : `Check what you learned in ${topic.name}`}</strong>
                <span className="small muted">{CHECKPOINT_NOTE}{cp?.tries ? ` Best so far: ${cp.best} of 5.` : ''}</span>
                <Link className="btn btn-outline pp-self" to={`${BASICS_BASE}/checkpoint/${topic.id}`} data-testid="pb-checkpoint-go">{cp?.passed ? 'Take it again' : 'Start the checkpoint'}</Link>
              </section>
            </>
          ) : <div className="px-soon" data-testid="px-soon"><strong>Coming soon</strong></div>}
        </section>
      </div>
    </div>
  );
}
