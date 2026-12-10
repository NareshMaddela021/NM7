// nm7 Courses, DSA visually (and later Programming basics), Try it: write one small function in the coding practice
// editor (practice/problem/PracticeEditor, the same editor as Coding practice: language picker, Format, Reset, Dark,
// font size, Full screen, Layouts, Focus mode, line numbers), starting in the student's coding language (remembered
// with Coding practice, lib/practicePrefs) with the lesson's starter function, on the coding practice runner
// (lib/coding/run.js runCases: Python and JavaScript in this browser, Java, C++ and C on nm7's code runner, "coming
// soon" while that is off). The picker lists Python, JavaScript, Java, C++ and C, each only when the lesson has a
// starter in it. Run runs the shown tests; Submit runs them and the hidden ones (lib/lessons/dsa/tryit.js) and, when
// one fails, shows the hint for the classic bug. Hint any time; after 2 wrong Submits Show the answer puts the solution
// in the editor (it still has to be submitted). Every test passing opens Practise.
import { useEffect, useRef, useState } from 'react';
import { IcCheckCircle, IcEye, IcHelp, IcInfo, IcPlay, IcStop, IcUpload, IcX } from '../../../components/icons';
import { allCases, startCases } from '../../../lib/coding/cases';
import { langById } from '../../../lib/coding/langs';
import { formatCode } from '../../../lib/coding/formatCode';
import { allPassed, runCases, warmUp } from '../../../lib/coding/run';
import { SOON } from '../../../lib/coding/runner';
import { TRY_LANGS, dsaHint, tally, tryProblem } from '../../../lib/lessons/dsa/tryit';
import CodeEditor from '../../playground/CodeEditor';
import PracticeEditor from '../practice/problem/PracticeEditor';
import { useTryView } from './useTryView';

const STATUS_KEY = { timeout: 'dx.timeout', loadfail: 'dx.loadfail', stopped: 'cx.stopped' };
/** The languages this lesson's Try it offers: the coding practice five, in that order, where the lesson has a starter. */
export const tryLangs = (tr) => [...TRY_LANGS, 'c'].filter((l) => typeof tr.starter?.[l] === 'string');

