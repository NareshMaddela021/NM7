// nm7 Courses, Git and GitHub basics: every Git lesson file, every Git practice task and the course glossary, in order
// from zero. Every scene is played on the simulated Git here, the same way the lesson page plays it, so:
//   - each lesson: its place in course.json, 4 to 8 steps with known labels, a Guess step (its right option is what the
//     simulated Git says at the end of the step: verify.ask), a Common mistake step, exactly one Where it's used box,
//     2 to 4 key points, New words exactly its glossary terms, 3 different existing practice tasks taught by then, and
//     no step command that fails unless the step says allowError;
//   - each Try it and practice task: the solution reaches every goal, the start does not, the wrong try does not and
//     gets a hint from the task's own rules (not the fallback);
//   - the glossary-order test: no lesson text (steps, Guess, Where it's used, recap, key points, Try it), practice task
//     text or glossary meaning uses a glossary term (or one of its forms, whole words) before the lesson that teaches
//     it. Commands (run, solution, a goal's cmd) are code and are not read as words. ALLOW lists deliberate exceptions;
//   - no links out: only the practice GitHub's address may appear.
import { describe, expect, it } from 'vitest';
import COURSE from '../../../content/courses/git/course.json';
import GLOSSARY from '../../../content/courses/git/glossary.json';
import { LABELS } from '../engine';
import { HUB_ADDRESS } from './hub';
import { compileLesson } from './play';
import { lessonStrings, newWordsOf, termRegex } from './glossary';
import { CHECK_KEYS, ask, goalsDone, hintRule, playTask, setupWorld, solved } from './tasks';

const FILES = import.meta.glob('../../../content/courses/git/lessons/*.json', { eager: true, import: 'default' });
const TASK_FILES = import.meta.glob('../../../content/git/tasks/*.json', { eager: true, import: 'default' });
const QUIZZES = import.meta.glob('../../../content/courses/git/quizzes/*.json', { eager: true, import: 'default' });
const LESSONS = Object.entries(FILES).map(([path, lesson]) => ({ file: path.split('/').pop().replace(/\.json$/, ''), lesson }));
const TASKS = Object.values(TASK_FILES).flatMap((f) => f.tasks);
const TASK_BY_ID = new Map(TASKS.map((t) => [t.id, t]));
const ORDER = COURSE.chapters.flatMap((ch) => ch.lessons.map((l) => l.id));
const at = (id) => ORDER.indexOf(id);
const PLANNED = new Map(COURSE.chapters.flatMap((ch, c) => ch.lessons.map((l, n) => [l.id, { ...l, chapter: c + 1, n: n + 1 }])));

/** Deliberate exceptions to the glossary order: { where, term, why }. Keep this short. */
export const ALLOW = [];
const allowed = (where, term) => ALLOW.some((a) => a.where === where && a.term === term);
/** The glossary terms a text uses that are taught after lesson index `idx`. */
const early = (text, idx) => GLOSSARY.terms.filter((t) => at(t.lesson) > idx && termRegex(t).test(text)).map((t) => t.term);
const LINK = /https?:\/\/|www\.|\.com\b/i;
const stripHub = (s) => String(s).split(HUB_ADDRESS).join('');

/** Every check object in a task (goals and hint rules), to catch unknown keys early. */
function checksOf(task) {
  const out = [];
  const walk = (c) => { if (!c || typeof c !== 'object') return; out.push(c); ['not'].forEach((k) => walk(c[k])); ['all', 'any'].forEach((k) => (c[k] || []).forEach(walk)); };
  (task.goals || []).forEach((g) => walk(g.check));
  (task.hints || []).forEach((h) => walk(h.when?.check));
  return out;
}

