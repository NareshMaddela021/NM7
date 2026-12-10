// nm7 Courses, AI basics for everyone, Try it: one of four small games. Every answer, chance and reply is pre-written
// lesson data (lib/lessons/ai/play.js judges it); nothing calls a model. Right tells the page (onSolved with the wrong
// tries before it), which opens Practise.
//   nextWord   think like an LLM: rounds of "which word comes next?"; after each pick the chances (top highlighted,
//              my pick outlined) and a short why; pass `pass` of the rounds (2 of 3), else Try again
//   findFact   an AI answer cut into sentences: tap the made-up one; a wrong tap says that part is true
//   workbench  improve a weak ask step by step: each step offers changes; a good one shows the better pre-written ask
//              and answer, a weak one says why it would not help; done when every step has its good change
//   sort       sort cards into two groups (e.g. safe or not safe to paste), then Check: wrong cards show why
import { useEffect, useRef, useState } from 'react';
import { IcCheck, IcCheckCircle, IcInfo, IcRefresh, IcSpark, IcUser, IcX, IcArrowRight } from '../../../components/icons';
import { barsOf, benchAt, benchChoice, factRight, roundRight, roundsPassed, sortResults, topWord } from '../../../lib/lessons/ai/play';
import { Bars } from './AiScene';
import '../../../styles/aicourse.css';

function Right({ children }) {
  return <p className="cx-feedback cx-feedback-right" role="status" data-testid="ai-try-right"><IcCheckCircle size={18} /><span>{children}</span></p>;
}
function Wrong({ children, testid = 'ai-try-wrong' }) {
  return <p className="cx-feedback cx-feedback-wrong" role="status" data-testid={testid}><IcX size={18} /><span>{children}</span></p>;
}

/** Calls onSolved once, with the wrong tries so far. */
function useSolve(onSolved) {
  const sent = useRef(false);
  return (tries) => { if (!sent.current) { sent.current = true; onSolved?.(tries); } };
}

function NextWord({ tr, t, solve, solved }) {
  const [round, setRound] = useState(0);
  const [picks, setPicks] = useState([]);
  const [tries, setTries] = useState(0);
  const rounds = tr.rounds;
  const r = rounds[round];
  const picked = picks[round];
  const finished = picks.length === rounds.length && round === rounds.length;
  const results = rounds.map((x, k) => (picks[k] === undefined ? false : roundRight(x, picks[k])));
  const right = results.filter(Boolean).length;
  const passed = finished && roundsPassed(tr, results);
  useEffect(() => { if (passed) solve(tries); }, [passed]); // eslint-disable-line react-hooks/exhaustive-deps
  const again = () => { setRound(0); setPicks([]); setTries((n) => n + 1); };
  if (finished) {
    return (
      <div className="stack g12" data-testid="ai-next-done">
        {passed ? <Right><strong>{t('ai.passed', { d: right, n: rounds.length })}</strong> {t('ai.done')}</Right>
          : <Wrong>{t('ai.failed', { d: right, n: rounds.length, p: tr.pass || rounds.length })}</Wrong>}
        {!passed && <div className="cx-controls"><button type="button" className="btn btn-ink" onClick={again} data-testid="ai-again"><IcRefresh size={16} />{t('ai.again')}</button></div>}
      </div>
    );
  }
  const top = topWord(r.bars);
  const bars = barsOf(r.bars).map((b) => ({ ...b, top: picked !== undefined && b.w === top, picked: b.w === picked, yours: true }));
  return (
    <div className="stack g12" data-testid="ai-next">
      <span className="small muted" data-testid="ai-round">{t('ai.round', { n: round + 1, m: rounds.length })}</span>
      <p className="ai-chips ai-try-text" data-testid="ai-round-text">
        {r.text.split(/\s+/).map((w, i) => <span key={i} className="ai-chip" data-s="given">{w}</span>)}
        <span className="ai-chip ai-chip-blank" data-s={picked === undefined ? 'blank' : roundRight(r, picked) ? 'new' : 'wrong'}>{picked ?? ' '}</span>
      </p>
      <div className="cx-options" role="group" aria-label={t('ai.pickWord')}>
        {r.options.map((o) => {
          const state = picked !== undefined && (o === top ? 'right' : o === picked ? 'wrong' : '');
          return (
            <button key={o} type="button" className="cx-option" data-state={state || undefined} aria-pressed={picked === o} disabled={picked !== undefined} onClick={() => setPicks((p) => { const n = [...p]; n[round] = o; return n; })} data-testid={`ai-opt-${o}`}>
              {state === 'right' && <IcCheck size={16} />}{state === 'wrong' && <IcX size={16} />}{o}
            </button>
          );
        })}
      </div>
      {picked !== undefined && (
        <>
          <Bars bars={bars} grown t={t} />
          <p className="cx-feedback cx-feedback-hint" data-testid="ai-why"><IcInfo size={18} /><span><strong>{t('ai.why')}:</strong> {r.why}</span></p>
          <div className="cx-controls">
            <button type="button" className="btn btn-ink" onClick={() => setRound((n) => n + 1)} data-testid="ai-next-round">
              {round + 1 < rounds.length ? t('ai.nextRound') : t('ai.seeResult')}<IcArrowRight size={16} />
            </button>
          </div>
        </>
      )}
      {solved && picks.length === 0 && <Right>{t('ai.done')}</Right>}
    </div>
  );
}

