// The practice problem page's left panel: Description / Hints / Solution / My submissions. A coding problem with a
// live DSA lesson on its idea links it: Review: <lesson> (nm7 Courses D3).
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { IcCheck, IcChevronDown, IcLock, IcX } from '../../../../components/icons';
import { examplesOf, hintsOf, similarOf, solutionNotes, solutionOf, topicById } from '../../../../lib/coding';
import { BASICS_LANGS, LANGS, langById } from '../../../../lib/coding/langs';
import { Level } from '../PracticeHome';
import { BasicsDescription, BasicsSolution } from './BasicsParts';
import { TRIES_FOR_SOLUTION, wrongTries } from '../../../../lib/basics';
import { codingReviewLesson } from '../../../../lib/lessons/links';
import { ReviewLesson } from '../../courses/LessonLinks';

export const LEFT_TABS = [['desc', 'Description'], ['hints', 'Hints'], ['solution', 'Solution'], ['subs', 'My submissions']];

/** Hint 1..3, one open at a time. */
export function Hints({ hints, idPrefix = 'pp-hint' }) {
  const [open, setOpen] = useState(-1);
  if (!hints.length) return <p className="muted small">No hints for this problem yet.</p>;
  return (
    <div className="pp-acc" data-testid="pp-hints">
      {hints.map((h, k) => (
        <div key={k} className="pp-acc-item">
          <button type="button" className="pp-acc-btn" aria-expanded={open === k} aria-controls={`${idPrefix}-${k}`} onClick={() => setOpen(open === k ? -1 : k)}>
            <span>Hint {k + 1}</span><IcChevronDown size={16} />
          </button>
          {open === k && <p className="pp-acc-body" id={`${idPrefix}-${k}`}>{h}</p>}
        </div>
      ))}
    </div>
  );
}

/** "Similar questions": each one's title (a link to it) and level; nothing when the list is empty. */
export function SimilarList({ items, base = '/me/practice/coding', testid }) {
  if (!items?.length) return null;
  return (
    <div className="stack g8" data-testid={testid}>
      <strong className="small">Similar questions</strong>
      <ul className="pp-similar">
        {items.map((s) => <li key={s.id}><Link to={`${base}/${s.id}`}>{s.title}</Link><Level level={s.level} /></li>)}
      </ul>
    </div>
  );
}

/** The problem's statement. exam: a timed test (mock company tests) shows no hints and no links to other problems. */
export function Description({ p, solved, exam = false, inCourse = false, hints = true }) {
  const t = topicById(p.topic);
  const examples = examplesOf(p);
  const similar = similarOf(p);
  return (
    <div className="stack g16" data-testid="pp-desc">
      <h1 className="pp-title">{p.code ? `${p.code}. ` : ''}{p.title}</h1>
      <div className="row g8 wrap">
        <Level level={p.level} />
        {t && <span className="px-tag">{t.name}</span>}
        {(p.tags || []).map((x) => <span key={x} className="px-tag">{x}</span>)}
        {solved && <span className="px-solved" data-testid="px-solved"><IcCheck size={14} />Solved</span>}
      </div>
      <p className="px-text">{p.text}</p>
      {examples.map((e, k) => (
        <div key={k} className="stack g4">
          <strong className="small">Example {k + 1}</strong>
          {e.text
            ? <pre className="px-pre px-code">{e.text}</pre>
            : (
              <div className="pp-example">
                <p><strong>Input: </strong><code>{e.input}</code></p>
                <p><strong>Output: </strong><code>{e.output}</code></p>
                {e.explanation && <p><strong>Explanation: </strong>{e.explanation}</p>}
              </div>
            )}
        </div>
      ))}
      {p.constraints && <div className="stack g4"><strong className="small">Constraints</strong><pre className="px-pre">{p.constraints}</pre></div>}
      {p.followUp && <div className="stack g4"><strong className="small">Follow-up</strong><p className="px-text">{p.followUp}</p></div>}
      {!exam && hints && hintsOf(p).length > 0 && <div className="stack g8"><strong className="small">Hints</strong><Hints hints={hintsOf(p)} idPrefix="pp-dhint" /></div>}
      {!exam && !inCourse && <SimilarList items={similar} />}
    </div>
  );
}

