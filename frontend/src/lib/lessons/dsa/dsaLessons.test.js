// nm7 Courses, DSA visually: every DSA lesson file, checked against the algorithm recorders and the coding bank.
// For each lesson:
//   - its place in course.json (id, chapter, number, title), its steps (4 to 8, labels, a Guess step and a Common mistake step);
//   - the generator approach: running the recorders again (fillLesson) gives exactly the stored file, so every box,
//     pointer, tracker value and check count on screen is what the algorithm really did;
//   - the code panel: all 5 views (Plain steps, Python, Java, C++, JavaScript) have every line a step lights up, and a
//     Common mistake step's buggy line exists in all 5;
//   - a Guess with `verify`: its right option is the recorded value (or the check count) when the answer is shown;
//   - the race bar labels and one cost step with a big input and a Where it's used box;
//   - Try it: the JavaScript solution passes every test and the JavaScript starter (the classic bug) fails at least one
//     and gets its own hint; all 4 runnable languages have a starter and a solution with the right function name
//     (the other languages are run by scratch checks in the PR; see README "DSA lessons");
//   - Practise: 3 existing nm7 Coding practice problems from the lesson's topic;
//   - Key points: 2 to 4; no links out of nm7.
// D2 and D3 add their lessons as files; this test picks them up with no change.
// PLAN DSA-BEGINNER: the course is in a new order (content/dsacourse/order.json). A lesson written in the new format
// (no tryIt: its practice is in content/dsacourse/lessons/<id>.json, checked by lib/dsacourse/content.test.js) has
// the code languages of its chapter (Plain steps and Python in chapter 1) and no race bar when it has none.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { LABELS, labelOf } from '../engine';
import { camel } from '../../coding/langs';
import COURSE from '../../../content/courses/dsa/course.json';
import { CODE_LANGS, showValue } from './play';
import { RECORDERS } from './recorders';
import { fillLesson, lessonText, linesUsed } from './steps';
import { TRY_LANGS, dsaHint } from './tryit';
import { lessonLangs, lessonsInOrder } from '../../dsacourse/order';

const FILES = import.meta.glob('../../../content/courses/dsa/lessons/*.json', { eager: true, import: 'default' });
const LESSONS = Object.entries(FILES).map(([path, lesson]) => ({ path, file: path.split('/').pop().replace(/\.json$/, ''), lesson }));
const raw = (file) => readFileSync(fileURLToPath(new URL(`../../../content/courses/dsa/lessons/${file}.json`, import.meta.url)), 'utf8');
const bank = (topic) => JSON.parse(readFileSync(fileURLToPath(new URL(`../../../content/coding/problems/${topic}.json`, import.meta.url)), 'utf8'));
const VIEW_KINDS = ['array', 'buckets', 'stack', 'queue', 'list', 'tree', 'graph', 'grid', 'dp', 'calls', 'console'];
const TYPES = /^(int|long|double|string|bool)(\?\[\]|\[\])*$/; // long?[]: a tree in level order (null: no node)
const last = (a) => a[a.length - 1];

/** Runs the JavaScript code of a Try it on every test: [{ ok, got, error }]. */
function runJs(lesson, code) {
  const t = lesson.tryIt;
  const fn = new Function(`${code}\nreturn ${camel(t.fn)};`)();
  return [...t.tests, ...t.hidden].map(([args, want]) => {
    try {
      const got = fn(...JSON.parse(JSON.stringify(args)));
      return { ok: JSON.stringify(got) === JSON.stringify(want), got: JSON.stringify(got) };
    } catch (e) { return { ok: false, error: String(e) }; }
  });
}

describe('the DSA course', () => {
  it('plans 109 lessons in 20 chapters (PLAN DSA-BEGINNER: content/dsacourse/order.json), and the certificate', () => {
    expect(COURSE.id).toBe('dsa');
    expect(COURSE.chapters).toHaveLength(20);
    const ids = COURSE.chapters.flatMap((ch) => ch.lessons.map((l) => l.id));
    expect(ids).toHaveLength(109);
    expect(new Set(ids).size).toBe(109);
    COURSE.chapters.forEach((ch, c) => {
      expect(ch.id).toBe(`dsa-ch${c + 1}`);
      for (const l of ch.lessons) expect(l.id).toMatch(/^dsa-(b\d+-\d+|\d+-\d+)$/);
    });
    expect(COURSE.certificate).toEqual({ title: 'DSA, visually', needs: 'the course exam' });
  });

  it('has a file for every reused lesson (82 kept from before) and only planned lessons', () => {
    const planned = new Set(COURSE.chapters.flatMap((ch) => ch.lessons.map((l) => l.id)));
    // every reused slot keeps its old lesson's file, whether it is still in the old format (tryIt) or moved to the new
    // one (its practice in content/dsacourse/lessons/<id>.json)
    const reused = lessonsInOrder().filter((l) => l.reuses).map((l) => l.id);
    expect(reused).toHaveLength(82);
    const files = new Set(LESSONS.map((x) => x.file));
    for (const id of reused) expect(files.has(id), id).toBe(true);
    for (const x of LESSONS.filter((y) => y.lesson.tryIt)) expect(reused, x.file).toContain(x.file);
    for (const x of LESSONS) expect(planned.has(x.file), x.file).toBe(true);
  });
});

