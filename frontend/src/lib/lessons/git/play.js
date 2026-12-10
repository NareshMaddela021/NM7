// nm7 Courses, Git and GitHub basics: how the lesson page plays a Git lesson. A lesson's steps list the commands they
// run (`run`, and `revealRun` for a Guess step's answer); this player runs them on the simulated Git (model.js) from
// the lesson's start, so every frame (the command bar typing, its output, the commit graph, the file box, the
// repository tracker) is what the commands really did. The tests run the same code, so a graph is never drawn by hand.
//
// A frame: { world, cmd: { text, typing, lines, tone, edit }, focus, show, site }. A command is two frames (typing,
// then its answer and the new state); a file edit ({ write, text }) or a practice GitHub event ({ hub }) is one.
// With prefers-reduced-motion the page shows each step's end at once.
import { run, runItem } from './model';
import { setupWorld } from './tasks';

export const PANELS = ['cmd', 'graph', 'files', 'tracker'];
export const RESULT_MS = 1000;
export const typingMs = (text) => Math.min(1500, 260 + 32 * String(text).length);

const memo = new WeakMap();

function framesFor(world0, items, base, task) {
  let world = world0;
  const frames = [];
  const results = [];
  for (const item of items || []) {
    if (typeof item === 'string') {
      frames.push({ s: { ...base, world, cmd: { text: item, typing: true, lines: [], tone: 'ok' } }, ms: typingMs(item), fx: {} });
      const r = run(world, item, task);
      world = r.world;
      results.push(r);
      frames.push({ s: { ...base, world, cmd: { text: item, typing: false, lines: r.code === 'clear' ? [] : r.lines, tone: r.tone } }, ms: RESULT_MS, fx: {} });
    } else {
      const r = runItem(world, item, task);
      world = r.world;
      results.push(r);
      const cmd = item.hub ? { text: '', typing: false, lines: [], tone: r.tone, hub: item.hub } : { text: '', typing: false, lines: [], tone: 'ok', edit: item.write };
      frames.push({ s: { ...base, world, cmd }, ms: RESULT_MS, fx: {} });
    }
  }
  return { frames, world, results };
}

/** Compile a lesson: per step { before, pre, end, run: frames, reveal: frames, results }. */
export function compileLesson(lesson) {
  if (memo.has(lesson)) return memo.get(lesson);
  const start = lesson.start || {};
  let world = setupWorld(start);
  let prev = { world, cmd: { text: '', typing: false, lines: [], tone: 'ok' }, focus: start.focus || null, show: start.show || PANELS, site: !!start.site };
  const steps = (lesson.steps || []).map((st) => {
    const base = { focus: st.focus || prev.focus, show: st.show || prev.show, site: st.site ?? prev.site };
    const before = { ...prev, ...base };
    const a = framesFor(world, st.run, base, null);
    const pre = a.frames.length ? a.frames[a.frames.length - 1].s : before;
    const b = framesFor(a.world, st.revealRun, base, null);
    const end = b.frames.length ? b.frames[b.frames.length - 1].s : pre;
    world = b.world;
    prev = end;
    const out = { before, pre, end, run: a.frames, reveal: b.frames, results: [...a.results, ...b.results], world };
    memo.set(st, out);
    return out;
  });
  const res = { start: setupWorld(start), steps };
  memo.set(lesson, res);
  return res;
}

const stepOf = (step) => memo.get(step) || { run: [], reveal: [] };

/** The engine the lesson page's player uses for a Git lesson (engine.js is SQL's). */
export const GIT_PLAYER = {
  states: (lesson) => compileLesson(lesson).steps.map(({ before, pre, end }) => ({ before, pre, end })),
  frames: (from, step, withReveal) => [...stepOf(step).run, ...(withReveal ? stepOf(step).reveal : [])],
  reveal: (from, step) => stepOf(step).reveal,
};
