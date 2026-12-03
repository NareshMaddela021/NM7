// Code playground STEP C: the debugger, /playground/debug, for Python and JavaScript. It records first, then steps
// (lib/playground/debug/trace.js): "Debug" runs the program once in the playground's own engine, recording every
// line it reaches (up to MAX_STEPS) with the variables there; then Step, Step over, Back, Continue (to the next
// breakpoint) and a step slider move through that recording, and the code view shows the current line. Breakpoints:
// tap a line number. The AI tutor can explain an error. Its own lazy chunk; acorn loads only for JavaScript.
import { useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import Header from '../../../components/Header';
import { headerLabels, useLang } from '../../../lib/i18n';
import { runWorker } from '../../../lib/playground/run';
import { ENGINES, PYODIDE_BASE } from '../../../lib/playground/engines';
import { MAX_STEPS, nextStop, outputAt, readTrace, stepOver } from '../../../lib/playground/debug/trace';
import { pyTrace } from '../../../lib/playground/debug/pytrace';
import PG from '../../../i18n/playground.json';
import CodeEditor from '../CodeEditor';
import ModeNav, { learnT } from '../ModeNav';
import TutorPanel from '../tutor/TutorPanel';
import '../../../styles/playground.css';
import '../../../styles/playground-learn.css';

export const SAMPLES = {
  python: { file: 'main.py', input: 'Asha', code: 'def average(marks):\n    total = 0\n    for m in marks:\n        total += m\n    return total / len(marks)\n\nname = input()\nmarks = [78, 85, 92]\nresult = average(marks)\nprint(name, "has an average of", round(result, 1))\n' },
  javascript: { file: 'main.js', input: 'Ravi', code: 'function average(marks) {\n  let total = 0;\n  for (const m of marks) {\n    total += m;\n  }\n  return total / marks.length;\n}\n\nconst name = readLine();\nconst marks = [78, 85, 92];\nconst result = average(marks);\nconsole.log(name, "has an average of", result.toFixed(1));\n' },
};

export default function DebugPage() {
  const [t0, lang] = useLang();
  const t = useMemo(() => learnT(lang, PG), [lang]);
  const [language, setLanguage] = useState('python');
  const [code, setCode] = useState(SAMPLES.python.code);
  const [stdin, setStdin] = useState(SAMPLES.python.input);
  const [docKey, setDocKey] = useState(0);
  const [trace, setTrace] = useState(null);
  const [at, setAt] = useState(0);
  const [bps, setBps] = useState(() => new Set());
  const [running, setRunning] = useState(false);
  const [phase, setPhase] = useState('');
  const [error, setError] = useState('');
  const stopRef = useRef(null);
  const file = SAMPLES[language].file;
  const files = useMemo(() => [{ name: file, text: code }], [docKey, file]); // eslint-disable-line react-hooks/exhaustive-deps

  const pick = (l) => { setLanguage(l); setCode(SAMPLES[l].code); setStdin(SAMPLES[l].input); setDocKey((k) => k + 1); setTrace(null); setError(''); setBps(new Set()); };

  const debug = async () => {
    if (running) return;
    setRunning(true); setTrace(null); setError(''); setAt(0);
    try {
      let program;
      if (language === 'python') program = pyTrace(code);
      else {
        const { jsTrace } = await import('../../../lib/playground/debug/jstrace');
        try { program = jsTrace(code); } catch (e) { setError(`SyntaxError: ${e.message}`); return; }
      }
      const eng = ENGINES[language];
      if (eng.loadTimeoutMs) setPhase('starting');
      const lines = [];
      const r = runWorker(eng.make, { code: program, stdin, base: PYODIDE_BASE },
        { timeoutMs: eng.timeoutMs, loadTimeoutMs: eng.loadTimeoutMs, onOut: (m) => lines.push(m), onReady: () => setPhase('') });
      stopRef.current = r.stop;
      const done = await r.done;
      const tr = readTrace(lines);
      if (done.status !== 'ok' && !tr.end) setError(done.status === 'timeout' ? t('pg.timeout', { s: eng.timeoutMs / 1000 }) : done.status === 'stopped' ? t('pg.stopped') : String(done.error || t('pg.engineFailed', { name: eng.name })));
      if (tr.end?.error) setError(tr.end.error);
      setTrace(tr);
      setAt(tr.steps.length && bps.size ? nextStop(tr.steps, -1, bps) : 0); // the first breakpoint, else the first step
    } finally {
      setRunning(false); setPhase(''); stopRef.current = null;
    }
  };

  const toggleBp = (n) => setBps((b) => { const x = new Set(b); if (x.has(n)) x.delete(n); else x.add(n); return x; });
  const steps = trace?.steps || [];
  const step = steps[at];
  const codeLines = code.split('\n');
  const go = (i) => setAt(Math.max(0, Math.min(steps.length - 1, i)));

  return (
    <>
      <Header labels={headerLabels(t0)} lang={lang} />
      <main id="main" className="pg-page" data-testid="playground-debug">
        <div className="pg-shell">
          <div className="pg-top row g12">
            <div className="stack g4 pg-head">
              <h1 className="pg-title">{t('pgl.dbg.title')}</h1>
              <p className="muted xs pg-intro">{t('pgl.dbg.intro')}</p>
              <ModeNav lang={lang} />
            </div>
            <label className="pg-field">
              <span className="xs muted">{t('pg.language')}</span>
              <select className="input pg-select" value={language} onChange={(e) => pick(e.target.value)} data-testid="pgl-dbg-language">
                <option value="python">Python</option>
                <option value="javascript">JavaScript</option>
              </select>
            </label>
            <div className="row g8 pg-actions">
              {running ? <button type="button" className="btn btn-outline" onClick={() => stopRef.current?.()}>{t('pg.stop')}</button>
                : <button type="button" className="btn btn-ink" onClick={debug} data-testid="pgl-debug">{t('pgl.dbg.debug')}</button>}
            </div>
          </div>

          <div className="pg-body">
            <div className="stack g8">
              <CodeEditor files={files} active={file} onChange={(_, x) => { setCode(x); setTrace(null); }} dark={false} fontSize={14} readOnly={false}
                docKey={docKey} label={t('pgl.dbg.title')} loadingText={t('pg.loadingEditor')} failedText={t('pg.editorFailed')} />
              <label className="pg-pane stack g4">
                <span className="pg-pane-title">{t('pg.input')}</span>
                <textarea className="input pg-stdin" rows={2} value={stdin} onChange={(e) => setStdin(e.target.value)} spellCheck={false} />
              </label>
            </div>
            <div className="pg-side stack g8">
              <section className="pg-pane stack g4" aria-label={t('pgl.dbg.code')}>
                <h2 className="pg-pane-title">{t('pgl.dbg.code')}</h2>
                <p className="xs muted">{t('pgl.dbg.bpHint')}</p>
                <ol className="pgl-dbg-code" data-testid="pgl-dbg-code">
                  {codeLines.map((l, i) => {
                    const n = i + 1;
                    return (
                      <li key={n} className={`${step?.line === n ? 'on' : ''}${bps.has(n) ? ' bp' : ''}`}>
                        <button type="button" className="pgl-dbg-ln" onClick={() => toggleBp(n)} aria-pressed={bps.has(n)} aria-label={t('pgl.dbg.bpLine', { n })}>{n}</button>
                        <code>{l || ' '}</code>
                      </li>
                    );
                  })}
                </ol>
              </section>
              {phase === 'starting' && <p className="xs muted" role="status">{t('pg.starting', { name: ENGINES[language].name })}</p>}
              {trace && (
                <section className="pg-pane stack g8" aria-label={t('pgl.dbg.controls')} data-testid="pgl-dbg-controls">
                  <div className="row g4">
                    <button type="button" className="btn btn-outline pg-small" onClick={() => go(0)} disabled={!at}>{t('pgl.dbg.first')}</button>
                    <button type="button" className="btn btn-outline pg-small" onClick={() => go(at - 1)} disabled={!at} data-testid="pgl-dbg-back">{t('pgl.dbg.back')}</button>
                    <button type="button" className="btn btn-ink pg-small" onClick={() => go(at + 1)} disabled={at >= steps.length - 1} data-testid="pgl-dbg-step">{t('pgl.dbg.step')}</button>
                    <button type="button" className="btn btn-outline pg-small" onClick={() => go(stepOver(steps, at))} disabled={at >= steps.length - 1}>{t('pgl.dbg.over')}</button>
                    <button type="button" className="btn btn-outline pg-small" onClick={() => go(nextStop(steps, at, bps))} disabled={at >= steps.length - 1} data-testid="pgl-dbg-continue">{t('pgl.dbg.continue')}</button>
                  </div>
                  {steps.length > 0 && (
                    <label className="stack g4 xs">
                      {t('pgl.dbg.stepOf', { n: at + 1, total: steps.length, line: step?.line ?? '-', fn: step?.fn === '<module>' || step?.fn === '<main>' ? t('pgl.dbg.top') : step?.fn })}
                      <input type="range" min={0} max={Math.max(0, steps.length - 1)} value={at} onChange={(e) => go(Number(e.target.value))} />
                    </label>
                  )}
                  {!steps.length && <p className="xs muted">{t('pgl.dbg.noSteps')}</p>}
                  {trace.end?.stopped && <p className="xs muted">{t('pgl.dbg.limit', { n: MAX_STEPS })}</p>}
                  <h3 className="pg-pane-title">{t('pgl.dbg.vars')}</h3>
                  {step && Object.keys(step.vars).length ? (
                    <table className="pg-table pgl-vars" data-testid="pgl-dbg-vars">
                      <tbody>{Object.entries(step.vars).map(([k, v]) => <tr key={k}><th scope="row">{k}</th><td>{v}</td></tr>)}</tbody>
                    </table>
                  ) : <p className="xs muted">{t('pgl.dbg.noVars')}</p>}
                  <h3 className="pg-pane-title">{t('pgl.dbg.output')}</h3>
                  <pre className="pg-out">{outputAt(trace, at) || ' '}</pre>
                </section>
              )}
              {error && <pre className="pg-out pg-err" role="alert" data-testid="pg-err">{error}</pre>}
              <TutorPanel language={language} code={code} error={error} lang={lang} t={t} />
              <p className="xs muted">{t('pgl.dbg.limits', { n: MAX_STEPS })}</p>
            </div>
          </div>
          <p className="xs muted pg-foot">{t('pg.privacy')} <Link to="/privacy#playground">{t('pg.privacyLink')}</Link></p>
        </div>
      </main>
    </>
  );
}
