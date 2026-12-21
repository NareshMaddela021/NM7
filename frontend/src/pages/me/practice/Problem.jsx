// One coding problem (/me/practice/coding/:id) or Programming basics problem (/me/practice/basics/:id: a whole
// program checked by its output, lib/basics.js). The page is the one coding layout every coding question uses
// (problem/CodingLayout.jsx, the same as the course coding questions and assignments):
// LEFT Description / Tutorial (the idea step by step, then the full solution with time and memory) / Hints (one at a
// time) / Discuss / My submissions; RIGHT the language picker (Python, JavaScript; Java and C++ shown as coming soon
// until the code runner is set up) and More (editor settings, Format, Copy, Reset, Full screen, Keyboard shortcuts),
// the editor (autosaved per problem and language), Testcase / Test result, and the footer with Debug, Run and Submit.
// On a computer the page fits the window (.pp-fit); the dashboard's side menu folds to icons on this page (MeLayout).
// On a phone the problem is on top and the code below it.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight } from '../../../components/icons';
import { hintsOf, neighbours, nextTopicStart, problemById, solutionNotes, topicOf } from '../../../lib/coding';
import { BASICS_BASE, TRIES_FOR_SOLUTION, basicsFor, isBasics, useBasicsLangs, wrongTries } from '../../../lib/basics';
import { allCases, startCases, withAnswers } from '../../../lib/coding/cases';
import { BASICS_FILES, langById, langsOf, looksLike, pickerOptions, runnableLang, runsNow, starterFor } from '../../../lib/coding/langs';
import { formatCode } from '../../../lib/coding/formatCode';
import { allPassed, runCases, warmUp } from '../../../lib/coding/run';
import { useProblem } from '../../../lib/codingStore';
import { usePracticePrefs } from '../../../lib/practicePrefs';
import { codingReviewLesson } from '../../../lib/lessons/links';
import { threadId } from '../../../lib/discuss';
import { Description, SolutionCode, stepsOf } from './problem/Question';
import { BasicsDescription, BasicsSolution } from './problem/BasicsParts';
import { DebugBody, DebugPanel, Result, Testcase } from './problem/TestPanel';
import CodingLayout from './problem/CodingLayout';
import { HintSteps, SubmissionList, Tutorial } from './problem/CodingParts';
import Discuss from './problem/Discuss';
import { ReviewLesson } from '../courses/LessonLinks';
import DailyBack from './DailyBack';
import SharePrompt from '../../../components/SharePrompt';
import PracticeShare from '../../../components/PracticeShare';

export { LayoutPicture, placeMenu } from './problem/EditorTools';
import '../../../styles/practice.css';

let pythonReady = false; // after the first run in this tab, Python comes from the browser's cache

/** Tab puts 4 spaces in (Shift+Tab takes up to 4 away at the start of the line); Esc lets Tab leave the box.
 *  Used by the plain code box shown when the editor can't load. */
export function onCodeKey(e, setValue) {
  if (e.key !== 'Tab' || e.currentTarget.dataset.escaped) { if (e.key === 'Escape') e.currentTarget.dataset.escaped = '1'; return; }
  e.preventDefault();
  const el = e.currentTarget;
  const { selectionStart: a, selectionEnd: b, value } = el;
  if (e.shiftKey) {
    const start = value.lastIndexOf('\n', a - 1) + 1;
    const cut = (value.slice(start).match(/^ {1,4}/) || [''])[0].length;
    if (!cut) return;
    const next = value.slice(0, start) + value.slice(start + cut);
    setValue(next);
    requestAnimationFrame(() => { el.selectionStart = Math.max(start, a - cut); el.selectionEnd = Math.max(start, b - cut); });
    return;
  }
  const next = `${value.slice(0, a)}    ${value.slice(b)}`;
  setValue(next);
  requestAnimationFrame(() => { el.selectionStart = el.selectionEnd = a + 4; });
}

/** The coding workspace (the one coding layout, problem/CodingLayout). inCourse (nm7 Courses, PR L7: Coding practice
 *  inside a lesson): no links out to Practice, and onPassed(id) after an accepted Submit (the same submission as here,
 *  so it counts in Practice once). top: the Previous / Next bar above the layout. */
