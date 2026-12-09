// nm7 Courses, How the web works and APIs, Try it: one request on the request tester (RequestTester.jsx), checked in
// the page against the lesson's tryIt.check (lib/lessons/web/judge.js: the method, the path, the status code and what
// the answer holds), with the hint for the common mistake when it is not right. Right opens Practise.
import { useRef, useState } from 'react';
import { IcCheckCircle, IcHelp, IcInfo } from '../../../components/icons';
import { hintFor, judge } from '../../../lib/lessons/web/judge';
import { readBack } from '../../../lib/lessons/web/tester';
import RequestTester from './RequestTester';

export default function WebTryIt({ lesson, t, onSolved, solved }) {
  const tr = lesson.tryIt;
  const [res, setRes] = useState(null); // { right, hint }
  const [hint, setHint] = useState(false);
  const wrong = useRef(0);
  const onResult = async (r) => {
    if (!r.ok) {
      wrong.current += 1;
      setRes({ right: false, hint: hintFor(tr, { error: r.error }) || t('wx.unknownHost') });
      return;
    }
    const verdict = await judge(tr.check, r.request, r.response, readBack);
    if (verdict.passed) { setRes({ right: true }); onSolved?.(wrong.current); return; }
    wrong.current += 1;
    setRes({ right: false, hint: hintFor(tr, { ...r, verdict }) });
  };
  return (
    <section className="mcard cx-try wx-try" aria-labelledby="cx-try-h">
      <h2 className="mcard-title" id="cx-try-h">{t('cx.try')}</h2>
      <p className="cx-narration" data-testid="wx-task">{tr.task}</p>
      <div className="cx-controls">
        <button type="button" className="btn btn-outline" aria-expanded={hint} onClick={() => setHint((h) => !h)} data-testid="cx-hint"><IcHelp size={16} />{hint ? t('cx.hideHint') : t('cx.hint')}</button>
      </div>
      {hint && <p className="cx-feedback cx-feedback-hint" data-testid="cx-hint-text"><IcInfo size={18} /><span>{tr.hint}</span></p>}
      <div aria-live="polite">
        {res && !res.right && <p className="cx-feedback cx-feedback-hint" data-testid="cx-try-hint"><IcInfo size={18} /><span>{res.hint}</span></p>}
        {(res?.right || (solved && !res)) && <p className="cx-feedback cx-feedback-right" data-testid="cx-try-right"><IcCheckCircle size={18} /><span><strong>{t('cx.correct')}</strong></span></p>}
      </div>
      <RequestTester start={tr.start} onResult={onResult} t={t} />
    </section>
  );
}
