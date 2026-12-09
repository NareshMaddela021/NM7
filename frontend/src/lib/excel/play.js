// nm7 Courses, Excel for data analysts: what the lesson page needs to play an Excel lesson (the browser side; the
// recorder and the engine are not needed to watch). Each stored snapshot is the whole picture (cells, formula bar,
// coloured references, arrows, fill box, padlocks, marks, tracker), so playing a step is showing its snapshots one after
// another, and jumping to a step shows the last snapshot of the step before it at once.
export const FRAME_MS = 800;

const last = (a) => (a && a.length ? a[a.length - 1] : null);

/** Per step { before, pre, end } (snapshots): when the step starts, after its frames, after its reveal. */
export function xlStates(lesson) {
  let cur = lesson.start;
  return (lesson.steps || []).map((st) => {
    const before = cur;
    const pre = last(st.frames) || before;
    const end = last(st.revealFrames) || pre;
    cur = end;
    return { before, pre, end };
  });
}

/** The frames of a list of snapshots, in the shape the lesson page's player plays ({ s, ms, fx }). */
export const xlFrames = (snaps) => (snaps || []).map((s) => ({ s, ms: s.ms || FRAME_MS, fx: {} }));

/** The engine the lesson page's player uses for an Excel lesson (lib/lessons/engine.js is the SQL one). */
export const XL_PLAYER = {
  states: xlStates,
  frames: (from, step, withReveal) => xlFrames([...(step.frames || []), ...(withReveal ? step.revealFrames || [] : [])]),
  reveal: (from, step) => xlFrames(step.revealFrames),
};