function FindFact({ tr, t, solve, solved }) {
  const [tapped, setTapped] = useState([]); // sentence indexes tapped, in order
  const found = tapped.some((k) => factRight(tr, k));
  const last = tapped[tapped.length - 1];
  const tap = (k) => {
    if (found || tapped.includes(k)) return;
    setTapped((x) => [...x, k]);
    if (factRight(tr, k)) solve(tapped.length);
  };
  return (
    <div className="stack g12" data-testid="ai-fact">
      <div className="ai-chat">
        {tr.ask && <div className="ai-msg" data-from="you"><span className="ai-msg-who"><IcUser size={14} /></span><p>{tr.ask}</p></div>}
        <div className="ai-msg" data-from="ai">
          <span className="ai-msg-who"><IcSpark size={14} /></span>
          <p className="ai-sentences" role="group" aria-label={t('ai.tapFact')}>
            {tr.sentences.map((s, k) => {
              const state = tapped.includes(k) ? (s.made ? 'made' : 'true') : found && s.made ? 'made' : '';
              return (
                <button key={k} type="button" className="ai-sentence" data-state={state || undefined} aria-pressed={tapped.includes(k)} disabled={found} onClick={() => tap(k)} data-testid={`ai-sentence-${k}`}>
                  {s.text}
                </button>
              );
            })}
          </p>
        </div>
      </div>
      <p className="small muted">{t('ai.tapFact')}</p>
      {found && <Right><strong>{t('ai.factRight')}</strong> {tr.why}</Right>}
      {!found && last !== undefined && <Wrong>{t('ai.factWrong')}{tr.sentences[last].why ? ` ${tr.sentences[last].why}` : ''}{tr.hint ? ` ${tr.hint}` : ''}</Wrong>}
      {solved && !tapped.length && <Right>{t('ai.done')}</Right>}
    </div>
  );
}

function Workbench({ tr, t, solve, solved }) {
  const [done, setDone] = useState(0); // steps with their good change chosen
  const [tried, setTried] = useState([]); // weak changes tried on the current step
  const [wrong, setWrong] = useState(0);
  const [last, setLast] = useState(null); // the last choice: { good, why }
  const steps = tr.steps;
  const cur = benchAt(tr, done);
  const finished = done === steps.length;
  const choose = (k) => {
    const o = benchChoice(tr, done, k);
    if (!o) return;
    setLast({ good: !!o.good, why: o.why || '' });
    if (o.good) {
      setTried([]);
      setDone((d) => d + 1);
      if (done + 1 === steps.length) solve(wrong);
    } else {
      setTried((x) => [...x, k]);
      setWrong((n) => n + 1);
    }
  };
  return (
    <div className="stack g12" data-testid="ai-bench">
      <div className="ai-bench">
        <section className="ai-textbox" data-testid="ai-bench-prompt">
          <span className="ai-cap">{t('ai.bench.prompt')}</span>
          <p className="ai-ask" key={`p${done}`}>{cur.prompt}</p>
        </section>
        <section className="ai-textbox ai-answer" data-testid="ai-bench-answer">
          <span className="ai-cap">{t('ai.bench.answer')}</span>
          <p className="ai-reply" key={`a${done}`}>{cur.answer}</p>
        </section>
      </div>
      {last && (last.good ? <Right><strong>{t('ai.bench.better')}</strong> {last.why}</Right> : <Wrong testid="ai-bench-weak"><strong>{t('ai.bench.notBetter')}</strong> {last.why}</Wrong>)}
      {!finished ? (
        <section className="stack g8" aria-labelledby="ai-bench-q">
          <span className="small muted" data-testid="ai-bench-step">{t('ai.bench.step', { n: done + 1, m: steps.length })}</span>
          <strong id="ai-bench-q">{steps[done].question || t('ai.bench.choose')}</strong>
          <div className="cx-options ai-bench-options" role="group" aria-labelledby="ai-bench-q">
            {steps[done].options.map((o, k) => (
              <button key={o.text} type="button" className="cx-option" data-state={tried.includes(k) ? 'wrong' : undefined} disabled={tried.includes(k)} onClick={() => choose(k)} data-testid={`ai-change-${k}`}>
                {tried.includes(k) && <IcX size={16} />}{o.text}
              </button>
            ))}
          </div>
        </section>
      ) : (
        <div className="stack g8" data-testid="ai-bench-done">
          <Right><strong>{t('ai.bench.done', { n: steps.length })}</strong> {t('ai.done')}</Right>
          <section className="ai-textbox ai-first"><span className="ai-cap">{t('ai.bench.first')}</span><p className="ai-reply">{tr.start.answer}</p></section>
        </div>
      )}
      {solved && done === 0 && <Right>{t('ai.done')}</Right>}
    </div>
  );
}