function Solution({ p, lang, solved }) {
  const [show, setShow] = useState(false);
  const [ask, setAsk] = useState(false);
  if (!solved && !show) {
    return (
      <div className="stack g12" data-testid="pp-solution-locked">
        <p className="row g8"><IcLock size={18} /><strong>Solve it first to see the solution.</strong></p>
        <p className="muted small">Trying on your own, with the hints, is how the practice sticks.</p>
        {ask ? (
          <div className="pp-confirm" role="group" aria-label="Show the solution?">
            <p>Are you sure? You can still solve it after, but it counts for less practice.</p>
            <div className="row g8 wrap">
              <button type="button" className="btn btn-ink" onClick={() => setShow(true)} data-testid="pp-solution-yes">Yes, show it</button>
              <button type="button" className="btn btn-outline" onClick={() => setAsk(false)}>Cancel</button>
            </div>
          </div>
        ) : <button type="button" className="btn btn-outline pp-self" onClick={() => setAsk(true)} data-testid="pp-solution-anyway">Show solution anyway</button>}
      </div>
    );
  }
  return <SolutionBody p={p} lang={lang} />;
}

/** The written solution's code only: a tab per language that has one (the coding layout's Tutorial ends with it). */
export function SolutionCode({ p, lang }) {
  const have = (p.kind === 'stdio' ? BASICS_LANGS : LANGS).filter((l) => solutionOf(p, l.id));
  const [pick, setPick] = useState(have.some((l) => l.id === lang) ? lang : have[0]?.id);
  if (!have.length) return <p className="muted" data-testid="pp-solution">No written solution for this problem yet. The hints point the way.</p>;
  const shown = have.some((l) => l.id === pick) ? pick : have[0].id;
  return (
    <div className="stack g4" data-testid="pp-solution">
      <div className="pp-cases" role="tablist" aria-label="Solution language">
        {have.map((l) => <button key={l.id} type="button" role="tab" aria-selected={shown === l.id} className="pp-case" onClick={() => setPick(l.id)} data-testid={`pp-sol-${l.id}`}>{l.label}</button>)}
      </div>
      <pre className="px-pre px-code" data-testid="pp-sol-code">{solutionOf(p, shown)}</pre>
    </div>
  );
}

