// Where course coding question solves are recorded: the ONE module the course screens use for it.
// Today they are kept in this browser (localStore.js). When CM4's lib/sqlcourse/submit.js is on main,
// recordSubmit also calls submitCourseQuestion(qid, sql) so the lesson Practice and Assignment steps
// complete on the server too; nothing else in the course changes.
import { questionState, saveCode, saveSubmit, useLocalCourse } from './localStore';

export { questionState, saveCode };
/** Re-renders when a solve is recorded. */
export const useQuestionStore = useLocalCourse;
/** A Submit of a course coding question: the SQL sent and the checked result { checks (0-3), score (0-10), verdict }. */
export function recordSubmit(qid, sql, result) {
  saveSubmit(qid, result);
}
