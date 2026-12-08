// One Beginner Contest problem (/me/practice/contests/beginner/:pid), on the Programming basics problem page's parts:
// the task text (RichText), the samples, the playground's editor, Run (the samples) and Submit (samples + hidden
// tests). Code is judged on Nm7's server, never in this browser, with the basics output check and its plain messages
// ("Expected 3 lines but you printed 2 lines."). While the contest is live, paste is blocked in the editor and the
// server's timer decides: a submit after the end is not counted. After the end anyone can practise (no rank) and the
// solutions and explanation open. Before the start the server sends nothing of the problem.
import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../../MeLayout';
import { IcArrowLeft, IcCheck, IcClock, IcPlay, IcUpload } from '../../../../components/icons';
import CodeEditor from '../../../playground/CodeEditor';
import { RichText } from '../problem/BasicsParts';
import { Level } from '../PracticeHome';
import { BEGINNER_BASE, countdown, runBeginner, submitBeginner, useBeginner, useTicker } from '../../../../lib/contests/beginner';
import '../../../../styles/practice.css';

const FILE = { python: 'main.py', javascript: 'main.js', java: 'Main.java', cpp: 'main.cpp' };
const VERDICT = {
  accepted: 'Accepted', wrong: 'Wrong answer', compile_error: 'Did not compile', runtime_error: 'Stopped with an error',
  time_limit: 'Took too long', memory_limit: 'Used too much memory',
};

/** The result of a Run or Submit as the server sent it: the verdict, tests passed and the first message. */
export function Verdict({ res, submit }) {
  if (!res) return null;
  const ok = res.verdict === 'accepted';
  return (
    <div className="stack g8" data-testid="bp-result" data-ok={ok || undefined}>
      <strong className={ok ? 'px-solved' : ''}>{ok && <IcCheck size={14} />}{VERDICT[res.verdict] || res.verdict} · {res.passed} of {res.total} {submit ? 'tests' : 'samples'} passed</strong>
      {res.message && <p className="small" data-testid="bp-message">{res.message}</p>}
      {res.error && <pre className="px-pre small" data-testid="bp-error">{res.error}</pre>}
      {res.practice && <span className="xs muted" data-testid="bp-practice">Practice mode: this does not count for the contest.</span>}
    </div>
  );
}

export function ProblemBody({ p }) {
  return (
    <div className="stack g16" data-testid="bp-desc">
      <h1 className="pp-title">{p.letter}. {p.title}</h1>
      <div className="row g8 wrap"><Level level={p.level} /><span className="px-tag">{p.points} pts</span></div>
      <RichText text={p.statement} />
      {p.inputFormat && <div className="stack g4"><strong className="small">Input</strong><RichText text={p.inputFormat} /></div>}
      {p.outputFormat && <div className="stack g4"><strong className="small">Output</strong><RichText text={p.outputFormat} /></div>}
      {p.samples.map((s, k) => (
        <div key={k} className="stack g4" data-testid={`bp-sample-${k + 1}`}>
          <strong className="small">Sample {k + 1}</strong>
          <pre className="px-pre">{s.stdin}</pre>
          <strong className="small">Expected output</strong>
          <pre className="px-pre">{s.expected}</pre>
          {s.note && <span className="xs muted">{s.note}</span>}
        </div>
      ))}
      <p className="xs muted">{p.compareRule} {p.hiddenCount} more hidden tests run on Submit.</p>
      {p.explanation && (
        <section className="stack g8" data-testid="bp-solution">
          <strong>Explanation</strong>
          <RichText text={p.explanation} />
          {p.commonMistake && <p className="small muted">Common mistake: {p.commonMistake}</p>}
          {Object.entries(p.solutions || {}).map(([lang, code]) => <div key={lang} className="stack g4"><strong className="small">{lang}</strong><pre className="px-pre px-code">{code}</pre></div>)}
        </section>
      )}
    </div>
  );
}

export default function BeginnerProblem() {
  const { pid } = useParams();
  const { loading, contest: c, error } = useBeginner();
  const p = useMemo(() => c?.problems?.find((x) => x.id === pid) || null, [c, pid]);
  const [lang, setLang] = useState('python');
  const [code, setCode] = useState({});
  const [res, setRes] = useState(null);
  const [busy, setBusy] = useState('');
  const left = useTicker(c?.phase === 'live' ? c.secondsLeft : 0);
  const live = c?.phase === 'live';
  const text = code[lang] ?? p?.languages.find((l) => l.key === lang)?.starter ?? '';
  const go = async (kind) => {
    setBusy(kind);
    try {
      const out = await (kind === 'run' ? runBeginner : submitBeginner)(c.id, p.id, lang, text);
      setRes({ ...out, submit: kind === 'submit' });
    } catch (e) {
      setRes({ verdict: 'error', passed: 0, total: 0, message: e.message, submit: kind === 'submit' });
    }
    setBusy('');
  };
  const back = <Link className="row g4 small" to={BEGINNER_BASE}><IcArrowLeft size={14} />Beginner Contest</Link>;
  if (loading) return <span className="small muted">Loading...</span>;
  if (error || !p) {
    return (
      <div className="stack g16" data-testid="bp-missing">
        <MeHead title="Beginner Contest" />
        {back}
        <p className="px-note">{error || 'This problem opens when the contest starts, for registered students. After the contest, anyone can practise it.'}</p>
      </div>
    );
  }
  return (
    <div className="stack g16" data-testid="bp-page">
      {back}
      {live && <span className="row g8 small" data-testid="bp-timer"><IcClock size={16} />{countdown(left)} left</span>}
      <ProblemBody p={p} />
      <div className="stack g8" onPasteCapture={live ? (e) => e.preventDefault() : undefined} data-testid="bp-editor">
        <label className="row g8 small">Language
          <select value={lang} onChange={(e) => setLang(e.target.value)} data-testid="bp-lang">
            {p.languages.map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
          </select>
        </label>
        <CodeEditor files={[{ name: FILE[lang], text }]} active={FILE[lang]} docKey={`${p.id}:${lang}`} onChange={(_, t) => setCode((x) => ({ ...x, [lang]: t }))}
          tabSize={lang === 'javascript' ? 2 : 4} label={`Code for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." />
        {live && <span className="xs muted">Paste is turned off during the contest.</span>}
        <div className="row g8">
          <button type="button" className="btn" disabled={!!busy} onClick={() => go('run')} data-testid="bp-run"><IcPlay size={16} />{busy === 'run' ? 'Running...' : 'Run'}</button>
          <button type="button" className="btn btn-signal" disabled={!!busy} onClick={() => go('submit')} data-testid="bp-submit"><IcUpload size={16} />{busy === 'submit' ? 'Submitting...' : 'Submit'}</button>
        </div>
        <Verdict res={res} submit={res?.submit} />
      </div>
    </div>
  );
}