function taskIsSound(task, label) {
  expect(task.text?.length, `${label} text`).toBeGreaterThan(20);
  expect(task.goals?.length, `${label} goals`).toBeGreaterThanOrEqual(1);
  for (const c of checksOf(task)) expect(Object.keys(c).some((k) => CHECK_KEYS.includes(k)), `${label}: ${JSON.stringify(c)}`).toBe(true);
  const start = setupWorld(task.start);
  expect(solved(task, start, { history: [], start }), `${label}: the start already passes`).toBe(false);
  const good = playTask(task, task.solution);
  expect(goalsDone(task, good.world, good.ctx), `${label}: the solution misses a goal`).toEqual(task.goals.map(() => true));
  expect(Array.isArray(task.wrong) && task.wrong.length > 0, `${label} has a wrong try`).toBe(true);
  const bad = playTask(task, task.wrong);
  expect(solved(task, bad.world, bad.ctx), `${label}: the wrong try passes`).toBe(false);
  expect(hintRule(task, bad.world, bad.ctx), `${label}: the wrong try gets only the fallback hint`).toBeGreaterThanOrEqual(0);
  expect(task.hint?.length, `${label} fallback hint`).toBeGreaterThan(10);
}

describe('the Git course plan and glossary', () => {
  it('plans 32 lessons in 10 chapters, ids in order', () => {
    expect(COURSE.id).toBe('git');
    expect(COURSE.chapters).toHaveLength(10);
    expect(ORDER).toHaveLength(32);
    COURSE.chapters.forEach((ch, c) => {
      expect(ch.id).toBe(`git-ch${c + 1}`);
      ch.lessons.forEach((l, n) => expect(l.id).toBe(`git-${c + 1}-${n + 1}`));
    });
    expect(COURSE.chapters[3].lessons[0].title).toBe('Branches: work on a copy without breaking main');
  });

  it('G1 has every lesson of chapters 1 to 4 (G2 and G3 add the rest)', () => {
    const live = new Set(LESSONS.map((l) => l.file));
    for (const ch of COURSE.chapters.slice(0, 4)) for (const l of ch.lessons) expect(live.has(l.id), l.id).toBe(true);
  });

  it('every glossary term belongs to a planned lesson, in course order, with no duplicates', () => {
    const terms = GLOSSARY.terms.map((t) => t.term.toLowerCase());
    expect(new Set(terms).size).toBe(terms.length);
    let last = -1;
    for (const t of GLOSSARY.terms) {
      expect(at(t.lesson), t.term).toBeGreaterThanOrEqual(0);
      expect(at(t.lesson), `${t.term} is out of course order`).toBeGreaterThanOrEqual(last);
      last = at(t.lesson);
      expect(t.means.length, t.term).toBeGreaterThan(15);
    }
  });

  it('a glossary meaning uses only terms taught in its lesson or before', () => {
    for (const t of GLOSSARY.terms) {
      const bad = early(t.means, at(t.lesson)).filter((x) => !allowed(`glossary:${t.term}`, x));
      expect(bad, `${t.term}: ${t.means}`).toEqual([]);
    }
  });
});

