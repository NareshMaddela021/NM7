// Programming basics content and its checks: the 25 planned topics with their exact counts (471 problems), every
// problem and checkpoint well formed, the output comparison and its messages (the same fixture build.py is tested
// against), the input fed to a program, the solution lock, checkpoints and badges. With python3 (always on CI) the
// builder re-runs every reference solution against its own tests (--verify) and checks the stdin harness (--self-test),
// and a stand-in worker runs the real harness so the Testcase input really reaches input(). --seeds re-runs every
// program that uses a set or a dict with 20 more hash seeds, so no starter passes and no expected output exists by luck.
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import TOPICS from './topics.json';
import {
  BASICS_PROBLEMS, BASICS_TOPICS, BASICS_TOTAL, PASS_MARK, TRIES_FOR_SOLUTION, badgesOf, basicsProblemById, checkpointOf,
  learnOf, markCheckpoint, solutionOpen, wrongTries,
} from '../../lib/basics';
import { compareOutput, judgeStdio, normOutput, stdioAnswers, stdioCases, stdioAll } from '../../lib/coding/stdio';
import { allCases, startCases, testCount } from '../../lib/coding/cases';
import { langsOf, starterFor } from '../../lib/coding/langs';
import { runStdio, runCases } from '../../lib/coding/run';
import { HARNESS_STDIO } from '../../lib/coding/harnessStdio';
import { BASICS_SOON } from '../../lib/coding/runner';
import { problemById, topicOf, filterProblems } from '../../lib/coding';

const here = dirname(fileURLToPath(import.meta.url));
const ROOT = join(here, '../../../..');
const BUILDER = join(ROOT, 'scripts/basics/build.py');
const CASES = JSON.parse(readFileSync(join(ROOT, 'scripts/basics/compare_cases.json'), 'utf8'));
const python = spawnSync('python3', ['--version']).status === 0;

const PLAN = [
  ['hello-output', 'Hello world and output', 6], ['variables', 'Variables', 10], ['data-types', 'Data types', 12],
  ['input', 'Input', 12], ['operators', 'Operators', 25], ['type-conversion', 'Type conversion', 12],
  ['comparison-logic', 'Comparison and logic', 15], ['if-else', 'If / else', 25], ['match', 'Switch / match', 10],
  ['for-loops', 'For loops', 25], ['while-loops', 'While loops', 25], ['loop-patterns', 'Break, continue and loop patterns', 15],
  ['nested-loops', 'Nested loops and patterns', 25], ['string-basics', 'Strings basics', 25], ['lists', 'Lists / arrays basics', 25],
  ['matrices', '2D lists / matrices', 25], ['functions', 'Functions', 25], ['scope-recursion', 'Scope and recursion basics', 25],
  ['dicts-sets', 'Dictionaries / maps and sets', 25], ['tuples', 'Tuples and simple structures', 12],
  ['errors-debugging', 'Errors and debugging', 15], ['builtins-libraries', 'Built-in functions and libraries', 15],
  ['files', 'Files (read and write)', 12], ['oop', 'OOP basics', 40], ['mini-projects', 'Mini projects', 10],
];

describe('the plan', () => {
  it('has the 25 topics in order with their exact counts, 471 in all', () => {
    expect(TOPICS.topics.map((t) => [t.id, t.count])).toEqual(PLAN.map(([id, , n]) => [id, n]));
    expect(TOPICS.total).toBe(471);
    expect(BASICS_TOTAL).toBe(471);
    expect(PLAN.reduce((s, [, , n]) => s + n, 0)).toBe(471);
  });
  it('every topic file has exactly its planned number of problems, numbered pb-<topic>-1 onwards', () => {
    for (const [id, , n] of PLAN) {
      const t = BASICS_TOPICS.find((x) => x.id === id);
      expect(t.problems.length, id).toBe(n);
      expect(t.problems.map((p) => p.id), id).toEqual(Array.from({ length: n }, (_, k) => `pb-${id}-${k + 1}`));
      expect(t.live, id).toBe(true);
    }
  });
  it('ids never clash with Coding practice and resolve through the shared lookups', () => {
    const p = problemById('pb-string-basics-1');
    expect(p.group).toBe('basics');
    expect(topicOf(p).name).toBe('Strings basics');
    expect(topicOf({ topic: 'strings' })?.id).toBe('strings'); // the Coding practice topic keeps its id
    expect(problemById('basics-e1').group).toBeUndefined(); // the old Coding practice "Basics & math" problems are unchanged
  });
});

