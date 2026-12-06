// One coding problem (/me/practice/coding/:id), Practice problem page 2.0. Two panels with a draggable divider:
// LEFT the question (Description / Hints / Solution / My submissions), RIGHT the code: language picker (Python,
// JavaScript, Java, C++; remembered), Format, Reset, Full screen, Layouts, the playground's editor (autosaved per
// problem and language), and the tests panel (Testcase / Test result) with Debug, Run and Submit.
// Layouts (remembered): Default, Side by side, Note-taking, Debug, and Focus mode (hides the question).
// Python and JavaScript run in this browser; Java and C++ on Nm7's code runner when it is set up (else "coming soon").
// On a phone: Question / Code / Result / Debug tabs at the top, no layouts.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcBug, IcCheck, IcColumns, IcEdit, IcFocus, IcMaximize, IcMinimize, IcMoon, IcPlay, IcRefresh, IcStop, IcSun, IcUpload } from '../../../components/icons';
import CodeEditor from '../../playground/CodeEditor';
import { neighbours, nextTopicStart, problemById, topicById } from '../../../lib/coding';
import { allCases, startCases, withAnswers } from '../../../lib/coding/cases';
import { LANGS, langById, looksLike, starterFor } from '../../../lib/coding/langs';
import { formatCode } from '../../../lib/coding/formatCode';
import { allPassed, runCases, warmUp } from '../../../lib/coding/run';
import { useProblem } from '../../../lib/codingStore';
import { FONT_SIZES, LAYOUTS, clampSplit, usePracticePrefs } from '../../../lib/practicePrefs';
import Question from './problem/Question';
import TestPanel, { DebugPanel, NotesPanel } from './problem/TestPanel';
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

const PHONE = '(max-width: 760px)';
function usePhone() {
  const [on, setOn] = useState(() => typeof window !== 'undefined' && !!window.matchMedia?.(PHONE).matches);
  useEffect(() => {
    const m = window.matchMedia?.(PHONE);
    if (!m) return undefined;
    const f = () => setOn(m.matches);
    m.addEventListener?.('change', f);
    return () => m.removeEventListener?.('change', f);
  }, []);
  return on;
}

const PHONE_TABS = [['question', 'Question'], ['code', 'Code'], ['result', 'Result'], ['debug', 'Debug']];

/* Small pictures of each layout: Q question, C code, T tests, N notes, D debug. */
const PICTURES = {
  default: [['Q'], ['C', 'T']],
  side: [['Q'], ['C'], ['T']],
  notes: [['Q'], ['C'], ['N', 'T']],
  debug: [['Q'], ['C'], ['D', 'T']],
  focus: [['C', 'T']],
};
const PART = { Q: 'Question', C: 'Code', T: 'Tests', N: 'Notes', D: 'Debug' };

export function LayoutPicture({ id }) {
  return (
    <span className="pp-pic" aria-hidden="true">
      {PICTURES[id].map((col, k) => (
        <span key={k} className="pp-pic-col">
          {col.map((x) => <span key={x} className={`pp-pic-box pp-pic-${x}`} title={PART[x]}>{x}</span>)}
        </span>
      ))}
    </span>
  );
}

/** Where the open menu goes: under the button, or above it when there is no room, always inside the window. */
export function placeMenu(btn, menu, view) {
  const gap = 6;
  const left = Math.min(Math.max(8, btn.right - menu.width), Math.max(8, view.width - menu.width - 8));
  let top = btn.bottom + gap;
  if (top + menu.height > view.height - 8) top = btn.top - gap - menu.height >= 8 ? btn.top - gap - menu.height : Math.max(8, view.height - menu.height - 8);
  return { left, top };
}

function LayoutMenu({ layout, setLayout, focus, setFocus }) {
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(null);
  const btn = useRef(null);
  const menu = useRef(null);
  useLayoutEffect(() => {
    if (!open) { setAt(null); return undefined; }
    const place = () => {
      if (!btn.current || !menu.current) return;
      const r = menu.current.getBoundingClientRect();
      setAt(placeMenu(btn.current.getBoundingClientRect(), { width: r.width, height: r.height }, { width: window.innerWidth, height: window.innerHeight }));
    };
    place();
    window.addEventListener('resize', place);
    window.addEventListener('scroll', place, true);
    return () => { window.removeEventListener('resize', place); window.removeEventListener('scroll', place, true); };
  }, [open]);
  useEffect(() => {
    if (!open) return undefined;
    const off = (e) => { if (!btn.current?.contains(e.target) && !menu.current?.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === 'Escape') { setOpen(false); btn.current?.focus(); } };
    document.addEventListener('pointerdown', off);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', off); document.removeEventListener('keydown', esc); };
  }, [open]);
  const pick = (fn) => { fn(); setOpen(false); };
  const list = (
    <div ref={menu} className="pp-menu" role="menu" aria-label="Layouts" style={at ? { left: at.left, top: at.top } : { left: -9999, top: 0 }} data-testid="pp-layout-menu">
      <div className="pp-menu-grid">
        {LAYOUTS.map((l) => (
          <button key={l.id} type="button" role="menuitemradio" aria-checked={!focus && layout === l.id} className="pp-menu-card" onClick={() => pick(() => { setFocus(false); setLayout(l.id); })} data-testid={`pp-layout-${l.id}`}>
            <LayoutPicture id={l.id} />
            <span className="pp-menu-name">{!focus && layout === l.id && <IcCheck size={14} />}{l.label}</span>
          </button>
        ))}
      </div>
      <button type="button" role="menuitemcheckbox" aria-checked={focus} className="pp-menu-card pp-menu-focus" onClick={() => pick(() => setFocus(!focus))} data-testid="pp-layout-focus">
        <LayoutPicture id="focus" />
        <span className="stack"><span className="pp-menu-name">{focus && <IcCheck size={14} />}Focus mode</span><span className="small muted">{focus ? 'Click again to show the question' : 'Hides the question'}</span></span>
      </button>
    </div>
  );
  return (
    <>
      <button ref={btn} type="button" className="pp-tool" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)} data-testid="pp-layouts"><IcColumns size={16} />Layouts</button>
      {open && createPortal(list, document.body)}
    </>
  );
}

