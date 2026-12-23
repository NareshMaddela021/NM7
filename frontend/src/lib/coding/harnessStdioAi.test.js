// The Prompt engineering course, Chapter 7: a program's ask_ai(prompt) is a stub. It returns the first canned reply
// whose words all appear in the prompt (any case), else a "did not understand" line. Run in python3 with the very
// harness the browser's Pyodide runs (harnessStdio.js), so the two cannot disagree.
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS_STDIO } from './harnessStdio';

const python = spawnSync('python3', ['--version']).status === 0;
const run = (code, cases) => {
  const driver = `${HARNESS_STDIO}\nimport sys\nprint(_nm7_stdio(sys.argv[1], sys.argv[2]))`;
  const r = spawnSync('python3', ['-I', '-c', driver, code, JSON.stringify(cases)], { encoding: 'utf8' });
  return JSON.parse(r.stdout);
};
const AI = [{ when: ['notice', 'canteen'], say: 'Canteen closed on Sunday.' }, { when: ['telugu'], say: 'ఆదివారం క్యాంటీన్ మూసి ఉంటుంది.' }];

describe.skipIf(!python)('ask_ai() in a Python program', () => {
  it('returns the first reply whose words are all in the prompt, in any case', () => {
    const r = run('print(ask_ai("Write a NOTICE for the Canteen"))\nprint(ask_ai("Now in Telugu"))', [{ in: '', ai: AI }]);
    expect(r.tests[0]).toEqual({ out: 'Canteen closed on Sunday.\nఆదివారం క్యాంటీన్ మూసి ఉంటుంది.\n', error: '' });
  });

  it('a prompt that matches nothing gets a clear line, not an error', () => {
    const r = run('print(ask_ai("hello"))', [{ in: '', ai: AI }]);
    expect(r.tests[0].out).toContain('did not understand this prompt');
  });

  it('works with input() and a prompt built from it, and each test has its own replies', () => {
    const code = 'name = input()\nprint(ask_ai("Greet " + name))';
    const r = run(code, [{ in: 'Ravi\n', ai: [{ when: ['ravi'], say: 'Hello Ravi' }] }, { in: 'Sita\n', ai: [{ when: ['sita'], say: 'Hello Sita' }] }]);
    expect(r.tests.map((t) => t.out)).toEqual(['Hello Ravi\n', 'Hello Sita\n']);
  });

  it('a prompt that is not text is a friendly TypeError, and without "ai" there is no ask_ai', () => {
    expect(run('ask_ai(5)', [{ in: '', ai: AI }]).tests[0].error).toMatch(/ask_ai\(\) needs the prompt as text/);
    expect(run('ask_ai("x")', [{ in: '' }]).tests[0].error).toMatch(/NameError/);
  });
});
