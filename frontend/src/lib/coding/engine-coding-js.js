// The JavaScript coding engine (a web worker, thrown away after one check): lockdown() first, then the person's code
// is loaded and its function is called once per case. console.log is captured per case. Whole numbers bigger than
// 2^53 arrive as BigInt. Answers go back as JSON text (BigInt as its digits), and the page compares them with the
// expected values without ever parsing those as JavaScript numbers (lib/coding/rawjson.js).
// In:  { code, fn, cases (JSON text [{ a: [args], e? }]) }, or { mode: 'stdio', code, cases (JSON text [{ in, files? }]) }
//      for a whole program (Programming basics, harnessStdioJs.js; the result is { error } or { tests: [{ out, error }] }),
//      or { mode: 'web', ... } for one on a page, with timers and fetch (the JavaScript course's Chapters 12-13,
//      harnessWebJs.js; the same result).
// Out: { type: 'ready' } as soon as the engine has loaded (the page starts the time limit then), then
//      { type: 'result', json: { printed, error?, cases: [{ got, out, error }] } }.
import { lockdown } from '../playground/lockdown';
import { show } from '../playground/format';
import { parse } from './rawjson';
import { toJson, toValue, where } from './jsvalues';
import { runJsStdio } from './harnessStdioJs';
import { runJsWeb } from './harnessWebJs';

const post = self.postMessage.bind(self);

self.onmessage = (ev) => {
  self.onmessage = null;
  const { code = '', fn = '', cases = '[]', mode = '' } = ev.data || {};
  if (mode === 'web') {
    lockdown(self); // (timers stay: the pretend clock waits on them; the program's fetch is the problem's own answers)
    runJsWeb(String(code), JSON.parse(String(cases))).then((r) => {
      if (!r.syntax) { post({ type: 'result', json: JSON.stringify(r) }); return; }
      const e = { name: 'SyntaxError', message: r.error.replace(/^SyntaxError: /, '') };
      import('./jsSyntax').then((m) => m.syntaxWhere(code, e), () => r.error)
        .then((error) => post({ type: 'result', json: JSON.stringify({ error }) }));
    });
    return;
  }
  if (mode === 'stdio') {
    lockdown(self);
    const r = runJsStdio(String(code), JSON.parse(String(cases)));
    if (!r.syntax) { post({ type: 'result', json: JSON.stringify(r) }); return; }
    const e = { name: 'SyntaxError', message: r.error.replace(/^SyntaxError: /, '') };
    import('./jsSyntax').then((m) => m.syntaxWhere(code, e), () => r.error)
      .then((error) => post({ type: 'result', json: JSON.stringify({ error }) }));
    return;
  }
  let buf = [];
  const line = (...a) => { if (buf.length < 200) buf.push(a.map((x) => (typeof x === 'string' ? x : show(x))).join(' ')); };
  const console = { log: line, info: line, debug: line, warn: line, error: line, table: line, dir: line, trace: line, group: line, groupEnd: () => {}, time: () => {}, timeEnd: () => {}, assert: (ok, ...a) => { if (!ok) line('Assertion failed:', ...a); }, clear: () => {} };
  self.console = console;
  lockdown(self);
  const take = () => { const s = buf.join('\n').slice(0, 2000); buf = []; return s; };
  let f;
  try {
    f = new Function('console', `${code}\n;return typeof ${fn} === 'function' ? ${fn} : undefined;\n//# sourceURL=solution.js`)(console);
  } catch (e) {
    const printed = take();
    if (!(e instanceof SyntaxError)) { post({ type: 'result', json: JSON.stringify({ error: where(e), printed, cases: [] }) }); return; }
    // the browser gives no line for a syntax error: find it with acorn, loaded only now
    import('./jsSyntax').then((m) => m.syntaxWhere(code, e), () => where(e))
      .then((error) => post({ type: 'result', json: JSON.stringify({ error, printed, cases: [] }) }));
    return;
  }
  const printed = take();
  if (typeof f !== 'function') {
    post({ type: 'result', json: JSON.stringify({ error: `Write a function named ${fn} (keep the first line: function ${fn}(...) {)`, printed, cases: [] }) });
    return;
  }
  const out = [];
  for (const c of parse(cases).v) {
    const obj = Object.fromEntries(c.v);
    const args = (obj.a?.v || []).map(toValue);
    const row = { got: null, out: '', error: '' };
    try { row.got = toJson(f(...args)); } catch (e) { row.error = e instanceof RangeError && /call stack/i.test(e.message) ? 'RangeError: too many calls inside calls (is there a base case?)' : where(e); }
    row.out = take();
    out.push(row);
  }
  post({ type: 'result', json: JSON.stringify({ printed, cases: out }) });
};

post({ type: 'ready' });