function Workspace({ p }) {
  const [prefs, setPrefs] = usePracticePrefs();
  const { lang, layout, split, dark, fontSize } = prefs;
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
  const [full, setFull] = useState(false);
  const job = useRef(null);
  const root = useRef(null);
  const editor = useRef(null);
  const grid = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  useEffect(() => {
    const f = () => setFull(document.fullscreenElement === root.current);
    document.addEventListener('fullscreenchange', f);
    return () => document.removeEventListener('fullscreenchange', f);
  }, []);

  const L = langById(lang);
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
  const fullscreen = () => {
    if (document.fullscreenElement) document.exitFullscreen?.();
    else root.current?.requestFullscreen?.().catch(() => say('Full screen is not available in this browser.'));
  };
  const format = () => {
    const tidy = formatCode(lang, code);
    if (tidy === code || tidy.trim() === code.trim()) { say('Your code is already tidy.'); return; }
    if (!editor.current?.replaceAll(tidy)) setCode(tidy);
    say(lang === 'python' ? 'Formatted: indentation in steps of 4, no spaces at line ends.' : 'Formatted.');
  };
  const reset = () => { setCode(starterFor(p, lang)); setResetKey((k) => k + 1); setResetAsk(false); };

  // the draggable divider between the question and the code (keyboard: arrow keys)
  const drag = (e) => {
    const box = grid.current?.getBoundingClientRect();
    if (!box) return;
    e.preventDefault();
    const move = (ev) => setPrefs({ split: clampSplit(((ev.clientX - box.left) / box.width) * 100) });
    const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
  };
  const dragKey = (e) => {
    if (e.key === 'ArrowLeft') { e.preventDefault(); setPrefs({ split: clampSplit(split - 2) }); }
    if (e.key === 'ArrowRight') { e.preventDefault(); setPrefs({ split: clampSplit(split + 2) }); }
  };

  const other = saved ? looksLike(lang, code) : null;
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
      <button type="button" className="pp-tool" onClick={format} data-testid="pp-format"><IcEdit size={16} />Format</button>
      <button type="button" className="pp-tool" onClick={() => setResetAsk(true)} disabled={!saved} data-testid="pp-reset"><IcRefresh size={16} />Reset</button>
      <button type="button" className="pp-tool" onClick={() => setPrefs({ dark: !dark })} aria-pressed={dark}>{dark ? <IcSun size={16} /> : <IcMoon size={16} />}{dark ? 'Light' : 'Dark'}</button>
      <label className="pp-font"><span className="sr-only">Font size</span>
        <select className="input" value={fontSize} onChange={(e) => setPrefs({ fontSize: Number(e.target.value) })} aria-label="Font size">
          {FONT_SIZES.map((s) => <option key={s} value={s}>{s}px</option>)}
        </select>
      </label>
      {!phone && <button type="button" className="pp-tool" onClick={fullscreen} data-testid="pp-full">{full ? <IcMinimize size={16} /> : <IcMaximize size={16} />}{full ? 'Exit full screen' : 'Full screen'}</button>}
      {!phone && <LayoutMenu layout={layout} setLayout={setLayout} focus={focus} setFocus={setFocus} />}
      {!phone && <button type="button" className="pp-tool" aria-pressed={focus} onClick={() => setFocus(!focus)} data-testid="pp-focus"><IcFocus size={16} />{focus ? 'Exit focus' : 'Focus mode'}</button>}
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
                tabSize={lang === 'python' || lang === 'java' ? 4 : 2} label={`${L.label} code for ${p.title}`} loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState}
                onCursor={(ln, col) => setCursor({ ln, col })} />}
      </div>
      <div className="pp-status small muted" data-testid="pp-status">
        <span>{store.error ? <span className="error">{store.error}</span> : store.saving ? 'Saving...' : 'Saved'}</span>
        <span>{L.label} · Ln {cursor.ln}, Col {cursor.col}</span>
      </div>
    </section>
  );

  const actions = (
    <div className="pp-actions" data-testid="pp-actions">
      <button type="button" className="btn btn-outline" onClick={debug} disabled={!saved} data-testid="pp-debug-btn"><IcBug size={16} />{debugOpen && !phone ? 'Close debug' : 'Debug'}</button>
      {running
        ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />Stop</button>
        : <button type="button" className="btn btn-outline" onClick={() => run('run')} disabled={!saved} data-testid="px-run"><IcPlay size={16} />Run</button>}
      <button type="button" className="btn btn-signal" onClick={() => run('submit')} disabled={!saved || running} data-testid="pp-submit"><IcUpload size={16} />Submit</button>
    </div>
  );

  const tests = <TestPanel p={p} tab={bottomTab} setTab={setBottomTab} cases={cases} setCases={setCases} res={res} loadingPython={loadingPython} />;
  const question = <Question p={p} tab={leftTab} setTab={setLeftTab} lang={lang} saved={saved} />;

  if (phone) {
    return (
      <div className="pp-phone" ref={root} data-testid="pp-workspace" data-phone>
        <div className="pp-ptabs" role="tablist" aria-label="Problem">
          {PHONE_TABS.map(([k, label]) => <button key={k} type="button" role="tab" aria-selected={phoneTab === k} className="pp-tab" onClick={() => setPhoneTab(k)} data-testid={`pp-ptab-${k}`}>{label}</button>)}
        </div>
        {phoneTab === 'question' && question}
        {phoneTab === 'code' && <>{editorBox}<TestPanel p={p} tab="cases" setTab={() => setPhoneTab('result')} cases={cases} setCases={setCases} res={res} loadingPython={loadingPython} /></>}
        {phoneTab === 'result' && <TestPanel p={p} tab="result" setTab={(t) => { if (t === 'cases') setPhoneTab('code'); }} cases={cases} setCases={setCases} res={res} loadingPython={loadingPython} />}
        {phoneTab === 'debug' && <DebugPanel res={res} loadingPython={loadingPython} />}
        {actions}
      </div>
    );
  }

  const third = layout === 'notes' ? <NotesPanel notes={saved?.notes || ''} setNotes={store.setNotes} saving={store.saving} />
    : layout === 'debug' ? <DebugPanel res={res} loadingPython={loadingPython} /> : null;
  const three = layout !== 'default';
  return (
    <div className={`pp-ws ${full ? 'pp-full' : ''}`} ref={root} data-testid="pp-workspace" data-layout={layout} data-focus={focus ? '1' : undefined}>
      <div className="pp-grid" ref={grid} style={focus ? undefined : { gridTemplateColumns: `${split}% 10px minmax(0, 1fr)` }}>
        {!focus && question}
        {!focus && <div className="pp-divider" role="separator" aria-orientation="vertical" aria-label="Resize the question panel" aria-valuenow={split} aria-valuemin={25} aria-valuemax={70} tabIndex={0} onPointerDown={drag} onKeyDown={dragKey} data-testid="pp-divider" />}
        <div className={`pp-right ${three ? 'pp-three' : ''}`}>
          {editorBox}
          {three
            ? <div className="pp-side">{third}{tests}</div>
            : tests}
          {actions}
        </div>
      </div>
    </div>
  );
}

