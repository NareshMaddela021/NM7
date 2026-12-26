// ONE layout for every coding question: Practice (/me/practice/coding/:id, /me/practice/basics/:id), the course coding
// practice questions (/me/courses/<course>/<lesson>?part=practise&q=...) and the course assignments (part=assignment).
//   left    tabs Description, Tutorial, Hints, Discuss, My submissions (always these five, in this order)
//   right   top bar: the language picker and "More" (Editor: font size, tab size, theme, auto-complete, word wrap;
//           Code: Format, Copy, Reset to starter code; View: Full screen of the code pane, Keyboard shortcuts),
//           the code editor, the Testcase / Test result tabs, and the footer (Saved, language, Ln / Col, Debug, Run,
//           Submit), which is always in view at any window height
// Above it, beside Previous / Next: Layouts (Default, Side by side, Note-taking, Debug; remembered) and Focus mode
// (hides the question), as on the Practice page before; not on a phone.
// A drag handle between left and right, and one between the editor and the testcase panel (lib/editorPrefs keeps both,
// and the editor settings, per person in this browser). Run, Debug and Submit switch to Test result.
// On a computer the layout fills the window from where it starts (no page scroll); on a phone the problem is on top and
// the code below it, with the footer kept at the bottom of the screen.
// The page gives the content (each tab's body, the testcase and result panels, the editor's text) and the actions; this
// file only lays them out, so every coding page looks and works the same.
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { IcBug, IcCopy, IcEdit, IcFocus, IcMaximize, IcMinimize, IcMore, IcPlay, IcRefresh, IcStop, IcUpload } from '../../../../components/icons';
import CodeEditor from '../../../playground/CodeEditor';
import Divider from './Divider';
export { ExampleBlock, HintSteps, SubmissionList, Tutorial } from './CodingParts';
import { LayoutMenu, placeMenu, useFullscreen, usePhone } from './EditorTools';
import { NotesPanel } from './TestPanel';
import { CODE_SPLIT, FONT_SIZES, SPLIT, TAB_SIZES, useEditorPrefs } from '../../../../lib/editorPrefs';
import '../../../../styles/practice.css';
import '../../../../styles/codingLayout.css';

export const CODING_TABS = [['desc', 'Description'], ['tutorial', 'Tutorial'], ['hints', 'Hints'], ['discuss', 'Discuss'], ['subs', 'My submissions']];
export const BOTTOM_TABS = [['cases', 'Testcase'], ['result', 'Test result']];
export const SHORTCUTS = [
  ['Ctrl + Enter', 'Run'],
  ['Ctrl + Shift + Enter', 'Submit'],
  ['Ctrl + Z', 'Undo'],
  ['Ctrl + Shift + Z', 'Redo'],
  ['Ctrl + /', 'Comment or uncomment the line'],
  ['Ctrl + F', 'Find in the code'],
  ['Alt + Up / Down', 'Move the line up or down'],
  ['Tab / Shift + Tab', 'Indent / outdent'],
  ['Esc', 'Close a menu'],
];
const percentX = (ev, box) => ((ev.clientX - box.left) / box.width) * 100;
const percentY = (ev, box) => ((ev.clientY - box.top) / box.height) * 100;
const MIN_FIT = 420; // below this the page scrolls; the footer still sticks to the bottom of the window

/** The layout's height on a computer: from its top to the bottom of the window (the page around it does not scroll). */
export function fitHeight(top, viewport, pad = 12) {
  return Math.max(MIN_FIT, Math.floor(viewport - top - pad));
}

function useFitHeight(ref, off) {
  const [h, setH] = useState(null);
  useLayoutEffect(() => {
    if (off) { setH(null); return undefined; }
    const measure = () => {
      const el = ref.current;
      if (!el) return;
      const top = el.getBoundingClientRect().top + window.scrollY;
      setH(fitHeight(top, window.innerHeight));
    };
    measure();
    window.addEventListener('resize', measure);
    const t = setTimeout(measure, 300); // after fonts and the header settle
    return () => { window.removeEventListener('resize', measure); clearTimeout(t); };
  }, [ref, off]);
  return h;
}

