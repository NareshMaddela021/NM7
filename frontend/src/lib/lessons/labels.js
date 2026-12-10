// nm7 Courses: the step labels (a small file of its own, so the course list can use it without the scene engine).
// A step's label. "mistake" (Common mistake) was called "trap" before; lesson files still on the old key (branches in
// flight) load the same, through LABEL_ALIASES (lib/lessons loadLesson turns it into "mistake").
export const LABELS = { concept: 'Concept', result: 'Result', guess: 'Your guess', mistake: 'Common mistake' };
export const LABEL_ALIASES = { trap: 'mistake' };
/** The label key a step's label stands for (old keys mapped to their new name). */
export const labelOf = (label) => LABEL_ALIASES[label] || label;
/** The lesson with every step's label on the current key (a copy when anything changed; the file's object is kept). */
export function withLabels(lesson) {
  if (!lesson?.steps?.some((st) => LABEL_ALIASES[st.label])) return lesson;
  return { ...lesson, steps: lesson.steps.map((st) => (LABEL_ALIASES[st.label] ? { ...st, label: labelOf(st.label) } : st)) };
}
