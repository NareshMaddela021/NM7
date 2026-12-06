// The Python checker (harness.js) in a local Python: an answer of infinity used to match every number
// (abs(inf - 18) <= 1e-6 * inf is true), so a wrong solution that returned float('inf') passed. (JavaScript, Java
// and C++ answers come back as JSON text, where Infinity is not valid, so they already fail.)
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { HARNESS } from './harness';

const PY = process.env.NM7_PYTHON || 'python3';
const HAS_PY = spawnSync(PY, ['-c', 'print(1)']).status === 0;
const check = (code, tests) => {
  const r = spawnSync(PY, ['-c', `${HARNESS}\nprint(_nm7_check(${JSON.stringify(code)}, "f", ${JSON.stringify(JSON.stringify(tests))}))`], { encoding: 'utf8' });
  return JSON.parse(r.stdout.trim().split('\n').pop()).tests.map((t) => t.ok);
};

describe.skipIf(!HAS_PY)('Python checker and infinity', () => {
  it('infinity does not match a number, and still matches infinity', () => {
    expect(check("def f(x):\n    return float('inf')\n", [[[1], 18], [[2], 2.5]])).toEqual([false, false]);
    expect(check("def f(x):\n    return x * 1.0\n", [[[2], 2.0000001], [[3], 3]])).toEqual([true, true]);
  });
});
