// Runs a whole JavaScript program (Programming basics) once per test, the way Node would: the test's input is what
// require('fs').readFileSync(0, 'utf8') returns (fd 0 and '/dev/stdin' are both standard input), the problem's files
// are in a fresh in-memory folder for each test (readFileSync, writeFileSync, appendFileSync, existsSync), and
// console.log / process.stdout.write are what it prints (console.error goes to standard error in Node, so it is not
// output here either). process.exit() just ends the program. Values are printed like Node's console.log for the
// simple cases (strings, numbers, true / false, arrays and plain objects on one line).
// prompt(message) (the JavaScript course's input, like Python's input()): returns the next line of the test's input,
// without its newline, or null once no line is left. The message is never printed: a test compares only what the
// program prints with console.log, and a browser shows a prompt's message in its box, not in the output. It reads
// the same input as readFileSync(0), so after a prompt() that returns what is left. Node has no prompt(): CI gives it
// the same one (scripts/basics/prompt_shim.cjs).
// The problem page runs this in a web worker (engine-coding-js.js, mode 'stdio'); CI runs the very same file in Node
// (scripts/basics/run_js.mjs) and checks that real Node prints the same for every reference solution.
//   runJsStdio(code, cases) -> { error, syntax? } (the code does not compile) | { tests: [{ out, error }] }
//   cases: [{ in: 'input text', files?: { 'data.txt': 'text' } }]

export const OUT_LIMIT = 200_000;
const KEEP = 20_000;

class Exit extends Error {}
class TooMuch extends Error {}

function str(x, inner, seen) {
  if (typeof x === 'string') return inner ? `'${x.replace(/\\/g, '\\\\').replace(/'/g, "\\'").replace(/\n/g, '\\n')}'` : x;
  if (typeof x === 'number') return Object.is(x, -0) ? '-0' : String(x);
  if (typeof x === 'bigint') return `${x}n`;
  if (typeof x === 'function') return x.name ? `[Function: ${x.name}]` : '[Function (anonymous)]';
  if (x === null || typeof x !== 'object') return String(x);
  if (seen.includes(x)) return '[Circular *1]';
  const next = [...seen, x];
  if (Array.isArray(x)) return x.length ? `[ ${x.map((y) => str(y, true, next)).join(', ')} ]` : '[]';
  if (x instanceof Map) return x.size ? `Map(${x.size}) { ${[...x].map(([k, v]) => `${str(k, true, next)} => ${str(v, true, next)}`).join(', ')} }` : 'Map(0) {}';
  if (x instanceof Set) return x.size ? `Set(${x.size}) { ${[...x].map((v) => str(v, true, next)).join(', ')} }` : 'Set(0) {}';
  if (x instanceof Error) return String(x.stack || x);
  const name = x.constructor && x.constructor !== Object ? `${x.constructor.name} ` : '';
  const keys = Object.keys(x);
  if (!keys.length) return `${name}{}`;
  const key = (k) => (/^[A-Za-z_$][\w$]*$/.test(k) ? k : `'${k}'`);
  return `${name}{ ${keys.map((k) => `${key(k)}: ${str(x[k], true, next)}`).join(', ')} }`;
}

/** One console.log line: its values joined by spaces, like Node. */
export const logLine = (args) => `${args.map((a) => str(a, false, [])).join(' ')}\n`;

/** "Line 3: TypeError: ..." (new Function puts 2 lines before the code). */
export function whereJs(e) {
  if (e instanceof RangeError && /call stack/i.test(e.message)) return 'RangeError: too many calls inside calls (is there a base case?)';
  if (!(e instanceof Error)) return `Uncaught ${str(e, true, [])}`;
  const m = /main\.js:(\d+):(\d+)/.exec(String(e.stack || ''));
  const text = `${e.name || 'Error'}: ${e.message}`;
  return m ? `Line ${Math.max(1, Number(m[1]) - 2)}: ${text}` : text;
}

function noFile(name) {
  const e = new Error(`ENOENT: no such file or directory, open '${name}'`);
  e.code = 'ENOENT';
  return e;
}

export function runJsStdio(code, cases) {
  let program;
  try {
    program = new Function('require', 'process', 'console', 'prompt', `${code}\n//# sourceURL=main.js`);
  } catch (e) {
    return { error: whereJs(e), syntax: e instanceof SyntaxError };
  }
  const tests = (cases || []).map((c) => {
    let out = '';
    let size = 0;
    const write = (s) => {
      size += s.length;
      if (size > OUT_LIMIT) throw new TooMuch('Your code printed too much (over 200,000 characters). Look for a loop that never ends.');
      if (out.length < KEEP) out += s;
    };
    let stdin = String(c?.in ?? '').replace(/\r\n/g, '\n');
    const files = new Map(Object.entries(c?.files || {}));
    const isStdin = (p) => p === 0 || p === '/dev/stdin';
    const fs = {
      readFileSync(p) {
        if (isStdin(p)) { const s = stdin; stdin = ''; return s; }
        const name = String(p).replace(/^\.\//, '');
        if (!files.has(name)) throw noFile(name);
        return files.get(name);
      },
      writeFileSync(p, data) { files.set(String(p).replace(/^\.\//, ''), String(data)); },
      appendFileSync(p, data) { const n = String(p).replace(/^\.\//, ''); files.set(n, (files.get(n) || '') + String(data)); },
      existsSync(p) { return files.has(String(p).replace(/^\.\//, '')); },
    };
    const require = (name) => {
      if (name === 'fs' || name === 'node:fs') return fs;
      if (name === 'readline' || name === 'node:readline') throw new Error('Read the input with require("fs").readFileSync(0, "utf8") on this page (readline is not available).');
      throw new Error(`Cannot find module '${name}'`);
    };
    /** The next input line (no newline), or null when the input is used up. */
    const prompt = () => {
      if (stdin === '') return null;
      const k = stdin.indexOf('\n');
      const line = k < 0 ? stdin : stdin.slice(0, k);
      stdin = k < 0 ? '' : stdin.slice(k + 1);
      return line;
    };
    const quiet = () => {};
    const console = { log: (...a) => write(logLine(a)), info: (...a) => write(logLine(a)), error: quiet, warn: quiet, debug: (...a) => write(logLine(a)) };
    const process = {
      argv: ['node', 'main.js'],
      env: {},
      exit: () => { throw new Exit(); },
      stdout: { write: (s) => { write(String(s)); return true; } },
      stderr: { write: () => true },
    };
    const row = { out: '', error: '' };
    try {
      program(require, process, console, prompt);
    } catch (e) {
      if (e instanceof TooMuch) row.error = e.message;
      else if (!(e instanceof Exit)) row.error = whereJs(e);
    }
    row.out = out;
    return row;
  });
  return { tests };
}