export default function Problem() {
  const { id } = useParams();
  const p = problemById(id);
  if (!p) {
    return (
      <div className="stack g16">
        <Link className="px-back" to="/me/practice/coding"><IcArrowLeft size={16} />Coding practice</Link>
        <MeHead title="Problem not found" sub="This problem isn't here. Pick one from the list." />
      </div>
    );
  }
  const t = topicById(p.topic);
  const { prev, next } = neighbours(p.id);
  const nextStart = next ? null : nextTopicStart(p.id);
  return (
    <div className="stack g12 pp-page">
      <nav className="pp-top" aria-label="Problems">
        <Link className="px-back" to={`/me/practice/coding?topic=${t.id}`}><IcArrowLeft size={16} />{t.name}</Link>
        <span className="row g8">
          {prev ? <Link className="btn btn-outline pp-navbtn" to={`/me/practice/coding/${prev.id}`} data-testid="px-prev" aria-label="Previous problem"><IcArrowLeft size={16} />Previous</Link> : null}
          {next ? <Link className="btn btn-outline pp-navbtn" to={`/me/practice/coding/${next.id}`} data-testid="px-next" aria-label="Next problem">Next<IcArrowRight size={16} /></Link> : null}
          {!next && nextStart ? <Link className="btn btn-outline pp-navbtn" to={`/me/practice/coding/${nextStart.id}`} data-testid="px-next-topic" aria-label={`Next topic: ${topicById(nextStart.topic).name}`}>Next topic<IcArrowRight size={16} /></Link> : null}
          {!next && !nextStart ? <Link className="btn btn-outline pp-navbtn" to="/me/practice/coding" data-testid="px-all-topics">Back to all topics</Link> : null}
        </span>
      </nav>
      <Workspace key={p.id} p={p} />
    </div>
  );
}
