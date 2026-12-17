// nm7 Courses, the side playground for DSA (and Programming basics) lessons (PR L2): the coding practice editor
// (PracticeEditor) running a whole Python or JavaScript program in this browser (lib/coding/run.js runStdio, the same
// engines as Coding practice), starting from this lesson's Try it function in my coding language. Run shows what the
// program prints for the optional input; nothing is checked or saved.
import { useEffect, useRef, useState } from 'react';
import { IcPlay, IcStop } from '../../../../components/icons';
import { runStdio, warmUp } from '../../../../lib/coding/run';
import { usePracticePrefs } from '../../../../lib/practicePrefs';
import PracticeEditor from '../../practice/problem/PracticeEditor';
import CodeEditor from '../../../playground/CodeEditor';

export const PG_LANGS = [{ id: 'python', label: 'Python', file: 'main.py', note: '# Call your function here and print what it returns.' },
  { id: 'javascript', label: 'JavaScript', file: 'main.js', note: '// Call your function here and print what it returns with console.log.' }];
export const startCode = (lesson, lang) => {
  const L = PG_LANGS.find((l) => l.id === lang) || PG_LANGS[0];
  const s = lesson.tryIt?.starter?.[L.id];
  return typeof s === 'string' && s.trim() ? `${s.replace(/\s+$/, '')}\n\n${L.note}\n` : `${L.note}\n`;
};
const STATUS_KEY = { timeout: 'dx.timeout', loadfail: 'dx.loadfail', stopped: 'cx.stopped' };

export default function CodePlayground({ lesson, t, Editor = CodeEditor, run = runStdio }) {
  const [prefs] = usePracticePrefs();
  const [lang, setLang] = useState(() => (PG_LANGS.some((l) => l.id === prefs.lang) ? prefs.lang : 'python'));
  const [codes, setCodes] = useState(() => Object.fromEntries(PG_LANGS.map((l) => [l.id, startCode(lesson, l.id)])));
  const [version, setVersion] = useState(0);
  const [input, setInput] = useState('');
  const [res, setRes] = useState(null); // { out, error }
  const [running, setRunning] = useState(false);
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  useEffect(() => { if (run === runStdio) warmUp(lang); }, [lang, run]);
  const L = PG_LANGS.find((l) => l.id === lang);
  const go = async () => {
    job.current?.stop();
    setRunning(true);
    setRes(null);
    const r = run({ lang, code: codes[lang], p: {}, cases: [{ args: [input] }] });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    if (out.status !== 'ok') { setRes({ error: STATUS_KEY[out.status] ? t(STATUS_KEY[out.status]) : out.error || t('cx.oops') }); return; }
    const c = out.cases?.[0] || {};
    setRes({ out: String(c.got ?? ''), error: String(c.error || '') });
  };
  const reset = () => { setCodes((c) => ({ ...c, [lang]: startCode(lesson, lang) })); setVersion((n) => n + 1); setRes(null); };
  return (
    <div className="stack g12 pg-code" data-testid="pg-code-pg">
      <div className="pp-pane cx-try-editor">
        <PracticeEditor toolsLabel={t('cx.tools')} picker={{ label: t('pg.lang'), value: lang, options: PG_LANGS, onChange: setLang, testid: 'pg-lang' }}
          onReset={reset} resetTestid="pg-reset" resetLabel={t('pg.reset')} file={L.file} text={codes[lang]} docKey={`pg:${lesson.id}:${lang}:${version}`}
          onChange={(text) => setCodes((c) => ({ ...c, [lang]: text }))} tabSize={4} label={L.label} loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')}
          plain={{ testid: 'pg-code' }} Editor={Editor} />
      </div>
      <label className="stack g4 small">
        <span>{t('pg.input')}</span>
        <textarea className="px-code pg-input" rows={2} value={input} onChange={(e) => setInput(e.target.value)} spellCheck={false} autoCapitalize="off" data-testid="pg-input" />
      </label>
      <div className="cx-controls">
        {running
          ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); setRunning(false); }} data-testid="pg-stop"><IcStop size={16} />{t('cx.stop')}</button>
          : <button type="button" className="btn btn-ink" onClick={go} data-testid="pg-run"><IcPlay size={16} />{t('pg.run')}</button>}
      </div>
      <section className="stack g4" aria-live="polite" aria-label={t('pg.output')}>
        <h3 className="dx-h">{t('pg.output')}</h3>
        {!res && <p className="small muted" data-testid="pg-empty">{t('pg.noOutput')}</p>}
        {res && <pre className="pg-out" data-testid="pg-out">{res.out || (res.error ? '' : t('pg.printedNothing'))}</pre>}
        {res?.error && <pre className="cx-error" data-testid="pg-error">{res.error}</pre>}
      </section>
    </div>
  );
}
