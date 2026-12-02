// Monaco (the editor of VS Code, open source), bundled from the monaco-editor package into lazy chunks served from
// nm7.si: this file loads only when /playground opens. Its language workers (TypeScript, CSS, HTML, JSON) start
// themselves from nm7.si too (new Worker(new URL(...)) inside the package). The editor gives autocomplete, error
// underlines, Format document, Find / Replace, light / dark and font size.
import * as monaco from 'monaco-editor/editor/editor.main';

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
