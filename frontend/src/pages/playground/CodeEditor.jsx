// The playground's editor: one Monaco editor with a model per file (switching tabs keeps each file's undo history).
// Monaco loads on first use (./monaco.js, its own chunks).
import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react';
import { editorLanguage } from '../../lib/playground/templates';

let loading;
const loadMonaco = () => (loading ||= import('./monaco').then((m) => m.default, (e) => { loading = undefined; throw e; }));

const CodeEditor = forwardRef(function CodeEditor({ files, active, onChange, dark, fontSize, readOnly, docKey, label, loadingText, failedText, onState, onCursor, tabSize = 2 }, ref) {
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
  useEffect(() => { tell.current?.(state); }, [state]); // 'loading' | 'ready' | 'failed' (the skill check's plain box fallback)

  useImperativeHandle(ref, () => ({
    format: () => ed.current?.getAction('editor.action.formatDocument')?.run(),
    find: () => ed.current?.getAction('actions.find')?.run(),
    replace: () => ed.current?.getAction('editor.action.startFindReplaceAction')?.run(),
    focus: () => ed.current?.focus(),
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
        automaticLayout: true, minimap: { enabled: false }, fontSize, theme: dark ? 'vs-dark' : 'vs', readOnly,
        scrollBeyondLastLine: false, tabSize: 2, wordWrap: 'on', ariaLabel: label, fixedOverflowWidgets: true,
      });
      ed.current.onDidChangeCursorPosition((e) => cursor.current?.(e.position.lineNumber, e.position.column));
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

  return (
    <div className="pg-editor" data-testid="pg-editor" data-state={state}>
      {state !== 'ready' && <p className="muted pg-editor-note" role={state === 'failed' ? 'alert' : 'status'}>{state === 'failed' ? failedText : loadingText}</p>}
      <div ref={box} className="pg-editor-box" />
    </div>
  );
});

export default CodeEditor;
