// nm7 Courses, DSA visually, Try it: write one small function in your coding language (Python, JavaScript, Java or
// C++; it starts in the language picked on Coding practice) in the playground's editor, on the existing coding practice
// runner (lib/coding/run.js runCases: Python and JavaScript in this browser, Java and C++ on nm7's code runner, "coming
// soon" while that is off). The starter often holds the lesson's classic bug. Run and check runs the shown tests and
// the hidden ones (lib/lessons/dsa/tryit.js); when one fails, the hint for the classic bug shows. Hint any time; after
// 2 wrong runs Show the answer puts the solution in the editor (it still has to be run). Every test passing opens
// Practise.
import { useEffect, useRef, useState } from 'react';
import { IcCheckCircle, IcEye, IcHelp, IcInfo, IcPlay, IcStop, IcX } from '../../../components/icons';
import { allCases } from '../../../lib/coding/cases';
import { langById } from '../../../lib/coding/langs';
import { allPassed, runCases, warmUp } from '../../../lib/coding/run';
import { SOON } from '../../../lib/coding/runner';
import { usePracticePrefs } from '../../../lib/practicePrefs';
import { TRY_LANGS, dsaHint, tally, tryProblem } from '../../../lib/lessons/dsa/tryit';
import CodeEditor from '../../playground/CodeEditor';
import { LANG_LABEL } from './DsaScene';

const STATUS_KEY = { timeout: 'dx.timeout', loadfail: 'dx.loadfail', stopped: 'cx.stopped' };

