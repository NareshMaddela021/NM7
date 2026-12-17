// nm7 Courses, the Cheat sheet PDF (lib/lessons/extras/cheatPdf.js): made with jsPDF in the browser; here in Node with
// the same library. Every example sheet fits on one A4 page with its title and parts, and a much longer sheet still
// fits on one page (the words shrink). Fake data for the long sheet.
import { jsPDF } from 'jspdf';
import { describe, expect, it } from 'vitest';
import { cheatSheetDoc, pdfName } from './cheatPdf';

const EXTRAS = import.meta.glob('../../../content/courses/*/extras/*.json', { eager: true, import: 'default' });
const WORDS = { cheat: 'Cheat sheet', key: 'Key points', syntax: 'Syntax', mistakes: 'Common mistakes', fix: 'Do this instead' };

describe('the Cheat sheet PDF', () => {
  it.each(Object.values(EXTRAS).filter((x) => x.cheatSheet).map((x) => [x.lesson, x]))('%s: one A4 page with its words', (id, x) => {
    const doc = cheatSheetDoc(jsPDF, { title: id, course: 'SQL, step by step', sheet: x.cheatSheet, words: WORDS });
    expect(doc.getNumberOfPages()).toBe(1);
    const text = doc.output();
    expect(text.startsWith('%PDF-')).toBe(true);
    for (const w of ['Key points', 'Syntax', 'Common mistakes']) expect(text).toContain(w);
  });
  it('a long sheet still fits on one page', () => {
    const line = 'A long line of fake words that goes on and on to fill the page with text for this test only.';
    const sheet = { keyPoints: Array(8).fill(line), syntax: Array(6).fill({ code: 'SELECT a, b\nFROM t\nWHERE a > 1;', note: line }), mistakes: Array(5).fill({ mistake: line, fix: line }) };
    const doc = cheatSheetDoc(jsPDF, { title: 'Long', course: 'Fake', sheet, words: WORDS });
    expect(doc.getNumberOfPages()).toBe(1);
  });
  it('names the file after the lesson', () => {
    expect(pdfName('sql-3-2')).toBe('nm7-cheat-sheet-sql-3-2.pdf');
    expect(pdfName('a b/c')).toBe('nm7-cheat-sheet-a-b-c.pdf');
  });
});
