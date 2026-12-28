// Excel course (slug excel): marking a practice task that is not a formula, in the browser, with the same rules as the
// server (backend app/lessons/excelcourse.py mark), which marks it again from excelcourse_keys.json. Two kinds, for
// what Excel does through its menus (a pivot, Power Query, a chart, a macro, a shortcut), where there is no formula to
// judge on the sheet:
//   choice  pick the one right option of 3 or 4: { options, answer }, sent as the option's index ("2")
//   order   put the steps in order: { steps } stored in the right order, shown mixed up (lib/lessons/mixed.js), sent
//           as the indexes in the order picked ("2,0,1,3")
// Plain module (explicit .js imports): node scripts and the tests use it too.
import { inOrder, mixed } from '../lessons/mixed.js';

export const ACTION_TYPES = ['choice', 'order'];
export const isAction = (q) => ACTION_TYPES.includes(q?.type);

/** The order an order exercise starts in (mixed up, the same every time). */
export const startOrder = (q) => mixed(q.id, q.steps);

/** Is `given` right for q? choice: the option's index; order: the order picked. */
export function isRight(q, given) {
  if (q.type === 'choice') return Number.isInteger(given) && given === q.answer;
  if (q.type === 'order') return inOrder(q.steps, given);
  return false;
}

/** What the server is sent: "2" for an option, "2,0,1,3" for an order. */
export const answerText = (q, given) => (q.type === 'order' ? (given || []).join(',') : String(given));
