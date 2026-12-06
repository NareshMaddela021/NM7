// Problem page fixes: "Runtime error" when the first failed test crashed, the line of a JavaScript syntax error,
// and the hint when the code looks like the other language.
import { describe, expect, it } from 'vitest';
import { headline } from '../../pages/me/practice/problem/TestPanel';
import { syntaxWhere } from './jsSyntax';
import { looksLike } from './langs';

const sub = (cases) => ({ status: 'ok', kind: 'submit', cases });

describe('submit verdict', () => {
  it('says Runtime error when the first failed test crashed, Wrong answer when it returned a wrong value', () => {
    expect(headline(sub([{ ok: true }, { ok: false, error: 'Line 2: ZeroDivisionError: division by zero' }]))).toBe('Runtime error');
    expect(headline(sub([{ ok: false, got: '3', error: '' }, { ok: false, error: 'Line 2: TypeError' }]))).toBe('Wrong answer');
    expect(headline(sub([{ ok: true }, { ok: true }]))).toBe('Accepted');
  });
});

describe('JavaScript syntax errors show the line', () => {
  it('finds the line with acorn', () => {
    const e = new SyntaxError("Unexpected identifier 'y'");
    expect(syntaxWhere('function f(a) {\n  let x = 1\n  def y\n}', e)).toBe("Line 3: SyntaxError: Unexpected identifier 'y'");
    expect(syntaxWhere('def top_score(nums):\n    return 1\n', new SyntaxError('Unexpected identifier'))).toMatch(/^Line 1: SyntaxError/);
  });
  it('keeps the message alone when acorn finds nothing wrong', () => {
    expect(syntaxWhere('function f() { return 1; }', new SyntaxError('odd'))).toBe('SyntaxError: odd');
  });
});

describe('code in the other language', () => {
  it('spots Python in the JavaScript box and JavaScript in the Python box', () => {
    expect(looksLike('javascript', 'def top_score(nums):\n    return max(nums)\n')).toBe('python');
    expect(looksLike('javascript', '# note\ndef f(a, b) -> int:\n    pass')).toBe('python');
    expect(looksLike('python', 'function topScore(nums) {\n  return Math.max(...nums);\n}')).toBe('javascript');
    expect(looksLike('python', 'const topScore = (nums) => Math.max(...nums);')).toBe('javascript');
  });
  it('stays quiet for code in the right language', () => {
    expect(looksLike('python', 'def top_score(nums):\n    best = nums[0]\n    return best\n')).toBeNull();
    expect(looksLike('javascript', 'function topScore(nums) {\n  // def x(): is a comment\n  return 1;\n}')).toBeNull();
    expect(looksLike('java', 'def f():')).toBeNull();
  });
});
