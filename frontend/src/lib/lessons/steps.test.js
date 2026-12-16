// nm7 Courses, the 6-step lesson (lib/lessons/steps.js): the step bar, which steps count, completion (all applicable
// steps; Watch only with a video; no extras means Coming soon and skipped), grandfathering, Next always going on, and
// the Quiz's scoring. Fake lessons only.
import { describe, expect, it } from 'vitest';
import { initPlayer } from './player';
import {
  ALL_STEPS, STEPS, applicableSteps, barSteps, firstStep, lessonComplete, nextStep, prevStep, quizInit, quizReducer, quizScore, stepBar, stepCount, stepMissing, stepsDone,
} from './steps';

const LESSON = { id: 'x-1-1', steps: [{ label: 'concept' }, { label: 'concept' }] };
const VIDEO = { ...LESSON, video: { src: '/v/x.mp4' } };
const Q = (answer) => ({ q: 'q', options: ['a', 'b', 'c'], answer, explain: 'because' });
const EXTRAS = { cheatSheet: { keyPoints: ['k'], syntax: [{ code: 'c' }], mistakes: [{ mistake: 'm', fix: 'f' }] }, quiz: [Q(0), Q(1), Q(2), Q(0), Q(1)], assignment: { engine: 'sql', checks: [{ label: 'l', type: 'rowCount', n: 1 }] } };

describe('which steps count', () => {
  it('always shows 6 steps in the same order', () => {
    expect(STEPS).toEqual(['watch', 'understand', 'cheatsheet', 'quiz', 'practise', 'assignment']);
    expect(Object.keys(stepBar({ lesson: LESSON, extras: null, part: 'understand', done: {} }))).toEqual(STEPS);
  });
  it('Watch counts only with a video; the extras steps only with their content', () => {
    expect(applicableSteps(LESSON, null)).toEqual(['understand', 'practise']);
    expect(applicableSteps(VIDEO, null)).toEqual(['watch', 'understand', 'practise']);
    expect(applicableSteps(LESSON, EXTRAS)).toEqual(['understand', 'cheatsheet', 'quiz', 'practise', 'assignment']);
    expect(applicableSteps(LESSON, { quiz: EXTRAS.quiz })).toEqual(['understand', 'quiz', 'practise']);
    expect(stepMissing('watch', LESSON, EXTRAS)).toBe('novideo');
    expect(stepMissing('assignment', LESSON, null)).toBe('soon');
    expect(stepMissing('assignment', LESSON, { assignment: { engine: 'not-yet', checks: [] } })).toBe('soon'); // an engine nm7 cannot check yet
  });
});

describe('the step bar', () => {
  it('done ticks, now, and missing steps shown as skipped and not opened', () => {
    const bar = stepBar({ lesson: LESSON, extras: { quiz: EXTRAS.quiz }, part: 'quiz', done: { understand: true, cheatsheet: true } });
    expect(bar.watch).toEqual({ state: 'skip', done: false, open: false, missing: 'novideo' });
    expect(bar.understand).toMatchObject({ state: 'done', done: true, open: true });
    expect(bar.cheatsheet).toMatchObject({ state: 'skip', done: false, missing: 'soon' }); // a missing step is never "done"
    expect(bar.quiz).toMatchObject({ state: 'now', open: true });
    expect(bar.practise).toMatchObject({ state: 'todo', open: true }); // Next always goes on: nothing is locked
    expect(bar.assignment.open).toBe(false);
  });
  it('Next and Back skip the missing steps; Next ends after the last one', () => {
    expect(nextStep('understand', LESSON, null)).toBe('practise');
    expect(nextStep('practise', LESSON, null)).toBeNull();
    expect(nextStep('understand', LESSON, EXTRAS)).toBe('cheatsheet');
    expect(nextStep('practise', LESSON, EXTRAS)).toBe('assignment');
    expect(prevStep('practise', LESSON, null)).toBe('understand');
    expect(prevStep('understand', VIDEO, null)).toBe('watch');
    expect(prevStep('understand', LESSON, null)).toBeNull();
  });
  it('a lesson opens on its first step not done', () => {
    expect(firstStep(LESSON, EXTRAS, {})).toBe('understand');
    expect(firstStep(LESSON, EXTRAS, { understand: true, cheatsheet: true })).toBe('quiz');
    expect(firstStep(LESSON, EXTRAS, Object.fromEntries(STEPS.map((k) => [k, true])))).toBe('understand');
  });
});

