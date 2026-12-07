// SQL Compare: the row diff follows the judge's rules (order, duplicates, NULLs, 1e-6 tolerance) and never disagrees
// with sameResult.
import { describe, expect, it } from 'vitest';
import { DIFF_CAP, columnsMessage, diffResults, matchRows, orderColumns } from './diff';
import { sameResult } from './sqlcore';

const t = (columns, rows) => ({ columns, rows });
const ab = (rows) => t(['a', 'b'], rows);
/** The diff and the judge agree on every pair. */
const both = (got, exp, ordered = false) => {
  const d = diffResults(got, exp, { ordered });
  expect(d.same).toBe(sameResult(got, exp, ordered));
  return d;
};

describe('diffResults', () => {
  it('reports no differences for the same rows in another order when order does not count', () => {
    const d = both(ab([[1, 'x'], [2, 'y']]), ab([[2, 'y'], [1, 'x']]));
    expect(d.kind).toBe('same');
    expect(d.items).toEqual([]);
    expect(d.gotMarks).toEqual(['', '']);
  });

  it('on an ordered problem, the same rows in another order are a wrong order, with the ORDER BY when known', () => {
    const d = diffResults(ab([[1, 'x'], [2, 'y']]), ab([[2, 'y'], [1, 'x']]), { ordered: true, orderBy: 'a DESC' });
    expect(d.same).toBe(false);
    expect(d.kind).toBe('order');
    expect(d.message).toBe('Same rows, wrong order. This question needs ORDER BY a DESC.');
    expect(d.at).toBe(0);
    expect(d.items).toEqual([]);
    expect(diffResults(ab([[1, 'x'], [2, 'y']]), ab([[2, 'y'], [1, 'x']]), { ordered: true }).message).toBe('Same rows, wrong order. This question needs the rows in a set order: check your ORDER BY.');
  });

  it('on an ordered problem with different rows, does the multiset diff', () => {
    const d = both(ab([[1, 'x'], [3, 'z']]), ab([[2, 'y'], [1, 'x']]), true);
    expect(d.kind).toBe('rows');
    expect(d.items).toEqual([{ type: 'missing', row: [2, 'y'], index: 0 }, { type: 'extra', row: [3, 'z'], index: 1 }]);
    expect(d.gotMarks).toEqual(['', 'extra']);
    expect(d.expMarks).toEqual(['missing', '']);
  });

  it('counts duplicates: a row returned twice once too often is one extra row', () => {
    const d = both(ab([[1, 'x'], [1, 'x'], [2, 'y']]), ab([[1, 'x'], [2, 'y']]));
    expect(d.kind).toBe('rows');
    expect(d.items).toEqual([{ type: 'extra', row: [1, 'x'], index: 1 }]);
    expect(d.message).toBe('You returned 3 rows; 2 are expected. 1 row is extra.');
    const missing = both(ab([[1, 'x']]), ab([[1, 'x'], [1, 'x']]));
    expect(missing.items).toEqual([{ type: 'missing', row: [1, 'x'], index: 1 }]);
    expect(missing.message).toBe('You returned 1 row; 2 are expected. 1 expected row is missing.');
  });

  it('matches NULL with NULL, and NULL never with a value', () => {
    expect(both(ab([[null, 'x']]), ab([[null, 'x']])).kind).toBe('same');
    const d = both(ab([[0, 'x']]), ab([[null, 'x']]));
    expect(d.kind).toBe('rows');
    expect(d.notes).toEqual([]);
  });

  it("explains NULL against an empty string ''", () => {
    const d = both(ab([[1, '']]), ab([[1, null]]));
    expect(d.kind).toBe('rows');
    expect(d.notes.join(' ')).toContain('NULL where the other has an empty string');
    expect(both(ab([[1, null]]), ab([[1, '']])).notes.join(' ')).toContain("empty string ('')");
  });

  it('uses the judge tolerance: within 1e-6 (relative, at least 1e-6) is the same, beyond is a near miss', () => {
    expect(both(ab([[1.0000005, 'x']]), ab([[1, 'x']])).kind).toBe('same');
    expect(both(ab([[1 + 1e-6, 'x']]), ab([[1, 'x']])).kind).toBe('same');
    expect(both(ab([[2200000.5, 'x']]), ab([[2200000, 'x']])).kind).toBe('same');
    expect(both(ab([['3.0', 'x']]), ab([[3, 'x']])).kind).toBe('same');
    const d = both(ab([[1.000003, 'x']]), ab([[1, 'x']]));
    expect(d.kind).toBe('rows');
    const near = both(ab([[12.35, 'x']]), ab([[12.3456, 'x']]));
    expect(near.notes).toContain('Values differ: 12.35 (yours) vs 12.3456 (expected), check ROUND.');
    expect(both(ab([[500, 'x']]), ab([[12, 'x']])).notes).toEqual([]);
  });

  it('a column-count mismatch says how many columns and which ones are expected', () => {
    const d = both(t(['a', 'b', 'c', 'd', 'e', 'f', 'g'], [[1, 2, 3, 4, 5, 6, 7]]), t(['name', 'city'], [['A', 'B']]));
    expect(d.kind).toBe('columns');
    expect(d.message).toBe('You returned 7 columns; 2 are expected (name, city).');
    expect(columnsMessage(1, ['x'])).toBe('You returned 1 column; 1 is expected (x).');
  });

  it(`lists at most ${DIFF_CAP} differences and counts the rest`, () => {
    const got = t(['n'], Array.from({ length: 80 }, (_, k) => [k]));
    const exp = t(['n'], Array.from({ length: 80 }, (_, k) => [k + 1000]));
    const d = both(got, exp);
    expect(d.total).toBe(160);
    expect(d.items).toHaveLength(DIFF_CAP);
    expect(d.more).toBe(110);
    expect(both(t(['n'], [[1]]), t(['n'], [[2]])).more).toBe(0);
  });

  it('reports errors instead of differences', () => {
    expect(diffResults({ error: 'Line 1: boom' }, ab([])).kind).toBe('error');
    expect(diffResults(ab([]), { error: 'x' }).message).toContain('The model answer failed here');
    expect(both(ab([]), ab([])).kind).toBe('same');
  });
});

describe('matchRows', () => {
  it('pairs rows as multisets with the tolerance', () => {
    expect(matchRows([[1.0000001], [2], [2]], [[2], [1], [3]])).toEqual({ missing: [2], extra: [2] });
  });
});

describe('orderColumns', () => {
  it("reads the outer query's ORDER BY", () => {
    expect(orderColumns('SELECT name, age\nFROM patients\nORDER BY age DESC, patient_id;\n')).toBe('age DESC, patient_id');
    expect(orderColumns('SELECT * FROM t ORDER BY a LIMIT 3')).toBe('a');
    expect(orderColumns('SELECT ROW_NUMBER() OVER (ORDER BY a) FROM t')).toBe('');
    expect(orderColumns('SELECT * FROM (SELECT * FROM t ORDER BY a) x')).toBe('');
    expect(orderColumns('SELECT a FROM t')).toBe('');
  });
});
