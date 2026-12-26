// Aptitude course (PR APT-L): reading and marking a practice question's answer in the browser, the same rules as the
// server's (backend app/lessons/aptitudecourse.py read_number and right_answer), which marks it again. A number is
// typed as "6", "-4", "3.5" or "7/2" (spaces, commas and a rupee sign are dropped).
const NUMBER = /^-?\d+(\.\d+)?(\/\d+(\.\d+)?)?$/;

/** A typed answer as a number (null when it is not one). */
export function readAnswer(text) {
  const t = String(text ?? '').replace(/[\s,₹]/g, '');
  if (!t || !NUMBER.test(t)) return null;
  const [a, b] = t.split('/');
  if (b === undefined) return Number(a);
  return Number(b) ? Number(a) / Number(b) : null;
}

/** Is `given` right for question q? choice: the option index picked; number: the text typed (within q.tolerance). */
export function isRight(q, given) {
  if (q.type === 'choice') return Number.isInteger(given) && given === q.answer;
  if (q.type === 'number') {
    const n = readAnswer(given);
    return n !== null && Math.abs(n - q.answer) <= (q.tolerance || 0) + 1e-9;
  }
  return false;
}

/** What the server is sent for an answer: the option's index, or the number as typed. */
export const answerText = (q, given) => (q.type === 'choice' ? String(given) : String(given ?? '').trim().slice(0, 40));
