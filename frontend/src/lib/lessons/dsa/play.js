// nm7 Courses, DSA visually: what the lesson page needs to play a DSA lesson (the browser side; the recorders are never
// loaded here). A DSA lesson's steps carry their recorded snapshots (steps[k].frames, and revealFrames for a Guess
// step's answer: lib/lessons/dsa/steps.js); each snapshot is a whole picture of the stage, the code line and the
// tracker, so playing a step is showing its snapshots one after another (the boxes, pointers and bars move between
// them with CSS), and jumping to a step shows the last snapshot of the step before it at once.
/** The code panel's choices, in order: plain steps, then the four practice languages. */
export const CODE_LANGS = ['plain', 'python', 'java', 'cpp', 'javascript'];

export const FRAME_MS = 900; // one snapshot on screen while a step plays
export const FAST_MS = 420; // a step with "speed": "fast" (many small checks, e.g. the pairs table)

const last = (a) => (a && a.length ? a[a.length - 1] : null);

/** The first snapshot of the lesson (what the stage shows before anything plays). */
export const firstFrame = (lesson) => (lesson.steps || []).map((s) => s.frames?.[0]).find(Boolean) || null;

/** Per step { before, pre, end } (snapshots): when the step starts, after its frames, after its reveal. */
export function dsaStates(lesson) {
  let cur = firstFrame(lesson);
  return (lesson.steps || []).map((st) => {
    const before = cur;
    const pre = last(st.frames) || before;
    const end = last(st.revealFrames) || pre;
    cur = end;
    return { before, pre, end };
  });
}

/** The frames of a list of snapshots, in the shape the lesson page's player plays ({ s, ms, fx }). */
export const dsaFrames = (snaps, ms = FRAME_MS) => (snaps || []).map((s) => ({ s, ms, fx: {} }));

/** The engine the lesson page's player uses for a DSA lesson (lib/lessons/engine.js is the SQL one). */
export const DSA_PLAYER = {
  states: dsaStates,
  frames: (from, step, withReveal) => dsaFrames([...(step.frames || []), ...(withReveal ? step.revealFrames || [] : [])], step.speed === 'fast' ? FAST_MS : FRAME_MS),
  reveal: (from, step) => dsaFrames(step.revealFrames, step.speed === 'fast' ? FAST_MS : FRAME_MS),
};

/** The code panel's lines for one language: [{ key, text, hl, bug }] with the running line lit and, on a common mistake step,
 *  the buggy line in place of the right one (bug.nth, counted from 0, picks one of several lines with that key). */
export function codeLines(lesson, lang, frame, step) {
  const lines = lesson.code?.[lang] || lesson.code?.plain || [];
  const bug = step?.bug;
  let seen = -1;
  return lines.map(([key, text]) => {
    if (bug && key === bug.key) seen += 1;
    const which = bug?.nth === undefined || seen === bug.nth;
    const swapped = bug && key === bug.key && which && typeof bug.text?.[lang] === 'string';
    return { key, text: swapped ? bug.text[lang] : text, hl: !!key && key === frame?.line, bug: !!swapped };
  });
}

/** The race bar: { mine, other, n? } for this moment (the cost step shows its big input). */
export function raceOf(lesson, frame, step) {
  if (step?.race) return { mine: step.race.mine, other: step.race.other, n: step.race.n };
  return { mine: frame?.checks ?? 0, other: lesson.race?.other ?? 0 };
}

/** A tracker value as people read it. */
export function showValue(v) {
  if (v === null || v === undefined) return 'none';
  if (typeof v === 'boolean') return v ? 'true' : 'false';
  if (Array.isArray(v)) return `[${v.map(showValue).join(', ')}]`;
  return String(v);
}
