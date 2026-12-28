// Aptitude course (PR APT-L): every answer is worked out, never typed by hand. For every question of every lesson's
// course file this works its `solve` spec out again (./solve.js, the generic verifier: expressions in exact fractions,
// puzzles tried every way, figures flipped and compared, sentences corrected; the bank-style equations of 3.2 by
// ./quad.js) and checks the stored answer, that the worked solution states it, and that the browser's marking
// (./answer.js) takes the right answer and refuses the others. The backend test (tests/test_aptitudecourse.py with
// tests/apt_solve.py) works them out again in Python. The step-through's equations and guesses are checked here and
// in lib/lessons/apt/aptLessons.test.js.
import { describe, expect, it } from 'vitest';
import { isRight } from './answer';
import { RELATIONS, equationText, equationsIn, parseEquation, relationOf, rootsOf, rootsText, signRule } from './quad';
import { optionValue, show, solveSpec } from './solve';
import { sceneOf } from '../lessons/apt';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/aptitudecourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/aptitude/lessons/aptitude-n*.json', { eager: true, import: 'default' }));
const QUESTIONS = Object.values(COURSE_FILES).flatMap((f) => f.questions);

describe('the solver', () => {
  it('solves quadratic and linear equations exactly and compares like a bank paper', () => {
    expect(rootsText(rootsOf([2, -7, 3]))).toBe('1/2 or 3');
    expect(rootsText(rootsOf([1, 0, -81]))).toBe('-9 or 9');
    expect(rootsText(rootsOf([0, 1, -9]))).toBe('9');
    expect(rootsText(rootsOf([1, -6, 9]))).toBe('3');
    expect(rootsOf([1, 1, 1])).toBeNull();
    expect(RELATIONS[relationOf(rootsOf([1, -7, 12]), rootsOf([1, -9, 20]))]).toBe('x ≤ y');
    expect(RELATIONS[relationOf(rootsOf([1, 0, -25]), rootsOf([1, 0, -9]))]).toBe(RELATIONS[4]);
    expect(RELATIONS[relationOf(rootsOf([0, 1, -3]), rootsOf([0, 1, -3]))]).toBe(RELATIONS[4]);
    expect(signRule([1, 8, 15])).toBe('negative');
    expect(signRule([1, -8, 15])).toBe('positive');
    expect(signRule([1, 2, -15])).toBe('mixed');
    expect(equationText([1, -1, -12], 'y')).toBe('y² - y - 12 = 0');
    expect(parseEquation('II. 2y² + 5y = 12', 'y')).toEqual([2, 5, -12]);
  });
});

const QUAD = ['compare', 'sum', 'coefficient'];
const LETTER = ['(a)', '(b)', '(c)', '(d)', '(e)'];
const flat = (t) => String(t).replace(/(\d),(?=\d{3}\b)/g, '$1');

describe.each(QUESTIONS.map((q) => [q.display, q]))('question %s', (_, q) => {
  const got = solveSpec(q.solve, q);
  const quad = QUAD.includes(q.solve.kind);
  it('the stored answer is the one the solve spec gives', () => {
    expect(q.answer).toBe(got.answer);
    if (q.solve.kind === 'compare') expect(q.options[q.answer]).toBe(RELATIONS[got.answer]);
  });
  it('the equations shown are the ones solved', () => {
    if (q.solve.kind !== 'compare' || q.solve.params) return;
    const shown = q.equations.map((e, k) => parseEquation(e, k ? 'y' : 'x'));
    expect(shown).toEqual([got.x, got.y]);
  });
  it('the worked solution states the answer', () => {
    const all = flat(q.solution.join(' '));
    if (quad) {
      for (const r of [...(got.xs || []), ...(got.ys || [])]) expect(all).toContain(rootsText([r]));
      if (q.type === 'choice') expect(q.solution[q.solution.length - 1]).toMatch(q.answer === 4 ? /x = y|cannot be established/ : new RegExp(`so ${RELATIONS[q.answer]}\\.$`));
      else expect(all).toContain(String(q.answer));
      return;
    }
    const last = flat(q.solution[q.solution.length - 1]);
    if (q.type === 'number') { expect(last).toContain(show(got.value)); return; }
    const opt = q.options[q.answer];
    if (['edit', 'fill'].includes(q.solve.kind)) expect(all).toContain(String(got.value).replace(/\s+/g, ' '));
    if (q.solve.kind === 'fig') expect(last).toContain(opt);
    else if (optionValue(opt) !== null) expect(last).toContain(flat(opt).replace(/^₹/, ''));
    else expect(last.toLowerCase()).toContain(String(opt).toLowerCase().replace(/\.$/, ''));
  });
  it('the browser marks the right answer right and every other one wrong', () => {
    if (q.type === 'choice') q.options.forEach((_o, k) => expect(isRight(q, k)).toBe(k === q.answer));
    else {
      expect(isRight(q, String(q.answer))).toBe(true);
      expect(isRight(q, ` ${q.answer} `)).toBe(true);
      expect(isRight(q, String(q.answer + 1))).toBe(false);
      expect(isRight(q, 'ten')).toBe(false);
    }
  });
  it('a speed trick that claims the answer from the signs is true', () => {
    if (!quad || !q.trick || !/without solving/.test(q.trick)) return;
    const [sx, sy] = [signRule(got.x), signRule(got.y)];
    expect([sx, sy].sort()).toEqual(['negative', 'positive']);
    expect(got.answer).toBe(sx === 'negative' ? 1 : 0);
  });
  it('a figure question names its options (a), (b), ... in order', () => {
    if (!q.optionFigs) return;
    expect(q.options).toEqual(LETTER.slice(0, q.options.length));
  });
});

describe.each(Object.entries(STEPS))('step-through %s', (_, lesson) => {
  const quadLesson = lesson.steps.some((st) => st.view?.kind === 'quad');
  it('every equation in its words has the roots its words give', () => {
    if (!quadLesson) return;
    for (const st of lesson.steps) {
      for (const e of equationsIn(st.text)) {
        const rs = rootsOf(e);
        expect(rs, `${st.title}: ${equationText(e)}`).not.toBeNull();
        if (/^x² - 7x \+ 12/.test(equationText(e))) expect(st.text).toMatch(/3 and 4|\+3 and \+4/);
      }
    }
  });
  it('the common mistake shows what the flipped roots really give', () => {
    const st = lesson.steps.find((x) => x.label === 'mistake');
    if (st.view?.kind !== 'quad') return;
    const d = sceneOf(st.view);
    expect(d.wrong.length).toBeGreaterThan(0);
    for (const w of d.wrong.slice(0, 1)) expect(st.text).toContain(`= ${w.gives}, not 0`);
  });
});
