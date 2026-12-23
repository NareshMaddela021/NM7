// The JavaScript course's Chapters 12 and 13 (web pages, async code and fetch): a whole program run once per test, like
// harnessStdioJs.js, with what a browser gives a page's script and nothing from outside:
//   - document: the problem's index.html as a small page (lib/coding/miniDom.js). With a page, each line of the test's
//     input is something the student does to it after the script has run, in order:
//       click <selector>               a click on the first element it matches
//       type <selector> <text>         the field's value becomes the text, then an input event
//       change <selector> <text>       the same with a change event (a select or a checkbox's on / off)
//       press <selector> <key>         a keydown event with that key (Enter, a, ...)
//       submit <selector>              a submit event on a form
//     With the problem's outFile "index.html", the page is shown after the output as "--- index.html ---" and its
//     tidy lines (miniDom.showPage), so a test checks what the page became the same way it checks printed text.
//     Without a page, the input is what prompt() reads (one line each call), as in every other chapter.
//   - setTimeout / setInterval / clearTimeout / clearInterval on a pretend clock: timers run in time order once the
//     program waits or ends, with no real waiting; top-level await works.
//   - fetch(url): only from the problem's (or the test's own) fetch map, { url: the JSON it answers }; any other url
//     fails the way a browser's does with no network (TypeError: Failed to fetch). Never the network: the tests are
//     the same everywhere and need no internet. A map value { status: 404, body: ... } answers with that status.
// The problem page runs this in its web worker (engine-coding-js.js, mode 'web'); vitest runs the same file.
//   runJsWeb(code, cases) -> Promise<{ error, syntax? } | { tests: [{ out, error }] }>
//   cases: [{ in, files?: { 'index.html': '...' }, outFile?: 'index.html', fetch?: { url: value } }]
import { DOM_SHOW, dispatch, makeDocument, showPage } from './miniDom.js';
import { OUT_LIMIT, logLine, whereJs } from './harnessStdioJs.js';

const KEEP = 20_000;
const TIMER_LIMIT = 1000;
const AsyncFunction = (async () => {}).constructor;
const flush = () => new Promise((r) => { setTimeout(r, 0); });

class Exit extends Error {}
class TooMuch extends Error {}

/** One action line of a test on the page (see above), done; a wrong line is the problem's own mistake. */
async function act(doc, line) {
  const m = /^(click|type|change|press|submit)\s+(\S+)\s*(.*)$/.exec(line.trim());
  if (!m) throw new Error(`the test's action "${line}" is not click, type, change, press or submit`);
  const [, what, sel, rest] = m;
  const el = doc.querySelector(sel);
  if (!el) throw new Error(`the page has no ${sel} to ${what}`);
  if (what === 'click') {
    if (el.disabled) return;
    if (el.type === 'checkbox') el.checked = !el.checked;
    const go = dispatch(el, 'click');
    if (go && el.type === 'submit') { const form = el.closest('form'); if (form) dispatch(form, 'submit'); }
  } else if (what === 'type') { el.value = rest; dispatch(el, 'input'); }
  else if (what === 'change') {
    if (el.type === 'checkbox') el.checked = rest === 'on' || rest === 'true';
    else el.value = rest;
    dispatch(el, 'input');
    dispatch(el, 'change');
  } else if (what === 'press') dispatch(el, 'keydown', { key: rest || 'Enter' });
  else dispatch(el, 'submit');
}

/** A Response with the JSON a fetch map gives (or its own status and body). */
function response(url, value) {
  const own = value && typeof value === 'object' && !Array.isArray(value) && 'status' in value && 'body' in value && Object.keys(value).length === 2;
  const status = own ? Number(value.status) : 200;
  const text = JSON.stringify(own ? value.body : value);
  return { ok: status >= 200 && status < 300, status, url, json: async () => JSON.parse(text), text: async () => text };
}

