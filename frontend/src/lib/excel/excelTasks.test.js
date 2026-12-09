// nm7 Practice, Excel: every practice task is checked here. Its right formula reads cells and passes its own check on
// every result cell, a typed number never passes, the functions it asks for are in the right formula, its hints are
// valid patterns, the sheet downloads as a real .xlsx, and nothing links outside nm7.
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { judge, targetCells, sheetWith } from './judge';
import { functionsOf } from './formula';
import { LEVELS, TASK_ID } from './tasks';
import { unzip, xlsxBytes } from './xlsx';

const DIR = fileURLToPath(new URL('../../content/excel/tasks/', import.meta.url));
const FILES = readdirSync(DIR).filter((f) => f.endsWith('.json')).sort();
const ALL = FILES.flatMap((f) => { const j = JSON.parse(readFileSync(DIR + f, 'utf8')); return j.tasks.map((task) => ({ file: f, level: j.level, task })); });

describe('the Excel task bank', () => {
  it('has unique ids, one file per level', () => {
    expect(new Set(ALL.map((x) => x.task.id)).size).toBe(ALL.length);
    FILES.forEach((f) => expect(LEVELS).toContain(f.replace('.json', '')));
  });
  it('has the Easy tasks', () => expect(ALL.filter((x) => x.level === 'easy').length).toBeGreaterThanOrEqual(3));
});

describe.each(ALL.map((x) => [x.task.id, x]))('%s', (id, { level, task }) => {
  it('is well formed', () => {
    expect(id).toMatch(TASK_ID);
    expect(task.level).toBe(level);
    expect(id[6]).toBe(level[0]);
    expect(task.title.length).toBeGreaterThan(3);
    expect(task.text.length).toBeGreaterThan(20);
    expect(task.hint.length).toBeGreaterThan(10);
    for (const h of task.hints || []) { expect(h.text).toBeTruthy(); if (h.when.formula) expect(() => new RegExp(h.when.formula, 'i')).not.toThrow(); }
    expect(JSON.stringify(task)).not.toMatch(/https?:|www\.|\.com\b/i);
  });
  it('its right formula passes on every result cell, with no error', () => {
    const r = judge(task, task.solution);
    expect(r.ok, JSON.stringify(r.cells)).toBe(true);
    expect(r.cells).toHaveLength(targetCells(task).length);
    const s = sheetWith(task, task.solution);
    for (const c of targetCells(task)) expect(s.kind(c), c).not.toBe('e');
    for (const f of task.needs || []) expect(functionsOf(task.solution)).toContain(f);
  });
  it('a typed answer is never right', () => {
    const s = sheetWith(task, task.solution);
    expect(judge(task, s.text(task.cell)).ok).toBe(false);
    if (task.starter) expect(judge(task, task.starter).ok).toBe(false);
  });
  it('downloads as .xlsx', () => {
    const files = unzip(xlsxBytes(task.sheet, { name: task.title }));
    expect(Object.keys(files)).toContain('xl/worksheets/sheet1.xml');
    expect(files['xl/workbook.xml']).toContain('<sheet name=');
  });
});