export default function CodeTryIt({ lesson, t, onSolved, solved, Editor = CodeEditor, run: runner = runCases }) {
  const tr = lesson.tryIt;
  const p = tryProblem(lesson);
  const v = useTryView(t);
  const langs = tryLangs(tr);
  const lang = langs.includes(v.prefs.lang) ? v.prefs.lang : langs[0];
  const [codes, setCodes] = useState(() => ({ ...tr.starter }));
  const [version, setVersion] = useState(0);
  const [res, setRes] = useState(null); // { kind, out, right, hint, count } | { status, error }
  const [running, setRunning] = useState(false);
  const [wrong, setWrong] = useState(0);
  const [hint, setHint] = useState(false);
  const job = useRef(null);
  const editor = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  useEffect(() => { warmUp(lang); }, [lang]);
  const code = codes[lang] ?? '';
  const L = langById(lang);
  const setCode = (text) => setCodes((c) => ({ ...c, [lang]: text }));
  const go = async (kind) => {
    job.current?.stop();
    setRunning(true);
    setRes(null);
    const r = runner({ lang, code, p, cases: kind === 'submit' ? allCases(p) : startCases(p) });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    if (out.status === 'soon') { setRes({ kind, status: 'soon', error: SOON }); return; }
    if (out.status !== 'ok' && out.status !== 'error') { setRes({ kind, status: out.status, error: STATUS_KEY[out.status] ? t(STATUS_KEY[out.status]) : t('cx.oops') }); return; }
    if (kind === 'run') { setRes({ kind, out }); return; } // Run: the shown tests only, nothing judged
    const right = allPassed(out);
    setRes({ kind, out, right, hint: right ? '' : dsaHint(tr, code, lang, out), count: out.status === 'ok' ? tally(tr, out) : null });
    if (right) onSolved?.(wrong);
    else setWrong((n) => n + 1);
  };
  const pick = (to) => { job.current?.stop(); setRunning(false); v.setPrefs({ lang: to }); setRes(null); };
  const showAnswer = () => { setCodes((c) => ({ ...c, [lang]: tr.solution[lang] })); setVersion((n) => n + 1); };
  const reset = () => { setCodes((c) => ({ ...c, [lang]: tr.starter[lang] })); setVersion((n) => n + 1); setRes(null); };
  const format = () => {
    const tidy = formatCode(lang, code);
    if (tidy === code || tidy.trim() === code.trim()) { v.say(t('cx.tidyCode')); return; }
    if (!editor.current?.replaceAll?.(tidy)) { setCode(tidy); setVersion((n) => n + 1); }
    v.say(t('cx.formattedCode'));
  };
  const shown = res?.out?.status === 'ok' ? res.out.cases.slice(0, tr.tests.length) : [];
  const judged = res?.kind === 'submit' && res.out;
  return (
    <section ref={v.root} className={`mcard cx-try dx-try ${v.full ? 'cx-full' : ''}`} aria-labelledby="cx-try-h" data-layout={v.layout} data-focus={v.focus ? '1' : undefined} data-testid="cx-try">
      <h2 className="mcard-title" id="cx-try-h">{t('cx.try')}</h2>
      {!v.focus && <p className="cx-narration" data-testid="cx-task">{tr.task}</p>}
      <div className="cx-try-grid">
        <div className="stack g12 cx-try-left">
          <div className="pp-pane cx-try-editor" data-testid="cx-editor">
            <PracticeEditor toolsLabel={t('cx.tools')} picker={{ label: t('dx.language'), value: lang, options: langs.map((l) => ({ id: l, label: langById(l).label })), onChange: pick, testid: 'dx-try-lang' }}
              onFormat={format} formatTestid="cx-format" formatLabel={t('cx.format')} onReset={reset} resetTestid="cx-reset" resetLabel={t('cx.reset')} view={v.view} more
              editorRef={editor} file={L.file} text={code} docKey={`${lesson.id}:${lang}:${version}`} onChange={setCode} tabSize={lang === 'javascript' ? 2 : 4}
              label={t('dx.yourCode', { l: L.label })} loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')} plain={{ testid: 'cx-code' }} Editor={Editor}>
              {v.note && <p className="px-note pp-flash" role="status" data-testid="cx-note">{v.note}</p>}
            </PracticeEditor>
          </div>
          <div className="cx-controls">
            {running
              ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); setRunning(false); }}><IcStop size={16} />{t('cx.stop')}</button>
              : <button type="button" className="btn btn-outline" onClick={() => go('run')} data-testid="cx-run"><IcPlay size={16} />{t('cx.runOnly')}</button>}
            <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={running} data-testid="cx-submit"><IcUpload size={16} />{t('cx.submit')}</button>
            <button type="button" className="btn btn-outline" aria-expanded={hint} onClick={() => setHint((h) => !h)} data-testid="cx-hint"><IcHelp size={16} />{hint ? t('cx.hideHint') : t('cx.hint')}</button>
            {wrong >= 2 && !res?.right && <button type="button" className="btn btn-ghost" onClick={showAnswer} data-testid="cx-show-answer"><IcEye size={16} />{t('cx.showAnswer')}</button>}
          </div>
          <p className="xs muted" data-testid="cx-run-help">{t('dx.runHelp')}</p>
          {running && <p className="small muted" role="status">{t('dx.running')}</p>}
          {hint && <p className="cx-feedback cx-feedback-hint" data-testid="cx-hint-text"><IcInfo size={18} /><span>{tr.hint}</span></p>}
          {res?.status && <p className="cx-feedback cx-feedback-wrong" role="alert" data-testid="dx-try-status">{res.error}</p>}
          <div aria-live="polite">
            {judged && !res.right && <p className="cx-feedback cx-feedback-hint" data-testid="cx-try-hint"><IcInfo size={18} /><span>{res.hint}</span></p>}
            {(res?.right || (solved && !judged)) && <p className="cx-feedback cx-feedback-right" data-testid="cx-try-right"><IcCheckCircle size={18} /><span><strong>{t('cx.correct')}</strong></span></p>}
          </div>
        </div>
        <div className="cx-try-right cx-results">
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