async function runOne(program, c) {
  let out = '';
  let size = 0;
  const write = (s) => {
    size += s.length;
    if (size > OUT_LIMIT) throw new TooMuch('Your code printed too much (over 200,000 characters). Look for a loop that never ends.');
    if (out.length < KEEP) out += s;
  };
  const html = c?.files?.['index.html'];
  const doc = typeof html === 'string' ? makeDocument(html) : null;
  let stdin = doc ? '' : String(c?.in ?? '').replace(/\r\n/g, '\n');
  const actions = doc ? String(c?.in ?? '').replace(/\r\n/g, '\n').split('\n').filter((l) => l.trim()) : [];
  const prompt = () => {
    if (stdin === '') return null;
    const k = stdin.indexOf('\n');
    const line = k < 0 ? stdin : stdin.slice(0, k);
    stdin = k < 0 ? '' : stdin.slice(k + 1);
    return line;
  };
  const show = (a) => a.map((x) => (x && typeof x === 'object' && typeof x[DOM_SHOW] === 'function' ? x[DOM_SHOW]() : x));
  const log = (...a) => write(logLine(show(a)));
  const console = { log, info: log, debug: log, error: () => {}, warn: () => {} };
  let clock = 0;
  let seq = 0;
  const timers = [];
  const addTimer = (fn, ms, args, every) => {
    if (typeof fn !== 'function') return 0;
    seq += 1;
    timers.push({ id: seq, at: clock + Math.max(0, Number(ms) || 0), seq, fn, args, every: every ? Math.max(1, Number(ms) || 0) : 0 });
    return seq;
  };
  const clear = (id) => { const k = timers.findIndex((t) => t.id === id); if (k >= 0) timers.splice(k, 1); };
  const answers = c?.fetch || {};
  const fetch = (url) => {
    const key = String(url);
    if (!(key in answers)) return Promise.reject(new TypeError('Failed to fetch'));
    return Promise.resolve(response(key, answers[key]));
  };
  const window = { document: doc, alert: (m) => log(String(m ?? '')), console };
  const params = {
    console, prompt, fetch, document: doc || undefined, window,
    alert: window.alert,
    setTimeout: (fn, ms, ...a) => addTimer(fn, ms, a, false), setInterval: (fn, ms, ...a) => addTimer(fn, ms, a, true),
    clearTimeout: clear, clearInterval: clear,
    process: { argv: ['node', 'main.js'], env: {}, exit: () => { throw new Exit(); }, stdout: { write: (s) => { write(String(s)); return true; } } },
    require: (name) => { throw new Error(`Cannot find module '${name}'`); },
  };
  const row = { out: '', error: '' };
  let failure = null;
  const settle = async () => {
    let ran = 0;
    for (;;) {
      await flush();
      if (failure) return;
      if (!timers.length) return;
      timers.sort((a, b) => a.at - b.at || a.seq - b.seq);
      const t = timers.shift();
      clock = t.at;
      if (t.every) { seq += 1; timers.push({ ...t, at: clock + t.every, seq }); }
      if ((ran += 1) > TIMER_LIMIT) { failure = new TooMuch('Too many timer calls (is a setInterval never cleared?)'); return; }
      try { await t.fn(...t.args); } catch (e) { failure = e; }
    }
  };
  // a handler's error stops the run the way an uncaught error does on a page's console
  const guard = (fn) => async () => { try { await fn(); } catch (e) { failure = failure || e; } };
  program(...Object.values(params)).catch((e) => { failure = e; });
  await settle();
  for (const a of actions) {
    if (failure) break;
    await guard(() => act(doc, a))();
    await settle();
  }
  if (failure instanceof TooMuch) row.error = failure.message;
  else if (failure && !(failure instanceof Exit)) row.error = whereJs(failure);
  if (!row.error && c?.outFile === 'index.html' && doc) {
    try { write(`--- index.html ---\n${showPage(doc)}\n`); } catch (e) { row.error = e.message; }
  }
  row.out = out;
  return row;
}

export async function runJsWeb(code, cases) {
  const names = ['console', 'prompt', 'fetch', 'document', 'window', 'alert', 'setTimeout', 'setInterval', 'clearTimeout', 'clearInterval', 'process', 'require'];
  let program;
  try {
    program = new AsyncFunction(...names, `${code}\n//# sourceURL=main.js`);
  } catch (e) {
    return { error: whereJs(e), syntax: e instanceof SyntaxError };
  }
  const tests = [];
  for (const c of cases || []) tests.push(await runOne(program, c));
  return { tests };
}