/** A small panel under a button: Esc or a click outside closes it, focus goes back to the button. */
function usePanel() {
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(null);
  const btn = useRef(null);
  const panel = useRef(null);
  useLayoutEffect(() => {
    if (!open) { setAt(null); return undefined; }
    const place = () => {
      if (!btn.current || !panel.current) return;
      const r = panel.current.getBoundingClientRect();
      setAt(placeMenu(btn.current.getBoundingClientRect(), { width: r.width, height: r.height }, { width: window.innerWidth, height: window.innerHeight }));
    };
    place();
    window.addEventListener('resize', place);
    return () => window.removeEventListener('resize', place);
  }, [open]);
  useEffect(() => {
    if (!open) return undefined;
    const off = (e) => { if (!btn.current?.contains(e.target) && !panel.current?.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === 'Escape') { setOpen(false); btn.current?.focus(); } };
    document.addEventListener('pointerdown', off);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', off); document.removeEventListener('keydown', esc); };
  }, [open]);
  return { open, setOpen, at, btn, panel };
}

function Toggle({ label, on, set, testid }) {
  return (
    <label className="cl-mrow">
      <span>{label}</span>
      <button type="button" role="switch" aria-checked={on} className={`cl-switch ${on ? 'on' : ''}`} onClick={() => set(!on)} data-testid={testid}><span className="sr-only">{on ? 'On' : 'Off'}</span></button>
    </label>
  );
}

/** "More": Editor, Code and View. */
export function CodingMore({ prefs, setPrefs, onFormat, onCopy, onReset, full, onFullscreen, onShortcuts, phone }) {
  const { open, setOpen, at, btn, panel } = usePanel();
  const pick = (fn) => () => { setOpen(false); fn?.(); };
  return (
    <span className="cl-more">
      <button ref={btn} type="button" className="cl-tool" aria-haspopup="dialog" aria-expanded={open} onClick={() => setOpen(!open)} data-testid="cl-more"><IcMore size={16} />More</button>
      {open && (
        <div ref={panel} className="cl-menu" role="dialog" aria-label="More editor tools" style={at ? { left: at.left, top: at.top } : { left: -9999, top: 0 }} data-testid="cl-more-panel">
          <div className="cl-mgroup" role="group" aria-labelledby="cl-mh-editor">
            <span className="cl-mh" id="cl-mh-editor">Editor</span>
            <label className="cl-mrow"><span>Font size</span>
              <select className="input" value={prefs.fontSize} onChange={(e) => setPrefs({ fontSize: Number(e.target.value) })} aria-label="Font size" data-testid="cl-font">
                {FONT_SIZES.map((s) => <option key={s} value={s}>{s}px</option>)}
              </select>
            </label>
            <label className="cl-mrow"><span>Tab size</span>
              <select className="input" value={prefs.tabSize} onChange={(e) => setPrefs({ tabSize: Number(e.target.value) })} aria-label="Tab size" data-testid="cl-tabsize">
                {TAB_SIZES.map((s) => <option key={s} value={s}>{s} spaces</option>)}
              </select>
            </label>
            <label className="cl-mrow"><span>Theme</span>
              <select className="input" value={prefs.theme} onChange={(e) => setPrefs({ theme: e.target.value })} aria-label="Theme" data-testid="cl-theme">
                <option value="dark">Dark</option><option value="light">Light</option>
              </select>
            </label>
            <Toggle label="Auto-complete" on={prefs.autocomplete} set={(v) => setPrefs({ autocomplete: v })} testid="cl-autocomplete" />
            <Toggle label="Word wrap" on={prefs.wordWrap} set={(v) => setPrefs({ wordWrap: v })} testid="cl-wrap" />
          </div>
          <div className="cl-mgroup" role="group" aria-labelledby="cl-mh-code">
            <span className="cl-mh" id="cl-mh-code">Code</span>
            {onFormat && <button type="button" className="cl-mitem" onClick={pick(onFormat)} data-testid="cl-format"><IcEdit size={15} />Format code</button>}
            <button type="button" className="cl-mitem" onClick={pick(onCopy)} data-testid="cl-copy"><IcCopy size={15} />Copy code</button>
            <button type="button" className="cl-mitem" onClick={pick(onReset)} data-testid="cl-reset"><IcRefresh size={15} />Reset to starter code</button>
          </div>
          <div className="cl-mgroup" role="group" aria-labelledby="cl-mh-view">
            <span className="cl-mh" id="cl-mh-view">View</span>
            {!phone && <button type="button" className="cl-mitem" onClick={pick(onFullscreen)} data-testid="cl-full">{full ? <IcMinimize size={15} /> : <IcMaximize size={15} />}{full ? 'Exit full screen' : 'Full screen'}</button>}
            <button type="button" className="cl-mitem" onClick={pick(onShortcuts)} data-testid="cl-shortcuts">Keyboard shortcuts</button>
          </div>
        </div>
      )}
    </span>
  );
}

