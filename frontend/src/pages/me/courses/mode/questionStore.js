// Where course coding question solves are recorded: the ONE module the course screens use for it.
// They are kept in this browser (localStore.js) for the screens, and when CM4's lib/sqlcourse/submit.js is in the app
// (found with import.meta.glob, so nothing fails before it lands) and a server is there, each Submit also goes to
// submitCourseQuestion(qid, sql): the server marks it and completes the lesson's Practice and Assignment steps.
import { LIVE } from '../../../../services/http';
import { questionState, saveCode, saveSubmit, useLocalCourse } from './localStore';

const SUBMIT = import.meta.glob('../../../../lib/sqlcourse/submit.js');

export { questionState, saveCode };
/** Re-renders when a solve is recorded. */
export const useQuestionStore = useLocalCourse;
/** A Submit of a course coding question: the SQL sent and the checked result { checks (0-3), score (0-10), verdict }. */
export function recordSubmit(qid, sql, result) {
  saveSubmit(qid, result);
  const load = Object.values(SUBMIT)[0];
  if (LIVE && load) load().then((m) => m.submitCourseQuestion(qid, sql)).catch(() => {});
}
