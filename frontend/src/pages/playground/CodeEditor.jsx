// The playground's editor: one Monaco editor with a model per file (switching tabs keeps each file's undo history).
// Monaco loads on first use (./monaco.js, its own chunks).
import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react';
import { editorLanguage } from '../../lib/playground/templates';
import { pythonEnter } from '../../lib/coding/pyEnter';

let loading;
const loadMonaco = () => (loading ||= import('./monaco').then((m) => m.default, (e) => { loading = undefined; throw e; }));

// blockPaste (contests only): paste, drop and the context menu are turned off in this editor, and onPasteBlocked is
// told each time someone tries (the page shows a short message). Practice and the playground keep paste.
/** The editor's font: Monaco's own code fonts, then Noto Sans Telugu (styles/base.css) so Telugu in code and strings
 *  shapes correctly instead of splitting into separate letters (styles/teluguFont.test.js). */
export const EDITOR_FONT = "ui-monospace, Menlo, Monaco, Consolas, 'Droid Sans Mono', 'Courier New', 'Noto Sans Telugu', monospace";
/** Monaco's suggestion options for auto-complete on or off. */
export const suggestOptions = (on) => ({
  quickSuggestions: on ? { other: true, comments: false, strings: false } : false,
  suggestOnTriggerCharacters: on, wordBasedSuggestions: on ? 'currentDocument' : 'off', parameterHints: { enabled: on },
});