function Sort({ tr, t, solve, solved }) {
  const [picks, setPicks] = useState(() => tr.cards.map(() => null));
  const [checked, setChecked] = useState(null); // [bool] after Check
  const [wrongTries, setWrongTries] = useState(0);
  const left = picks.filter((p) => p === null).length;
  const allRight = checked && checked.every(Boolean);
  const put = (k, b) => { setChecked(null); setPicks((p) => p.map((x, i) => (i === k ? b : x))); };
  const check = () => {
    const res = sortResults(tr, picks);
    setChecked(res);
    if (res.every(Boolean)) solve(wrongTries);
    else setWrongTries((n) => n + 1);
  };
  return (
    <div className="stack g12" data-testid="ai-sort">
      <ul className="ai-sort">
        {tr.cards.map((c, k) => {
          const st = checked ? (checked[k] ? 'right' : 'wrong') : '';
          return (
            <li key={c.text} className="ai-sort-card" data-state={st || undefined} data-testid={`ai-card-${k}`}>
              <span className="ai-sort-text">{st === 'right' && <IcCheck size={16} />}{st === 'wrong' && <IcX size={16} />}{c.text}</span>
              <span className="ai-sort-bins" role="group" aria-label={c.text}>
                {tr.bins.map((b, j) => (
                  <button key={b} type="button" className="btn btn-outline ai-bin" aria-pressed={picks[k] === j} aria-label={t('ai.sort.put', { c: c.text, b })} disabled={!!allRight} onClick={() => put(k, j)} data-testid={`ai-card-${k}-bin-${j}`}>{b}</button>
                ))}
              </span>
              {st === 'wrong' && c.why && <span className="xs ai-sort-why">{c.why}</span>}
            </li>
          );
        })}
      </ul>
      {!allRight && (
        <div className="cx-controls">
          <button type="button" className="btn btn-ink" disabled={left > 0} onClick={check} data-testid="ai-sort-check">{t('ai.sort.check')}</button>
          {left > 0 && <span className="small muted" data-testid="ai-sort-left">{t('ai.sort.left', { n: left })}</span>}
        </div>
      )}
      {allRight && <Right><strong>{t('ai.sort.right')}</strong> {t('ai.done')}</Right>}
      {checked && !allRight && <Wrong>{t('ai.sort.wrong', { n: checked.filter((x) => !x).length })}</Wrong>}
      {solved && !checked && <Right>{t('ai.done')}</Right>}
    </div>
  );
}

const GAMES = { nextWord: NextWord, findFact: FindFact, workbench: Workbench, sort: Sort };

export default function AiTryIt({ lesson, t, onSolved, solved }) {
  const tr = lesson.tryIt;
  const solve = useSolve(onSolved);
  const Game = GAMES[tr?.type];
  return (
    <section className="mcard cx-try" aria-labelledby="cx-try-h" data-testid="ai-try">
      <h2 className="mcard-title" id="cx-try-h">{t('cx.try')}</h2>
      <p className="cx-narration">{tr.task}</p>
      {Game && <Game tr={tr} t={t} solve={solve} solved={solved} />}
    </section>
  );
}
