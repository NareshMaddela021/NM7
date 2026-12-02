// The JavaScript / TypeScript engine (a web worker; TypeScript arrives already turned into JavaScript). It runs the
// code once and is then thrown away (run.js terminates it, also on the time limit). console.* lines go back to the
// page; prompt() / readLine() read the input box one line at a time. lockdown() runs first: see lockdown.js.
import { lockdown } from './lockdown';
import { capped, show } from './format';

const post = self.postMessage.bind(self); // kept before lockdown takes postMessage away from the visitor's code

self.onmessage = async (ev) => {
  self.onmessage = null; // one job per worker
  const { code = '', stdin = '' } = ev.data || {};
  const out = capped((stream, text) => post({ type: 'out', stream, text }));
  const line = (stream) => (...a) => out(stream, a.map((x) => show(x)).join(' '));
  const lines = String(stdin).split('\n');
  let at = 0;
  const readLine = () => (at < lines.length ? lines[at++] : null);
  const console = {
    log: line('stdout'), info: line('stdout'), debug: line('stdout'), warn: line('stderr'), error: line('stderr'),
    table: (rows) => out('stdout', show(rows)), dir: line('stdout'), trace: line('stderr'), assert: (ok, ...a) => { if (!ok) line('stderr')('Assertion failed:', ...a); },
    group: line('stdout'), groupEnd: () => {}, time: () => {}, timeEnd: () => {}, clear: () => {},
  };
  self.console = console;
  self.prompt = readLine;
  self.readLine = readLine;
  // timers: the run is done when the code has returned and no timer is waiting (an interval keeps it going until it
  // is cleared or the time limit ends the worker)
  const waiting = new Set();
  let returned = false;
  const idle = () => { if (returned && !waiting.size) post({ type: 'done' }); };
  const { setTimeout: st, clearTimeout: ct, setInterval: si, clearInterval: ci } = self;
  self.setTimeout = (fn, ms, ...a) => { const id = st(() => { waiting.delete(id); try { if (typeof fn === 'function') fn(...a); } catch (e) { post({ type: 'error', text: show(e) }); } idle(); }, ms); waiting.add(id); return id; };
  self.clearTimeout = (id) => { ct(id); waiting.delete(id); idle(); };
  self.setInterval = (fn, ms, ...a) => { const id = si(() => { try { if (typeof fn === 'function') fn(...a); } catch (e) { post({ type: 'error', text: show(e) }); } }, ms); waiting.add(id); return id; };
  self.clearInterval = (id) => { ci(id); waiting.delete(id); idle(); };
  self.addEventListener('unhandledrejection', (e) => { e.preventDefault(); post({ type: 'error', text: show(e.reason) }); });
  lockdown(self);
  try {
    const AsyncFunction = Object.getPrototypeOf(async () => {}).constructor;
    const names = ['console', 'prompt', 'readLine', 'setTimeout', 'clearTimeout', 'setInterval', 'clearInterval'];
    await new AsyncFunction(...names, code)(console, readLine, readLine, self.setTimeout, self.clearTimeout, self.setInterval, self.clearInterval);
    returned = true;
    idle();
  } catch (e) {
    post({ type: 'error', text: e instanceof Error ? `${e.name}: ${e.message}` : show(e) });
  }
};
