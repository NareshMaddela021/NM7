// Excel course: every practice task and assignment of a finished lesson is judged by nm7's own spreadsheet engine
// (lib/excel, through lib/excelcourse/judge.js). Its model formula passes the sheet on screen and every hidden check;
// its starter fails; a typed answer (the visible answers, hard-coded) fails; and the examples students see are what
// the model formula gives on the sheet. A choice or order task (an action lesson, lib/excelcourse/answer.js) is right
// only with its own answer, starts mixed up, and is marked the same way as the server's keys say.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { answerAt, runSheet, submitSheet, sheetWithSet } from './judge';
import { answerText, isAction, isRight, startOrder } from './answer';
import { targetCells } from '../excel/judge.js';
import { makeSheet } from '../excel/sheet.js';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const FILES = Object.fromEntries(Object.entries(import.meta.glob('../../content/excelcourse/lessons/*.json', { eager: true, import: 'default' })).map(([p, x]) => [name(p), x]));
const ALL = Object.values(FILES).filter((f) => f.finished).flatMap((f) => f.questions.map((q) => [q.id, q]));
const QUESTIONS = ALL.filter(([, q]) => !isAction(q));
const ACTIONS = ALL.filter(([, q]) => isAction(q));
const KEYS = JSON.parse(readFileSync(fileURLToPath(new URL('../../../../backend/app/lessons/excelcourse_keys.json', import.meta.url)), 'utf8'));

/** A formula that hard-codes what the sheet on screen shows in the task's first cell (it reads a cell, so it is not
 *  refused as a typed value, but it ignores the data). */
function hardCoded(q) {
  const v = runSheet(q, q.solution).cells[0].want;
  return typeof v === 'number' ? `=${v}+0*LEN(${q.cell})` : `="${String(v).replace(/"/g, '""')}"&LEFT(${q.cell},0)`;
}

describe('the judge', () => {
  it('sets cells on a copy of the sheet and never changes the task', () => {
    const sheet = { rows: [['a', 'b'], [1, 2]] };
    expect(sheetWithSet(sheet, { C3: 5, A1: null }).rows).toEqual([[null, 'b'], [1, 2], [null, null, 5]]);
    expect(sheet.rows).toEqual([['a', 'b'], [1, 2]]);
  });
  it('a spilling formula (spill) is checked in every cell of its block; one cell right is not enough', () => {
    const q = { sheet: { rows: [['n'], [3]] }, cell: 'C1', spill: 'C3', solution: '=SEQUENCE(A2)', checks: [{ name: 'other n', set: { A2: 4 } }] };
    expect(targetCells(q)).toEqual(['C1', 'C2', 'C3']);
    expect(submitSheet(q, '=SEQUENCE(A2)').ok).toBe(true);
    expect(submitSheet(q, '=A2-2').ok).toBe(false);
  });
});

describe.each(QUESTIONS)('%s', (id, q) => {
  it('the model formula passes the sheet on screen and every hidden check', () => {
    const r = submitSheet(q, q.solution);
    expect(r.checks.filter((c) => !c.ok).map((c) => c.name)).toEqual([]);
    expect(r.ok).toBe(true);
    expect(r.total).toBe(1 + q.checks.length);
  });
  it('the starter fails', () => {
    expect(submitSheet(q, q.starter).ok).toBe(false);
    expect(runSheet(q, q.starter).ok).toBe(false);
  });
  it('a hard-coded answer fails (on screen when filled, always on the hidden checks)', () => {
    const r = submitSheet(q, hardCoded(q));
    expect(r.ok).toBe(false);
    expect(r.checks.some((c) => !c.ok)).toBe(true);
    expect(submitSheet(q, String(runSheet(q, q.solution).cells[0].wantText)).first.reason).toBe('notFormula');
  });
  it('every hidden check changes what the model formula gives (a check that changes nothing proves nothing)', () => {
    const base = runSheet(q, q.solution).cells.map((c) => c.wantText).join('|');
    const sheetChanged = q.checks.map((c) => JSON.stringify(sheetWithSet(q.sheet, c.set).rows) !== JSON.stringify(q.sheet.rows));
    expect(sheetChanged.every(Boolean)).toBe(true);
    const answers = q.checks.map((c) => targetCells(q).map((cell) => answerAt(q, cell, c)).join('|'));
    expect(answers.some((a) => a !== base)).toBe(true);
  });
  it('the examples: real cells of the task, each with an answer from the model formula', () => {
    for (const e of q.examples) {
      expect(targetCells(q)).toContain(e.cell);
      expect(answerAt(q, e.cell, e.set ? { set: e.set } : null)).not.toBe('');
    }
  });
});

describe('the action task kinds', () => {
  it('choice and order are marked like the server does', () => {
    const c = { id: 'x-q1', type: 'choice', options: ['a', 'b', 'c'], answer: 2 };
    expect(isRight(c, 2)).toBe(true);
    expect(isRight(c, 1)).toBe(false);
    expect(answerText(c, 2)).toBe('2');
    const o = { id: 'x-q2', type: 'order', steps: ['a', 'b', 'c', 'd'] };
    expect(isRight(o, [0, 1, 2, 3])).toBe(true);
    expect(isRight(o, [1, 0, 2, 3])).toBe(false);
    expect(isRight(o, [0, 1, 2])).toBe(false);
    expect(answerText(o, [2, 0, 1, 3])).toBe('2,0,1,3');
  });
});

describe.each(ACTIONS.length ? ACTIONS : [['(none yet)', null]])('%s', (id, q) => {
  it('its right answer passes, every other fails, and the server keys agree', () => {
    if (!q) return;
    const k = KEYS.questions[q.id];
    expect(k, `${q.id} is in excelcourse_keys.json (run dsacourse_keys.py --course excel)`).toBeTruthy();
    if (q.type === 'choice') {
      q.options.forEach((_, j) => expect(isRight(q, j), `option ${j}`).toBe(j === q.answer));
      expect(k).toMatchObject({ type: 'choice', answer: q.answer, options: q.options.length });
    } else {
      const start = startOrder(q);
      expect(isRight(q, start)).toBe(false); // it starts mixed up
      expect(isRight(q, q.steps.map((_, j) => j))).toBe(true);
      expect(answerText(q, q.steps.map((_, j) => j))).toBe(q.steps.map((_, j) => j).join(','));
      expect(k).toMatchObject({ type: 'order', steps: q.steps.length });
    }
    if (q.sheet) expect(() => makeSheet(q.sheet).size()).not.toThrow();
  });
});