const CodeEditor = forwardRef(function CodeEditor({ files, active, onChange, dark, fontSize, readOnly, docKey, label, loadingText, failedText, onState, onCursor, onSelection, tabSize = 2, blockPaste = false, onPasteBlocked, wordWrap = true, autocomplete = true }, ref) {
  const box = useRef(null);
  const ed = useRef(null);
  const models = useRef({});
  const monacoRef = useRef(null);
  const change = useRef(onChange);
  change.current = onChange;
  const [state, setState] = useState('loading');
  const tell = useRef(onState);
  tell.current = onState;
  const cursor = useRef(onCursor); // optional: (line, column) as the caret moves (the practice page's Ln / Col)
  cursor.current = onCursor;
  const selection = useRef(onSelection); // optional: the selected text ('' for none) as it changes (the SQL page's Run selected)
  selection.current = onSelection;
  const blocked = useRef(onPasteBlocked);
  blocked.current = onPasteBlocked;
  useEffect(() => { tell.current?.(state); }, [state]); // 'loading' | 'ready' | 'failed' (the skill check's plain box fallback)

  useImperativeHandle(ref, () => ({
    format: () => ed.current?.getAction('editor.action.formatDocument')?.run(),
    find: () => ed.current?.getAction('actions.find')?.run(),
    replace: () => ed.current?.getAction('editor.action.startFindReplaceAction')?.run(),
    focus: () => ed.current?.focus(),
    /** The text of the main selection, '' when nothing is selected. */
    selectedText: () => {
      const m = ed.current?.getModel();
      const sel = ed.current?.getSelection();
      return m && sel && !sel.isEmpty() ? m.getValueInRange(sel) : '';
    },
    /** Replaces the whole open file as one change that Ctrl+Z can undo (the practice page's Format). */
    replaceAll: (text) => {
      const m = ed.current?.getModel();
      if (!m) return false;
      ed.current.pushUndoStop();
      ed.current.executeEdits('format', [{ range: m.getFullModelRange(), text }]);
      ed.current.pushUndoStop();
      return true;
    },
    /** The editor's own errors (red underlines) in a file, e.g. TypeScript type errors: ["Line 3: ..."]. */
    errors: (name) => {
      const m = models.current[name];
      const monaco = monacoRef.current;
      if (!m || !monaco) return [];
      return monaco.editor.getModelMarkers({ resource: m.uri }).filter((x) => x.severity === monaco.MarkerSeverity.Error).map((x) => `Line ${x.startLineNumber}: ${x.message}`);
    },
  }), []);

  // the editor itself, once
  useEffect(() => {
    let dead = false;
    loadMonaco().then((monaco) => {
      if (dead || !box.current) return;
      monacoRef.current = monaco;
      ed.current = monaco.editor.create(box.current, {
        automaticLayout: true, minimap: { enabled: false }, fontSize, fontFamily: EDITOR_FONT, theme: dark ? 'vs-dark' : 'vs', readOnly,
        scrollBeyondLastLine: false, tabSize: 2, wordWrap: wordWrap ? 'on' : 'off', ariaLabel: label, fixedOverflowWidgets: true,
        ...suggestOptions(autocomplete),
        ...(blockPaste ? { contextmenu: false, dragAndDrop: false, dropIntoEditor: { enabled: false }, pasteAs: { enabled: false } } : {}),
      });
      if (blockPaste) {
        const no = () => blocked.current?.();
        ed.current.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyV, no);
        ed.current.addCommand(monaco.KeyMod.Shift | monaco.KeyCode.Insert, no);
        const stop = (e) => { e.preventDefault(); e.stopPropagation(); no(); };
        box.current.addEventListener('paste', stop, true);
        box.current.addEventListener('drop', stop, true);
        ed.current.onDidPaste(() => { ed.current?.trigger('nopaste', 'undo', null); no(); }); // any way that got past the above
      }
      ed.current.onDidChangeCursorPosition((e) => cursor.current?.(e.position.lineNumber, e.position.column));
      ed.current.onDidChangeCursorSelection((e) => {
        const m = ed.current?.getModel();
        selection.current?.(m && !e.selection.isEmpty() ? m.getValueInRange(e.selection) : '');
      });
      // Python: Enter after a line ending in ":" always indents one more level (Monaco's own rule can miss when typing fast)
      const editor = ed.current;
      editor.addCommand(monaco.KeyCode.Enter, () => {
        const m = editor.getModel();
        const sels = editor.getSelections() || [];
        const at = sels.length === 1 && sels[0].isEmpty() ? sels[0].getPosition() : null;
        const line = at && m ? m.getLineContent(at.lineNumber) : '';
        const go = at && pythonEnter(line.slice(0, at.column - 1), line.slice(at.column - 1), m.getOptions().tabSize);
        if (!go) { editor.trigger('keyboard', 'type', { text: '\n' }); return; }
        const range = new monaco.Range(at.lineNumber, at.column, at.lineNumber, at.column + go.drop);
        editor.executeEdits('python-enter', [{ range, text: go.text, forceMoveMarkers: true }]);
        editor.setPosition({ lineNumber: at.lineNumber + 1, column: go.text.length });
        editor.revealPosition(editor.getPosition());
      }, "editorTextFocus && !editorReadonly && editorLangId == 'python' && !suggestWidgetVisible && !inSnippetMode && !inlineSuggestionVisible");
      setState('ready');
    }, () => { if (!dead) setState('failed'); });
    return () => {
      dead = true;
      ed.current?.dispose();
      ed.current = null;
      Object.values(models.current).forEach((m) => m.dispose());
      models.current = {};
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // a different snippet / template: new models
  useEffect(() => {
    const monaco = monacoRef.current;
    if (state !== 'ready' || !monaco) return;
    Object.values(models.current).forEach((m) => m.dispose());
    models.current = {};
    const stamp = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
    for (const f of files) {
      const m = monaco.editor.createModel(f.text, editorLanguage(f.name), monaco.Uri.parse(`file:///${stamp}/${f.name}`));
      m.updateOptions({ tabSize });
      m.onDidChangeContent(() => change.current?.(f.name, m.getValue()));
      models.current[f.name] = m;
    }
    ed.current.setModel(models.current[active] || models.current[files[0]?.name] || null);
  }, [state, docKey]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { if (state === 'ready' && models.current[active]) ed.current.setModel(models.current[active]); }, [state, active]);
  useEffect(() => { if (state === 'ready') monacoRef.current.editor.setTheme(dark ? 'vs-dark' : 'vs'); }, [state, dark]);
  useEffect(() => { if (state === 'ready') ed.current.updateOptions({ fontSize, readOnly }); }, [state, fontSize, readOnly]);
  useEffect(() => { if (state === 'ready') ed.current.updateOptions({ ariaLabel: label }); }, [state, label]);
  // the coding layout's editor settings (More > Editor), changed while the editor is open
  useEffect(() => { if (state === 'ready') ed.current.updateOptions({ wordWrap: wordWrap ? 'on' : 'off', ...suggestOptions(autocomplete) }); }, [state, wordWrap, autocomplete]);
  useEffect(() => { if (state === 'ready') Object.values(models.current).forEach((m) => m.updateOptions({ tabSize })); }, [state, tabSize]);

  return (
    <div className="pg-editor" data-testid="pg-editor" data-state={state}>
      {state !== 'ready' && <p className="muted pg-editor-note" role={state === 'failed' ? 'alert' : 'status'}>{state === 'failed' ? failedText : loadingText}</p>}
      <div ref={box} className="pg-editor-box" />
    </div>
  );
});

export default CodeEditor;
