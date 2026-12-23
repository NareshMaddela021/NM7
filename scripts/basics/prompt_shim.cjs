// Node has no prompt(); the page's JavaScript harness (frontend/src/lib/coding/harnessStdioJs.js) gives a program one
// that reads standard input a line at a time. langrun.py loads this file first (node --require) so real Node runs a
// program that uses prompt() the same way: the next line without its newline, or null once no line is left; the
// message is never printed; readFileSync(0) after a prompt() returns what is left. main.js keeps its own line numbers.
const fs = require('fs');

const read = fs.readFileSync;
let rest = null; // the input not read yet, once a prompt() has read it

globalThis.prompt = () => {
  if (rest === null) rest = String(read(0, 'utf8')).replace(/\r\n/g, '\n');
  if (rest === '') return null;
  const k = rest.indexOf('\n');
  const line = k < 0 ? rest : rest.slice(0, k);
  rest = k < 0 ? '' : rest.slice(k + 1);
  return line;
};
fs.readFileSync = function readFileSync(p, ...more) {
  if (rest !== null && (p === 0 || p === '/dev/stdin')) { const s = rest; rest = ''; return s; }
  return read.call(this, p, ...more);
};
