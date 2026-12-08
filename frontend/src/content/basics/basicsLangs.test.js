// Programming basics in C, C++, Java and JavaScript: every topic's langs file has all 471 problems in each language
// (a starter and a solution, Fix it / Change it starters that differ, the language's own text where it prints
// something else), 5 checkpoint questions and a Learn example per language; loading a topic puts them into the
// problems (the picker then offers five languages, the page shows that language's text, notes and expected output);
// C, C++ and Java go to the code runner with every test as one case (files written before main), JavaScript runs in
// the in-browser harness (checked here on real reference solutions, files included). That every reference solution
// really passes in gcc, g++, Java and Node is checked by build.py --verify in CI's basics-langs job.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import {
  BASICS_PROBLEMS, BASICS_TOPICS, basicsFor, basicsProblemById, basicsTopicById, checkpointLang, checkpointOf, learnOf, loadBasicsLangs,
} from '../../lib/basics';
import { BASICS_FILES, BASICS_LANGS, langsOf, looksLike, starterFor } from '../../lib/coding/langs';
import { runStdio } from '../../lib/coding/run';
import { BASICS_SOON, runStdioOnRunner, runtimeError, withFiles } from '../../lib/coding/runner';
import { runJsStdio } from '../../lib/coding/harnessStdioJs';
import { judgeStdio, stdioAll } from '../../lib/coding/stdio';
import { solutionNotes } from '../../lib/coding';

const FOUR = ['c', 'cpp', 'java', 'javascript'];
const here = dirname(fileURLToPath(import.meta.url));
const file = (id) => JSON.parse(readFileSync(join(here, 'langs', `${id}.json`), 'utf8'));
const FILES = Object.fromEntries(BASICS_TOPICS.map((t) => [t.id, file(t.id)]));

