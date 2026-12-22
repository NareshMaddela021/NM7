// JavaScript course: rule 2 finds each idea in code and refuses it before its lesson.
import { describe, expect, it } from 'vitest';
import { ideasIn, rule2Problems, TEACHES } from './rule2';
import { lessonEntry } from './order';

describe('rule 2 (nothing before its lesson)', () => {
  it('every idea names a real lesson', () => {
    for (const t of TEACHES) expect(lessonEntry(t.lesson), t.id).not.toBeNull();
  });

  it.each([
    ['console.log("Hi", 3);', ['log']],
    ['let x = 3;\nconsole.log(x);', ['log', 'variable']],
    ['console.log("a" + "b");', ['log', 'maths']],
    ['const name = "Asha";\nconsole.log(`Hi ${name.length}`);', ['log', 'variable', 'template', 'length']],
    ['const n = Number(prompt());', ['variable', 'prompt', 'types']],
    ['if (n === null) {\n  console.log("none");\n}', ['log', 'compare', 'if', 'nothing']],
    ['if (a > 1) {\n  x = 1;\n} else if (a < 0) {\n  x = 2;\n}', ['compare', 'if', 'elseif']],
    ['const ok = a && !b;', ['variable', 'logic']],
    ['const y = a !== b ? 1 : 2;', ['variable', 'compare', 'ternary']],
    ['switch (d) {\n  case 1:\n    break;\n}', ['switch']],
    ['for (let i = 0; i < 5; i++) {\n  console.log(i);\n}', ['log', 'variable', 'maths', 'compare', 'for']],
    ['for (const ch of s) {\n  console.log(ch);\n}', ['log', 'variable', 'for', 'forof']],
    ['console.log(s[0], s.slice(1));', ['log', 'index']],
    ['console.log(s.toUpperCase());', ['log', 'strmethods']],
    ['const a = [1, 2];\na.push(3);', ['variable', 'array', 'arraymethods']],
    ['const g = [[1, 2], [3, 4]];\nconsole.log(g[1][0]);', ['log', 'variable', 'array', 'index', 'nested']],
    ['const p = { name: "Asha", age: 20 };', ['variable', 'object']],
    ['for (const k in p) {\n  console.log(k);\n}', ['log', 'variable', 'for', 'objloop']],
    ['const m = new Map();', ['variable', 'mapset']],
    ['// hi\nconsole.log("// not a comment");', ['log', 'comment']],
    ['function add(a, b) {\n  return a + b;\n}', ['maths', 'function', 'return']],
    ['function greet(name = "friend") {\n  console.log(name);\n}', ['log', 'function', 'default']],
    ['const sq = (x) => x * x;', ['variable', 'maths', 'arrow']],
    ['function f(n) {\n  if (n === 0) {\n    return 0;\n  }\n  return n + f(n - 1);\n}', ['maths', 'compare', 'if', 'function', 'return', 'recursion']],
    // defined and then called (even twice) is not recursion
    ['function hi() {\n  console.log("Hi");\n}\nhi();\nhi();', ['log', 'function']],
    ['try {\n  JSON.parse(s);\n} catch (e) {\n  throw new Error("bad");\n}', ['json', 'try', 'throw']],
    ['const d = xs.map((x) => x * 2).filter((x) => x > 2);', ['variable', 'maths', 'compare', 'arrow', 'map', 'filter']],
    ['const [a, ...rest] = xs;', ['variable', 'index', 'spread']],
    ['class Dog extends Animal {\n  constructor(n) {\n    super(n);\n    this.n = n;\n  }\n}', ['class', 'extends']],
    ['document.querySelector("#b").addEventListener("click", go);', ['document', 'select', 'events']],
    ['setTimeout(() => console.log(1), 10);', ['log', 'arrow', 'timers']],
    ['const r = await fetch(url);', ['variable', 'async', 'fetch']],
  ])('%j uses %j', (code, ideas) => {
    expect(ideasIn(code).sort()).toEqual([...ideas].sort());
  });

  it('refuses an idea before its lesson and allows it after', () => {
    expect(rule2Problems('js-1-2', 'x', { code: 'let x = 3;\nconsole.log(x);' })).toEqual(['x: uses let and const before 2.1 let and const']);
    expect(rule2Problems('js-2-1', 'x', { code: 'let x = 3;\nconsole.log(x);' })).toEqual([]);
    expect(rule2Problems('js-1-2', 'x', { text: 'Use `prompt()` here' })).toHaveLength(1);
    expect(rule2Problems('js-0-7', 'x', { code: 'console.log("Hi");', allow: ['log'] })).toEqual([]);
    expect(rule2Problems('js-14-6', 'x', { code: 'const r = await fetch(url);' })).toEqual([]);
  });
});

describe('the ternary operator (3.6)', () => {
  it('is found in code, but a question mark that ends an English question is not it', () => {
    expect(ideasIn('const a = b > 2 ? "big" : "small";')).toContain('ternary');
    for (const s of ['What does this program show?', 'x ?? 0', 'user?.name', 'Which line is wrong?\nA: line 2']) expect(ideasIn(s)).not.toContain('ternary');
  });
});

describe('spread and destructuring (10.5)', () => {
  it('is found in code, but three dots that stand for "some code" are not it', () => {
    for (const s of ['Math.max(...marks)', 'const all = [...a, ...b];', 'const copy = { ...p };', 'const [a, b] = pair;']) expect(ideasIn(s)).toContain('spread');
    for (const s of ['(item, i) => ...', '.filter(...).map(...)', 'and so on...']) expect(ideasIn(s)).not.toContain('spread');
  });
});
