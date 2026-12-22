// Python course (PLAN PY): rule 2 finds each idea in code and refuses it before its lesson.
import { describe, expect, it } from 'vitest';
import { ideasIn, rule2Problems, TEACHES } from './rule2';
import { lessonEntry } from './order';

describe('rule 2 (nothing before its lesson)', () => {
  it('every idea names a real lesson', () => {
    for (const t of TEACHES) expect(lessonEntry(t.lesson), t.id).not.toBeNull();
  });

  it.each([
    ['print("Hi", 3)', ['print']],
    ['x = 3\nprint(x)', ['print', 'variable']],
    ['print("a" + "b")', ['print', 'maths']],
    ['n = int(input())', ['variable', 'input', 'types']],
    ['for i in range(5):\n    print(i)', ['print', 'for']],
    ['print(s[0])', ['print', 'index']],
    ['for ch in s:\n    print(ch)', ['print', 'for']],
    ['if "a" in s:\n    print(1)', ['print', 'if', 'in']],
    ['a = [1, 2]', ['variable', 'list']],
    ['print(f"{x}")', ['print', 'fstring']],
    ['# hi\nprint("#")', ['print', 'comment']],
    ['print("# not a comment")', ['print']],
    ['d = {}', ['variable', 'dict']],
    ['def f(n):\n    return f(n - 1)', ['maths', 'def', 'return', 'recursion']],
    // defined and then called (even twice) is not recursion; a call inside its own body is
    ['def greet():\n    print("Hi")\ngreet()\ngreet()', ['print', 'def']],
    ['def a(n):\n    return n\ndef b(n):\n    return a(n) + 1\nprint(b(2))', ['print', 'maths', 'def', 'return']],
    ['def f(n):\n    if n == 0:\n        return 0\n    return n + f(n - 1)\nprint(f(3))', ['print', 'maths', 'compare', 'if', 'def', 'return', 'recursion']],
    ['while n > 0:\n    n = n // 10', ['variable', 'maths', 'compare', 'while']],
  ])('%j uses %j', (code, ideas) => {
    expect(ideasIn(code).sort()).toEqual([...ideas].sort());
  });

  it('refuses an idea before its lesson and allows it after', () => {
    expect(rule2Problems('py-1-2', 'x', { code: 'x = 3\nprint(x)' })).toEqual(['x: uses variables before 2.1 Variables']);
    expect(rule2Problems('py-2-1', 'x', { code: 'x = 3\nprint(x)' })).toEqual([]);
    expect(rule2Problems('py-1-2', 'x', { text: 'Use `input()` here' })).toHaveLength(1);
    expect(rule2Problems('py-0-7', 'x', { code: 'print("Hi")', allow: ['print'] })).toEqual([]);
  });
});
