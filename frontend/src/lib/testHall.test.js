// College test hall helpers (PR T): the level mix and live totals (the same numbers as the server), what the bank
// can't fill, the form body, the countdown, and the Excel file: numbers stay numbers, text never runs as a formula.
import { describe, expect, it } from 'vitest';
import { clock, emptyForm, formBody, levelMix, msLeft, safeCell, sheetFiles, shortOf, timeUsed, totals } from './testHall';
import { unzip, zip } from './excel/xlsx';

const CATALOG = [
  { key: 'quant', name: 'Quantitative aptitude', marks: 1, minutesEach: 1, max: 50, bank: { easy: 30, medium: 30, hard: 3 } },
  { key: 'coding', name: 'Coding', marks: 10, minutesEach: 20, max: 4, bank: { easy: 6, medium: 4, hard: 0 } },
  { key: 'di', name: 'Data interpretation', marks: 1, minutesEach: 1.5, max: 40, bank: { easy: 20, medium: 20, hard: 20 } },
];

describe('set up', () => {
  it('level mix: Mixed is 40 / 40 / 20, a single level takes them all', () => {
    expect(levelMix(10, 'mixed')).toEqual({ easy: 4, medium: 4, hard: 2 });
    expect(levelMix(1, 'mixed')).toEqual({ easy: 1 });
    expect(levelMix(5, 'hard')).toEqual({ hard: 5 });
  });

  it('live totals follow adding and removing sections', () => {
    const secs = [{ key: 'quant', count: 10, level: 'mixed' }, { key: 'coding', count: 2, level: 'easy' }];
    expect(totals(secs, CATALOG)).toEqual({ sections: 2, questions: 12, minutes: 50, marks: 30 });
    expect(totals([...secs, { key: 'di', count: 5, level: 'easy' }], CATALOG)).toEqual({ sections: 3, questions: 17, minutes: 58, marks: 35 });
    expect(totals(secs.slice(1), CATALOG)).toEqual({ sections: 1, questions: 2, minutes: 40, marks: 20 });
  });

  it('says which level the bank cannot fill', () => {
    expect(shortOf({ key: 'quant', count: 20, level: 'mixed' }, CATALOG)).toEqual({ level: 'hard', have: 3 });
    expect(shortOf({ key: 'quant', count: 10, level: 'mixed' }, CATALOG)).toBeNull();
    expect(shortOf({ key: 'coding', count: 1, level: 'hard' }, CATALOG)).toEqual({ level: 'hard', have: 0 });
  });

  it('the body the server takes', () => {
    const b = formBody({ ...emptyForm(), name: '  Mid-term  ', batch: '2026', minutes: '75', cutoff: '40' });
    expect(b.name).toBe('Mid-term');
    expect(b.batch).toBe(2026);
    expect(b.minutes).toBe(75);
    expect(b.sections[0]).toEqual({ key: 'quant', count: 10, level: 'mixed' });
    expect(formBody({ ...emptyForm(), name: 'x' }).batch).toBeNull();
  });
});

describe('the clock', () => {
  it('counts down by the server clock', () => {
    expect(clock(61000)).toBe('01:01');
    expect(clock(3723000)).toBe('1:02:03');
    expect(clock(-5)).toBe('00:00');
    expect(msLeft(10000, 4000, 1000, 3000)).toBe(4000);
    expect(timeUsed(45)).toBe('45 s');
    expect(timeUsed(900)).toBe('15 min');
    expect(timeUsed(3900)).toBe('1 h 5 min');
    expect(timeUsed(null)).toBe('');
  });
});

describe('the Excel file', () => {
  it('escapes cells that would run as formulas', () => {
    expect(safeCell('=SUM(A1:A9)')).toBe("'=SUM(A1:A9)");
    expect(safeCell('+91')).toBe("'+91");
    expect(safeCell('-1')).toBe("'-1");
    expect(safeCell('@cmd')).toBe("'@cmd");
    expect(safeCell("'=already")).toBe("'=already");
    expect(safeCell('Asha Rao')).toBe('Asha Rao');
    expect(safeCell(42)).toBe(42);
  });

  it('writes text as plain text (never a formula) and numbers as numbers', () => {
    const files = sheetFiles(['Rank', 'Name', 'Score'], [[1, '=HYPERLINK("http://x")', 18], [2, 'Ravi <K> & co', 12]]);
    const sheet = files['xl/worksheets/sheet1.xml'];
    expect(sheet).not.toContain('<f>');
    expect(sheet).toContain('<t xml:space="preserve">\'=HYPERLINK(&quot;http://x&quot;)</t>');
    expect(sheet).toContain('<c r="C2"><v>18</v></c>');
    expect(sheet).toContain('Ravi &lt;K&gt; &amp; co');
    expect(sheet).toContain('<c r="A1" s="1" t="inlineStr">');
    const back = unzip(zip(files));
    expect(Object.keys(back)).toContain('xl/workbook.xml');
    expect(back['xl/worksheets/sheet1.xml']).toBe(sheet);
  });
});
