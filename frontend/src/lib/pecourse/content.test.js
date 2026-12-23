// Prompt engineering course: every piece of written course content keeps the format of
// content/courses/pe/WRITING.md (the rules are in check.js; this runs them on every finished lesson: its course file
// with "finished": true, its step-through and its extras). A lesson not finished yet is a slot: its title and video
// come from order.json and nothing else is checked. scripts/pe-steps.mjs --check keeps the token counts and frames.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/pe/course.json';
import ORDER from '../../content/pecourse/order.json';
import { courseFileProblems, extrasProblems, stepsProblems, wordsProblems, GENERIC } from './check';
import { fillProblems, fillSteps } from '../../../scripts/pe-steps.mjs';
import { CHAPTERS, lessonEntry, lessonsInOrder } from './order';
import { scorePrompt } from '../promptChallenges/scoring';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/pecourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/pe/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/pe/extras/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapters 1 to 10, 39 lessons: 41 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display])).toEqual([['pe-start-what', 'video', '0.1'], ['pe-start-how', 'video', '0.2']]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
    expect(lessonsInOrder()).toHaveLength(39);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => expect(l.display).toBe(`${c.n}.${k + 1}`));
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.lessons.map((l) => l.id)])).toEqual(CHAPTERS.map((c) => [c.id, c.lessons.map((l) => l.id)]));
  });

  it('every file belongs to a lesson in order.json', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 prompt challenges and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/pe/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the token counts and frames are what scripts/pe-steps.mjs writes', () => {
    expect(COURSE_FILES[id]).toEqual(fillProblems(COURSE_FILES[id]));
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
  it('no cheat sheet example passes a challenge of the same lesson (the cheat sheet never gives an answer away)', () => {
    const qs = COURSE_FILES[id].questions.filter((x) => x.type === 'prompt');
    for (const ex of EXTRAS[id].cheatSheet.syntax) for (const q of qs) {
      expect(scorePrompt(q, ex.code, q.refTokens).score, `${q.id} is answered by the cheat sheet example "${ex.code.slice(0, 40)}..."`).toBeLessThan(90);
    }
  });
  it('every model prompt passes, a generic prompt and the starter do not', () => {
    for (const q of COURSE_FILES[id].questions.filter((x) => x.type === 'prompt')) {
      expect(scorePrompt(q, q.reference, q.refTokens).score, q.id).toBeGreaterThanOrEqual(90);
      expect(scorePrompt(q, GENERIC, 12).score, q.id).toBe(0);
      if (q.starter) expect(scorePrompt(q, q.starter, 8).score, q.id).toBeLessThan(90);
    }
  });
});
