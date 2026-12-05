import { describe, expect, it } from 'vitest';
import { formatCode } from './formatCode';
import { runCases } from './run';
import { allCases, startCases, testCount, withAnswers } from './cases';
import { PROBLEMS, problemById, solutionNotes, solutionOf } from '../coding';
import { splitTests } from './rawjson';

const p = problemById('basics-e1');

/* A stand-in worker: says 'ready' after `load` ms, answers `run` ms after the job arrives. */
function fakeWorker({ load, run, answer = '"Odd"' }) {
  return () => {
    const w = { terminate() { w.dead = true; } };
    setTimeout(() => { if (!w.dead) w.onmessage?.({ data: { type: 'ready' } }); }, load);
    w.postMessage = () => {
      setTimeout(() => { if (!w.dead) w.onmessage?.({ data: { type: 'result', json: JSON.stringify({ printed: '', cases: [{ got: answer, out: '', error: '' }] }) } }); }, load + run);
    };
    return w;
  };
}

describe('JavaScript time limit', () => {
  it('starts when the engine is ready, so a slow start is not a timeout', async () => {
    const r = await runCases({ lang: 'javascript', code: '', p, cases: [{ args: ['7'], expected: '"Odd"' }] }, { makeWorker: fakeWorker({ load: 80, run: 5 }), timeLimit: 50 }).done;
    expect(r.status).toBe('ok');
    expect(r.cases[0].ok).toBe(true);
  });
  it('still stops code that runs too long after it starts', async () => {
    const r = await runCases({ lang: 'javascript', code: '', p, cases: [{ args: ['7'] }] }, { makeWorker: fakeWorker({ load: 5, run: 200 }), timeLimit: 40 }).done;
    expect(r.status).toBe('timeout');
  });
  it('an engine that never starts is a load failure, not a timeout', async () => {
    const r = await runCases({ lang: 'javascript', code: '', p, cases: [{ args: ['7'] }] }, { makeWorker: fakeWorker({ load: 10_000, run: 0 }), timeLimit: 20, loadLimit: 40 }).done;
    expect(r.status).toBe('error');
    expect(r.error).toMatch(/JavaScript did not start/);
  });
  it('runs every Submit case in one worker', async () => {
    let made = 0;
    const make = fakeWorker({ load: 1, run: 1 });
    const cases = allCases(p);
    await runCases({ lang: 'javascript', code: '', p, cases }, { makeWorker: () => { made += 1; return make(); }, timeLimit: 100 }).done;
    expect(made).toBe(1);
  });
});

describe('Format', () => {
  it('lays out one-line JavaScript', () => {
    expect(formatCode('javascript', 'function digitSum(n){let s=0;while(n>0){s+=n%10;n=Math.floor(n/10)}return s}')).toBe(
      'function digitSum(n) {\n  let s=0;\n  while(n>0) {\n    s+=n%10;\n    n=Math.floor(n/10)\n  }\n  return s\n}\n',
    );
  });
  it('leaves strings, comments, for-loops and empty braces alone', () => {
    const out = formatCode('javascript', 'const t="a;{b}"; // x;y\nfor(let i=0;i<3;i++){}\nconst o={};');
    expect(out).toBe('const t="a;{b}"; // x;y\nfor(let i=0;i<3;i++) {}\nconst o={};\n');
  });
  it('indents Java and C++ by 4 and keeps #include', () => {
    expect(formatCode('java', 'class Solution { public String evenOrOdd(long n) { return "Odd"; } }')).toBe('class Solution {\n    public String evenOrOdd(long n) {\n        return "Odd";\n    }\n}\n');
    expect(formatCode('cpp', '#include <bits/stdc++.h>\nint f(){if(1){return 1;}else{return 0;}}')).toBe('#include <bits/stdc++.h>\nint f() {\n    if(1) {\n        return 1;\n    } else {\n        return 0;\n    }\n}\n');
  });
  it('Python: tabs and 2-space steps become 4, line-end spaces go, blank runs shrink', () => {
    expect(formatCode('python', 'def f(n):\n\tif n:   \n\t\treturn 1\n\n\n\n\treturn 0')).toBe('def f(n):\n    if n:\n        return 1\n\n    return 0\n');
    expect(formatCode('python', 'def f(n):\n  return [1,\n         2]\n')).toBe('def f(n):\n    return [1,\n         2]\n');
    expect(formatCode('python', 'def f():\n    s = """\n  keep\n"""\n    return s\n')).toBe('def f():\n    s = """\n  keep\n"""\n    return s\n');
  });
});

describe('hidden tests and solutions', () => {
  it('Submit checks the visible tests and the hidden ones', () => {
    const q = { ...p, hidden: '[[[11],"Odd"],[[12],"Even"],[[99999999999999999999],"Odd"]]' };
    expect(startCases(q)).toHaveLength(3);
    expect(allCases(q)).toHaveLength(6);
    expect(testCount(q)).toBe(6);
    expect(allCases(q)[5].args).toEqual(['99999999999999999999']);
    expect(withAnswers(q, [{ args: ['12'] }])[0].expected).toBe('"Even"');
  });
  it('every problem with hidden tests has them in the same format', () => {
    for (const x of PROBLEMS.filter((y) => y.hidden != null)) {
      expect(typeof x.hidden).toBe('string');
      expect(() => splitTests(x.hidden)).not.toThrow();
    }
  });
  it('reads solutions with an explanation and complexity', () => {
    const q = { solution: { python: 'def f(): pass', javascript: 'function f() {}', explanation: 'Look at the last digit.', complexity: 'O(1) time, O(1) space' } };
    expect(solutionOf(q, 'javascript')).toBe('function f() {}');
    expect(solutionOf(q, 'explanation')).toBe('Look at the last digit.'); // not a language; the page only asks for languages
    expect(solutionNotes(q)).toEqual({ explanation: 'Look at the last digit.', complexity: 'O(1) time, O(1) space' });
    expect(solutionNotes({})).toEqual({ explanation: '', complexity: '' });
  });
});
