import { describe, expect, it } from 'vitest';
import { formatCode } from './formatCode';
import { runCases } from './run';
import { allCases, startCases, testCount, withAnswers } from './cases';
import { PROBLEMS, problemById, solutionNotes, solutionOf } from '../coding';
import { parse, splitTests } from './rawjson';
import { toJson, toValue } from './jsvalues';
import { judge } from './judge';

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
  it('reads solutions with how it works, time, space and a common mistake', () => {
    const q = { solution: { python: 'def f(): pass', javascript: 'function f() {}', how: 'Look at the last digit.', time: 'O(1)', space: 'O(1)', commonMistake: 'Lower case.' } };
    expect(solutionOf(q, 'javascript')).toBe('function f() {}');
    expect(solutionOf(q, 'java')).toBe('');
    expect(solutionNotes(q)).toEqual({ how: 'Look at the last digit.', time: 'O(1)', space: 'O(1)', commonMistake: 'Lower case.' });
    expect(solutionNotes({})).toEqual({ how: '', time: '', space: '', commonMistake: '' });
  });
});

describe('content batches 1-5 (E1-E20, M1-M20, H1-H10)', () => {
  const batch = PROBLEMS.filter((x) => x.topic === 'basics' && /^([EM]([1-9]|1[0-9]|20)|H([1-9]|10))$/.test(x.code));
  it('has 3 examples, 3 hints, a solution in Python and JavaScript, similar questions and at least 10 hidden tests', () => {
    expect(batch).toHaveLength(50);
    for (const x of batch) {
      expect(x.examples).toHaveLength(3);
      expect(x.hints).toHaveLength(3);
      expect(x.solution.python).toContain(`def ${x.fn}(`);
      expect(x.solution.javascript).toBeTruthy();
      for (const k of ['how', 'time', 'space', 'commonMistake']) expect(x.solution[k]).toBeTruthy();
      expect(x.similar.every((id) => problemById(id))).toBe(true);
      expect(splitTests(x.hidden).length).toBeGreaterThanOrEqual(10); // 10, plus any added to catch a known bug
      expect(testCount(x)).toBe(splitTests(x.tests).length + splitTests(x.hidden).length);
    }
    expect(testCount(problemById('basics-e1'))).toBe(13);
    for (const x of batch) {
      if (x.level === 'easy') expect(x.followUp).toBeNull();
      else expect(x.followUp).toMatch(/\?/);
    }
  });
  it('the JavaScript reference solution passes every visible and hidden test (big numbers exact)', () => {
    for (const x of batch) {
      const fn = x.fn.replace(/_+([a-z0-9])/g, (_, c) => c.toUpperCase());
      const f = new Function(`${x.solution.javascript}\nreturn ${fn};`)();
      const cases = allCases(x);
      const rows = cases.map((c) => ({ got: toJson(f(...c.args.map((a) => toValue(parse(a))))), out: '' }));
      const res = judge(x, cases, rows);
      const bad = res.filter((r) => r.ok !== true).map((r) => `${x.code} ${r.input}: got ${r.got}, expected ${r.expected}`);
      expect(bad).toEqual([]);
    }
  });
  it('keeps big numbers exact in the hidden tests', () => {
    expect(problemById('basics-e2').hidden).toContain('[[999999999999999999],162]');
    expect(problemById('basics-e9').hidden).toContain('[[1000000000000000001],true]');
    expect(problemById('basics-e14').hidden).toContain('[[19],121645100408832000]');
    expect(problemById('basics-m12').hidden).toContain('[[90],2880067194370816120]');
    expect(problemById('basics-m19').hidden).toContain('[[999999999999999999],999999999]');
    expect(problemById('basics-m5').hidden).toContain('[[1000000000000000000],249999999999999995]');
    expect(problemById('basics-m7').hidden).toContain('[[1000000000000000000],"110111100000101101101011001110100111011001000000000000000000"]');
    expect(problemById('basics-e19').hidden).toContain('[[999999999999999999],150094635296999121]');
    expect(problemById('basics-h9').hidden).toContain('[[1000000000000000000],13122212213313233323123313213211312231]');
    expect(problemById('basics-h7').hidden).toContain('[[1000000000000000000],150094635296999121]');
    expect(problemById('basics-h6').hidden).toContain('[[1000000000000000],67500000000000001]');
    expect(problemById('basics-h3').hidden).toContain('[["99999999999999999999","99999999999999999999"],9]');
  });
  it('H3 has hidden tests with 1,000-digit inputs (constraints say up to 1,000 digits)', () => {
    const h3 = problemById('basics-h3');
    const long = allCases(h3).filter((c) => c.args.some((a) => a.length > 900));
    expect(long.map((c) => c.expected)).toEqual(['1', '2', '9']);
    expect(splitTests(h3.hidden)).toHaveLength(10);
  });
  it('compares decimals with a small tolerance (1600 matches 1600.0)', () => {
    const e11 = problemById('basics-e11');
    const cases = [{ args: ['10000', '8', '2'], expected: '1600.0' }, { args: ['1', '1', '1'], expected: '0.01' }];
    expect(judge(e11, cases, [{ got: '1600' }, { got: '0.010000000000000002' }]).map((r) => r.ok)).toEqual([true, true]);
    expect(judge(e11, cases, [{ got: '1600.5' }, { got: '0.02' }]).map((r) => r.ok)).toEqual([false, false]);
  });
});
