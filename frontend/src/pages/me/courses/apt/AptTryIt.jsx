// nm7 Courses, Aptitude visually: Try it. One question like a real test question, with a clock (about 45 seconds,
// shown as it runs; it never blocks: after the time a note says that in a test you would move on). The answer is a
// number typed in (6, 4.5, 1/2, ₹1,200 all read) or one of the options. A listed common wrong answer gets its own
// feedback (for example averaging or adding the days); anything else gets the lesson's hint. A right answer shows the
// full shortcut working (the lesson's method, lib/lessons/apt/methods) and opens Practise.
import { useEffect, useRef, useState } from 'react';
import { IcCheckCircle, IcClock, IcInfo, IcX } from '../../../../components/icons';
import { TRY_SECONDS, judgeTry, methodOf } from '../../../../lib/lessons/apt';
import '../../../../styles/aptitude-course.css';

const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

export default function AptTryIt({ lesson, t, onSolved, solved }) {
  const tr = lesson.tryIt;
  const limit = tr.seconds || TRY_SECONDS;
  const [text, setText] = useState('');
  const [choice, setChoice] = useState(null);
  const [res, setRes] = useState(solved ? { right: true } : null);
  const [secs, setSecs] = useState(0);
  const [took, setTook] = useState(null);
  const tries = useRef(0);
  const start = useRef(Date.now());
  const right = !!res?.right;
  useEffect(() => {
    if (right) return undefined;
    const id = setInterval(() => setSecs(Math.floor((Date.now() - start.current) / 1000)), 1000);
    return () => clearInterval(id);
  }, [right]);
  const working = methodOf(tr.method);
  const check = (e) => {
    e?.preventDefault();
    const given = tr.options ? choice : text;
    if (given === null || given === '') return;
    const r = judgeTry(tr, given);
    if (!r.notNumber) tries.current += 1;
    setRes(r);
    if (r.right) {
      setTook(Math.floor((Date.now() - start.current) / 1000));
      onSolved?.(tries.current - 1);
    }
  };
  return (
    <section className="mcard cx-try ax-try" aria-labelledby="ax-try-h" data-testid="ax-try">
      <div className="ax-try-head">
        <h2 className="mcard-title" id="ax-try-h">{t('cx.try')}</h2>
        {!right && (
          <span className="ax-clock" data-over={secs > limit || undefined} data-testid="ax-clock"><IcClock size={14} />{t('ax.clock', { s: mmss(secs), m: mmss(limit) })}</span>
        )}
      </div>
      <p className="ax-q" data-testid="ax-question">{tr.question}</p>
      {!right && secs > limit && <p className="xs muted ax-over" data-testid="ax-over">{t('ax.overTime', { m: mmss(limit) })}</p>}
      {!right && (
        <form className="ax-answer" onSubmit={check}>
          {tr.options ? (
            <div className="cx-options" role="radiogroup" aria-label={tr.question}>
              {tr.options.map((o, k) => (
                <button key={o} type="button" role="radio" aria-checked={choice === k} className="cx-option" data-state={choice === k ? 'picked' : undefined} onClick={() => setChoice(k)} data-testid={`ax-opt-${k}`}>{o}</button>
              ))}
            </div>
          ) : (
            <label className="ax-field">
              <span className="small">{t('ax.answer')}{tr.unit ? ` (${tr.unit})` : ''}</span>
              <input className="input ax-input" inputMode="decimal" autoComplete="off" value={text} onChange={(e) => setText(e.target.value)} data-testid="ax-input" />
            </label>
          )}
          <button type="submit" className="btn btn-ink" disabled={tr.options ? choice === null : !text.trim()} data-testid="ax-check">{t('ax.check')}</button>
        </form>
      )}
      {res && !res.right && (
        <p className={`cx-feedback ${res.notNumber ? 'cx-feedback-hint' : 'cx-feedback-wrong'}`} role="status" data-testid="ax-feedback">
          {res.notNumber ? <IcInfo size={18} /> : <IcX size={18} />}<span><strong>{t('ax.notYet')}.</strong> {res.feedback}</span>
        </p>
      )}
      {right && (
        <>
          <p className="cx-feedback cx-feedback-right" role="status" data-testid="ax-right">
            <IcCheckCircle size={18} /><span><strong>{t('ax.right')}.</strong> {working?.text}{took !== null ? ` ${t('ax.took', { s: mmss(took) })}` : ''}</span>
          </p>
          {working && (
            <section className="ax-working" data-testid="ax-working">
              <h3 className="dx-h">{t('ax.working')}</h3>
              <ol>{working.short.map((l) => <li key={l}>{l}</li>)}</ol>
            </section>
          )}
        </>
      )}
    </section>
  );
}
