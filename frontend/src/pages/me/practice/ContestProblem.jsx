// One contest problem (/me/practice/contests/:cid/:pid): the statement and samples, a language picker, the editor with
// paste turned off (contests only, a short message when someone tries), Run (samples only) and Submit (samples and
// hidden tests, judged in the server's sandbox). The time left is the server's: at zero the editor locks and Submit
// goes away (the server also refuses a late submit with 409). Leaving the tab or full screen is counted (POST honesty)
// and only ever shown to admins as a warning. After the end: practise-after mode (no rank, no points) and the solutions.
// Drafts stay in this browser only. The solution links the live DSA, visually lessons its explanation's idea points to
// (lib/lessons/links dsaLessonsForText), at most 2.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { LIVE } from '../../../services/http';
import { IcArrowLeft, IcClock, IcLock, IcPlay } from '../../../components/icons';
import CodeEditor from '../../playground/CodeEditor';
import { LANGS, LEVEL_NAME, PASTE_BLOCKED, VERDICT, clock, contestPath, getProblem, honesty, loadDraft, problemPath, resultLine, runCode, saveDraft, submitCode } from '../../../lib/contests';
import { useCountdown } from './ContestsHome';
import { dsaLessonsForText } from '../../../lib/lessons/links';
import { LessonChips } from '../courses/LessonLinks';
import '../../../styles/contests.css';

const FILE = { python: 'main.py', javascript: 'main.js', java: 'Main.java', cpp: 'main.cpp' };

function Samples({ samples }) {
  return (
    <div className="stack g8">
      {samples.map((s, i) => (
        <div className="ct-sample" key={i} data-testid="ct-sample">
          <strong className="small">Sample {i + 1}</strong>
          <div className="ct-io">
            <div><span className="xs muted">Input</span><pre>{s.stdin}</pre></div>
            <div><span className="xs muted">Output</span><pre>{s.expected}</pre></div>
          </div>
          {s.note && <span className="xs muted">{s.note}</span>}
        </div>
      ))}
    </div>
  );
}

export function Solutions({ solution }) {
  const keys = Object.keys(solution?.solutions || {});
  const [lang, setLang] = useState(keys[0]);
  if (!keys.length) return null;
  return (
    <section className="ct-solution stack g8" data-testid="ct-solution">
      <h2 className="h3">Solution</h2>
      {solution.explanation && <p className="small ct-pre">{solution.explanation}</p>}
      <LessonChips lessons={dsaLessonsForText(solution.explanation)} testid="ct-lessons" />
      <div className="row g8 wrap" role="group" aria-label="Solution language">
        {keys.map((k) => <button key={k} type="button" className={`btn btn-sm ${k === lang ? 'btn-ink' : 'btn-ghost'}`} aria-pressed={k === lang} onClick={() => setLang(k)}>{(LANGS.find((l) => l[0] === k) || [k, k])[1]}</button>)}
      </div>
      <pre className="ct-code">{solution.solutions[lang]}</pre>
    </section>
  );
}

