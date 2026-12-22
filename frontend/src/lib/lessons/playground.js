// nm7 Courses, the lesson page's side playground (PR L2), pure: which playground a lesson gets and what this browser
// remembers about it. On computers the lesson is on the left and the playground on the right (drag the divider to
// change the width, Hide playground / Show playground); on phones the playground is a tab next to the lesson.
// SQL: the SQL practice editor on the lesson's tables; DSA (and Programming basics): the coding editor running Python
// or JavaScript; Excel: the lesson's sheet; How the web works and APIs: the request tester; Git: the practice terminal.
// Aptitude and AI basics have no playground, so none is offered.
export const PG_KIND = { sql: 'sql', dsa: 'code', basics: 'code', python: 'code', py: 'code', js: 'code', excel: 'excel', web: 'web', git: 'git' };

/** The lesson's playground: 'sql' | 'code' | 'excel' | 'web' | 'git', or null (none offered). */
export const playgroundKind = (lesson) => PG_KIND[lesson?.course] || null;

export const PG_KEY = 'nm7-lesson-playground-v1';
export const PG_WIDTH = { min: 30, max: 65, start: 45, step: 5 }; // the playground's share of the row, in %
export const clampWidth = (w) => (Number.isFinite(w) ? Math.min(PG_WIDTH.max, Math.max(PG_WIDTH.min, Math.round(w))) : PG_WIDTH.start);

/** What this browser remembers: { hidden, width }. Storage that throws or holds junk reads as the defaults. */
export function readPg() {
  try {
    const v = JSON.parse(localStorage.getItem(PG_KEY) || '{}');
    return { hidden: v?.hidden === true, width: clampWidth(Number(v?.width ?? PG_WIDTH.start)) };
  } catch {
    return { hidden: false, width: PG_WIDTH.start };
  }
}
export function savePg(v) {
  try { localStorage.setItem(PG_KEY, JSON.stringify({ hidden: !!v.hidden, width: clampWidth(v.width) })); } catch { /* a private window just does not remember */ }
}

/** The playground's width while dragging: its share of the row from the pointer to the row's right edge. */
export const widthAt = (clientX, rect) => clampWidth(((rect.right - clientX) / Math.max(1, rect.width)) * 100);