export function Workspace({ p: problem, inCourse = false, onPassed, top = null }) {
  const [prefs, setPrefs] = usePracticePrefs();
  useBasicsLangs(isBasics(problem) ? problem.topic : null); // Programming basics: C, C++, Java and JavaScript load now
  const LANGS = langsOf(problem); // a Programming basics problem: only the languages it has a starter and a solution in
  const lang = runnableLang(prefs.lang, LANGS.map((l) => l.id)); // Java, C++ and C do not run yet (no code runner)
  const p = basicsFor(problem, lang); // a basics problem's text, hints and expected output in that language
  const basics = isBasics(problem);
  const store = useProblem(p.id);
  const { saved } = store;
  const [leftTab, setLeftTab] = useState('desc');
  const [bottomTab, setBottomTab] = useState('cases');
  const [cases, setCases] = useState(() => startCases(p).map((c) => ({ args: c.args })));
  const [res, setRes] = useState(null);
  const [resetAsk, setResetAsk] = useState(false);
  const [resetKey, setResetKey] = useState(0);
  const [note, setNote] = useState('');
  const job = useRef(null);
  const editor = useRef(null);
  useEffect(() => () => job.current?.stop(), []);

  const L0 = langById(lang);
  const L = p.kind === 'stdio' ? { ...L0, file: BASICS_FILES[lang] || L0.file } : L0;
  const code = saved ? saved.codes[lang] || starterFor(p, lang) : '';
  const running = res?.status === 'running';
  const setCode = (text) => store.setCode(lang, text);
  useEffect(() => { warmUp(lang); }, [lang]); // the JavaScript engine loads while the person reads and types
  const say = (text) => { setNote(text); if (text) setTimeout(() => setNote((n) => (n === text ? '' : n)), 4000); };

  const go = useCallback(async (kind) => {
    if (!saved) return null;
    job.current?.stop();
    const list = kind === 'submit' ? allCases(p) : withAnswers(p, cases);
    const at = Date.now();
    setRes({ status: 'running', kind, at });
    const r = runCases({ lang, code, p, cases: list }, { onReady: () => { pythonReady = true; setRes((x) => (x?.at === at ? { ...x, ready: true } : x)); } });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return null;
    job.current = null;
    const result = { ...out, kind, at };
    setRes(result);
    if (kind === 'submit' && (out.status === 'ok' || out.status === 'error')) {
      const total = list.length;
      const passedN = out.status === 'ok' ? out.cases.filter((c) => c.ok).length : 0;
      const sub = { lang, verdict: out.status === 'error' ? 'error' : allPassed(out) ? 'accepted' : 'wrong', passed: passedN, total, ms: Date.now() - at };
      if (sub.verdict === 'accepted') { store.passed(lang, code, sub); onPassed?.(problem.id); } else store.submitted(lang, code, sub);
    }
    return result;
  }, [saved, p, cases, lang, code, store, onPassed, problem.id]);

  const format = () => {
    const tidy = formatCode(lang, code);
    if (tidy === code || tidy.trim() === code.trim()) { say('Your code is already tidy.'); return; }
    if (!editor.current?.replaceAll(tidy)) setCode(tidy);
    say(lang === 'python' ? 'Formatted: indentation in steps of 4, no spaces at line ends.' : 'Formatted.');
  };
  const reset = () => { setCode(starterFor(p, lang)); setResetKey((k) => k + 1); setResetAsk(false); };

  const other0 = saved ? looksLike(lang, code) : null;
  const other = other0 && LANGS.some((l) => l.id === other0) && runsNow(other0) ? other0 : null;
  /** Keeps the code and moves it to the other language (the person typed Python with JavaScript picked, or back). */
  const switchTo = (to) => { store.setCode(to, code); setPrefs({ lang: to }); setRes(null); };
  const loadingPython = running && lang === 'python' && !pythonReady && !res?.ready;

  // after an accepted submit: share a card (never the code) or challenge a friend to the same problem; the server's
  // share block may add the once-a-day "Today's set done" panel or the first-practice note
  const solvedNow = res?.kind === 'submit' && res.status === 'ok' && allPassed(res);
  const share = inCourse ? null : (
    <div className="pp-share">
      <PracticeShare share={store.share} />
      {solvedNow && <SharePrompt what={{ kind: 'solve', item: p.id, title: p.title }} label="Share this solve" text="Solved. Nice work!" challenge={p.id} title={p.title} testid="pp-share" />}
    </div>
  );
  const solved = !!saved?.solved;
  // nm7 Courses D3: Review: <lesson> (a live DSA, visually lesson), suggested in a note after 2 wrong Submits like SQL
  const review = basics ? null : codingReviewLesson(p);
  const nudge = !!review && !solved && wrongTries(saved?.submissions) >= TRIES_FOR_SOLUTION;
  const notes = solutionNotes(p, basics ? lang : undefined);
  const solutionNode = basics
    ? <BasicsSolution key={p.id} saved={saved} onSaw={store.sawSolution}><SolutionCode p={p} lang={lang} /></BasicsSolution>
    : <SolutionCode p={p} lang={lang} />;
  const tabs = {
    desc: (
      <>
        {review && !inCourse && <ReviewLesson lesson={review} nudge={nudge} />}
        {basics ? <BasicsDescription p={p} solved={solved} lang={lang} /> : <Description p={p} solved={solved} inCourse={inCourse} hints={false} />}
      </>
    ),
    tutorial: <Tutorial key={p.id} steps={stepsOf(notes.how)} solution={solutionNode} time={notes.time} memory={notes.space} mistake={notes.commonMistake} locked={!basics && !solved} />,
    hints: <HintSteps key={p.id} hints={hintsOf(p)} />,
    discuss: <Discuss qid={threadId(basics ? 'basics' : 'practice', problem.id)} />,
    subs: <SubmissionList rows={(saved?.submissions || []).map((s) => ({ verdict: s.verdict, lang: langById(s.lang).label, detail: `${s.passed} / ${s.total} tests`, at: s.at }))} />,
  };
  const notice = (
    <>
      {note && <p className="px-note" role="status">{note}</p>}
      {resetAsk && (
        <div className="pp-confirm" role="group" aria-label="Reset your code?">
          <p>Replace your {L.label} code for this problem with the starter code?</p>
          <div className="row g8 wrap">
            <button type="button" className="btn btn-ink btn-sm" onClick={reset} data-testid="pp-reset-yes">Reset</button>
            <button type="button" className="btn btn-outline btn-sm" onClick={() => setResetAsk(false)}>Cancel</button>
          </div>
        </div>
      )}
      {other && (
        <div className="pp-confirm" role="group" aria-label="Wrong language?" data-testid="pp-other-lang">
          <p>This looks like {langById(other).label}. Switch the language to {langById(other).label}?</p>
          <div className="row g8 wrap">
            <button type="button" className="btn btn-ink btn-sm" onClick={() => switchTo(other)} data-testid="pp-other-lang-yes">Switch to {langById(other).label}</button>
          </div>
        </div>
      )}
    </>
  );
  return (
    <CodingLayout testid="pp-workspace" top={top} tabs={tabs} tab={leftTab} setTab={setLeftTab} bottomTab={bottomTab} setBottomTab={setBottomTab}
      picker={{ value: lang, options: pickerOptions(LANGS), onChange: (to) => { setPrefs({ lang: to }); setRes(null); } }}
      ed={{ file: L.file, text: code, docKey: `${p.id}:${lang}:${resetKey}:${saved ? 1 : 0}`, onChange: setCode, label: `${L.label} code for ${p.title}`, editorRef: editor, plainTestid: 'px-code' }}
      onFormat={format} onReset={() => setResetAsk(true)} notice={notice}
      testcase={<Testcase p={p} cases={cases} setCases={setCases} lang={lang} />}
      result={res?.kind === 'debug' ? <DebugBody res={res} loadingPython={loadingPython} /> : <Result key={res?.at || 0} res={res} loadingPython={loadingPython} mistake={p.kind === 'stdio' ? p.mistake : ''} />}
      saved={store.error ? store.error : store.saving ? 'Saving...' : saved ? 'Saved' : 'Loading your code...'} langLabel={L.label}
      running={running} disabled={!saved} onRun={() => go('run')} onSubmit={() => go('submit')} onDebug={() => go('debug')} onStop={() => { job.current?.stop(); }}
      notes={{ value: saved?.notes || '', onChange: store.setNotes, saving: store.saving }} debugPanel={<DebugPanel res={res} loadingPython={loadingPython} />}
      after={share} />
  );
}

