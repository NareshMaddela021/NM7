// AI product management course: every piece of written course content keeps the format of
// content/courses/pm/WRITING.md (the rules are in check.js; this runs them on every finished lesson: its course file
// with "finished": true, its step-through and its extras). A lesson not finished yet is a slot: its title and video
// come from order.json and nothing else is checked. scripts/pe-steps.mjs --course pm --check keeps the token counts
// and frames.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/pm/course.json';
import ORDER from '../../content/pmcourse/order.json';
import { courseFileProblems, earlyIdeas, extrasProblems, stepsProblems, wordsProblems, GENERIC } from './check';
import { fillPmSteps, fillProblems } from '../../../scripts/pe-steps.mjs';
import { CHAPTERS, lessonEntry, lessonsInOrder } from './order';
import { scorePrompt } from '../promptChallenges/scoring';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/pmcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/pm/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/pm/extras/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

// the titles of the video files, exactly
const TITLES = [
  ['AI basics for managers', ['Machine learning and GenAI', 'What LLMs can and cannot do', 'Data, training and accuracy in plain words', 'Cost per answer']],
  ['Finding AI use cases', ['Problems worth solving with AI', 'Build, buy or use an API', 'Scoring ideas by value and effort']],
  ['Designing the AI feature', ['The user journey with AI', 'Designing for AI mistakes', 'No-code prompt prototypes']],
  ['Writing the AI spec', ['The spec template', 'Inputs, outputs and examples', 'When is the AI good enough']],
  ['Measuring AI quality', ['Test sets', 'Accuracy, speed and cost', 'A/B tests', 'User feedback loops']],
  ['Product data', ['Product metrics', 'Reading dashboards', 'SQL questions a PM asks']],
  ['Risk and rules', ['Bias and fairness', "Privacy and India's DPDP Act", 'Misuse and safety']],
  ['Launch and grow', ['Pilot and rollout', 'Pricing AI features', 'Working with engineers and data scientists']],
  ['Capstone', ['Capstone: spec and no-code prototype of an AI feature', 'AI PM interview practice']],
];

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapters 1 to 9, 28 lessons: 30 video slots', () => {
    expect(ORDER.course).toBe('pm');
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display, x.title])).toEqual([
      ['pm-start-what', 'video', '0.1', 'What an AI product manager does'],
      ['pm-start-how', 'video', '0.2', 'AI PM and a normal PM'],
    ]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9]);
    expect(CHAPTERS.map((c) => c.lessons.length)).toEqual([4, 3, 3, 3, 4, 3, 3, 3, 2]);
    expect(lessonsInOrder()).toHaveLength(28);
    for (const c of CHAPTERS) {
      expect(c.id).toBe(`pm-ch${c.n}`);
      expect(c.lang).toBe('prompt');
      c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`pm-${c.n}-${k + 1}`); });
    }
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });

  it('chapter and lesson titles are exactly the video files\' titles', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
  });

  it('every file belongs to a lesson in order.json', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
  });

  it('an idea used before its lesson is caught (a test set before 5.1, the DPDP Act before 7.2)', () => {
    expect(earlyIdeas('pm-3-2', 'Run it on a test set of 50 questions.')).toEqual(['a test set (taught in 5.1)']);
    expect(earlyIdeas('pm-5-1', 'Run it on a test set of 50 questions.')).toEqual([]);
    expect(earlyIdeas('pm-4-1', 'Follow the DPDP Act.')).toEqual(["India's DPDP Act (taught in 7.2)"]);
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 practice tasks and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/pm/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the token counts and frames are what scripts/pe-steps.mjs --course pm writes', () => {
    expect(COURSE_FILES[id]).toEqual(fillProblems(COURSE_FILES[id]));
    expect(STEPS[id]).toEqual(fillPmSteps(STEPS[id]));
  });
  it('no cheat sheet example passes a task of the same lesson (the cheat sheet never gives an answer away)', () => {
    const qs = COURSE_FILES[id].questions;
    for (const ex of EXTRAS[id].cheatSheet.syntax) for (const q of qs) {
      expect(scorePrompt(q, ex.code, q.refTokens).score, `${q.id} is answered by the cheat sheet example "${ex.code.slice(0, 40)}..."`).toBeLessThan(90);
    }
  });
  it('every model answer passes, a generic answer and the starter do not', () => {
    for (const q of COURSE_FILES[id].questions) {
      expect(scorePrompt(q, q.reference, q.refTokens).score, q.id).toBeGreaterThanOrEqual(90);
      expect(scorePrompt(q, GENERIC, 12).score, q.id).toBe(0);
      if (q.starter) expect(scorePrompt(q, q.starter, 8).score, q.id).toBeLessThan(90);
    }
  });
});