function ShortcutsDialog({ onClose }) {
  const box = useRef(null);
  useEffect(() => {
    box.current?.focus();
    const esc = (e) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', esc);
    return () => document.removeEventListener('keydown', esc);
  }, [onClose]);
  return (
    <div className="cl-modal" role="presentation" onPointerDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div ref={box} className="cl-dialog" role="dialog" aria-modal="true" aria-labelledby="cl-sc-h" tabIndex={-1} data-testid="cl-shortcuts-dialog">
        <h2 id="cl-sc-h">Keyboard shortcuts</h2>
        <p className="muted small">On a Mac use Cmd in place of Ctrl.</p>
        <table className="cl-sc"><tbody>{SHORTCUTS.map(([k, v]) => <tr key={k}><th scope="row"><kbd>{k}</kbd></th><td>{v}</td></tr>)}</tbody></table>
        <button type="button" className="btn btn-ink btn-sm" onClick={onClose} data-testid="cl-shortcuts-close">Close</button>
      </div>
    </div>
  );
}

/** The editor (Monaco), or a plain text box when Monaco cannot load. */
function CodeBox({ ed, prefs }) {
  const [state, setState] = useState('loading');
  const dark = prefs.theme === 'dark';
  if (state === 'failed') {
    return <textarea className="px-code cl-plain" value={ed.text} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" style={{ fontSize: prefs.fontSize }}
      onChange={(e) => ed.onChange(e.target.value)} aria-label={ed.label} data-testid={ed.plainTestid || 'cl-code'} />;
  }
  return (
    <div className={`cl-editor ${dark ? 'dark' : ''}`} data-testid="cl-editor">
      <CodeEditor ref={ed.editorRef} files={[{ name: ed.file, text: ed.text }]} active={ed.file} docKey={ed.docKey} onChange={(_, t) => ed.onChange(t)} dark={dark}
        fontSize={prefs.fontSize} tabSize={prefs.tabSize} wordWrap={ed.wrap ?? prefs.wordWrap} autocomplete={ed.wrap ? false : prefs.autocomplete} label={ed.label}
        loadingText="Loading the editor..." failedText="The editor did not load." onState={setState} onCursor={ed.onCursor} />
    </div>
  );
}

/**
 * tabs: { desc, tutorial, hints, discuss, subs } (each tab's body); title: the question's title (for labels)
 * picker: { value, options: [{ id, label, disabled }], onChange } or { fixed: 'SQLite' }
 * ed: { file, text, docKey, onChange, label, editorRef, plainTestid, starter, wrap (always wrapped: a prompt) }; onFormat (optional), onReset()
 * testcase, result: the two bottom panels; notice: a line over the editor (a flash, a question to the student)
 * saved: 'Saved' | 'Saving...' | an error; langLabel; running; onRun, onSubmit, onDebug, onStop; disabled
 * top: the bar above the layout (Previous / Next); after: anything under it on a phone (a share card)
 * notes: { value, onChange, saving, where } (the Note-taking layout); debugPanel: the Debug layout's panel
 * editor: a node in place of the code editor (the Excel course: a formula bar over a small sheet); no Ln / Col then
 */
