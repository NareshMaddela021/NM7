// The practice editor, shared by the coding and SQL practice pages and by nm7 Courses' Try it (SQL and DSA): the
// toolbar (the language or database picker, Format, Reset, then Dark, font size, Full screen, Layouts and Focus mode
// from EditorTools), any notes under it (children), and the editor itself (playground/CodeEditor: Monaco with line
// numbers; a plain text box when Monaco can't load). The page keeps the code, runs it and lays out the panels; this
// only draws the editor part, so every page that writes code looks and works the same.
// Backward compatible by design: every prop has the old page's default, and the test ids are passed in by the page.
import { useState } from 'react';
import { IcEdit, IcRefresh } from '../../../../components/icons';
import CodeEditor from '../../../playground/CodeEditor';
import { ViewTools } from './EditorTools';
import '../../../../styles/practice.css';

/**
 * picker: { label, value, options: [{ id, label, disabled }], onChange, testid } (left out: no picker)
 * view: the ViewTools props (dark, fontSize, setPrefs, phone, full, onFullscreen, layout, setLayout, focus, setFocus, layouts)
 * ready: false shows `waiting` (the page's code is still loading) instead of the editor
 * plain: { testid, onKeyDown, onSelect, onFocus } for the plain text box shown when the editor can't load
 */
export default function PracticeEditor({
  toolsLabel = 'Code tools', picker, onFormat, formatDisabled = false, formatTestid = 'pp-format', formatLabel = 'Format',
  onReset, resetDisabled = false, resetTestid = 'pp-reset', resetLabel = 'Reset', view, children,
  boxRef, boxClass = '', boxStyle, ready = true, waiting = 'Loading your code...',
  editorRef, file, text, docKey, onChange, tabSize = 2, label, loadingText = 'Loading the editor...', failedText = 'The editor did not load.',
  onSelection, onCursor, onState, plain = {}, Editor = CodeEditor,
}) {
  const [state, setState] = useState('loading');
  const tell = (s) => { setState(s); onState?.(s); };
  const dark = !!view?.dark;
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
        {onFormat && <button type="button" className="pp-tool" onClick={onFormat} disabled={formatDisabled} data-testid={formatTestid}><IcEdit size={16} />{formatLabel}</button>}
        {onReset && <button type="button" className="pp-tool" onClick={onReset} disabled={resetDisabled} data-testid={resetTestid}><IcRefresh size={16} />{resetLabel}</button>}
        {view && <ViewTools {...view} />}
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
