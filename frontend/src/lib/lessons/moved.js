// nm7 Courses, PR L6-SQL: the lesson page's note on a lesson that moved (lib/lessons/renumber.js has the id map). Its own
// file so the course pages do not carry it.
/** The lessons whose old address is now another lesson: today's id -> { was: the lesson that used to be here, now:
 *  where it is today }. An old link or bookmark to /me/courses/sql/sql-8-3 cannot be sent on (8.3 is a real lesson
 *  again), so that page says where the old lesson went (MovedNote in LessonPage). */
export const MOVED_HERE = {
  'sql-8-3': { was: 'Foreign keys', now: 'sql-8-4' },
  'sql-8-4': { was: 'Upserts', now: 'sql-8-5' },
  'sql-8-5': { was: 'Transactions', now: 'sql-8-6' },
};
