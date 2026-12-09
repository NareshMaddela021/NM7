// One coding problem (/me/practice/coding/:id) or Programming basics problem (/me/practice/basics/:id: a whole
// program checked by its output, lib/basics.js), Practice problem page 2.0. Two panels with a draggable divider (arrow keys too;
// double-click resets it):
// LEFT the question (Description / Hints / Solution / My submissions), RIGHT the code: language picker (Python,
// JavaScript, Java, C++; remembered), Format, Reset, Full screen, Layouts, the playground's editor (autosaved per
// problem and language), and the tests panel (Testcase / Test result) with Debug, Run and Submit.
// Layouts (remembered): Default, Side by side, Note-taking, Debug, and Focus mode (hides the question).
// On a computer the page fits the window (lib/practiceFit, .pp-fit): no page scroll, the toolbar is one row (the
// language and a More menu with Format, Reset, Dark, font size, Full screen, Layouts and Focus mode), the editor
// takes most of the height with a drag handle to the Testcase panel (remembered), and Debug / Run / Submit stay at
// the bottom with the save status. The dashboard's side menu folds to icons on this page (MeLayout).
// Python and JavaScript run in this browser; Java and C++ on Nm7's code runner when it is set up (else "coming soon").
// Programming basics also offers C (on the runner too); its problems show the picked language's text and notes.
// On a phone: Question / Code / Result / Debug tabs at the top, no layouts.
import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcBug, IcEdit, IcPlay, IcRefresh, IcStop, IcUpload } from '../../../components/icons';
import CodeEditor from '../../playground/CodeEditor';
import { neighbours, nextTopicStart, problemById, topicOf } from '../../../lib/coding';
import { BASICS_BASE, basicsFor, isBasics, useBasicsLangs } from '../../../lib/basics';
import { allCases, startCases, withAnswers } from '../../../lib/coding/cases';
import { BASICS_FILES, langById, langsOf, looksLike, starterFor } from '../../../lib/coding/langs';
import { formatCode } from '../../../lib/coding/formatCode';
import { allPassed, runCases, warmUp } from '../../../lib/coding/run';
import { useProblem } from '../../../lib/codingStore';
import { DEFAULTS, clampSplit, usePracticePrefs } from '../../../lib/practicePrefs';
import Question from './problem/Question';
import TestPanel, { DebugPanel, NotesPanel } from './problem/TestPanel';
import { useFullscreen, usePhone } from './problem/EditorTools';
import MoreMenu from './problem/MoreMenu';
import Divider from './problem/Divider';
import { CODE_SPLIT, clampCodeSplit, codeRows, percentY } from '../../../lib/practiceFit';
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

const PHONE_TABS = [['question', 'Question'], ['code', 'Code'], ['result', 'Result'], ['debug', 'Debug']];

