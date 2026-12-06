// Coding practice (/me/practice/coding?topic=&level=&q=): 20 topics (a list on the left, a scroll row on phones),
// Easy / Medium / Hard chips, search, solved per level, and the problem list. Topics without problems yet say so.
import { useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcSearch } from '../../../components/icons';
import { LEVELS, LEVEL_NAME, PLAN, PLAN_PER_TOPIC, PLANNED, TOPICS, filterProblems, levelProgress, topicById } from '../../../lib/coding';
import { useCoding } from '../../../lib/codingStore';
import { ProblemList } from './PracticeHome';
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
      <MeHead title="Coding practice" sub={`${PLANNED.toLocaleString('en-IN')} problems planned in ${TOPICS.length} topics, from easy to hard. Write Python or JavaScript and run the tests in your browser.`} />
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
          {topic.live ? (
            <>
              <div className="px-levels" data-testid="px-level-progress">
                {LEVELS.map((l) => {
                  const p = prog[l];
                  const pct = p.total ? Math.round((p.done / p.total) * 100) : 0;
                  return (
                    <div key={l} className="px-level">
                      <span className="small px-level-head"><strong className={`px-lv px-lv-${l}`}>{LEVEL_NAME[l]}</strong><span>{p.done}/{p.total}</span></span>
                      <span className="px-bar" aria-hidden="true"><span style={{ width: `${pct}%` }} /></span>
                    </div>
                  );
                })}
              </div>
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
