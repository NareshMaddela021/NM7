// nm7 Courses engine: states, frames and the checks list, on a tiny made-up lesson.
import { describe, expect, it } from 'vitest';
import { ACTIONS, apply, applyAll, buildStates, checksOf, expand, framesOf, initialState, setupSql, shownResult, sqlValue, uncheckedResults, visibleRows } from './engine';

const LESSON = {
  id: 't', scene: 'tables',
  tables: [
    { name: 'a', columns: [['id', 'INTEGER'], ['name', 'TEXT']], rows: [[1, 'Asha'], [2, "D'Souza"]] },
    { name: 'b', columns: [['id', 'INTEGER'], ['a_id', 'INTEGER']], rows: [[10, 1], [11, 1], [12, null]] },
  ],
  steps: [
    { label: 'concept', title: 'one', text: 'x', actions: [{ type: 'show', table: 'a' }, { type: 'show', table: 'b' }] },
    { label: 'result', title: 'two', text: 'x', actions: [{ type: 'result', columns: ['name'] }, { type: 'emit', rows: [['Asha']], from: ['a', 0] }], sql: 'SELECT name FROM a WHERE id = 1' },
    { label: 'guess', title: 'three', text: 'x', actions: [{ type: 'mark', table: 'a', rows: [1] }], guess: { question: 'q', options: ['1', '2'], answer: 0, right: 'r', wrong: 'w', verify: 'SELECT 1' },
      reveal: [{ type: 'emit', rows: [["D'Souza"]], from: ['a', 1], miss: true }] },
  ],
};
LESSON.steps[2].sql = 'SELECT name FROM a';

describe('the sample tables as SQL', () => {
  it('writes literals and the setup', () => {
    expect(sqlValue(null)).toBe('NULL');
    expect(sqlValue(true)).toBe('1');
    expect(sqlValue(2.5)).toBe('2.5');
    expect(sqlValue("D'Souza")).toBe("'D''Souza'");
    expect(setupSql(LESSON)).toBe("CREATE TABLE a (id INTEGER, name TEXT);\nINSERT INTO a VALUES\n(1, 'Asha'),\n(2, 'D''Souza');\nCREATE TABLE b (id INTEGER, a_id INTEGER);\nINSERT INTO b VALUES\n(10, 1),\n(11, 1),\n(12, NULL);");
  });
});

