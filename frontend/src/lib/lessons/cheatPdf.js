// nm7 Courses, Download all cheat sheets (PR L2, the course page): one PDF per chapter with the cheat sheet of every
// lesson in it that has one (key points, syntax lines with their notes, Common mistakes and their fixes), made in this
// browser from the same lesson extras the lesson page shows (lib/lessons/extras, content/courses/EXTRAS.md). This file
// and the PDF writer (jspdf) load only when Download is pressed; the course page never carries them.
import { jsPDF as JsPDF } from 'jspdf';
import { loadExtras } from './extras';
import { chapterSheets } from './overview';

const W = 595; const H = 842; const M = 48; const TEXT_W = W - 2 * M;

// The PDF's built-in fonts read Latin-1 only: typographic quotes and dashes become plain ones; anything else is dropped.
const PLAIN = { '‘': "'", '’': "'", '“': '"', '”': '"', '–': '-', '—': '-', '…': '...', ' ': ' ', '≤': '<=', '≥': '>=', '≠': '!=' };
export const latin1 = (s) => String(s ?? '').replace(/[^\n\x20-\x7e\xa0-\xff]/g, (c) => PLAIN[c] ?? '');

export const pdfName = (course, ch) => `nm7-${course.id}-chapter-${ch.n}-cheat-sheets.pdf`;

/** Writes the chapter's PDF. `sheets`: [{ lesson, cheatSheet }]. -> the jsPDF document. */
export function writeChapterPdf(course, ch, sheets) {
  const doc = new JsPDF({ unit: 'pt', format: 'a4' });
  let y = M;
  const room = (h) => { if (y + h > H - M) { doc.addPage(); y = M; } };
  const lines = (text, { size = 10.5, font = 'helvetica', style = 'normal', indent = 0, gap = 4, color = [30, 30, 30] } = {}) => {
    doc.setFont(font, style); doc.setFontSize(size); doc.setTextColor(...color);
    const lh = size * 1.35;
    for (const part of String(text).split('\n')) {
      for (const l of doc.splitTextToSize(latin1(part) || ' ', TEXT_W - indent)) { room(lh); doc.text(l, M + indent, y + size); y += lh; }
    }
    y += gap;
  };
  lines(`${course.title}`, { size: 11, color: [110, 110, 110], gap: 2 });
  lines(`Chapter ${ch.n}: ${ch.title}`, { size: 20, style: 'bold', gap: 2 });
  lines(`Cheat sheets for ${sheets.length} ${sheets.length === 1 ? 'lesson' : 'lessons'}`, { size: 11, color: [110, 110, 110], gap: 14 });
  for (const { lesson, cheatSheet: cs } of sheets) {
    room(60);
    doc.setDrawColor(210, 210, 210); doc.line(M, y, W - M, y); y += 10;
    lines(`${ch.n}.${lesson.n} ${lesson.title}`, { size: 14, style: 'bold', gap: 6 });
    lines('Key points', { size: 11, style: 'bold', gap: 2 });
    for (const k of cs.keyPoints || []) lines(`- ${k}`, { indent: 8, gap: 2 });
    y += 4;
    lines('Syntax', { size: 11, style: 'bold', gap: 2 });
    for (const s of cs.syntax || []) {
      lines(s.code, { font: 'courier', size: 9.5, indent: 8, gap: 1 });
      if (s.note) lines(s.note, { indent: 8, size: 9.5, color: [90, 90, 90], gap: 4 });
    }
    y += 2;
    lines('Common mistakes', { size: 11, style: 'bold', gap: 2 });
    for (const m of cs.mistakes || []) {
      lines(`- ${m.mistake}`, { indent: 8, gap: 1 });
      lines(`Instead: ${m.fix}`, { indent: 18, color: [70, 70, 70], gap: 3 });
    }
    y += 10;
  }
  const pages = doc.getNumberOfPages();
  for (let p = 1; p <= pages; p += 1) {
    doc.setPage(p); doc.setFont('helvetica', 'normal'); doc.setFontSize(8.5); doc.setTextColor(130, 130, 130);
    doc.text(`nm7 Courses: ${latin1(course.title)}, chapter ${ch.n}. Page ${p} of ${pages}`, M, H - 24);
  }
  return doc;
}

/** The chapter's cheat sheets as a PDF: { blob, file, count } (count 0: nothing to download, no blob). */
export async function chapterCheatSheets(course, ch, { load = loadExtras } = {}) {
  const lessons = chapterSheets(course, ch);
  const got = await Promise.all(lessons.map((l) => load(course.id, l.id)));
  const sheets = lessons.map((lesson, k) => ({ lesson, cheatSheet: got[k]?.cheatSheet })).filter((s) => s.cheatSheet);
  if (!sheets.length) return { blob: null, file: pdfName(course, ch), count: 0 };
  return { blob: writeChapterPdf(course, ch, sheets).output('blob'), file: pdfName(course, ch), count: sheets.length };
}

/** Saves a blob as a file in the browser. */
export function saveFile(blob, file) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = file; a.rel = 'noopener';
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
}