describe('the langs files', () => {
  it('have every problem of every topic in C, C++, Java and JavaScript: 471 in each language', () => {
    const count = Object.fromEntries(FOUR.map((l) => [l, 0]));
    for (const t of BASICS_TOPICS) {
      const d = FILES[t.id];
      expect(d.id).toBe(t.id);
      expect(Object.keys(d.problems), t.id).toEqual(t.problems.map((p) => p.id));
      for (const p of t.problems) {
        expect(Object.keys(d.problems[p.id]).sort(), p.id).toEqual([...FOUR].sort());
        for (const l of FOUR) {
          const x = d.problems[p.id][l];
          expect(typeof x.solution === 'string' && x.solution.trim().length > 0, `${p.id} ${l}`).toBe(true);
          expect(typeof x.starter, `${p.id} ${l}`).toBe('string');
          if (p.type === 'fix' || p.type === 'change') expect(x.starter.trim(), `${p.id} ${l}`).not.toBe(x.solution.trim());
          if (x.hints) expect(x.hints, `${p.id} ${l}`).toHaveLength(2);
          if (x.tests) {
            expect(x.tests.length, `${p.id} ${l}`).toBe(p.tests.length); // same inputs, its own expected output
            expect(x.tests.map((c) => c.in), `${p.id} ${l}`).toEqual(p.tests.map((c) => c.in));
            expect(typeof x.text === 'string' && x.text.length > 0, `${p.id} ${l}: an own output needs its own text`).toBe(true);
          }
          count[l] += 1;
        }
      }
    }
    expect(count).toEqual({ c: 471, cpp: 471, java: 471, javascript: 471 });
  });
  it('every solution is a whole program in its language (the picker never mistakes one for another)', () => {
    for (const d of Object.values(FILES)) {
      for (const [id, byLang] of Object.entries(d.problems)) {
        expect(byLang.c.solution, id).toMatch(/\bint main\(void\)/);
        expect(byLang.cpp.solution, id).toMatch(/using namespace std;[\s\S]*\bint main\(\)/);
        expect(byLang.java.solution, id).toMatch(/^public class Main \{/m);
        expect(byLang.javascript.solution, id).not.toMatch(/^\s*(#include|public class)/m);
        for (const l of FOUR) expect(looksLike(l, byLang[l].solution), `${id} ${l}`).toBe(null);
      }
    }
  });
  it('each language has 5 checkpoint questions (both kinds, 4 different options) and its own Learn lines and example', () => {
    for (const d of Object.values(FILES)) {
      for (const l of FOUR) {
        const qs = d.checkpoint[l];
        expect(qs.length, `${d.id} ${l}`).toBe(5);
        expect(new Set(qs.map((q) => q.kind)), `${d.id} ${l}`).toEqual(new Set(['predict', 'bug']));
        for (const q of qs) {
          expect(new Set(q.options).size, `${d.id} ${l}`).toBe(4);
          expect(q.answer >= 0 && q.answer <= 3, `${d.id} ${l}`).toBe(true);
          expect(q.why.length > 5, `${d.id} ${l}`).toBe(true);
        }
        expect(d.learn.example[l].trim().length > 0, `${d.id} ${l}`).toBe(true);
        expect(d.learn.langLines[l].length >= 3 && d.learn.langLines[l].length <= 6, `${d.id} ${l}`).toBe(true);
      }
    }
  });
  it('never link to outside sites', () => {
    const text = JSON.stringify(Object.values(FILES).map((d) => [d.learn.langLines, Object.values(d.problems).map((x) => FOUR.map((l) => [x[l].text, x[l].hints, x[l].mistake, x[l].notes]))]));
    expect(text).not.toMatch(/https?:|www\.|leetcode|hackerrank|geeksforgeeks|codechef/i);
  });
  it('notes say how a language does what Python does differently (Java has no tuples, C has no dictionary)', () => {
    const notes = (id, l) => FILES[basicsProblemById(id).topic].problems[id][l].notes || '';
    const tuples = BASICS_TOPICS.find((t) => t.id === 'tuples').problems.map((p) => notes(p.id, 'java')).join(' ');
    expect(tuples).toMatch(/no tuples|no built-in type/i);
    const dicts = BASICS_TOPICS.find((t) => t.id === 'dicts-sets').problems.map((p) => notes(p.id, 'c')).join(' ');
    expect(dicts).toMatch(/C has no dictionary/);
  });
});

describe('loading a topic\'s other languages', () => {
  it('puts them into the problems: the picker offers Python, C, C++, Java and JavaScript, each with its starter', async () => {
    const p = basicsProblemById('pb-if-else-3');
    expect(langsOf(p).map((l) => l.id)).toEqual(['python']);
    await loadBasicsLangs('if-else');
    expect(langsOf(p).map((l) => l.id)).toEqual(['python', 'c', 'cpp', 'java', 'javascript']);
    expect(langsOf(p).map((l) => l.label)).toEqual(['Python', 'C', 'C++', 'Java', 'JavaScript']);
    expect(BASICS_LANGS.map((l) => BASICS_FILES[l.id])).toEqual(['main.py', 'main.c', 'main.cpp', 'Main.java', 'main.js']);
    for (const l of FOUR) expect(starterFor(p, l)).toBe(FILES['if-else'].problems[p.id][l].starter);
    expect(await loadBasicsLangs('if-else')).toBe(basicsTopicById('if-else')); // once
  });
  it('the page shows the picked language\'s text, hints, mistake, notes and its own expected output', async () => {
    await loadBasicsLangs('hello-output');
    const p = basicsProblemById('pb-hello-output-3');
    const own = FILES['hello-output'].problems[p.id].c;
    const c = basicsFor(p, 'c');
    expect(c.text).toBe(own.text);
    expect(c.tests).toEqual(own.tests);
    expect(c.solution.how).toBe(own.notes || '');
    const py = basicsFor(p, 'python');
    expect(py.text).toBe(p.base.text);
    expect(py.tests).toBe(p.base.tests);
    expect(stdioAll(c).map((x) => x.expected)).toEqual(own.tests.map((x) => x.out));
    // the solution tab: every language's code, and the notes and mistake of the tab shown
    for (const l of ['python', ...FOUR]) expect(typeof c.solution[l] === 'string' && c.solution[l].length > 0, l).toBe(true);
    const java = FILES['hello-output'].problems[p.id].java;
    expect(solutionNotes(c, 'java').how).toBe(java.notes || '');
    expect(solutionNotes(c, 'java').commonMistake).toBe(java.mistake || p.base.mistake);
  });
  it('a language can have its own title where the Python one does not fit', async () => {
    await loadBasicsLangs('oop');
    const p = basicsProblemById('pb-oop-34');
    expect(basicsFor(p, 'java').title).toBe('instanceof check');
    expect(basicsFor(p, 'cpp').title).toBe('dynamic_cast check');
    expect(basicsFor(p, 'python').title).toBe(p.base.title);
  });
  it('the checkpoint and the Learn box come in the picked language once loaded (else Python)', async () => {
    const t = basicsTopicById('variables');
    expect(checkpointLang(t, 'java')).toBe('python');
    expect(learnOf(t, 'java').lang).toBe('python');
    await loadBasicsLangs('variables');
    expect(checkpointLang(t, 'java')).toBe('java');
    expect(checkpointOf(t, 'java')).toEqual(FILES.variables.checkpoint.java);
    expect(learnOf(t, 'java')).toEqual({ lines: FILES.variables.learn.langLines.java, example: FILES.variables.learn.example.java, lang: 'java' });
    expect(learnOf(t, 'python').example).toBe(t.learn.example.python);
  });
});

describe('Run and Submit', () => {
  const p = basicsProblemById('pb-input-1');
  const cases = [{ args: ['Asha\n'], expected: 'Hi Asha\n' }, { args: ['Ravi\n'], expected: 'Hi Ravi\n' }];
  it('C, C++ and Java go to the code runner (the same path as Coding practice); JavaScript does not', async () => {
    for (const lang of ['c', 'cpp', 'java']) {
      const seen = [];
      const runner = (job) => { seen.push(job); return { done: Promise.resolve({ status: 'ok', cases: [] }), stop() {} }; };
      await runStdio({ lang, code: 'x', p, cases }, { runner }).done;
      expect(seen.map((j) => j.lang), lang).toEqual([lang]);
    }
    const never = () => { throw new Error('JavaScript must not go to the runner'); };
    const makeWorker = () => {
      const w = { terminate() {} };
      w.postMessage = (m) => {
        expect(m.mode).toBe('stdio');
        const r = runJsStdio(m.code, JSON.parse(m.cases));
        setTimeout(() => { w.onmessage({ data: { type: 'ready' } }); w.onmessage({ data: { type: 'result', json: JSON.stringify(r) } }); }, 0);
      };
      return w;
    };
    const code = 'const lines = require("fs").readFileSync(0, "utf8").split("\\n");\nconsole.log("Hi " + lines[0]);\n';
    const r = await runStdio({ lang: 'javascript', code, p, cases }, { runner: never, makeWorker }).done;
    expect(r.status).toBe('ok');
    expect(r.cases.map((c) => c.ok)).toEqual([true, true]);
  });
  it('sends one request with every test as a case and judges each output like Python', async () => {
    const bodies = [];
    const post = async (body) => { bodies.push(body); return { status: 'ok', results: [{ status: 'ok', stdout: 'Hi Asha\n' }, { status: 'ok', stdout: 'Hi Ravy\n' }] }; };
    const r = await runStdioOnRunner({ lang: 'c', code: 'int main(void) { return 0; }', p, cases }, { ready: async () => true, post }).done;
    expect(bodies).toEqual([{ language: 'c', source: 'int main(void) { return 0; }', cases: [{ stdin: 'Asha\n' }, { stdin: 'Ravi\n' }] }]);
    expect(r.status).toBe('ok');
    expect(r.cases.map((c) => c.ok)).toEqual([true, false]);
    expect(r.cases[1].message).toBe('Expected "Hi Ravi" but you printed "Hi Ravy".');
  });
  it('shows a compile error, a runtime error with its line, a time limit, and says coming soon while the runner is off', async () => {
    const ready = async () => true;
    const one = (res) => runStdioOnRunner({ lang: 'java', code: 'x', p, cases: cases.slice(0, 1) }, { ready, post: async () => res }).done;
    expect(await one({ status: 'compile_error', compileOutput: 'Main.java:3: error: ; expected' })).toEqual({ status: 'error', error: 'Main.java:3: error: ; expected' });
    const stderr = 'Exception in thread "main" java.lang.ArithmeticException: / by zero\n\tat Main.main(Main.java:5)';
    expect((await one({ status: 'ok', results: [{ status: 'runtime_error', stderr, exitCode: 1 }] })).cases[0].error).toBe('Line 5: ArithmeticException: / by zero');
    expect((await one({ status: 'ok', results: [{ status: 'time_limit' }] })).cases[0].error).toMatch(/took too long/);
    expect(runtimeError('c', '', 139)).toBe('Your program stopped with an error (exit code 139).');
    const off = await runStdioOnRunner({ lang: 'cpp', code: 'x', p, cases }, { ready: async () => false, post: () => { throw new Error('not sent'); } }).done;
    expect(off).toEqual({ status: 'soon', error: BASICS_SOON });
    expect(BASICS_SOON).toMatch(/C, C\+\+ and Java/);
  });
  it('writes a problem\'s files before main runs, keeping the person\'s line numbers', async () => {
    const files = { 'marks.txt': 'Asha 90\n' };
    const c = withFiles('c', 'int main(void) {\n    return 0;\n}\n', files);
    expect(c).toContain('nm7_put("marks.txt", "Asha 90\\n");');
    expect(c).toContain('__attribute__((constructor))');
    expect(c.split('#line 1\n')[1]).toBe('int main(void) {\n    return 0;\n}\n');
    const javaCode = 'public class Main {\n    public static void main(String[] args) throws IOException {\n        int x = 1;\n    }\n}\n';
    const j = withFiles('java', javaCode, files);
    expect(j.split('\n')[1]).toBe('    public static void main(String[] args) throws IOException { Nm7Files.write();');
    expect(j.split('\n')[2]).toBe('        int x = 1;');
    expect(j).toContain('put("marks.txt", "Asha 90\\n");');
    expect(withFiles('java', javaCode, {})).toBe(javaCode);
    expect(withFiles('javascript', 'x', files)).toBe('x');
    const bodies = [];
    const q = { kind: 'stdio', files };
    await runStdioOnRunner({ lang: 'cpp', code: 'int main() {}', p: q, cases: cases.slice(0, 1) }, { ready: async () => true, post: async (b) => { bodies.push(b); return { status: 'ok', results: [{ status: 'ok', stdout: '' }] }; } }).done;
    expect(bodies[0].source).toBe(withFiles('cpp', 'int main() {}', files));
  });
});

describe('the in-browser JavaScript harness on real reference solutions', () => {
  const topics = ['input', 'files', 'mini-projects'];
  it('every JavaScript solution passes its tests (files included) and every Fix it / Change it starter fails', async () => {
    for (const id of topics) await loadBasicsLangs(id);
    const list = BASICS_PROBLEMS.filter((p) => topics.includes(p.topic));
    expect(list.length).toBe(12 + 12 + 10);
    for (const raw of list) {
      const p = basicsFor(raw, 'javascript');
      const cases = stdioAll(p);
      const feed = cases.map((c) => ({ in: String(c.args[0]), ...(p.files ? { files: p.files } : {}) }));
      const run = (code) => {
        const r = runJsStdio(code, feed);
        return r.tests ? judgeStdio(cases, r.tests).every((c) => c.ok) : false;
      };
      expect(run(p.langs.javascript.solution), p.id).toBe(true);
      if (p.type === 'fix' || p.type === 'change') expect(run(p.langs.javascript.starter), `${p.id} starter`).toBe(false);
    }
  });
});