function Workspace({ p: problem }) {
  const [prefs, setPrefs] = usePracticePrefs();
  const { layout, split, dark, fontSize } = prefs;
  useBasicsLangs(isBasics(problem) ? problem.topic : null); // Programming basics: C, C++, Java and JavaScript load now
  const LANGS = langsOf(problem); // a Programming basics problem: only the languages it has a starter and a solution in
  const lang = LANGS.some((l) => l.id === prefs.lang) ? prefs.lang : LANGS[0].id;
  const p = basicsFor(problem, lang); // a basics problem's text, hints and expected output in that language
  const store = useProblem(p.id);
  const { saved } = store;
  const phone = usePhone();
  const [leftTab, setLeftTab] = useState('desc');
  const [bottomTab, setBottomTab] = useState('cases');
  const [phoneTab, setPhoneTab] = useState('question');
  const [focus, setFocus] = useState(false);
  const [prevLayout, setPrevLayout] = useState('default');
  const [cases, setCases] = useState(() => startCases(p).map((c) => ({ args: c.args })));
  const [res, setRes] = useState(null);
  const [cursor, setCursor] = useState({ ln: 1, col: 1 });
  const [resetAsk, setResetAsk] = useState(false);
  const [resetKey, setResetKey] = useState(0);
  const [note, setNote] = useState('');
  const [editorState, setEditorState] = useState('loading');
  const job = useRef(null);
  const root = useRef(null);
  const editor = useRef(null);
  const grid = useRef(null);
  const stack = useRef(null);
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
      if (sub.verdict === 'accepted') store.passed(lang, code, sub); else store.submitted(lang, code, sub);
    }
    return result;
  }, [saved, p, cases, lang, code, store]);

  const run = async (kind) => {
    setBottomTab('result');
    if (phone) setPhoneTab('result');
    await go(kind);
  };
  const debugOpen = layout === 'debug';
  const debug = () => {
    if (phone) { setPhoneTab('debug'); if (!res) go('run'); return; }
    if (debugOpen) { setPrefs({ layout: prevLayout === 'debug' ? 'default' : prevLayout }); return; }
    setPrevLayout(layout);
    setPrefs({ layout: 'debug' });
    setFocus(false);
    if (!res) go('run');
  };
  const setLayout = (id) => { if (id !== 'debug') setPrevLayout(id); setPrefs({ layout: id }); };
  const [full, fullscreen] = useFullscreen(root, () => say('Full screen is not available in this browser.'));
  const format = () => {
    const tidy = formatCode(lang, code);
    if (tidy === code || tidy.trim() === code.trim()) { say('Your code is already tidy.'); return; }
    if (!editor.current?.replaceAll(tidy)) setCode(tidy);
    say(lang === 'python' ? 'Formatted: indentation in steps of 4, no spaces at line ends.' : 'Formatted.');
  };
  const reset = () => { setCode(starterFor(p, lang)); setResetKey((k) => k + 1); setResetAsk(false); };

  const other0 = saved ? looksLike(lang, code) : null;
  const other = other0 && LANGS.some((l) => l.id === other0) ? other0 : null;
  /** Keeps the code and moves it to the other language (the person typed Python with JavaScript picked, or back). */
  const switchTo = (to) => { store.setCode(to, code); setPrefs({ lang: to }); setRes(null); };
  const loadingPython = running && lang === 'python' && !pythonReady && !res?.ready;
  const header = (
    <div className="pp-bar" role="toolbar" aria-label="Code tools">
      <label className="pp-lang">
        <span className="sr-only">Language</span>
        <select className="input" value={lang} onChange={(e) => { setPrefs({ lang: e.target.value }); setRes(null); }} data-testid="pp-lang">
          {LANGS.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
        </select>
      </label>
      <MoreMenu
        tools={(close) => (
          <>
            <button type="button" className="pp-tool" onClick={() => { format(); close(); }} data-testid="pp-format"><IcEdit size={16} />Format</button>
            <button type="button" className="pp-tool" onClick={() => { setResetAsk(true); close(); }} disabled={!saved} data-testid="pp-reset"><IcRefresh size={16} />Reset</button>
          </>
        )}
        dark={dark} fontSize={fontSize} setPrefs={setPrefs} phone={phone} full={full} onFullscreen={fullscreen} layout={layout} setLayout={setLayout} focus={focus} setFocus={setFocus}
      />
    </div>
  );

  // the save status and the cursor: under the editor on a phone, beside Debug / Run / Submit on a computer
  const status = (
    <div className="pp-status small muted" data-testid="pp-status">
      <span>{store.error ? <span className="error">{store.error}</span> : store.saving ? 'Saving...' : 'Saved'}</span>
      <span>{L.label} · Ln {cursor.ln}, Col {cursor.col}</span>
    </div>
  );
  const editorBox = (
    <section className="pp-pane pp-code" aria-label="Your code">
      {header}
      {resetAsk && (
        <div className="pp-confirm" role="group" aria-label="Reset your code?">
          <p>Replace your {L.label} code for this problem with the empty starter?</p>
          <div className="row g8 wrap">
            <button type="button" className="btn btn-ink" onClick={reset} data-testid="pp-reset-yes">Reset</button>
            <button type="button" className="btn btn-outline" onClick={() => setResetAsk(false)}>Cancel</button>
          </div>
        </div>
      )}
      {note && <p className="px-note pp-flash" role="status">{note}</p>}
      {other && (
        <div className="pp-confirm" role="group" aria-label="Wrong language?" data-testid="pp-other-lang">
          <p>This looks like {langById(other).label}. Switch the language to {langById(other).label}?</p>
          <div className="row g8 wrap">
            <button type="button" className="btn btn-ink" onClick={() => switchTo(other)} data-testid="pp-other-lang-yes">Switch to {langById(other).label}</button>
          </div>
        </div>
      )}
      <div className={`pp-editor ${dark ? 'dark' : ''}`}>
        {!saved ? <p className="muted pg-editor-note" role="status">Loading your code...</p>
          : editorState === 'failed'
            ? <textarea className="px-code pp-plain" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => onCodeKey(e, setCode)} onFocus={(e) => { delete e.currentTarget.dataset.escaped; }} aria-label={`${L.label} code for ${p.title}`} data-testid="px-code" />
            : <CodeEditor ref={editor} files={[{ name: L.file, text: code }]} active={L.file} docKey={`${p.id}:${lang}:${resetKey}`} onChange={(_, text) => setCode(text)} dark={dark} fontSize={fontSize}
                tabSize={lang === 'javascript' ? 2 : 4} label={`${L.label} code for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState}
                onCursor={(ln, col) => setCursor({ ln, col })} />}
      </div>
      {phone && status}
    </section>
  );

  const actions = (
    <div className="pp-actions" data-testid="pp-actions">
      {!phone && status}
      <button type="button" className="btn btn-outline" onClick={debug} disabled={!saved} data-testid="pp-debug-btn"><IcBug size={16} />{debugOpen && !phone ? 'Close debug' : 'Debug'}</button>
      {running
        ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />Stop</button>
        : <button type="button" className="btn btn-outline" onClick={() => run('run')} disabled={!saved} data-testid="px-run"><IcPlay size={16} />Run</button>}
      <button type="button" className="btn btn-signal" onClick={() => run('submit')} disabled={!saved || running} data-testid="pp-submit"><IcUpload size={16} />Submit</button>
    </div>
  );

  // after an accepted submit: share a card (never the code) or challenge a friend to the same problem; the server's
  // share block may add the once-a-day "Today's set done" panel or the first-practice note
  const solvedNow = res?.kind === 'submit' && res.status === 'ok' && allPassed(res);
  const share = (
    <>
      <PracticeShare share={store.share} />
      {solvedNow && <SharePrompt what={{ kind: 'solve', item: p.id, title: p.title }} label="Share this solve" text="Solved. Nice work!" challenge={p.id} title={p.title} testid="pp-share" />}
    </>
  );
  const tests = <TestPanel p={p} tab={bottomTab} setTab={setBottomTab} cases={cases} setCases={setCases} res={res} loadingPython={loadingPython} lang={lang} />;
  const question = <Question p={p} tab={leftTab} setTab={setLeftTab} lang={lang} saved={saved} onSawSolution={store.sawSolution} />;

  if (phone) {
    return (
      <div className="pp-phone" ref={root} data-testid="pp-workspace" data-phone>
        <div className="pp-ptabs" role="tablist" aria-label="Problem">
          {PHONE_TABS.map(([k, label]) => <button key={k} type="button" role="tab" aria-selected={phoneTab === k} className="pp-tab" onClick={() => setPhoneTab(k)} data-testid={`pp-ptab-${k}`}>{label}</button>)}
        </div>
        {phoneTab === 'question' && question}
        {phoneTab === 'code' && <>{editorBox}<TestPanel p={p} tab="cases" setTab={() => setPhoneTab('result')} cases={cases} setCases={setCases} res={res} loadingPython={loadingPython} lang={lang} /></>}
        {phoneTab === 'result' && <TestPanel p={p} tab="result" setTab={(t) => { if (t === 'cases') setPhoneTab('code'); }} cases={cases} setCases={setCases} res={res} loadingPython={loadingPython} lang={lang} />}
        {phoneTab === 'debug' && <DebugPanel res={res} loadingPython={loadingPython} />}
        {actions}
        {share}
      </div>
    );
  }

  const third = layout === 'notes' ? <NotesPanel notes={saved?.notes || ''} setNotes={store.setNotes} saving={store.saving} />
    : layout === 'debug' ? <DebugPanel res={res} loadingPython={loadingPython} /> : null;
  const three = layout !== 'default';
  const codeSplit = clampCodeSplit(prefs.codeSplit);
  return (
    <div className={`pp-ws ${full ? 'pp-full' : ''}`} ref={root} data-testid="pp-workspace" data-layout={layout} data-focus={focus ? '1' : undefined}>
      <div className="pp-grid" ref={grid} style={focus ? undefined : { gridTemplateColumns: `${split}% 10px minmax(0, 1fr)` }}>
        {!focus && question}
        {!focus && <Divider value={split} min={25} max={70} def={DEFAULTS.split} clamp={clampSplit} set={(n) => setPrefs({ split: n })} boxRef={grid} label="Resize the question panel" testid="pp-divider" />}
        <div className={`pp-right ${three ? 'pp-three' : ''}`}>
          {three
            ? <>{editorBox}<div className="pp-side">{third}{tests}</div></>
            : (
              <div className="pp-stack" ref={stack} style={{ gridTemplateRows: codeRows(codeSplit) }}>
                {editorBox}
                <Divider axis="y" value={codeSplit} min={CODE_SPLIT.min} max={CODE_SPLIT.max} def={CODE_SPLIT.def} step={CODE_SPLIT.step} clamp={clampCodeSplit} measure={percentY} set={(n) => setPrefs({ codeSplit: n })} boxRef={stack} label="Resize the code and Testcase panels" testid="pp-divider-y" />
                {tests}
              </div>
            )}
          {actions}
          <div className="pp-share">{share}</div>
        </div>
      </div>
    </div>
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
  return (
    <div className="stack g12 pp-page pp-fit">
      <DailyBack />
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
      <Workspace key={p.id} p={p} />
    </div>
  );
}