describe('every problem', () => {
  it('is well formed: type, level, 2 hints, a common mistake, tests with input and output, a Python starter and solution', () => {
    const order = { type: 0, fix: 1, change: 2, write: 3 };
    for (const t of BASICS_TOPICS) {
      // starts with Type it and has every kind (Type it, Fix it, Change it, Write it)
      expect(t.problems[0].type, t.id).toBe('type');
      expect(new Set(t.problems.map((p) => p.type)), t.id).toEqual(new Set(Object.keys(order)));
      for (const p of t.problems) {
        expect(Object.keys(order), p.id).toContain(p.type);
        expect(['easy', 'medium', 'hard'], p.id).toContain(p.level);
        expect(p.hints.length, p.id).toBe(2);
        expect(p.mistake.length > 5, p.id).toBe(true);
        expect(p.tests.length >= 1 && p.tests.length <= 8, p.id).toBe(true);
        for (const c of p.tests) expect(typeof c.in === 'string' && typeof c.out === 'string' && c.out !== '', p.id).toBe(true);
        expect(typeof p.langs.python.solution === 'string' && typeof p.langs.python.starter === 'string', p.id).toBe(true);
        if (p.type === 'fix' || p.type === 'change') expect(p.langs.python.starter.trim(), p.id).not.toBe(p.langs.python.solution.trim());
        expect(p.kind).toBe('stdio');
      }
    }
  });
  it('levels never go down within a topic', () => {
    const rank = { easy: 0, medium: 1, hard: 2 };
    for (const t of BASICS_TOPICS) {
      const ranks = t.problems.map((p) => rank[p.level]);
      expect(ranks, t.id).toEqual([...ranks].sort((a, b) => a - b));
    }
  });
  it('a program that reads input gets at least 2 different inputs; one that does not has one empty input', () => {
    for (const p of BASICS_PROBLEMS) {
      const reads = /\binput\(/.test(p.langs.python.solution);
      if (reads) expect(new Set(p.tests.map((c) => c.in)).size >= 2 && p.tests.every((c) => c.in !== ''), p.id).toBe(true);
      else expect(p.tests.map((c) => c.in), p.id).toEqual(['']);
    }
  });
  it('never links to outside sites', () => {
    const text = JSON.stringify(BASICS_TOPICS.map((t) => [t.learn, t.problems.map((p) => [p.text, p.hints, p.mistake])]));
    expect(text).not.toMatch(/https?:|www\.|\.com\b|leetcode|hackerrank|geeksforgeeks|codechef/i);
  });
  it('Type it problems show the code to type; the first problem of each topic opens the Learn box', () => {
    for (const p of BASICS_PROBLEMS.filter((x) => x.type === 'type')) expect(p.text, p.id).toContain('```');
    for (const t of BASICS_TOPICS) {
      expect(t.problems[0].first, t.id).toBe(true);
      expect(t.problems.slice(1).every((p) => !p.first), t.id).toBe(true);
      const l = learnOf(t);
      expect(l.lines.length >= 3 && l.lines.length <= 6, t.id).toBe(true);
      expect(l.example.length > 0, t.id).toBe(true);
    }
  });
});

describe('checkpoints', () => {
  it('each topic has 5 questions with both kinds, 4 different options and an answer in range', () => {
    for (const t of BASICS_TOPICS) {
      const qs = checkpointOf(t);
      expect(qs.length, t.id).toBe(5);
      expect(new Set(qs.map((q) => q.kind)), t.id).toEqual(new Set(['predict', 'bug']));
      for (const q of qs) {
        expect(new Set(q.options).size, t.id).toBe(4);
        expect(q.answer >= 0 && q.answer <= 3, t.id).toBe(true);
        expect(q.why.length > 5, t.id).toBe(true);
      }
    }
  });
  it('right answers are spread over the four options', () => {
    const count = [0, 0, 0, 0];
    for (const t of BASICS_TOPICS) for (const q of checkpointOf(t)) count[q.answer] += 1;
    for (const c of count) expect(c).toBeGreaterThan(10);
  });
  it('marks a checkpoint: 4 of 5 passes, 3 does not', () => {
    const qs = checkpointOf(BASICS_TOPICS[0]);
    const right = qs.map((q) => q.answer);
    expect(PASS_MARK).toBe(4);
    expect(markCheckpoint(qs, right)).toMatchObject({ right: 5, total: 5, passed: true });
    const four = [...right];
    four[0] = (four[0] + 1) % 4;
    expect(markCheckpoint(qs, four)).toMatchObject({ right: 4, passed: true, results: [false, true, true, true, true] });
    four[1] = (four[1] + 1) % 4;
    expect(markCheckpoint(qs, four)).toMatchObject({ right: 3, passed: false });
    expect(markCheckpoint(qs, [])).toMatchObject({ right: 0, passed: false });
  });
  it('badges come from passed checkpoints; all 25 earn the certificate', () => {
    expect(badgesOf({})).toEqual({ passed: [], count: 0, total: 25, certificate: false });
    expect(badgesOf({ variables: { passed: true }, input: { passed: false } })).toMatchObject({ passed: ['variables'], count: 1, certificate: false });
    const all = Object.fromEntries(BASICS_TOPICS.map((t) => [t.id, { passed: true }]));
    expect(badgesOf(all)).toMatchObject({ count: 25, certificate: true });
  });
});

describe('hints and the solution lock', () => {
  it('opens the solution after 2 wrong Submits (Runs are not saved as submissions) or once solved', () => {
    expect(TRIES_FOR_SOLUTION).toBe(2);
    const wrong = { verdict: 'wrong' };
    expect(wrongTries([wrong, { verdict: 'accepted' }, { verdict: 'error' }])).toBe(2);
    expect(solutionOpen({ solved: false, submissions: [] })).toBe(false);
    expect(solutionOpen({ solved: false, submissions: [wrong] })).toBe(false);
    expect(solutionOpen({ solved: false, submissions: [wrong, wrong] })).toBe(true);
    expect(solutionOpen({ solved: true, submissions: [] })).toBe(true);
  });
  it('every problem has exactly 2 hints and a common mistake note for the solution tab', () => {
    for (const p of BASICS_PROBLEMS) {
      expect(p.hints).toHaveLength(2);
      expect(p.solution.commonMistake, p.id).toBe(p.mistake);
      expect(p.solution.python, p.id).toBe(p.langs.python.solution);
    }
  });
});

describe('output comparison', () => {
  it('matches the fixture build.py is tested against (same results and messages)', () => {
    expect(CASES.length).toBeGreaterThan(10);
    for (const c of CASES) expect(compareOutput(c.expected, c.got), JSON.stringify(c)).toEqual({ ok: c.ok, message: c.message });
  });
  it('ignores spaces at line ends and one final new line, and is case-sensitive', () => {
    expect(normOutput('a  \nb\t\n')).toBe('a\nb');
    expect(compareOutput('Hello\n', 'Hello   ').ok).toBe(true);
    expect(compareOutput('Hello\n', 'Hello\n\n').ok).toBe(false);
    expect(compareOutput('Hello\n', 'hello\n')).toEqual({ ok: false, message: 'Expected "Hello" but you printed "hello". Check the capital letters: the check is case-sensitive.' });
    expect(compareOutput('a b\n', 'ab\n').message).toBe('Expected "a b" but you printed "ab". Check the spaces.');
    expect(compareOutput('1\n2\n3\n', '1\n2\n').message).toBe('Expected 3 lines but you printed 2 lines. Line 3 should be "3".');
    expect(compareOutput('1\n', '1\n2\n').message).toBe('Expected 1 line but you printed 2 lines. The extra line 2 is "2".');
    expect(compareOutput('x\n', '').message).toBe('Expected "x" but you printed nothing.');
    expect(compareOutput('1\n2\n', '1\n5\n').message).toBe('Line 2: expected "2" but you printed "5".');
  });
});

describe('input fed to the program', () => {
  const p = basicsProblemById('pb-input-1');
  it('the Testcase panel starts with each test input filled in; Submit runs every test', () => {
    expect(p.tests.length).toBeGreaterThanOrEqual(2);
    expect(startCases(p)).toEqual(stdioCases(p));
    expect(startCases(p)[0]).toEqual({ args: [p.tests[0].in], expected: p.tests[0].out });
    expect(allCases(p)).toEqual(stdioAll(p));
    expect(testCount(p)).toBe(p.tests.length);
    expect(stdioAnswers(p, [{ args: [p.tests[0].in] }, { args: ['my own input\n'] }]).map((c) => c.expected)).toEqual([p.tests[0].out, null]);
  });
  it('judges each case from the engine rows, with the message', () => {
    const cases = [{ args: ['3\n'], expected: '6\n' }, { args: ['4\n'], expected: '8\n' }, { args: ['x'], expected: null }, { args: ['5\n'], expected: '10\n' }];
    const rows = [{ out: '6\n', error: '' }, { out: '9\n', error: '' }, { out: 'hi', error: '' }, { out: '', error: 'Line 1: ValueError' }];
    const r = judgeStdio(cases, rows);
    expect(r.map((x) => x.ok)).toEqual([true, false, null, false]);
    expect(r[1].message).toBe('Expected "8" but you printed "9".');
    expect(r[3].error).toBe('Line 1: ValueError');
    expect(r[0]).toMatchObject({ stdio: true, input: '3\n', got: '6\n' });
  });
  it('a basics problem offers Python until its other languages load, and starts from its starter code', () => {
    expect(langsOf(p).map((l) => l.id)).toEqual(['python']); // the other four load with the problem (basicsLangs.test.js)
    expect(starterFor(basicsProblemById('pb-if-else-3'), 'python')).toBe(basicsProblemById('pb-if-else-3').langs.python.starter);
  });
  it('C, C++ and Java say coming soon while the code runner is off (this build has none)', async () => {
    for (const lang of ['c', 'cpp', 'java']) expect(await runStdio({ lang, code: 'x', p, cases: startCases(p) }).done).toEqual({ status: 'soon', error: BASICS_SOON });
    expect(await runStdio({ lang: 'ruby', code: '', p, cases: startCases(p) }).done).toEqual({ status: 'soon' });
  });
  it.skipIf(!python)('the real harness feeds the input to input() and compares the output (stand-in worker running python3)', async () => {
    const makeWorker = () => {
      const w = { onmessage: null, onerror: null, terminate() {} };
      w.postMessage = (m) => {
        expect(m.mode).toBe('stdio');
        const driver = `${HARNESS_STDIO}\nimport sys\nprint(_nm7_stdio(sys.argv[1], sys.argv[2]))`;
        const r = spawnSync('python3', ['-I', '-c', driver, m.code, m.cases], { encoding: 'utf8', timeout: 20000 });
        setTimeout(() => { w.onmessage({ data: { type: 'ready' } }); w.onmessage({ data: { type: 'result', json: r.stdout.trim() } }); }, 0);
      };
      return w;
    };
    const code = 'name = input()\nage = int(input())\nprint("Hi", name)\nprint(age + 1)\n';
    const cases = [{ args: ['Asha\n19\n'], expected: 'Hi Asha\n20\n' }, { args: ['Ravi\n7\n'], expected: 'Hi Ravi\n9\n' }, { args: ['X\nabc\n'], expected: 'Hi X\n1\n' }];
    const r = await runCases({ lang: 'python', code, p: { kind: 'stdio' }, cases }, { makeWorker }).done;
    expect(r.status).toBe('ok');
    expect(r.cases.map((c) => c.ok)).toEqual([true, false, false]);
    expect(r.cases[1].message).toBe('Line 2: expected "9" but you printed "8".');
    expect(r.cases[2].error).toMatch(/^Line 2: ValueError/);
    // a reference solution passes its own tests through the same path
    const q = basicsProblemById('pb-files-1');
    const all = await runStdio({ lang: 'python', code: q.langs.python.solution, p: q, cases: allCases(q) }, { makeWorker }).done;
    expect(all.cases.every((c) => c.ok)).toBe(true);
  }, 30000);
});

describe('the topic list', () => {
  it('filters a topic list like Coding practice (level and search, with the basics topic name)', () => {
    const t = BASICS_TOPICS.find((x) => x.id === 'variables');
    expect(filterProblems({ list: t.problems, topic: 'variables' })).toHaveLength(10);
    const easy = filterProblems({ list: t.problems, topic: 'variables', level: 'easy' });
    expect(easy.length > 0 && easy.every((p) => p.level === 'easy')).toBe(true);
    expect(filterProblems({ list: BASICS_PROBLEMS, q: 'strings basics' })).toHaveLength(25);
  });
});

// A fixed hash seed for the builder itself; the builder also gives every program it runs a fixed seed.
const BUILD_ENV = { ...process.env, PYTHONDONTWRITEBYTECODE: '1', PYTHONHASHSEED: '0' };

describe.skipIf(!python)('the builder (python3)', () => {
  it('passes its self-test (stdin harness, files, errors, the comparison fixture)', () => {
    const r = spawnSync('python3', [BUILDER, '--self-test'], { encoding: 'utf8', timeout: 120000, env: BUILD_ENV });
    expect(r.stdout + r.stderr).toMatch(/self-test passed/);
    expect(r.status).toBe(0);
  }, 130000);
  // Python here; C, C++, Java and JavaScript need gcc, g++, a JDK and node, so CI checks them in their own job
  // (basics-langs in .github/workflows/ci.yml runs build.py --verify for all five).
  it('every Python reference solution passes its own tests and the app files are up to date (--verify --python-only)', () => {
    const r = spawnSync('python3', [BUILDER, '--verify', '--python-only'], { encoding: 'utf8', timeout: 300000, env: BUILD_ENV });
    expect(r.stdout + r.stderr).toMatch(/every reference solution passes its tests/);
    expect(r.status).toBe(0);
  }, 310000);
  // A set of strings comes out in a new order with every hash seed, so a starter that prints a set could pass by
  // luck (a Fix it starter once did) and a solution that prints one could store an output that depends on luck.
  it('set and dict programs never pass or fail by luck: the same result with hash seeds 0 to 20 (--seeds)', () => {
    const r = spawnSync('python3', [BUILDER, '--seeds'], { encoding: 'utf8', timeout: 300000, env: BUILD_ENV });
    expect(r.stdout + r.stderr).toMatch(/give the same result with every hash seed/);
    expect(r.status).toBe(0);
  }, 310000);
});
