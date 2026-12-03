import { execFileSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { jsTrace, instrument } from './jstrace';
import { importBlock, pyTrace } from './pytrace';
import { nextStop, outputAt, readTrace, stepOver } from './trace';

/** Runs a program the way engine-js does (an async function with console and readLine) and returns its lines. */
async function runJs(code, input = '') {
  const lines = [];
  const ins = input.split('\n');
  let at = 0;
  const readLine = () => (at < ins.length ? ins[at++] : null);
  const AsyncFunction = Object.getPrototypeOf(async () => {}).constructor;
  await new AsyncFunction('console', 'readLine', 'prompt', code)({ log: (...a) => lines.push({ stream: 'stdout', text: a.join(' ') }) }, readLine, readLine);
  return lines;
}
const runPy = (code, input = '') => execFileSync('python3', ['-I', '-c', code], { input, encoding: 'utf8' }).split('\n').map((text) => ({ stream: 'stdout', text }));

const JS = `function square(n) {
  const r = n * n;
  return r;
}
let total = 0;
for (let i = 1; i <= 3; i++) {
  total += square(i);
  console.log('total', total);
}
const name = readLine();
console.log('bye', name);`;

const PY = `def square(n):
    r = n * n
    return r

total = 0
for i in range(1, 4):
    total += square(i)
    print("total", total)
name = input()
print("bye", name)`;

describe('JavaScript debugger', () => {
  it('records each statement with its line, function and the variables there', async () => {
    const t = readTrace(await runJs(jsTrace(JS), 'Asha'));
    expect(t.end).toEqual({ stopped: false, error: '' });
    expect(t.output).toBe('total 1\ntotal 5\ntotal 14\nbye Asha');
    expect(t.steps[0]).toMatchObject({ line: 5, fn: '<main>', depth: 0 });
    const inSquare = t.steps.find((s) => s.fn === 'square' && s.line === 3);
    expect(inSquare.vars).toMatchObject({ n: '1', r: '1' });
    expect(inSquare.depth).toBe(1);
    const last = t.steps.at(-1);
    expect(last.line).toBe(11);
    expect(last.vars).toMatchObject({ total: '14', name: '"Asha"' });
    // the output so far at a step
    const third = t.steps.findIndex((s) => s.line === 8 && s.vars.total === '5');
    expect(outputAt(t, third)).toBe('total 1');
  });
  it('breakpoints, step over and the step limit', async () => {
    const t = readTrace(await runJs(jsTrace(JS)));
    const bp = new Set([8]);
    const a = nextStop(t.steps, 0, bp);
    expect(t.steps[a].line).toBe(8);
    const b = nextStop(t.steps, a, bp);
    expect(t.steps[b].line).toBe(8);
    expect(nextStop(t.steps, b, bp, -1)).toBe(a);
    const call = t.steps.findIndex((s) => s.line === 7);
    expect(t.steps[stepOver(t.steps, call)].line).toBe(8); // over square()
    const loop = readTrace(await runJs(jsTrace('let n = 0;\nwhile (true) {\n  n++;\n}', 50)));
    expect(loop.end.stopped).toBe(true);
    expect(loop.steps).toHaveLength(50);
  });
  it('a runtime error ends the recording with the error; a syntax error is said before running', async () => {
    const t = readTrace(await runJs(jsTrace('const a = 1;\nnull.x;')));
    expect(t.end.error).toMatch(/TypeError/);
    expect(() => instrument('let = ;')).toThrow(SyntaxError);
  });
});

describe('Python debugger', () => {
  it('records the visitor lines with frames, variables and output', () => {
    const t = readTrace(runPy(pyTrace(PY), 'Ravi\n'));
    expect(t.end).toEqual({ stopped: false, error: '' });
    expect(t.output.trim()).toBe('total 1\ntotal 5\ntotal 14\nbye Ravi');
    const ret = t.steps.find((s) => s.fn === 'square' && s.event === 'return');
    expect(ret.vars).toMatchObject({ n: '1', r: '1' });
    expect(ret.depth).toBe(1);
    expect(t.steps.at(-1).vars).toMatchObject({ total: '14', name: "'Ravi'" });
    expect(Object.keys(t.steps.at(-1).vars)).not.toContain('square'); // functions are left out
  });
  it('stops at the step limit and reports errors with their line', () => {
    expect(readTrace(runPy(pyTrace('while True:\n    pass', 30))).end.stopped).toBe(true);
    const t = readTrace(runPy(pyTrace('x = 1\ny = x / 0')));
    expect(t.end.error).toBe('Line 2: ZeroDivisionError: division by zero');
  });
  it('lists the imports so the engine loads the packages', () => {
    expect(importBlock('import pandas as pd\nfrom sklearn.tree import X')).toBe('if False:\n    import pandas\n    import sklearn\n');
    expect(pyTrace('import math\nprint(math.pi)')).toMatch(/^if False:\n {4}import math\n/);
  });
});