export default function ContestProblem() {
  const { cid, pid } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [tick, setTick] = useState(0);
  const [lang, setLang] = useState('python');
  const [code, setCode] = useState('');
  const [editorState, setEditorState] = useState('loading');
  const [busy, setBusy] = useState('');
  const [res, setRes] = useState(null);
  const [note, setNote] = useState('');
  const noteTimer = useRef(null);
  const reload = useCallback(() => setTick((n) => n + 1), []);

  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    getProblem(cid, pid).then((x) => { if (on) { setD(x); setErr(''); } }, (e) => { if (on) setErr(e.message || 'This problem did not load.'); });
    return () => { on = false; };
  }, [cid, pid, tick]);

  const p = d?.problem;
  const c = d?.contest;
  const starter = useCallback((l) => p?.languages?.find((x) => x.key === l)?.starter || '', [p]);
  useEffect(() => { if (p) setCode(loadDraft(cid, pid, lang) ?? starter(lang)); }, [p, cid, pid, lang, starter]);

  const left = useCountdown(c?.phase === 'live' ? c.secondsLeft : 0, reload);
  const live = c?.phase === 'live' && left > 0;
  const practice = c?.phase === 'ended' || c?.phase === 'final';
  const locked = !!c && !live && !practice;
  const canSubmit = (live && c.registered) || practice;

  // tab switches and leaving full screen, counted only while the contest runs (warnings for admins, never a verdict)
  useEffect(() => {
    if (!live || !c?.registered) return undefined;
    const vis = () => { if (document.visibilityState === 'hidden') honesty(cid, 'tab').catch(() => {}); };
    const fs = () => { if (!document.fullscreenElement) honesty(cid, 'fullscreen').catch(() => {}); };
    document.addEventListener('visibilitychange', vis);
    document.addEventListener('fullscreenchange', fs);
    return () => { document.removeEventListener('visibilitychange', vis); document.removeEventListener('fullscreenchange', fs); };
  }, [live, c?.registered, cid]);

  useEffect(() => () => clearTimeout(noteTimer.current), []);
  const blocked = useCallback(() => {
    setNote(PASTE_BLOCKED);
    clearTimeout(noteTimer.current);
    noteTimer.current = setTimeout(() => setNote(''), 4000);
  }, []);
  const edit = (text) => { setCode(text); saveDraft(cid, pid, lang, text); };

  const go = async (what) => {
    setBusy(what); setRes(null);
    try {
      const r = what === 'run' ? await runCode(cid, pid, lang, code) : await submitCode(cid, pid, lang, code, practice ? 'practice' : 'contest');
      setRes(r);
      if (what === 'submit') reload();
    } catch (e) {
      setRes({ error: e.message || 'That did not go through.' });
      if (e.status === 409) reload();
    }
    setBusy('');
  };

  const back = <Link className="px-back" to={contestPath(cid)}><IcArrowLeft size={16} />Back to the contest</Link>;
  if (!LIVE) return <div className="stack g16">{back}<MeHead title="Contest problem" sub="Contests need your Nm7 account." /></div>;
  if (err) return <div className="stack g16">{back}<p className="error" role="alert">{err}</p></div>;
  if (!p) return <div className="stack g16">{back}<span className="small muted" role="status">Loading…</span></div>;
  const solved = d.submissions?.some((s) => s.verdict === 'accepted' && !s.practice);

  return (
    <div className="stack g16 ct-problem">
      {back}
      <MeHead title={p.title} sub={`${LEVEL_NAME[p.level] || ''} · ${p.points} points`} />
      <div className="row g12 wrap ct-countrow" data-testid="ct-pstatus">
        {live && <span className="ct-count" data-testid="ct-timeleft"><IcClock size={16} />Time left {clock(left)}</span>}
        {locked && <span className="ct-count" data-testid="ct-locked"><IcLock size={16} />Time is up. Your last accepted answers count.</span>}
        {practice && <span className="small ct-practice" data-testid="ct-practice">Practice mode: the contest has ended, so submits here do not change ranks or points.</span>}
        {live && !c.registered && <span className="small muted">You did not register, so you can read the problem now and submit once the contest ends.</span>}
        {solved && <span className="px-solved small">Solved</span>}
      </div>
      <nav className="row g8 wrap" aria-label="Problems">
        {d.others.map((o) => <Link key={o.id} className={`btn btn-sm ${o.id === pid ? 'btn-ink' : 'btn-ghost'}`} aria-current={o.id === pid ? 'page' : undefined} to={problemPath(cid, o.id)}>{o.letter}</Link>)}
      </nav>
      <div className="ct-split">
        <section className="ct-statement stack g12" aria-label="Problem">
          <p className="ct-pre">{p.statement}</p>
          {p.inputFormat && <div><h2 className="h4">Input</h2><p className="small ct-pre">{p.inputFormat}</p></div>}
          {p.outputFormat && <div><h2 className="h4">Output</h2><p className="small ct-pre">{p.outputFormat}</p></div>}
          {p.constraints && <div><h2 className="h4">Limits</h2><p className="small ct-pre">{p.constraints}</p></div>}
          <Samples samples={p.samples || []} />
          <span className="xs muted">Submit also runs {p.hiddenCount} hidden tests.</span>
        </section>
        <section className="ct-work stack g8" aria-label="Your code">
          <div className="row g8 wrap">
            <label className="small row g8">Language
              <select value={lang} onChange={(e) => { setLang(e.target.value); setRes(null); }} data-testid="ct-lang">
                {(p.languages || []).map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
              </select>
            </label>
            <span className="xs muted">Pasting is off in contests.</span>
          </div>
          <div className="ct-editor" data-locked={locked || undefined}>
            {editorState === 'failed'
              ? <textarea className="px-code" value={code} readOnly={locked} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off"
                  onChange={(e) => edit(e.target.value)} onPaste={(e) => { e.preventDefault(); blocked(); }} onDrop={(e) => { e.preventDefault(); blocked(); }}
                  aria-label={`Code for ${p.title}`} data-testid="ct-code" />
              : <CodeEditor key={`${pid}:${lang}`} files={[{ name: FILE[lang], text: code }]} active={FILE[lang]} docKey={`${cid}:${pid}:${lang}`} onChange={(_, text) => edit(text)}
                  dark={false} fontSize={14} readOnly={locked} tabSize={lang === 'python' || lang === 'java' ? 4 : 2} label={`Code for ${p.title}`}
                  loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} blockPaste onPasteBlocked={blocked} />}
          </div>
          {note && <p className="small ct-note" role="status" data-testid="ct-paste-note">{note}</p>}
          {!locked && (
            <div className="row g8 wrap">
              <button type="button" className="btn btn-outline" disabled={!!busy} onClick={() => go('run')} data-testid="ct-run"><IcPlay size={16} />{busy === 'run' ? 'Running…' : 'Run samples'}</button>
              {canSubmit && <button type="button" className="btn btn-signal" disabled={!!busy || (solved && !practice)} onClick={() => go('submit')} data-testid="ct-submit">{busy === 'submit' ? 'Judging…' : practice ? 'Submit (practice)' : 'Submit'}</button>}
            </div>
          )}
          {res && (res.error && !res.verdict
            ? <p className="error small" role="alert" data-testid="ct-result">{res.error}</p>
            : (
              <div className="stack g8" data-testid="ct-result" role="status">
                <strong className="small" data-verdict={res.verdict}>{resultLine(res)}</strong>
                {res.error && <pre className="ct-code small">{res.error}</pre>}
                {(res.samples || []).map((s, i) => (
                  <div key={i} className="xs ct-io">
                    <div><span className="muted">Sample {i + 1}: {s.passed ? 'matches' : 'does not match'}. Your output</span><pre>{s.got || ''}</pre></div>
                  </div>
                ))}
              </div>
            ))}
          {d.submissions?.length > 0 && (
            <details className="small">
              <summary>Your submits ({d.submissions.length})</summary>
              <ul className="ct-subs">{d.submissions.map((s, i) => <li key={i}>{VERDICT[s.verdict] || s.verdict} · {s.passed} of {s.total}{s.practice ? ' · practice' : ''}</li>)}</ul>
            </details>
          )}
        </section>
      </div>
      {practice && p.solutions && <Solutions solution={p} />}
    </div>
  );
}
