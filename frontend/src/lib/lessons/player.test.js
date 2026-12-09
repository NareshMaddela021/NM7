// nm7 Courses Watch player: Next / Back, chips (only reached steps), Guess blocking Next, Replay, Start again,
// Play all, and the top bar.
import { describe, expect, it } from 'vitest';
import { afterPlay, canNext, chips, hasVideo, initPlayer, lessonParts, playerReducer, topBar, verdict, watchDone } from './player';

const step = (label, guess) => ({ label, title: label, text: 'x', actions: [], ...(guess ? { guess } : {}) });
const G = { question: 'q?', options: ['0', '1', '2'], answer: 1, right: 'r', wrong: 'w' };
const LESSON = { steps: [step('concept'), step('result'), step('guess', G), step('mistake')] };
const reduce = playerReducer(LESSON);
const run = (...acts) => acts.reduce(reduce, initPlayer());

describe('moving between steps', () => {
  it('Next moves on and marks the step reached; every arrival replays (run goes up)', () => {
    const p = run({ type: 'next' });
    expect(p).toMatchObject({ step: 1, reached: 1, run: 2 });
    expect(run({ type: 'next' }, { type: 'back' })).toMatchObject({ step: 0, reached: 1, run: 3 });
  });
  it('Back stops at the first step', () => {
    expect(run({ type: 'back' })).toEqual(initPlayer());
  });
  it('only reached steps are clickable', () => {
    const p = run({ type: 'next' });
    expect(reduce(p, { type: 'go', to: 3 })).toBe(p);
    expect(reduce(p, { type: 'go', to: 0 })).toMatchObject({ step: 0, reached: 1 });
    expect(chips(p, LESSON).map((c) => [c.state, c.clickable])).toEqual([['seen', true], ['now', false], ['locked', false], ['locked', false]]);
  });
});

describe('Guess steps', () => {
  it('block Next until answered; the first answer counts', () => {
    const p = run({ type: 'next' }, { type: 'next' });
    expect(p.step).toBe(2);
    expect(canNext(p, LESSON)).toBe(false);
    expect(reduce(p, { type: 'next' })).toBe(p);
    const wrong = reduce(p, { type: 'answer', option: 0 });
    expect(verdict(wrong, LESSON)).toBe('wrong');
    expect(reduce(wrong, { type: 'answer', option: 1 })).toBe(wrong);
    expect(canNext(wrong, LESSON)).toBe(true);
    expect(verdict(reduce(p, { type: 'answer', option: 1 }), LESSON)).toBe('right');
    expect(reduce(p, { type: 'answer', option: 7 })).toBe(p);
  });
  it('an answer on a step that is not a Guess does nothing', () => {
    const p = initPlayer();
    expect(reduce(p, { type: 'answer', option: 0 })).toBe(p);
    expect(verdict(p, LESSON)).toBeNull();
  });
});

describe('Replay, Start again, Play all', () => {
  it('Replay plays the same step again; Start again goes to step 1 and keeps what was reached', () => {
    const p = run({ type: 'next' }, { type: 'replay' });
    expect(p).toMatchObject({ step: 1, run: 3 });
    expect(reduce({ ...p, auto: true }, { type: 'restart' })).toMatchObject({ step: 0, reached: 1, auto: false, run: 4 });
  });
  it('Play all goes on after each step, waits at an unanswered Guess and stops at the end', () => {
    let p = run({ type: 'playAll' });
    expect(afterPlay(p, LESSON)).toBe('next');
    p = reduce(reduce(p, { type: 'next' }), { type: 'next' });
    expect(afterPlay(p, LESSON)).toBe('wait');
    p = reduce(p, { type: 'answer', option: 1 });
    expect(afterPlay(p, LESSON)).toBe('next');
    p = reduce(p, { type: 'next' });
    expect(afterPlay(p, LESSON)).toBe('stop');
    expect(afterPlay(reduce(p, { type: 'stop' }), LESSON)).toBe('stop');
    expect(reduce(p, { type: 'go', to: 0 }).auto).toBe(false); // a chip stops Play all
  });
});

describe('Watch done and the top bar', () => {
  it('Watch is done at the last step with every Guess before it answered', () => {
    const p = run({ type: 'next' }, { type: 'next' }, { type: 'answer', option: 2 }, { type: 'next' });
    expect(watchDone(p, LESSON)).toBe(true);
    expect(watchDone(run({ type: 'next' }), LESSON)).toBe(false);
  });
  it('lights Step through (Guess steps inside it), then Try it, then Practise', () => {
    const at = (bar) => Object.fromEntries(Object.entries(bar).map(([k, v]) => [k, v.state]));
    expect(at(topBar({ p: initPlayer(), lesson: LESSON, part: 'watch' }))).toEqual({ watch: 'now', try: 'todo', practise: 'todo' });
    const g = run({ type: 'next' }, { type: 'next' });
    expect(topBar({ p: g, lesson: LESSON, part: 'watch' }).watch).toMatchObject({ state: 'now', done: false }); // a Guess is inside Step through
    expect(topBar({ p: g, lesson: LESSON, part: 'watch' }).try.open).toBe(false);
    const done = run({ type: 'next' }, { type: 'next' }, { type: 'answer', option: 1 }, { type: 'next' });
    const onTry = topBar({ p: done, lesson: LESSON, part: 'try' });
    expect(at(onTry)).toEqual({ watch: 'done', try: 'now', practise: 'todo' });
    expect(onTry.try.open && !onTry.practise.open).toBe(true); // Practise waits for Try it right
    const tried = topBar({ p: done, lesson: LESSON, part: 'practise', tried: true });
    expect(at(tried)).toEqual({ watch: 'done', try: 'done', practise: 'now' });
    expect(tried.practise).toMatchObject({ open: true, done: false });
    expect(topBar({ p: done, lesson: LESSON, part: 'practise', tried: true, complete: true }).practise).toMatchObject({ state: 'now', done: true });
  });

  it('remembers Step through and Try it from before (coming back from a practice problem)', () => {
    const bar = topBar({ p: initPlayer(), lesson: LESSON, part: 'practise', watched: true, tried: true });
    expect(bar.try).toMatchObject({ open: true, done: true });
    expect(bar.practise.open).toBe(true);
    const complete = topBar({ p: initPlayer(), lesson: LESSON, part: 'watch', complete: true });
    expect(Object.values(complete).every((x) => x.done && x.open)).toBe(true);
  });

  it('has a Video slot only when the lesson has a video (none yet)', () => {
    expect(lessonParts(LESSON)).toEqual(['watch', 'try', 'practise']);
    expect(hasVideo({ video: null })).toBe(false);
    expect(hasVideo({ video: { src: ' ' } })).toBe(false);
    const withVideo = { ...LESSON, video: { src: '/videos/sql-1-1.mp4', minutes: 2 } };
    expect(lessonParts(withVideo)).toEqual(['video', 'watch', 'try', 'practise']);
    expect(Object.keys(topBar({ p: initPlayer(), lesson: withVideo, part: 'video' }))).toEqual(['video', 'watch', 'try', 'practise']);
  });
});