describe.each(LESSONS.map((x) => [x.file, x]))('%s', (_, { file, lesson }) => {
  const old = !!lesson.tryIt; // an old-format lesson (Try it, Practise and the race bar in the lesson file)
  const langs = old ? CODE_LANGS : ['plain', ...lessonLangs(lesson.id)];
  it('sits in the course where course.json says, with 4 to 8 steps, a Guess and a Common mistake', () => {
    expect(lesson.id).toBe(file);
    expect(lesson.course).toBe('dsa');
    expect(lesson.scene).toBe('dsa');
    expect(['beginner', 'intermediate', 'advanced']).toContain(lesson.level);
    const ch = COURSE.chapters[lesson.chapter - 1];
    expect(ch, `chapter ${lesson.chapter}`).toBeTruthy();
    expect(ch.lessons[lesson.n - 1].id).toBe(lesson.id);
    expect(ch.lessons[lesson.n - 1].title).toBe(lesson.title);
    expect(lesson.goal.length).toBeGreaterThan(20);
    expect(lesson.steps.length).toBeGreaterThanOrEqual(4);
    expect(lesson.steps.length).toBeLessThanOrEqual(8);
    for (const st of lesson.steps) {
      expect(Object.keys(LABELS)).toContain(labelOf(st.label));
      expect(st.title.length).toBeGreaterThan(3);
      expect(st.text.length).toBeGreaterThan(20);
      expect(st.frames?.length, st.title).toBeGreaterThan(0);
      if (st.guess) expect(st.label).toBe('guess');
    }
    expect(lesson.steps.some((s) => s.label === 'guess' && s.guess)).toBe(true);
    expect(lesson.steps.some((s) => labelOf(s.label) === 'mistake')).toBe(true);
    expect(lesson.steps[0].label).toBe('concept');
  });

  it('is exactly what the recorders give (node scripts/dsa-steps.mjs)', () => {
    expect(lessonText(fillLesson(lesson))).toBe(raw(file));
    expect(lesson.runs.main).toBeTruthy();
    for (const run of Object.values(lesson.runs)) {
      const R = RECORDERS[run.algo];
      expect(R, run.algo).toBeTruthy();
      if (run.variant) expect(R.variants).toContain(run.variant);
    }
  });

  it('every snapshot is a whole picture: a known code line, the tracker and known scene views', () => {
    for (const st of lesson.steps) {
      const run = lesson.runs[st.run || 'main'];
      for (const f of [...st.frames, ...(st.revealFrames || [])]) {
        expect(RECORDERS[run.algo].keys).toContain(f.line);
        expect(Array.isArray(f.vars)).toBe(true);
        expect(Number.isInteger(f.checks)).toBe(true);
        expect(f.views.length).toBeGreaterThan(0);
        for (const v of f.views) expect(VIEW_KINDS).toContain(v.kind);
      }
    }
  });

  it('has the code panel in Plain steps and its languages, with every line a step lights up', () => {
    expect(Object.keys(lesson.code).sort()).toEqual([...langs].sort());
    const used = linesUsed(lesson);
    expect(used.size).toBeGreaterThan(1);
    for (const lang of langs) {
      const keys = new Set(lesson.code[lang].map(([k]) => k).filter(Boolean));
      for (const k of used) expect(keys.has(k), `${lang} has no line "${k}"`).toBe(true);
      for (const [, text] of lesson.code[lang]) expect(typeof text).toBe('string');
    }
    for (const st of lesson.steps.filter((s) => s.bug)) {
      expect(labelOf(st.label)).toBe('mistake');
      for (const lang of langs) expect(typeof st.bug.text[lang], `${st.title} ${lang}`).toBe('string');
    }
  });

  it('a Guess has 2 to 4 options, says why, and its right option is what the algorithm shows', () => {
    for (const st of lesson.steps.filter((s) => s.guess)) {
      const g = st.guess;
      expect(g.options.length).toBeGreaterThanOrEqual(2);
      expect(g.options.length).toBeLessThanOrEqual(4);
      expect(new Set(g.options).size).toBe(g.options.length);
      expect(g.options[g.answer]).toBeDefined();
      expect(g.right.length).toBeGreaterThan(10);
      expect(g.wrong.length).toBeGreaterThan(10);
      expect(st.revealFrames?.length, 'a Guess shows its answer by playing on').toBeGreaterThan(0);
      expect(g.verify, `${st.title}: a Guess is checked against the recording`).toBeTruthy();
      const end = last(st.revealFrames);
      const shown = g.verify.checks ? String(end.checks) : showValue(Object.fromEntries(end.vars)[g.verify.var]);
      expect(g.options[g.answer]).toBe(shown);
    }
  });

  it.runIf(old)('has the race bar and one cost step with a big input and Where it is used', () => {
    expect(lesson.race.mine.length).toBeGreaterThan(2);
    expect(lesson.race.simple.length).toBeGreaterThan(2);
    expect(lesson.race.unit.length).toBeGreaterThan(2);
    expect(Number.isFinite(lesson.race.other)).toBe(true);
    const cost = lesson.steps.filter((s) => s.race);
    expect(cost).toHaveLength(1);
    // a big input: 1,000 or more, except for the recursion and backtracking lessons, whose cost grows so fast (2^n,
    // n!) that n = 8 to 30 is already big (D2's chapter 10: dsa-10-*, now chapters 8 and 15)
    expect(cost[0].race.n).toBeGreaterThanOrEqual(/^dsa-10-/.test(lesson.id) ? 8 : 1000);
    expect(Number.isFinite(cost[0].race.mine) && Number.isFinite(cost[0].race.other)).toBe(true);
    const where = lesson.steps.filter((s) => s.where);
    expect(where).toEqual(cost);
    expect(cost[0].where.length).toBeGreaterThanOrEqual(2);
    expect(cost[0].where.length).toBeLessThanOrEqual(4);
  });

  it.runIf(old)('Try it: the solution passes, the starter has the classic bug and its hint, in every language', () => {
    const t = lesson.tryIt;
    expect(t.task.length).toBeGreaterThan(20);
    expect(t.fn).toMatch(/^[a-z][a-z0-9_]*$/);
    for (const p of t.params) expect(p.type).toMatch(TYPES);
    expect(t.returns).toMatch(TYPES);
    expect(t.tests.length).toBeGreaterThanOrEqual(3);
    expect(t.hidden.length).toBeGreaterThanOrEqual(3);
    for (const c of [...t.tests, ...t.hidden]) expect(c[0]).toHaveLength(t.params.length);
    for (const lang of TRY_LANGS) {
      expect(typeof t.starter[lang], lang).toBe('string');
      expect(typeof t.solution[lang], lang).toBe('string');
      expect(t.starter[lang]).not.toBe(t.solution[lang]);
      const name = lang === 'python' ? `def ${t.fn}(` : `${camel(t.fn)}(`;
      expect(t.starter[lang]).toContain(name);
      expect(t.solution[lang]).toContain(name);
      if (lang === 'java' || lang === 'cpp') expect(t.solution[lang]).toContain('class Solution');
    }
    expect(runJs(lesson, t.solution.javascript).filter((c) => !c.ok)).toEqual([]);
    const bad = runJs(lesson, t.starter.javascript);
    expect(bad.some((c) => !c.ok), 'the starter must fail a test').toBe(true);
    const hint = dsaHint(t, t.starter.javascript, 'javascript', { status: 'ok', cases: bad });
    expect(hint).not.toBe(t.hint); // the classic bug has its own hint
    expect(t.hint.length).toBeGreaterThan(10);
  });

  it.runIf(old)('Practise: 3 different nm7 Coding practice problems from the lesson topic', () => {
    expect(lesson.practice).toHaveLength(3);
    expect(new Set(lesson.practice).size).toBe(3);
    const ids = new Set(bank(lesson.topic).map((p) => p.id));
    for (const id of lesson.practice) expect(ids.has(id), id).toBe(true);
  });

  it('has 2 to 4 key points, a recap and no links out of nm7', () => {
    expect(lesson.keyPoints.length).toBeGreaterThanOrEqual(2);
    expect(lesson.keyPoints.length).toBeLessThanOrEqual(4);
    for (const k of lesson.keyPoints) {
      expect(k.length).toBeGreaterThanOrEqual(15);
      expect(k.length).toBeLessThanOrEqual(140);
    }
    expect(lesson.recap.length).toBeGreaterThan(0);
    expect(raw(file)).not.toMatch(/https?:|www\./);
  });
});