export default function Problem() {
  const { id } = useParams();
  const p = problemById(id);
  const base = p?.group === 'basics' ? BASICS_BASE : '/me/practice/coding';
  if (!p) {
    return (
      <div className="stack g16">
        <Link className="px-back" to="/me/practice/coding"><IcArrowLeft size={16} />Coding practice</Link>
        <MeHead title="Problem not found" sub="This problem isn't here. Pick one from the list." />
      </div>
    );
  }
  const t = topicOf(p);
  const { prev, next } = neighbours(p.id);
  const nextStart = next ? null : nextTopicStart(p.id);
  const top = (
    <nav className="pp-top" aria-label="Problems">
      <Link className="px-back" to={`${base}?topic=${t.id}`}><IcArrowLeft size={16} />{t.name}</Link>
      <span className="row g8">
        {prev ? <Link className="btn btn-outline pp-navbtn" to={`${base}/${prev.id}`} data-testid="px-prev" aria-label="Previous problem"><IcArrowLeft size={16} />Previous</Link> : null}
        {next ? <Link className="btn btn-outline pp-navbtn" to={`${base}/${next.id}`} data-testid="px-next" aria-label="Next problem">Next<IcArrowRight size={16} /></Link> : null}
        {!next && p.group === 'basics' ? <Link className="btn btn-outline pp-navbtn" to={`${BASICS_BASE}/checkpoint/${t.id}`} data-testid="pb-to-checkpoint">Checkpoint</Link> : null}
        {!next && nextStart ? <Link className="btn btn-outline pp-navbtn" to={`${base}/${nextStart.id}`} data-testid="px-next-topic" aria-label={`Next topic: ${topicOf(nextStart).name}`}>Next topic<IcArrowRight size={16} /></Link> : null}
        {!next && !nextStart ? <Link className="btn btn-outline pp-navbtn" to={base} data-testid="px-all-topics">Back to all topics</Link> : null}
      </span>
    </nav>
  );
  return (
    <div className="stack g12 pp-page pp-fit">
      <DailyBack />
      <Workspace key={p.id} p={p} top={top} />
    </div>
  );
}
