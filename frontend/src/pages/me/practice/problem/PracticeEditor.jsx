// The practice editor, shared by the coding and SQL practice pages and by nm7 Courses' Try it (SQL and DSA): the
// toolbar (the language or database picker, Format, Reset, then Dark, font size, Full screen, Layouts and Focus mode
// from EditorTools), any notes under it (children), and the editor itself (playground/CodeEditor: Monaco with line
// numbers; a plain text box when Monaco can't load). The page keeps the code, runs it and lays out the panels; this
// only draws the editor part, so every page that writes code looks and works the same.
// more: the toolbar is one row, the picker and a More menu (problem/MoreMenu) holding Format, Reset and the view
// tools; the practice problem pages use it so the toolbar never wraps (off by default: the old toolbar).
// Backward compatible by design: every prop has the old page's default, and the test ids are passed in by the page.
import { useState } from 'react';
import { IcEdit, IcRefresh } from '../../../../components/icons';
import CodeEditor from '../../../playground/CodeEditor';
import { ViewTools } from './EditorTools';
import MoreMenu from './MoreMenu';
import '../../../../styles/practice.css';

/**
 * picker: { label, value, options: [{ id, label, disabled }], onChange, testid } (left out: no picker)
 * view: the ViewTools props (dark, fontSize, setPrefs, phone, full, onFullscreen, layout, setLayout, focus, setFocus, layouts)
 * ready: false shows `waiting` (the page's code is still loading) instead of the editor
 * plain: { testid, onKeyDown, onSelect, onFocus } for the plain text box shown when the editor can't load
 * extra: more toolbar buttons after Format and Reset (the SQL course workspace's Show tables, Focus and Full screen)
 * darkEditor: a dark editor without the view tools (the SQL course mode's editors)
 */
export default function PracticeEditor({
  toolsLabel = 'Code tools', picker, onFormat, formatDisabled = false, formatTestid = 'pp-format', formatLabel = 'Format',
  onReset, resetDisabled = false, resetTestid = 'pp-reset', resetLabel = 'Reset', view, more = false, children,
  boxRef, boxClass = '', boxStyle, ready = true, waiting = 'Loading your code...',
  editorRef, file, text, docKey, onChange, tabSize = 2, label, loadingText = 'Loading the editor...', failedText = 'The editor did not load.',
  onSelection, onCursor, onState, plain = {}, Editor = CodeEditor, extra = null, darkEditor = false,
}) {
  const [state, setState] = useState('loading');
  const tell = (s) => { setState(s); onState?.(s); };
  const dark = darkEditor || !!view?.dark;
  // Format and Reset: in the toolbar, or in the More menu (close shuts it after one is used)
  const tools = (close) => (
    <>
      {onFormat && <button type="button" className="pp-tool" onClick={() => { onFormat(); close?.(); }} disabled={formatDisabled} data-testid={formatTestid}><IcEdit size={16} />{formatLabel}</button>}
      {onReset && <button type="button" className="pp-tool" onClick={() => { onReset(); close?.(); }} disabled={resetDisabled} data-testid={resetTestid}><IcRefresh size={16} />{resetLabel}</button>}
    </>
  );
  return (
    <>
      <div className="pp-bar" role="toolbar" aria-label={toolsLabel}>
        {picker && (
          <label className="pp-lang">
            <span className="sr-only">{picker.label}</span>
            <select className="input" value={picker.value} onChange={(e) => picker.onChange(e.target.value)} aria-label={picker.label} data-testid={picker.testid}>
              {picker.options.map((o) => <option key={o.id} value={o.id} disabled={o.disabled}>{o.label}</option>)}
            </select>
          </label>
        )}
        {more ? (
          <MoreMenu
            {...(view || {})}
            setPrefs={view?.setPrefs || (() => {})}
            tools={(close) => tools(close)}
          />
        ) : (
          <>
            {tools()}
            {extra}
            {view && <ViewTools {...view} />}
          </>
        )}
      </div>
      {children}
      <div ref={boxRef} className={`pp-editor ${boxClass} ${dark ? 'dark' : ''}`.replace(/\s+/g, ' ').trim()} style={boxStyle} data-testid="pp-editor-box">
        {!ready ? <p className="muted pg-editor-note" role="status">{waiting}</p>
          : state === 'failed'
            ? <textarea className="px-code pp-plain" value={text} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => onChange(e.target.value)}
                onKeyDown={plain.onKeyDown ? (e) => plain.onKeyDown(e, onChange) : undefined} onSelect={plain.onSelect} onFocus={plain.onFocus} aria-label={label} data-testid={plain.testid} />
            : <Editor ref={editorRef} files={[{ name: file, text }]} active={file} docKey={docKey} onChange={(_, t) => onChange(t)} dark={dark} fontSize={view?.fontSize} tabSize={tabSize}
                label={label} loadingText={loadingText} failedText={failedText} onState={tell} onCursor={onCursor} onSelection={onSelection} />}
      </div>
    </>
  );
}
