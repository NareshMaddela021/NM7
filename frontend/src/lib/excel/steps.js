// nm7 Courses, Excel for data analysts: turning a lesson's actions into its stored steps (the generator approach). The
// lesson's sheet is loaded into the engine, every step's actions ("do", and "reveal" for a Guess step's answer) are
// played in order by the recorder (lib/excel/recorder.js), and their snapshots are written into the lesson
// (lesson.start, steps[k].frames, steps[k].revealFrames, lesson.view: the grid size). frontend/scripts/excel-steps.mjs
// saves the result into the files; excelLessons.test.js runs fillLesson() again and the stored lesson must be exactly
// the same, so a value on screen can never be wrong. Plain module (explicit .js imports) for the node script.
import { play, snap, startState } from './recorder.js';
import './actionsE2.js'; // E2's recorder actions (dropdown, dedupe, split)
import './scenes.js'; // E3: the pivot table, chart, sparkline, dashboard card and Goal Seek actions (registerAction)

/** The lesson with its recorded parts filled in (a new object; the input is not changed). */
export function fillLesson(lesson) {
  const st = startState(lesson.sheet);
  const start = snap(st);
  let rows = start.g.length;
  let cols = start.g[0]?.length || 0;
  const grow = (fs) => { for (const f of fs) { rows = Math.max(rows, f.g.length); cols = Math.max(cols, ...f.g.map((r) => r.length), 0); } };
  const steps = (lesson.steps || []).map((s, k) => {
    const out = { ...s };
    delete out.frames;
    delete out.revealFrames;
    out.frames = play(st, s.do, `${lesson.id} step ${k + 1}`);
    if (s.reveal) out.revealFrames = play(st, s.reveal, `${lesson.id} step ${k + 1} reveal`);
    grow(out.frames);
    grow(out.revealFrames || []);
    return out;
  });
  const extra = lesson.sheet?.view || {};
  return { ...lesson, view: { rows: Math.max(rows, extra.rows || 0), cols: Math.max(cols, extra.cols || 0) }, start, steps };
}

/** JSON text for a lesson file: readable, each snapshot on one line. */
export function lessonText(lesson) {
  const one = (v) => JSON.stringify(v);
  const fmt = (v, pad, key) => {
    if (key === 'frames' || key === 'revealFrames') return v.length ? `[\n${v.map((f) => `${pad}  ${one(f)}`).join(',\n')}\n${pad}]` : '[]';
    if (key === 'start') return one(v);
    const flat = one(v);
    if (v === null || typeof v !== 'object' || flat.length + pad.length <= 110) return flat;
    const inner = `${pad}  `;
    if (Array.isArray(v)) return `[\n${v.map((x) => `${inner}${fmt(x, inner)}`).join(',\n')}\n${pad}]`;
    return `{\n${Object.entries(v).map(([k, x]) => `${inner}${one(k)}: ${fmt(x, inner, k)}`).join(',\n')}\n${pad}}`;
  };
  return `${fmt(lesson, '')}\n`;
}

/** The snapshot a step ends on (after its reveal when it has one), else the one before it. */
export function endOf(lesson, k) {
  let cur = lesson.start;
  for (let j = 0; j <= k; j += 1) {
    const s = lesson.steps[j];
    const f = [...(s.frames || []), ...(s.revealFrames || [])];
    if (f.length) cur = f[f.length - 1];
  }
  return cur;
}