describe('completion', () => {
  const all = (keys) => Object.fromEntries(keys.map((k) => [k, true]));
  it('complete only when every applicable step is done', () => {
    const steps = applicableSteps(LESSON, EXTRAS);
    expect(lessonComplete(steps, all(['understand', 'cheatsheet', 'quiz', 'practise']))).toBe(false);
    expect(lessonComplete(steps, all(steps))).toBe(true);
    expect(stepCount(steps, all(['understand', 'quiz']))).toEqual({ done: 2, total: 5 });
  });
  it('without extras the old rule stays: Step through and Practise', () => {
    const steps = applicableSteps(LESSON, null);
    expect(lessonComplete(steps, all(['understand']))).toBe(false);
    expect(lessonComplete(steps, all(['understand', 'practise']))).toBe(true);
  });
  it('Watch counts once there is a video', () => {
    const steps = applicableSteps(VIDEO, null);
    expect(lessonComplete(steps, all(['understand', 'practise']))).toBe(false);
    expect(lessonComplete(steps, all(['watch', 'understand', 'practise']))).toBe(true);
  });
  it('a lesson complete before the 6 steps stays complete (grandfathered)', () => {
    expect(lessonComplete(applicableSteps(LESSON, EXTRAS), {}, true)).toBe(true);
  });
  it('steps done come from the server, this browser and the page', () => {
    const p = { ...initPlayer(), reached: 1 };
    expect(stepsDone({ lesson: LESSON, p }).understand).toBe(true); // the last step reached
    expect(stepsDone({ lesson: LESSON, p: initPlayer() }).understand).toBe(false);
    expect(stepsDone({ lesson: LESSON, marks: { watched: true } }).understand).toBe(true);
    expect(stepsDone({ lesson: LESSON, saved: ['quiz', 'assignment'] })).toMatchObject({ quiz: true, assignment: true, cheatsheet: false });
    expect(stepsDone({ lesson: LESSON, local: { cheatsheet: true } }).cheatsheet).toBe(true);
    // Practise: Try it right and at least 1 problem solved (the old rule), or the server's record
    expect(stepsDone({ lesson: LESSON, tried: true, solvedHere: 0 }).practise).toBe(false);
    expect(stepsDone({ lesson: LESSON, tried: true, solvedHere: 1 }).practise).toBe(true);
    expect(stepsDone({ lesson: LESSON, saved: ['practise'] }).practise).toBe(true);
  });
});

describe('quiz scoring', () => {
  const quiz = EXTRAS.quiz;
  const play = (picks) => picks.reduce((s, o) => quizReducer(quiz)(quizReducer(quiz)(s, { type: 'answer', option: o }), { type: 'next' }), quizInit());
  it('the first answer counts, Next waits for an answer', () => {
    const r = quizReducer(quiz);
    let s = r(quizInit(), { type: 'next' });
    expect(s.at).toBe(0);
    s = r(s, { type: 'answer', option: 2 });
    s = r(s, { type: 'answer', option: 0 });
    expect(s.answers[0]).toBe(2);
    expect(r(s, { type: 'answer', option: 9 })).toBe(s);
  });
  it('scores right answers out of 5 and says when it is finished', () => {
    expect(quizScore(quiz, play([0, 1, 2, 0, 1]).answers)).toEqual({ right: 5, total: 5, finished: true });
    expect(quizScore(quiz, play([1, 1, 2, 0, 0]).answers)).toEqual({ right: 3, total: 5, finished: true });
    expect(quizScore(quiz, play([0, 1]).answers)).toEqual({ right: 2, total: 5, finished: false });
  });
  it('Try again starts over', () => {
    expect(quizReducer(quiz)(play([0, 1, 2]), { type: 'again' })).toEqual(quizInit());
  });
});

describe('PR L6-SQL: the Topic and Intro reading steps', () => {
  const INTRO = { lessonIntro: { lesson: 'x-1-1' } };
  const FIRST = { ...INTRO, topicIntro: { chapter: 'x-ch1' } };
  it('are in the bar before Watch only where the lesson has them, never as Coming soon', () => {
    expect(barSteps(LESSON, null)).toEqual(STEPS);
    expect(barSteps(LESSON, INTRO)).toEqual(['intro', ...STEPS]);
    expect(barSteps(LESSON, { ...EXTRAS, ...FIRST })).toEqual(['topic', 'intro', ...STEPS]);
    expect(ALL_STEPS.slice(0, 3)).toEqual(['topic', 'intro', 'watch']);
    expect(stepMissing('intro', LESSON, null)).toBe('none');
    expect(Object.keys(stepBar({ lesson: LESSON, extras: INTRO, part: 'intro', done: {} }))[0]).toBe('intro');
  });
  it('count toward completion; a lesson complete before stays complete', () => {
    const app = applicableSteps(LESSON, FIRST);
    expect(app).toEqual(['topic', 'intro', 'understand', 'practise']);
    const done = stepsDone({ lesson: LESSON, saved: ['understand', 'practise', 'intro'] });
    expect(lessonComplete(app, done)).toBe(false); // the topic intro is not read yet
    expect(lessonComplete(app, { ...done, topic: true })).toBe(true);
    expect(lessonComplete(app, {}, true)).toBe(true); // grandfathered
    expect(stepCount(app, done)).toEqual({ done: 3, total: 4 });
  });
  it('the lesson opens on the first of the 6 steps not done (the card shows above the bar), and Next goes on', () => {
    expect(firstStep(LESSON, FIRST, {})).toBe('understand');
    expect(firstStep(LESSON, FIRST, { understand: true })).toBe('practise');
    expect(nextStep('topic', LESSON, FIRST)).toBe('intro');
    expect(nextStep('intro', LESSON, FIRST)).toBe('understand');
    expect(prevStep('understand', LESSON, FIRST)).toBe('intro');
  });
});
