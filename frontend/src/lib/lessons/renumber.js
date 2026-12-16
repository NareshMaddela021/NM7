// nm7 Courses, PR L6-SQL: SQL chapter 8 got a new lesson 8.3, All types of keys, so Foreign keys, Upserts and
// Transactions moved one place on (8.3 to 8.4, 8.4 to 8.5, 8.5 to 8.6). Pages and links use today's ids; a record
// keeps the id it was saved under (its stored id), and the server translates (backend app/lessons/catalog.py STORED,
// the same map: tests/test_lesson_renumber.py compares them). This browser's own notes (marks.js, the preview's
// progress in store.js) are kept the same way. Nothing saved is ever rewritten.
export const STORED = { 'sql-8-3': 'sql-8-keys', 'sql-8-4': 'sql-8-3', 'sql-8-5': 'sql-8-4', 'sql-8-6': 'sql-8-5' };
const PUBLIC = Object.fromEntries(Object.entries(STORED).map(([k, v]) => [v, k]));

/** The id a lesson's records are saved under (today's id for every lesson that never moved). */
export const storedId = (id) => STORED[id] || id;
/** Today's lesson id for a saved id. */
export const publicId = (stored) => PUBLIC[stored] || stored;

/** The lessons whose old address is now another lesson: today's id -> { was: the lesson that used to be here, now:
 *  where it is today }. An old link or bookmark to /me/courses/sql/sql-8-3 cannot be sent on (8.3 is a real lesson
 *  again), so that page says where the old lesson went (MovedNote in LessonPage). */
export const MOVED_HERE = {
  'sql-8-3': { was: 'Foreign keys', now: 'sql-8-4' },
  'sql-8-4': { was: 'Upserts', now: 'sql-8-5' },
  'sql-8-5': { was: 'Transactions', now: 'sql-8-6' },
};

/** { lesson: value } saved under stored ids -> the same under today's ids. */
export const byPublicId = (map) => Object.fromEntries(Object.entries(map || {}).map(([k, v]) => [publicId(k), v]));
