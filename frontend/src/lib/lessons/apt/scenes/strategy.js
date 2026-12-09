// Aptitude scenes for test strategy (chapter 10, A3): options (a test question's four options with some crossed
// out: how many are left, the chance a guess among them is right and, with marks for right and wrong answers, the
// marks a guess is worth) and plan (a test's minutes shared over its questions: seconds per question, review time
// kept back, and the minutes of each section or round). Numbers come from the view's own data (compute).
import { show } from '../num.js';

const options = {
  compute(v) {
    const n = (v.options || []).length;
    const crossed = v.crossed || [];
    const left = n - crossed.length;
    const chance = 100 / left;
    const values = { left, chance };
    const tracker = [['Options left', `${left} of ${n}`], ['Chance a guess is right', `1 in ${left} = ${show(chance)}%`]];
    if (v.plus !== undefined) {
      const minus = v.minus || 0;
      const worth = (v.plus - minus * (left - 1)) / left;
      values.worth = worth;
      tracker.push(['Right / wrong', `+${show(v.plus)} / -${show(minus)}`], ['A guess is worth', `${show(worth)} marks`]);
    }
    return { q: v.q || '', options: v.options || [], crossed, answer: v.answer, showAnswer: !!v.reveal, values, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.options) || v.options.length < 2 || v.options.length > 5) out.push('needs 2 to 5 options');
    if (!v.q) out.push('needs the question (q)');
    const crossed = v.crossed || [];
    if (crossed.some((k) => !Number.isInteger(k) || k < 0 || k >= (v.options || []).length) || new Set(crossed).size !== crossed.length) out.push('crossed are different option numbers');
    if (crossed.length >= (v.options || []).length) out.push('at least one option stays');
    if (!Number.isInteger(v.answer)) out.push('needs the right option (answer)');
    if (crossed.includes(v.answer)) out.push('never cross out the right answer');
    if (v.minus !== undefined && v.plus === undefined) out.push('minus needs plus');
    return out;
  },
};

const plan = {
  compute(v) {
    const sections = v.sections || [];
    const questions = v.questions ?? sections.reduce((s, x) => s + x.questions, 0);
    const reserve = v.reserve || 0;
    const work = v.minutes - reserve;
    const perQuestion = (work * 60) / questions;
    const values = { perQuestion, questions, work };
    const tracker = [['Test', `${show(questions)} questions in ${show(v.minutes)} minutes`]];
    if (reserve) tracker.push(['Kept for review', `${show(reserve)} minutes`]);
    tracker.push(['Seconds per question', `${show(work)} x 60 / ${show(questions)} = ${show(perQuestion)} s`]);
    const rows = sections.map((s) => {
      const minutes = s.minutes ?? (s.questions * perQuestion) / 60;
      values[`minutes.${s.name}`] = minutes;
      tracker.push([s.name, `${show(s.questions)} questions, ${show(minutes)} min`]);
      return { ...s, minutes };
    });
    return { minutes: v.minutes, reserve, rows, values, tracker };
  },
  check(v) {
    const out = [];
    if (!(v.minutes > 0)) out.push('needs minutes');
    const sections = v.sections || [];
    if (v.questions === undefined && !sections.length) out.push('needs questions or sections');
    if (sections.length > 4) out.push('at most 4 sections');
    for (const s of sections) if (!s.name || !(s.questions >= 0)) out.push('each section needs a name and questions');
    const q = v.questions ?? sections.reduce((s, x) => s + x.questions, 0);
    if (!(q > 0)) out.push('needs at least one question');
    if ((v.reserve || 0) >= v.minutes) out.push('review time must leave time to work');
    if (sections.every((s) => s.minutes !== undefined) && sections.length && Math.abs(sections.reduce((s, x) => s + x.minutes, 0) + (v.reserve || 0) - v.minutes) > 1e-9) out.push('section minutes and review time must add up to the test minutes');
    return out;
  },
};

export const SCENES = { options, plan };
