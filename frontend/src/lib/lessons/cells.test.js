import { describe, expect, it } from 'vitest';
import { cellText, realColumns } from './engine';

describe('the course number rule', () => {
  it('finds REAL columns by name or by a value with decimals', () => {
    expect(realColumns(['name', 'cgpa', 's.cgpa', 'year', 'avg'], [['A', 9, 9, 2, 7.5], ['B', 8.5, 8.5, 3, 8]])).toEqual([false, true, true, false, true]);
    expect(realColumns(['rating', 'n'], [])).toEqual([true, false]);
  });
  it('writes 9.0 in a REAL column, the rest as it is, NULL for no value', () => {
    expect(cellText(9, true)).toBe('9.0');
    expect(cellText(9.4, true)).toBe('9.4');
    expect(cellText(9, false)).toBe('9');
    expect(cellText(null, true)).toBe('NULL');
    expect(cellText(undefined)).toBe('NULL');
    expect(cellText('CSE', true)).toBe('CSE');
  });
});