export default function CodeTryIt({ lesson, t, onSolved, solved, Editor = CodeEditor, run: runner = runCases }) {
  const tr = lesson.tryIt;
  const p = tryProblem(lesson);
  const [prefs, setPrefs] = usePracticePrefs();
  const lang = TRY_LANGS.includes(prefs.lang) ? prefs.lang : 'python';
  const [codes, setCodes] = useState(() => ({ ...tr.starter }));
  const [version, setVersion] = useState(0);
  const [editorState, setEditorState] = useState('loading');
  const [res, setRes] = useState(null); // { out, right, hint, count } | { status, error }
  const [running, setRunning] = useState(false);
  const [wrong, setWrong] = useState(0);
  const [hint, setHint] = useState(false);
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  useEffect(() => { warmUp(lang); }, [lang]);
  const code = codes[lang] ?? '';
  const L = langById(lang);
  const run = async () => {
    job.current?.stop();
    setRunning(true);
    setRes(null);
    const r = runner({ lang, code, p, cases: allCases(p) });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    if (out.status === 'soon') { setRes({ status: 'soon', error: SOON }); return; }
    if (out.status !== 'ok' && out.status !== 'error') { setRes({ status: out.status, error: STATUS_KEY[out.status] ? t(STATUS_KEY[out.status]) : t('cx.oops') }); return; }
    const right = allPassed(out);
    setRes({ out, right, hint: right ? '' : dsaHint(tr, code, lang, out), count: out.status === 'ok' ? tally(tr, out) : null });
    if (right) onSolved?.(wrong);
    else setWrong((n) => n + 1);
  };
  const pick = (to) => { job.current?.stop(); setRunning(false); setPrefs({ lang: to }); setRes(null); };
  const showAnswer = () => { setCodes((c) => ({ ...c, [lang]: tr.solution[lang] })); setVersion((v) => v + 1); };
  const shown = res?.out?.status === 'ok' ? res.out.cases.slice(0, tr.tests.length) : [];
  return (
    <section className="mcard cx-try dx-try" aria-labelledby="cx-try-h">
      <h2 className="mcard-title" id="cx-try-h">{t('cx.try')}</h2>
      <p className="cx-narration">{tr.task}</p>
      <div className="cx-try-grid">
        <div className="stack g12 cx-try-left">
          <div className="row g8 wrap dx-try-bar">
            <label className="row g8 small">
              <span>{t('dx.language')}</span>
              <select className="input dx-try-lang" value={lang} onChange={(e) => pick(e.target.value)} data-testid="dx-try-lang">
                {TRY_LANGS.map((l) => <option key={l} value={l}>{LANG_LABEL[l]}</option>)}
              </select>
            </label>
          </div>
          <div className="cx-editor">
            {editorState === 'failed'
              ? <textarea className="px-code cx-plain-code" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => setCodes((c) => ({ ...c, [lang]: e.target.value }))} aria-label={t('dx.yourCode', { l: L.label })} data-testid="cx-code" />
              : <Editor key={`${lang}:${version}`} files={[{ name: L.file, text: code }]} active={L.file} docKey={`${lesson.id}:${lang}:${version}`} onChange={(_, text) => setCodes((c) => ({ ...c, [lang]: text }))} fontSize={14} tabSize={lang === 'javascript' ? 2 : 4}
                  label={t('dx.yourCode', { l: L.label })} loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')} onState={setEditorState} />}
          </div>
          <div className="cx-controls">
            {running
              ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />{t('cx.stop')}</button>
              : <button type="button" className="btn btn-ink" onClick={run} data-testid="cx-run"><IcPlay size={16} />{t('cx.run')}</button>}
            <button type="button" className="btn btn-outline" aria-expanded={hint} onClick={() => setHint((h) => !h)} data-testid="cx-hint"><IcHelp size={16} />{hint ? t('cx.hideHint') : t('cx.hint')}</button>
            {wrong >= 2 && !res?.right && <button type="button" className="btn btn-ghost" onClick={showAnswer} data-testid="cx-show-answer"><IcEye size={16} />{t('cx.showAnswer')}</button>}
          </div>
          {running && <p className="small muted" role="status">{t('dx.running')}</p>}
          {hint && <p className="cx-feedback cx-feedback-hint" data-testid="cx-hint-text"><IcInfo size={18} /><span>{tr.hint}</span></p>}
          {res?.status && <p className="cx-feedback cx-feedback-wrong" role="alert" data-testid="dx-try-status">{res.error}</p>}
          <div aria-live="polite">
            {res?.out && !res.right && <p className="cx-feedback cx-feedback-hint" data-testid="cx-try-hint"><IcInfo size={18} /><span>{res.hint}</span></p>}
            {(res?.right || (solved && !res?.out)) && <p className="cx-feedback cx-feedback-right" data-testid="cx-try-right"><IcCheckCircle size={18} /><span><strong>{t('cx.correct')}</strong></span></p>}
          </div>
        </div>
        <div className="stack g12 cx-try-right">
          <section className="dx-tests" aria-label={t('dx.tests')} data-testid="dx-tests">
            <h3 className="dx-h">{t('dx.tests')}</h3>
            <ol className="dx-cases">
              {tr.tests.map(([args, expected], k) => {
                const c = shown[k];
                return (
                  <li key={k} className="dx-case" data-ok={c ? String(c.ok === true) : undefined} data-testid={`dx-case-${k}`}>
                    <span className="dx-case-h">{c ? (c.ok ? <IcCheckCircle size={16} label={t('dx.passed')} /> : <IcX size={16} label={t('dx.failed')} />) : null}{t('dx.caseN', { n: k + 1 })}</span>
                    <code className="dx-case-in">{tr.params.map((x, j) => `${x.name} = ${JSON.stringify(args[j])}`).join(', ')}</code>
                    <span className="small">{t('dx.expected')}: <code>{JSON.stringify(expected)}</code></span>
                    {c && !c.ok && <span className="small">{c.error ? <span className="dx-err">{c.error}</span> : <>{t('dx.got')}: <code>{c.got || t('dx.nothing')}</code></>}</span>}
                  </li>
                );
              })}
            </ol>
            <p className="small muted" data-testid="dx-hidden">{res?.count ? t('dx.hiddenDone', { d: res.count.hiddenPassed, n: res.count.hiddenTotal }) : t('dx.hiddenTests', { n: (tr.hidden || []).length })}</p>
            {res?.out?.status === 'error' && <pre className="cx-error" data-testid="dx-error">{res.out.error}</pre>}
            {res?.count && <p className="small" data-testid="dx-tally"><strong>{t('dx.tally', { d: res.count.passed, n: res.count.total })}</strong></p>}
          </section>
        </div>
      </div>
    </section>
  );
}
