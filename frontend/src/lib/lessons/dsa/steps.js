// nm7 Courses, DSA visually: turning a lesson's runs into its stored steps (the generator approach). A DSA lesson names
// its runs ({ algo, input, variant? }: lib/lessons/dsa/recorders.js) and, per step, which snapshots of which run the
// step plays: trace [from, to] (and reveal [from, to] for a Guess step's answer). fillLesson() runs the recorders and
// writes those snapshots into the lesson (steps[k].frames, steps[k].revealFrames), the race bar's numbers
// (lesson.race.other for the lesson's input, steps[k].race {mine, other} for a big input on the cost step) and nothing
// else. frontend/scripts/dsa-steps.mjs saves the result into the lesson files; dsaLessons.test.js runs fillLesson()
// again and the stored lesson must be exactly the same, so a box or a pointer can never be wrong.
// Plain module (explicit .js imports) so the node script can import it too.
import { RECORDERS, record } from './recorders.js';

export { CODE_LANGS } from './play.js';

const slice = (trace, range, where) => {
  if (!Array.isArray(range) || range.length !== 2 || !Number.isInteger(range[0]) || !Number.isInteger(range[1]) || range[0] > range[1] || range[0] < 0 || range[1] >= trace.length) {
    throw new Error(`${where}: trace ${JSON.stringify(range)} is outside the run's ${trace.length} snapshots`);
  }
  return trace.slice(range[0], range[1] + 1);
};

/** Every run of the lesson recorded: { name: { trace, other } }. */
export function recordRuns(lesson) {
  return Object.fromEntries(Object.entries(lesson.runs || {}).map(([name, run]) => [name, record(run)]));
}

/** The lesson with its recorded parts filled in (a new object; the input is not changed). */
export function fillLesson(lesson) {
  const runs = recordRuns(lesson);
  if (!runs.main) throw new Error(`${lesson.id}: needs a "main" run`);
  const steps = (lesson.steps || []).map((st, k) => {
    const where = `${lesson.id} step ${k + 1}`;
    const name = st.run || 'main';
    const run = runs[name];
    if (!run) throw new Error(`${where}: no run "${name}"`);
    const out = { ...st };
    delete out.frames;
    delete out.revealFrames;
    if (st.trace) out.frames = slice(run.trace, st.trace, where);
    if (st.reveal) out.revealFrames = slice(run.trace, st.reveal, `${where} reveal`);
    if (st.race) {
      const R = RECORDERS[lesson.runs[name].algo];
      const { mine, other } = R.cost(st.race);
      out.race = { ...st.race, mine, other };
    }
    return out;
  });
  return { ...lesson, race: { ...lesson.race, other: runs.main.other }, steps };
}

/** JSON text for a lesson file: readable, with each snapshot (and any short value) on one line. */
export function lessonText(lesson) {
  const one = (v) => JSON.stringify(v);
  const fmt = (v, pad, key) => {
    if (key === 'frames' || key === 'revealFrames') {
      return v.length ? `[\n${v.map((f) => `${pad}  ${one(f)}`).join(',\n')}\n${pad}]` : '[]';
    }
    const flat = one(v);
    if (v === null || typeof v !== 'object' || flat.length + pad.length <= 110) return flat;
    const inner = `${pad}  `;
    if (Array.isArray(v)) return `[\n${v.map((x) => `${inner}${fmt(x, inner)}`).join(',\n')}\n${pad}]`;
    return `{\n${Object.entries(v).map(([k, x]) => `${inner}${one(k)}: ${fmt(x, inner, k)}`).join(',\n')}\n${pad}}`;
  };
  return `${fmt(lesson, '')}\n`;
}

/** The code line keys each step can light up: every frame's line, plus the step's bug line. */
export function linesUsed(lesson) {
  const keys = new Set();
  for (const st of lesson.steps || []) {
    for (const f of [...(st.frames || []), ...(st.revealFrames || [])]) if (f.line) keys.add(f.line);
    if (st.bug?.key) keys.add(st.bug.key);
  }
  return keys;
}
