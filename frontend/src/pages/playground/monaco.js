// Monaco (the editor of VS Code, open source), bundled from the monaco-editor package into lazy chunks served from
// nm7.si: this file loads only when /playground opens. Its language workers (TypeScript, CSS, HTML, JSON) are
// built as separate files on nm7.si too (MonacoEnvironment below). The editor gives autocomplete, error
// underlines, Format document, Find / Replace, light / dark and font size.
import * as monaco from 'monaco-editor/editor/editor.main';
import EditorWorker from 'monaco-editor/editor/editor.worker?worker';
import TsWorker from 'monaco-editor/language/typescript/ts.worker?worker';
import CssWorker from 'monaco-editor/language/css/css.worker?worker';
import HtmlWorker from 'monaco-editor/language/html/html.worker?worker';
import JsonWorker from 'monaco-editor/language/json/json.worker?worker';

// Vite builds each worker as its own file on nm7.si; Monaco asks here for the one a language needs (without this the
// built site logged "Failed to load worker script for label: editorWorkerService" and ran that work on the page)
self.MonacoEnvironment = {
  getWorker(_, label) {
    if (label === 'typescript' || label === 'javascript') return new TsWorker();
    if (label === 'css' || label === 'scss' || label === 'less') return new CssWorker();
    if (label === 'html' || label === 'handlebars' || label === 'razor') return new HtmlWorker();
    if (label === 'json') return new JsonWorker();
    return new EditorWorker();
  },
};

const ts = monaco.typescript || monaco.languages.typescript;
if (ts) {
  const common = { target: ts.ScriptTarget.ES2022, allowNonTsExtensions: true, jsx: ts.JsxEmit.Preserve, lib: ['es2022', 'dom'] };
  ts.typescriptDefaults.setCompilerOptions({ ...common, strict: true, noEmit: true });
  ts.javascriptDefaults.setCompilerOptions({ ...common, allowJs: true, checkJs: false });
  ts.javascriptDefaults.setDiagnosticsOptions({ noSemanticValidation: true, noSyntaxValidation: false });
  // prompt() and readLine() read the Input box in the JS / TS engine
  ts.typescriptDefaults.addExtraLib('declare function readLine(): string | null;', 'file:///nm7-playground.d.ts');
}

export default monaco;