describe.each(LESSONS)('Git lesson $file', ({ file, lesson }) => {
  const plan = PLANNED.get(file);
  const idx = at(file);
  it('matches its place in course.json', () => {
    expect(plan, `${file} is not in course.json`).toBeTruthy();
    expect(lesson).toMatchObject({ id: file, course: 'git', chapter: plan.chapter, n: plan.n, title: plan.title, scene: 'git' });
    expect(lesson.goal.length).toBeGreaterThan(20);
    expect(lesson.minutes).toBeGreaterThan(0);
  });
  it('has 4 to 8 steps with a Guess, a Common mistake and one Where it\'s used box', () => {
    expect(lesson.steps.length).toBeGreaterThanOrEqual(4);
    expect(lesson.steps.length).toBeLessThanOrEqual(8);
    for (const st of lesson.steps) {
      expect(Object.keys(LABELS), st.title).toContain(st.label);
      expect(st.title && st.text, 'every step has a title and words').toBeTruthy();
    }
    expect(lesson.steps.some((s) => s.label === 'guess' && s.guess)).toBe(true);
    expect(lesson.steps.some((s) => s.label === 'mistake')).toBe(true);
    expect(lesson.steps.filter((s) => s.where?.length)).toHaveLength(1);
    expect(lesson.keyPoints.length).toBeGreaterThanOrEqual(2);
    expect(lesson.keyPoints.length).toBeLessThanOrEqual(4);
    expect(lesson.recap.length).toBeGreaterThanOrEqual(2);
  });
  it('plays on the simulated Git: no command fails unless the step allows it, and each Guess answer is what Git says', () => {
    const c = compileLesson(lesson);
    lesson.steps.forEach((st, k) => {
      const failed = c.steps[k].results.filter((r) => r.tone === 'err').map((r) => r.cmd);
      if (!st.allowError) expect(failed, `${st.title}`).toEqual([]);
      else expect(failed.length, `${st.title} allows an error but has none`).toBeGreaterThan(0);
      if (st.guess) {
        const g = st.guess;
        expect(g.options.length).toBeGreaterThanOrEqual(2);
        expect(g.options.length).toBeLessThanOrEqual(4);
        expect(g.right && g.wrong).toBeTruthy();
        expect(g.verify?.ask, `${st.title}: a Guess needs verify.ask`).toBeTruthy();
        expect(ask(c.steps[k].world, g.verify.ask), `${st.title}: ${g.question}`).toBe(String(g.options[g.answer]));
      }
    });
  });
  it('New words are exactly its glossary terms, in glossary order', () => {
    const want = GLOSSARY.terms.filter((t) => t.lesson === file).map((t) => t.term);
    expect(lesson.newWords).toEqual(want);
    expect(newWordsOf(lesson).map((w) => w.term)).toEqual(want);
  });
  it('uses no term before the lesson that teaches it (order from zero)', () => {
    for (const { path, text } of lessonStrings(lesson)) {
      const bad = early(text, idx).filter((x) => !allowed(`${file}:${path}`, x));
      expect(bad, `${file} ${path}: ${text}`).toEqual([]);
    }
  });
  it('its Try it is a sound task', () => taskIsSound(lesson.tryIt, `${file} Try it`));
  it('links 3 different existing practice tasks taught by then, and no outside site', () => {
    expect(lesson.practice).toHaveLength(3);
    expect(new Set(lesson.practice).size).toBe(3);
    for (const id of lesson.practice) {
      expect(TASK_BY_ID.has(id), id).toBe(true);
      expect(at(TASK_BY_ID.get(id).after), `${id} is taught after ${file}`).toBeLessThanOrEqual(idx);
    }
    expect(stripHub(JSON.stringify(lesson))).not.toMatch(LINK);
  });
});

describe('Git practice tasks', () => {
  it('have unique ids git-e<n>, a level, a title and the lesson they come after', () => {
    expect(new Set(TASKS.map((t) => t.id)).size).toBe(TASKS.length);
    for (const t of TASKS) {
      expect(t.id).toMatch(/^git-[emh][0-9]{1,3}$/);
      expect(t.level).toBe({ e: 'easy', m: 'medium', h: 'hard' }[t.id[4]]);
      expect(t.title.length, t.id).toBeGreaterThan(5);
      expect(at(t.after), `${t.id} after`).toBeGreaterThanOrEqual(0);
    }
  });
  it.each(TASKS.map((t) => [t.id, t]))('%s is sound and uses only words taught by then', (id, task) => {
    taskIsSound(task, id);
    for (const { path, text } of lessonStrings(task)) {
      const bad = early(text, at(task.after)).filter((x) => !allowed(`${id}:${path}`, x));
      expect(bad, `${id} ${path}: ${text}`).toEqual([]);
    }
    expect(stripHub(JSON.stringify(task))).not.toMatch(LINK);
  });
});

describe('Git chapter quizzes', () => {
  it('have 5 questions of 2 to 4 options, no answers, and use only words taught by the end of their chapter', () => {
    for (const ch of COURSE.chapters.filter((c) => c.quiz)) {
      const quiz = Object.entries(QUIZZES).find(([p]) => p.endsWith(`/${ch.quiz}.json`))?.[1];
      if (!quiz) continue; // a chapter's quiz arrives with its lessons
      expect(quiz).toMatchObject({ id: ch.quiz, course: 'git' });
      expect(quiz.questions).toHaveLength(5);
      const lastLesson = Math.max(...ch.lessons.map((l) => at(l.id)));
      for (const q of quiz.questions) {
        expect(q.answer, 'quiz files never hold the answer').toBeUndefined();
        expect(q.options.length).toBeGreaterThanOrEqual(2);
        expect(q.options.length).toBeLessThanOrEqual(4);
        for (const text of [q.q, ...(q.code ? [] : []), ...q.options]) expect(early(text, lastLesson), `${ch.quiz}: ${text}`).toEqual([]);
      }
    }
  });
});
