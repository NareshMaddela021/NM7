// prompt() in the JavaScript harness (the JavaScript course's input): the next input line without its newline, null
// once the input is used up, the message never printed, and the same input as readFileSync(0). Real Node gets the
// same prompt() from scripts/basics/prompt_shim.cjs (checked here too when node runs).
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { runJsStdio } from './harnessStdioJs';

const outs = (code, ins) => runJsStdio(code, ins.map((x) => ({ in: x }))).tests.map((t) => t.out || t.error);

describe('prompt() in the JavaScript harness', () => {
  it('reads one line at a time and gives null when no line is left', () => {
    const code = 'const a = prompt("Your name?");\nconst b = prompt();\nconsole.log(a, b, prompt());\n';
    expect(outs(code, ['Asha\nRavi\nSita\n', 'Asha', '', 'x\r\ny\r\n', '\n'])).toEqual([
      'Asha Ravi Sita\n', // the message is never printed
      'Asha null null\n', // a last line without a newline is still a line
      'null null null\n',
      'x y null\n', // Windows line ends read as plain lines
      ' null null\n', // one empty line is an empty text, then nothing
    ]);
  });
  it('reads numbers as text, as a browser does', () => {
    expect(outs('const n = prompt();\nconsole.log(typeof n, Number(n) + 1);\n', ['41\n'])).toEqual(['string 42\n']);
  });
  it('shares the input with readFileSync(0): what is left after the prompts', () => {
    const code = 'const first = prompt();\nconst rest = require("fs").readFileSync(0, "utf8");\nconsole.log(first, JSON.stringify(rest));\n';
    expect(outs(code, ['a\nb\nc\n'])).toEqual(['a "b\\nc\\n"\n']);
  });
  it('an error keeps its line number', () => {
    expect(outs('const x = prompt();\nx.toUpperCase();\n', [''])).toEqual(["Line 2: TypeError: Cannot read properties of null (reading 'toUpperCase')"]);
  });

  const node = spawnSync('node', ['--version']).status === 0;
  it.runIf(node)('real Node with prompt_shim.cjs prints the same', () => {
    const shim = fileURLToPath(new URL('../../../../scripts/basics/prompt_shim.cjs', import.meta.url));
    const dir = mkdtempSync(join(tmpdir(), 'nm7-prompt-'));
    try {
      const code = 'const a = prompt("?");\nconst b = prompt();\nconsole.log(a, b, prompt());\nconsole.log(JSON.stringify(require("fs").readFileSync(0, "utf8")));\n';
      writeFileSync(join(dir, 'main.js'), code);
      for (const input of ['Asha\nRavi\nSita\nGita\n', 'Asha', '', 'x\r\ny\r\n']) {
        const r = spawnSync('node', ['--require', shim, join(dir, 'main.js')], { input, encoding: 'utf8' });
        expect(r.stdout, JSON.stringify(input)).toBe(outs(code, [input])[0]);
      }
    } finally { rmSync(dir, { recursive: true, force: true }); }
  });
});