export default function CodingLayout({ testid = 'cl-layout', top = null, tabs, tab: tabIn, setTab: setTabIn, picker, ed, onFormat, onReset, onCopy, testcase, result,
  bottomTab: bottomIn, setBottomTab: setBottomIn, notice = null, saved = 'Saved', langLabel = '', running = false, onRun, onSubmit, onDebug, onStop, disabled = false, after = null,
  notes = null, debugPanel = null, editor = null }) {
  const phone = usePhone();
  const [prefs, setPrefs] = useEditorPrefs();
  const [tabOwn, setTabOwn] = useState('desc');
  const [bottomOwn, setBottomOwn] = useState('cases');
  const tab = tabIn ?? tabOwn;
  const setTab = setTabIn ?? setTabOwn;
  const bottomTab = bottomIn ?? bottomOwn;
  const setBottomTab = setBottomIn ?? setBottomOwn;
  const [cursor, setCursor] = useState({ ln: 1, col: 1 });
  const [shortcuts, setShortcuts] = useState(false);
  const [flash, setFlash] = useState('');
  const [focus, setFocus] = useState(false);
  const layout = phone ? 'default' : prefs.layout;
  const focusOn = focus && !phone;
  const root = useRef(null);
  const grid = useRef(null);
  const right = useRef(null);
  const stack = useRef(null);
  const height = useFitHeight(root, phone);
  const say = useCallback((text) => { setFlash(text); setTimeout(() => setFlash((f) => (f === text ? '' : f)), 3500); }, []);
  const [full, fullscreen] = useFullscreen(right, () => say('Full screen is not available in this browser.'));
  const act = (fn) => () => { if (disabled || !fn) return; setBottomTab('result'); fn(); };
  const copy = async () => {
    if (onCopy) { onCopy(); return; }
    try { await navigator.clipboard.writeText(ed.text); say('Copied your code.'); } catch { say('Copy did not work in this browser. Select the code and press Ctrl + C.'); }
  };
  // Ctrl / Cmd + Enter: Run; with Shift: Submit (before the editor sees the key)
  const keys = useRef({});
  keys.current = { run: act(onRun), submit: act(onSubmit), running };
  useEffect(() => {
    const el = root.current;
    if (!el) return undefined;
    const down = (e) => {
      if (e.key !== 'Enter' || !(e.ctrlKey || e.metaKey) || e.altKey) return;
      e.preventDefault(); e.stopPropagation();
      if (keys.current.running) return;
      (e.shiftKey ? keys.current.submit : keys.current.run)();
    };
    el.addEventListener('keydown', down, true);
    return () => el.removeEventListener('keydown', down, true);
  }, []);
  const left = (
    <section className="cl-pane cl-left" aria-label="The question">
      <div className="cl-tabs" role="tablist" aria-label="Question">
        {CODING_TABS.map(([k, label]) => (
          <button key={k} type="button" role="tab" id={`cl-lt-${k}`} aria-selected={tab === k} aria-controls="cl-left-body" className="cl-tab" onClick={() => setTab(k)} data-testid={`cl-tab-${k}`}>{label}</button>
        ))}
      </div>
      <div className="cl-body" id="cl-left-body" role="tabpanel" aria-labelledby={`cl-lt-${tab}`} data-testid={`cl-body-${tab}`}>{tabs[tab]}</div>
    </section>
  );
  const bar = (
    <div className="cl-bar" role="toolbar" aria-label="Code tools">
      {picker?.fixed
        ? <span className="cl-fixed" data-testid="cl-lang-fixed">{picker.fixed}</span>
        : picker && (
          <label className="cl-lang"><span className="sr-only">Language</span>
            <select className="input" value={picker.value} onChange={(e) => picker.onChange(e.target.value)} aria-label="Language" data-testid="cl-lang">
              {picker.options.map((o) => <option key={o.id} value={o.id} disabled={o.disabled}>{o.label}</option>)}
            </select>
          </label>
        )}
      <CodingMore prefs={prefs} setPrefs={setPrefs} onFormat={onFormat} onCopy={copy} onReset={onReset} full={full} onFullscreen={fullscreen} onShortcuts={() => setShortcuts(true)} phone={phone} />
    </div>
  );
  const code = (
    <div className="cl-pane cl-code">
      {(flash || notice) && <div className="cl-notice">{flash && <p className="px-note" role="status" data-testid="cl-flash">{flash}</p>}{notice}</div>}
      {editor || <CodeBox ed={{ ...ed, onCursor: (ln, col) => setCursor({ ln, col }) }} prefs={prefs} />}
    </div>
  );
  const tests = (
    <section className="cl-pane cl-tests" aria-label="Tests">
      <div className="cl-tabs" role="tablist" aria-label="Tests">
        {BOTTOM_TABS.map(([k, label]) => <button key={k} type="button" role="tab" aria-selected={bottomTab === k} className="cl-tab" onClick={() => setBottomTab(k)} data-testid={`cl-btab-${k}`}>{label}</button>)}
      </div>
      <div className="cl-body" data-testid={`cl-bbody-${bottomTab}`}>{bottomTab === 'cases' ? testcase : result}</div>
    </section>
  );
  const foot = (
    <div className="cl-foot" data-testid="cl-foot">
      <span className="cl-status small muted" data-testid="cl-status">
        <span data-testid="cl-saved">{saved}</span>
        <span>{langLabel}</span>
        {!editor && <span>Ln {cursor.ln}, Col {cursor.col}</span>}
      </span>
      <span className="cl-acts">
        {onDebug && <button type="button" className="btn btn-outline btn-sm" onClick={act(onDebug)} disabled={disabled || running} data-testid="cl-debug"><IcBug size={15} />Debug</button>}
        {running
          ? <button type="button" className="btn btn-ink btn-sm" onClick={onStop} data-testid="cl-stop"><IcStop size={15} />Stop</button>
          : <button type="button" className="btn btn-outline btn-sm" onClick={act(onRun)} disabled={disabled} data-testid="cl-run"><IcPlay size={15} />Run</button>}
        <button type="button" className="btn btn-signal btn-sm" onClick={act(onSubmit)} disabled={disabled || running} data-testid="cl-submit"><IcUpload size={15} />Submit</button>
      </span>
    </div>
  );
  const viewTools = !phone && (
    <span className="cl-view" role="group" aria-label="Layout">
      <LayoutMenu layout={layout} setLayout={(id) => setPrefs({ layout: id })} focus={focusOn} setFocus={setFocus} />
      <button type="button" className="pp-tool" aria-pressed={focusOn} onClick={() => setFocus(!focusOn)} data-testid="pp-focus"><IcFocus size={16} />{focusOn ? 'Exit focus' : 'Focus mode'}</button>
    </span>
  );
  const notesPanel = notes
    ? <NotesPanel notes={notes.value || ''} setNotes={notes.onChange} saving={notes.saving} where={notes.where} />
    : <section className="pp-pane pp-notes" aria-label="Notes" data-testid="pp-notes"><div className="pp-body muted small">Notes are not available here.</div></section>;
  const debugBox = debugPanel || <section className="pp-pane pp-debug" aria-label="Debug" data-testid="pp-debug"><div className="pp-body muted small">Press Debug to see your code run step by step.</div></section>;
  const third = layout === 'notes' ? notesPanel : layout === 'debug' ? debugBox : null;
  const three = layout !== 'default';
  const dialog = shortcuts && <ShortcutsDialog onClose={() => setShortcuts(false)} />;
  if (phone) {
    return (
      <div className="cl cl-phone" ref={root} data-testid={testid} data-phone>
        {top}
        {left}
        <section className="cl-right" ref={right} aria-label="Your code">{bar}{code}{tests}{foot}</section>
        {after}
        {dialog}
      </div>
    );
  }
  return (
    <div className="cl" ref={root} data-testid={testid} data-layout={layout} data-focus={focusOn ? '1' : undefined} style={height ? { height } : undefined}>
      <div className="cl-topbar">{top}{viewTools}</div>
      <div className="cl-grid" ref={grid} style={{ gridTemplateColumns: focusOn ? 'minmax(0, 1fr)' : `${prefs.split}% 10px minmax(0, 1fr)` }}>
        {!focusOn && left}
        {!focusOn && <Divider value={prefs.split} min={SPLIT.min} max={SPLIT.max} def={SPLIT.def} step={SPLIT.step} measure={percentX} set={(n) => setPrefs({ split: n })} boxRef={grid} label="Resize the question panel" testid="cl-divider" />}
        <section className={`cl-right ${full ? 'cl-full' : ''}`} ref={right} aria-label="Your code">
          {bar}
          {three
            ? <div className="cl-three" data-testid="cl-three">{code}<div className="cl-side">{third}{tests}</div></div>
            : (
              <div className="cl-stack" ref={stack} style={{ gridTemplateRows: `minmax(60px, ${prefs.codeSplit}fr) 10px minmax(60px, ${100 - prefs.codeSplit}fr)` }}>
                {code}
                <Divider axis="y" value={prefs.codeSplit} min={CODE_SPLIT.min} max={CODE_SPLIT.max} def={CODE_SPLIT.def} step={CODE_SPLIT.step} measure={percentY} set={(n) => setPrefs({ codeSplit: n })} boxRef={stack} label="Resize the code and Testcase panels" testid="cl-divider-y" />
                {tests}
              </div>
            )}
          {foot}
        </section>
      </div>
      {after}
      {dialog}
    </div>
  );
}
