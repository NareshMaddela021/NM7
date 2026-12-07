// A multiple-choice section of a mock company test (aptitude or verbal): one question at a time, the question map
// (palette: answered / skipped / flagged / not visited), Skip, Flag for review, Clear, Previous / Next, and Submit
// section with a confirm. Every change is saved to the server at once (onSave); the server sent the questions without
// their answers. The question, its options and the map are the aptitude test's own pieces. On a wide screen (1024px and
// up) the question scrolls on the left and the palette, its counts and Submit section stay in a panel on the right;
// on a phone they stack under the question.
import { useEffect, useRef, useState } from 'react';
import { IcArrowLeft, IcArrowRight, IcFlag } from '../../../../components/icons';
import { aptTopicById } from '../../../../lib/aptitude';
import { PALETTE, mapState, paletteCounts } from '../../../../lib/mock';
import { Level } from '../PracticeHome';
import { Options, QuestionBody, QuestionMap } from '../aptitude/parts';
import useFlusher from './useFlusher';

const topicName = (id) => aptTopicById(id)?.name || id;

/** Submit-section confirm: what is answered, skipped and flagged. */
export function SubmitConfirm({ name, counts, total, last, onYes, onNo, busy, extra = '' }) {
  return (
    <div className="pp-confirm" role="alertdialog" aria-label={`Submit ${name}?`} data-testid="mk-confirm">
      <p><strong>Submit {name} now?</strong> {counts.answered + counts.flaggedAnswered} of {total} answered{extra ? ' in this section' : ''}{counts.flagged ? `, ${counts.flagged} flagged for review` : ''}. {extra ? `${extra} ` : ''}You cannot come back to {extra ? 'them' : 'this section'}. {last ? 'This ends the test.' : 'The next section starts right away.'}</p>
      <div className="px-actions">
        <button type="button" className="btn btn-signal" onClick={onYes} disabled={busy} data-testid="mk-confirm-yes">{busy ? 'Submitting...' : 'Yes, submit'}</button>
        <button type="button" className="btn btn-outline" onClick={onNo}>Keep going</button>
      </div>
    </div>
  );
}

export default function McqSection({ section, passages, onSave, onSubmit, last, busy, submitAs, flushers }) {
  const { questions } = section;
  const [items, setItems] = useState(() => section.items.map((x) => ({ ...x })));
  const [cur, setCur] = useState(0); // a resumed section opens at question 1; the palette shows what is done
  const [confirm, setConfirm] = useState(false);
  const entered = useRef(Date.now());
  const itemsRef = useRef(items);
  itemsRef.current = items;

  const patch = (k, p, save = p) => {
    setItems((xs) => xs.map((x, i) => (i === k ? { ...x, ...p } : x)));
    onSave({ qid: questions[k].qid, ...save });
  };
  /** Time on the current question so far (seconds), kept on the item. */
  const spent = (k) => {
    const now = Date.now();
    const add = Math.round((now - entered.current) / 1000);
    entered.current = now;
    return (itemsRef.current[k]?.seconds || 0) + add;
  };
  useEffect(() => {
    // the question on screen counts as visited
    if (!itemsRef.current[cur]?.visited) patch(cur, { visited: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cur]);
  const go = (to) => {
    if (to < 0 || to >= questions.length || to === cur) return;
    const s = spent(cur);
    patch(cur, { seconds: s, visited: true });
    setCur(to);
    setConfirm(false);
  };
  // Submit test: the time on the question on screen is saved first
  const curRef = useRef(cur);
  curRef.current = cur;
  useFlusher(flushers, () => patch(curRef.current, { seconds: spent(curRef.current) }));
  const q = questions[cur];
  const it = items[cur];
  const counts = paletteCounts(items);
  const flaggedAnswered = items.filter((x) => x.flagged && x.choice !== null && x.choice !== undefined).length;
  return (
    <div className="stack g12 mk-mcq" data-testid="mk-mcq">
      <div className="stack g12 mk-main" data-testid="mk-main">
      <article className="px-card ap-card" aria-label={`Question ${cur + 1}`} data-testid="mk-question">
        <div className="ap-q-head">
          <strong className="small">Question {cur + 1} of {questions.length}</strong>
          <span className="small muted">{topicName(q.topic)}</span>
          <Level level={q.level} />
          {it.flagged && <span className="ap-flagged"><IcFlag size={14} />Flagged</span>}
        </div>
        <QuestionBody q={q} passage={passages?.[q.passage]} />
        <Options q={q} chosen={it.choice} onChoose={(k) => patch(cur, { choice: k, visited: true }, { choice: k })} name="mk" />
        <div className="px-actions">
          {it.choice !== null && it.choice !== undefined && <button type="button" className="btn btn-outline" onClick={() => patch(cur, { choice: null }, { clear: true })} data-testid="mk-clear">Clear answer</button>}
          <button type="button" className="btn btn-outline" aria-pressed={!!it.flagged} onClick={() => patch(cur, { flagged: !it.flagged })} data-testid="mk-flag"><IcFlag size={16} />{it.flagged ? 'Unflag' : 'Flag for review'}</button>
        </div>
        <div className="px-nav">
          <button type="button" className="btn btn-outline" disabled={cur === 0} onClick={() => go(cur - 1)} data-testid="mk-prev"><IcArrowLeft size={16} />Previous</button>
          {cur < questions.length - 1
            ? <button type="button" className="btn btn-outline" onClick={() => go(cur + 1)} data-testid="mk-next">{it.choice === null || it.choice === undefined ? 'Skip' : 'Next'}<IcArrowRight size={16} /></button>
            : <button type="button" className="btn btn-signal" onClick={() => setConfirm(true)} data-testid="mk-finish">{submitAs ? 'Submit all sections' : 'Submit section'}</button>}
        </div>
      </article>
      </div>
      <section className="stack g8 mk-side" aria-labelledby="mk-h-map" data-testid="mk-side">
        {confirm && (
          <SubmitConfirm name={submitAs?.name || section.name} extra={submitAs?.extra} counts={{ ...counts, flaggedAnswered }} total={questions.length} last={last} busy={busy}
            onYes={() => { if (flushers) onSubmit(); else { patch(cur, { seconds: spent(cur) }); onSubmit(); } }} onNo={() => setConfirm(false)} />
        )}
        <div className="row g8 wrap" style={{ justifyContent: 'space-between' }}>
          <h2 className="small" id="mk-h-map" style={{ margin: 0 }}>Question palette</h2>
          <button type="button" className="btn btn-outline" onClick={() => setConfirm(true)} data-testid="mk-submit">{submitAs ? 'Submit all sections' : 'Submit section'}</button>
        </div>
        <ul className="ap-legend mk-legend" data-testid="mk-legend">
          {PALETTE.map(([k, label]) => <li key={k} data-state={k}><span className="mk-dot" data-state={k} aria-hidden="true" />{label}: <strong>{counts[k]}</strong></li>)}
        </ul>
        <QuestionMap items={items} cur={cur} onPick={go} stateOf={mapState} testid="mk-map" />
      </section>
    </div>
  );
}
