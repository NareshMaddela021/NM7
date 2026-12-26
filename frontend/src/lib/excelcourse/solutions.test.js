// Excel course: every practice task and assignment of a finished lesson is judged by nm7's own spreadsheet engine
// (lib/excel, through lib/excelcourse/judge.js). Its model formula passes the sheet on screen and every hidden check;
// its starter fails; a typed answer (the visible answers, hard-coded) fails; and the examples students see are what
// the model formula gives on the sheet.
import { describe, expect, it } from 'vitest';
import { answerAt, runSheet, submitSheet, sheetWithSet } from './judge';
import { targetCells } from '../excel/judge.js';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const FILES = Object.fromEntries(Object.entries(import.meta.glob('../../content/excelcourse/lessons/*.json', { eager: true, import: 'default' })).map(([p, x]) => [name(p), x]));
const QUESTIONS = Object.values(FILES).filter((f) => f.finished).flatMap((f) => f.questions.map((q) => [q.id, q]));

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