describe('actions', () => {
  const s0 = initialState(LESSON);
  it('show: the table appears and its rows load in', () => {
    const [f] = expand(s0, { type: 'show', table: 'a' });
    expect(f.s.tables.a.shown).toBe(true);
    expect(f.s.order).toEqual(['a']);
    expect(f.fx).toEqual({ 'a:0': 'enter', 'a:1': 'enter' });
    expect(s0.tables.a.shown).toBe(false); // never changes the state it was given
  });
  it('type: types only the new part, after erasing what differs', () => {
    const s1 = apply(s0, { type: 'type', sql: 'SELECT a\nFROM t' });
    const f = expand(s1, { type: 'type', sql: 'SELECT a\nFROM t\nWHERE x' });
    expect(f[0].s.query.text.startsWith('SELECT a\nFROM t')).toBe(true);
    expect(f.every((x) => x.s.query.text.length > 'SELECT a\nFROM t'.length)).toBe(true);
    expect(f[f.length - 1].s.query.text).toBe('SELECT a\nFROM t\nWHERE x');
    const g = expand(s1, { type: 'type', sql: 'SELECT b' });
    expect(g.some((x) => x.s.query.text === 'SELECT ')).toBe(true); // erased back to the common part
    expect(g[g.length - 1].s.query.text).toBe('SELECT b');
    expect(apply(s0, { type: 'type', target: 'server', sql: 'x' }).server).toBe('x');
  });
  it('highlight: clauses one by one, ending on the last', () => {
    const s1 = apply(s0, { type: 'type', sql: 'SELECT a\nFROM t\nWHERE x' });
    const f = expand(s1, { type: 'highlight', lines: [0, 2] });
    expect(f.map((x) => x.s.query.hl)).toEqual([0, 2]);
    expect(f[1].fx).toEqual({ 'q:2': 'hl' });
    expect(() => expand(s1, { type: 'highlight', line: 3 })).toThrow(/no query line 3/);
  });
  it('scan: a moving highlight over the right rows, matches green with a line', () => {
    const s1 = applyAll(s0, [{ type: 'show', table: 'a' }, { type: 'show', table: 'b' }]);
    const f = expand(s1, { type: 'scan', table: 'a', row: 0, against: 'b', matches: [0, 1] });
    expect(f).toHaveLength(4); // start, then one frame per right row
    expect(f[0].s.tables.a.rows[0].st).toBe('scan');
    expect(f[3].fx).toEqual({ 'b:2': 'scanning' });
    const end = f[3].s;
    expect(end.tables.b.rows.map((r) => r.st)).toEqual(['match', 'match', '']);
    expect(end.links).toEqual([{ from: 'a:0', to: 'b:0' }, { from: 'a:0', to: 'b:1' }]);
    const none = expand(s1, { type: 'scan', table: 'a', row: 1, against: 'b', matches: [] });
    expect(none[none.length - 1].fx).toEqual({ 'a:1': 'shake' });
    expect(none[none.length - 1].s.tables.a.rows[1].st).toBe('miss');
  });
  it('emit: a row flies in from its source and lands; a miss shakes first and keeps its NULLs', () => {
    const s1 = applyAll(s0, [{ type: 'show', table: 'a' }, { type: 'result', columns: ['name', 'b'] }]);
    const f = expand(s1, { type: 'emit', rows: [['Asha', null]], from: ['a', 0], miss: true });
    expect(f.map((x) => Object.values(x.fx)[0])).toEqual(['shake', 'land']);
    const row = f[1].s.result.rows[0];
    expect(row).toMatchObject({ cells: ['Asha', null], st: 'miss', from: 'a:0' });
    expect(f[1].fx.count).toBe('bump');
    expect(() => expand(s1, { type: 'emit', rows: [['x']] })).toThrow(/wrong number of cells/);
  });
  it('filter: crossed out, then slides away and is gone from the result', () => {
    const s1 = apply(s0, { type: 'result', columns: ['n'], rows: [[1], [2], [3]] });
    const f = expand(s1, { type: 'filter', rows: [0, 2] });
    expect(f.map((x) => Object.values(x.fx)[0])).toEqual(['cross', 'leave']);
    expect(f[0].s.result.rows.map((r) => r.st)).toEqual(['out', '', 'out']);
    expect(visibleRows(f[1].s.result).map((r) => r.cells)).toEqual([[2]]);
    expect(shownResult(f[1].s)).toEqual({ columns: ['n'], rows: [[2]] });
  });
  it('group: rows drop into buckets one by one', () => {
    const f = expand(apply(s0, { type: 'show', table: 'b' }), { type: 'group', table: 'b', by: 'a_id' });
    expect(f).toHaveLength(3);
    expect(f[2].s.buckets.groups.map((g) => [g.key, g.rows.length])).toEqual([[1, 2], [null, 1]]);
    expect(f[0].fx).toEqual({ 'b:b:0': 'drop' });
  });
  it('rank: numbers appear one by one in a new column', () => {
    const s1 = apply(s0, { type: 'result', columns: ['n'], rows: [[5], [5], [3]] });
    const f = expand(s1, { type: 'rank', column: 'rnk', values: [1, 1, 3] });
    expect(f).toHaveLength(3);
    expect(f[0].s.result.rows.map((r) => r.cells)).toEqual([[5, 1], [5, null], [3, null]]);
    expect(shownResult(f[2].s).rows).toEqual([[5, 1], [5, 1], [3, 3]]);
  });
  it('set, pill and screen: the architecture scene', () => {
    const s1 = apply(s0, { type: 'set', table: 'a', row: 0, col: 'name', value: 'Asha K' });
    expect(s1.tables.a.rows[0].cells).toEqual([1, 'Asha K']);
    const p = apply(s1, { type: 'pill', text: 'SQL query', from: 'server', to: 'db' });
    expect(p.arch.pill).toMatchObject({ text: 'SQL query', from: 'server', at: 'db', n: 1 });
    expect(apply(p, { type: 'pill', text: 'rows', from: 'db', to: 'server' }).arch.pill.n).toBe(2);
    expect(() => apply(s1, { type: 'pill', text: 'x', from: 'app', to: 'app' })).toThrow();
    expect(apply(s1, { type: 'screen', as: 'skeleton' }).arch.screen).toBe('skeleton');
  });
  it('check and unknown actions', () => {
    expect(expand(s0, { type: 'check', sql: 'SELECT 1' })).toEqual([]);
    expect(() => expand(s0, { type: 'fly' })).toThrow(/unknown action "fly"/);
    expect(() => expand(s0, { type: 'show', table: 'zz' })).toThrow(/no table "zz"/);
    expect(ACTIONS).toContain('scan');
  });
});

describe('steps', () => {
  it('each step starts from the end of the one before; a Guess reveal comes after its actions', () => {
    const st = buildStates(LESSON);
    expect(st[1].before).toBe(st[0].end);
    expect(shownResult(st[1].end).rows).toEqual([['Asha']]);
    expect(shownResult(st[2].pre).rows).toEqual([['Asha']]);
    expect(shownResult(st[2].end).rows).toEqual([['Asha'], ["D'Souza"]]);
  });
  it('frames of a step end on its end state (reduced motion jumps straight there)', () => {
    const st = buildStates(LESSON);
    const f = framesOf(st[1].before, LESSON.steps[1].actions);
    expect(f[f.length - 1].s).toEqual(st[1].pre);
    expect(f.every((x) => x.ms > 0)).toBe(true);
  });
  it('lists the checks in order, and finds a result change with no check', () => {
    const kinds = checksOf(LESSON).map((e) => `${e.step}:${e.kind}`);
    expect(kinds).toEqual(['0:table', '0:table', '1:check', '1:table', '1:table', '2:guess', '2:check', '2:table', '2:table']);
    expect(uncheckedResults(LESSON)).toEqual([]);
    const bad = { ...LESSON, steps: LESSON.steps.map((s, k) => (k === 2 ? { ...s, sql: undefined } : s)) };
    expect(uncheckedResults(bad)).toEqual([2]);
  });
});