/** "First do this. Then that." -> ["First do this.", "Then that."]: the Tutorial's steps from a written explanation. */
export const stepsOf = (text) => String(text || '').split(/(?<=[.!?])\s+(?=[A-Z0-9(`'"])/).map((x) => x.trim()).filter(Boolean);

/** The written solution: a tab per language that has one, then How it works, Time / Space and a Common mistake. */
export function SolutionBody({ p, lang }) {
  const have = (p.kind === 'stdio' ? BASICS_LANGS : LANGS).filter((l) => solutionOf(p, l.id));
  const [pick, setPick] = useState(have.some((l) => l.id === lang) ? lang : have[0]?.id);
  if (!have.length) return <p className="muted" data-testid="pp-solution">No written solution for this problem yet. The hints point the way.</p>;
  const shown = have.some((l) => l.id === pick) ? pick : have[0].id;
  const notes = solutionNotes(p, p.kind === 'stdio' ? shown : undefined);
  return (
    <div className="stack g12" data-testid="pp-solution">
      <div className="stack g4">
        <div className="pp-cases" role="tablist" aria-label="Solution language">
          {have.map((l) => <button key={l.id} type="button" role="tab" aria-selected={shown === l.id} className="pp-case" onClick={() => setPick(l.id)} data-testid={`pp-sol-${l.id}`}>{l.label}</button>)}
        </div>
        <pre className="px-pre px-code" data-testid="pp-sol-code">{solutionOf(p, shown)}</pre>
      </div>
      {notes.how && <div className="stack g4"><strong className="small">{p.kind === 'stdio' ? `Notes for ${langById(shown).label}` : 'How it works'}</strong><p className="px-text" data-testid="pp-sol-notes">{notes.how}</p></div>}
      {(notes.time || notes.space) && (
        <dl className="pp-cost">
          {notes.time && <div><dt className="small muted">Time</dt><dd><code>{notes.time}</code></dd></div>}
          {notes.space && <div><dt className="small muted">Space</dt><dd><code>{notes.space}</code></dd></div>}
        </dl>
      )}
      {notes.commonMistake && <div className="pp-mistake" data-testid="pp-mistake"><strong className="small">Common mistake</strong><p>{notes.commonMistake}</p></div>}
    </div>
  );
}

const VERDICT = { accepted: 'Accepted', wrong: 'Wrong answer', error: 'Error' };
const when = (ms) => { try { return new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch { return ''; } };

function Submissions({ list }) {
  if (!list.length) return <p className="muted" data-testid="pp-subs">No submissions yet. Press Submit to check your code against every test.</p>;
  return (
    <ul className="pp-subs" data-testid="pp-subs">
      {list.map((s, k) => (
        <li key={k} className="pp-sub">
          <span className={`pp-verdict ${s.verdict === 'accepted' ? 'ok' : 'bad'}`}>{s.verdict === 'accepted' ? <IcCheck size={14} /> : <IcX size={14} />}{VERDICT[s.verdict] || s.verdict}</span>
          <span>{langById(s.lang).label}</span>
          <span>{s.passed} / {s.total} tests</span>
          <span className="muted small">{s.at ? when(s.at) : ''}</span>
        </li>
      ))}
    </ul>
  );
}

export default function Question({ p, tab, setTab, lang, saved, onSawSolution = () => {}, inCourse = false }) {
  const solved = !!saved?.solved;
  const basics = p.group === 'basics';
  const locked = basics ? !solved && !saved?.sawSolution : !solved;
  // nm7 Courses D3: Review: <lesson> (a live DSA, visually lesson), suggested in a note after 2 wrong Submits like SQL
  const review = basics ? null : codingReviewLesson(p);
  const nudge = !!review && !solved && wrongTries(saved?.submissions) >= TRIES_FOR_SOLUTION;
  return (
    <section className="pp-pane pp-question" aria-label="The question">
      <div className="pp-tabs-wrap"><div className="pp-tabs" role="tablist" aria-label="Question">
        {LEFT_TABS.map(([k, label]) => (
          <button key={k} type="button" role="tab" id={`pp-lt-${k}`} aria-selected={tab === k} aria-controls="pp-left-body" className="pp-tab" onClick={() => setTab(k)} data-testid={`pp-tab-${k}`}>
            {k === 'solution' && locked && <IcLock size={14} />}{k === 'subs' ? <><span className="pp-lt-long">{label}</span><span className="pp-lt-short">Submissions</span></> : label}
          </button>
        ))}
      </div></div>
      <div className="pp-body" id="pp-left-body" role="tabpanel" aria-labelledby={`pp-lt-${tab}`}>
        {tab === 'desc' && review && !inCourse && <ReviewLesson lesson={review} nudge={nudge} />}
        {tab === 'desc' && (basics ? <BasicsDescription p={p} solved={solved} lang={lang} /> : <Description p={p} solved={solved} inCourse={inCourse} />)}
        {tab === 'hints' && <Hints hints={hintsOf(p)} />}
        {tab === 'solution' && (basics
          ? <BasicsSolution key={p.id} saved={saved} onSaw={onSawSolution}><SolutionBody p={p} lang={lang} /></BasicsSolution>
          : <Solution key={p.id} p={p} lang={lang} solved={solved} />)}
        {tab === 'subs' && <Submissions list={saved?.submissions || []} />}
      </div>
    </section>
  );
}
