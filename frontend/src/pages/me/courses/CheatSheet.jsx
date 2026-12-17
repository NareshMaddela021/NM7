// nm7 Courses, step 3 Cheat sheet (PR L1): one page from the lesson's extras (content/courses/<course>/extras): Key
// points, Syntax lines and Common mistakes with what to do instead, and Download PDF (made in the browser,
// lib/lessons/extras/cheatPdf.js; jsPDF loads only when pressed). Opening it counts the step as done.
import { useState } from 'react';
import { IcCheckCircle, IcDownload, IcInfo, IcX } from '../../../components/icons';

export default function CheatSheet({ lesson, course, sheet, t }) {
  const [pdf, setPdf] = useState(''); // '' | 'making' | 'failed'
  const download = async () => {
    setPdf('making');
    try {
      const { downloadCheatSheet } = await import('../../../lib/lessons/extras/cheatPdf');
      await downloadCheatSheet({ title: lesson.title, course: course?.title || '', sheet,
        words: { cheat: t('ls.cheatH'), key: t('ls.cheatKey'), syntax: t('ls.cheatSyntax'), mistakes: t('ls.cheatMistakes'), fix: t('ls.cheatFix') } }, lesson.id);
      setPdf('');
    } catch { setPdf('failed'); }
  };
  return (
    <section className="mcard ls-cheat" aria-labelledby="ls-cheat-h" data-testid="ls-cheat">
      <div className="ls-head">
        <h2 className="mcard-title" id="ls-cheat-h">{t('ls.cheatH')}</h2>
        <button type="button" className="btn btn-outline" onClick={download} disabled={pdf === 'making'} data-testid="ls-pdf">
          <IcDownload size={16} />{pdf === 'making' ? t('ls.pdfMaking') : t('ls.pdf')}
        </button>
      </div>
      {pdf === 'failed' && <p className="cx-feedback cx-feedback-wrong" role="alert">{t('ls.pdfFailed')}</p>}
      <div className="ls-cheat-grid">
        <section aria-labelledby="ls-cheat-key">
          <h3 className="dx-h" id="ls-cheat-key">{t('ls.cheatKey')}</h3>
          <ul className="ls-points">{sheet.keyPoints.map((p) => <li key={p}><IcCheckCircle size={16} /><span>{p}</span></li>)}</ul>
        </section>
        <section aria-labelledby="ls-cheat-syntax">
          <h3 className="dx-h" id="ls-cheat-syntax">{t('ls.cheatSyntax')}</h3>
          <ul className="ls-syntax">
            {sheet.syntax.map((s) => (
              <li key={s.code}><pre className="ls-code">{s.code}</pre>{s.note && <span className="small muted">{s.note}</span>}</li>
            ))}
          </ul>
        </section>
      </div>
      <section aria-labelledby="ls-cheat-mistakes">
        <h3 className="dx-h" id="ls-cheat-mistakes">{t('ls.cheatMistakes')}</h3>
        <ul className="ls-mistakes" data-testid="ls-mistakes">
          {sheet.mistakes.map((m) => (
            <li key={m.mistake}>
              <span className="ls-mistake"><IcX size={16} /><span>{m.mistake}</span></span>
              <span className="ls-fix"><IcInfo size={16} /><span><strong>{t('ls.cheatFix')}:</strong> {m.fix}</span></span>
            </li>
          ))}
        </ul>
      </section>
    </section>
  );
}
