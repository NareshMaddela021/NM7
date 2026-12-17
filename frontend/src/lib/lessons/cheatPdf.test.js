// nm7 Courses, Download all cheat sheets (PR L2, lib/lessons/cheatPdf.js): one PDF per chapter with every cheat sheet
// of that chapter (key points, syntax, Common mistakes), made from the lesson extras (fake ones here); a chapter with
// none gives no file; typographic characters the PDF fonts cannot draw become plain ones.
import { describe, expect, it, vi } from 'vitest';
import { courseById } from './index';
import { chapterCheatSheets, latin1, pdfName, writeChapterPdf } from './cheatPdf';

const sql = courseById('sql');
const ch1 = sql.chapters[0];
const sheet = (k) => ({
  keyPoints: [`Fake key point ${k}`, 'A second point'],
  syntax: [{ code: `SELECT name\nFROM fake_${k};`, note: 'Picks one column.' }],
  mistakes: [{ mistake: `Fake mistake ${k}`, fix: 'Do it the right way.' }],
});

describe('a chapter PDF', () => {
  it('holds the chapter title and every lesson cheat sheet in it', () => {
    const lessons = ch1.lessons.slice(0, 2);
    const doc = writeChapterPdf(sql, ch1, lessons.map((lesson, k) => ({ lesson, cheatSheet: sheet(k) })));
    const text = doc.output();
    expect(text.startsWith('%PDF')).toBe(true);
    expect(text).toContain(`Chapter ${ch1.n}: ${ch1.title}`);
    for (const [k, l] of lessons.entries()) {
      expect(text).toContain(`${ch1.n}.${l.n} ${l.title}`);
      expect(text).toContain(`Fake key point ${k}`);
      expect(text).toContain(`FROM fake_${k};`);
      expect(text).toContain(`Fake mistake ${k}`);
    }
    expect(text).toContain('Common mistakes');
    expect(text).toContain('Page 1 of');
  });
  it('a long chapter goes on to more pages', () => {
    const many = Array.from({ length: 12 }, (_, k) => ({ lesson: { ...ch1.lessons[0], n: k + 1 }, cheatSheet: sheet(k) }));
    expect(writeChapterPdf(sql, ch1, many).getNumberOfPages()).toBeGreaterThan(1);
  });
  it('one file per chapter, named by course and chapter', () => {
    expect(pdfName(sql, sql.chapters[0])).toBe('nm7-sql-chapter-1-cheat-sheets.pdf');
    expect(pdfName(sql, sql.chapters[2])).toBe('nm7-sql-chapter-3-cheat-sheets.pdf');
  });
  it('quotes and dashes become plain; other symbols are dropped', () => {
    expect(latin1('It’s “fine” — x ≤ 3')).toBe('It\'s "fine" - x <= 3');
    expect(latin1('a\u{1F600}b')).toBe('ab');
  });
});

describe('chapterCheatSheets', () => {
  it('loads the extras of the chapter lessons that have a cheat sheet and makes one PDF', async () => {
    const load = vi.fn(async (course, id) => ({ cheatSheet: sheet(id) }));
    const r = await chapterCheatSheets(sql, ch1, { load });
    expect(load).toHaveBeenCalledWith('sql', 'sql-1-1');
    expect(load.mock.calls.every(([c]) => c === 'sql')).toBe(true);
    expect(r.count).toBe(load.mock.calls.length);
    expect(r.file).toBe('nm7-sql-chapter-1-cheat-sheets.pdf');
    expect(r.blob.type).toBe('application/pdf');
    expect(r.blob.size).toBeGreaterThan(500);
  });
  it('a chapter without cheat sheets gives no file', async () => {
    const r = await chapterCheatSheets(sql, sql.chapters[1], { load: async () => null });
    expect(r).toEqual({ blob: null, file: 'nm7-sql-chapter-2-cheat-sheets.pdf', count: 0 });
  });
});
