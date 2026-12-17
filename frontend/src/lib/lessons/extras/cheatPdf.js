// nm7 Courses, the Cheat sheet's PDF download (PR L1): one A4 page made in the browser with jsPDF (MIT, already used for
// resumes and QR posters), loaded only when Download PDF is pressed. Key points, Syntax (in a fixed-width font) and
// Common mistakes with their fix, under the course and lesson title. The words shrink a little if a sheet is long, so it
// stays on one page.
const PAGE = { w: 595.28, h: 841.89, m: 48 };

/** The PDF's file name: nm7-cheat-sheet-<lesson id>.pdf */
export const pdfName = (lessonId) => `nm7-cheat-sheet-${String(lessonId || 'lesson').replace(/[^\w-]+/g, '-')}.pdf`;

/** Draws the sheet on `doc` (a jsPDF document) at a scale; returns the height used (pt). */
function draw(doc, { title, course, sheet, words }, k) {
  const W = PAGE.w - PAGE.m * 2;
  let y = PAGE.m;
  const put = (text, { font = 'helvetica', style = 'normal', size = 11, indent = 0, gap = 4, color = [30, 30, 46] } = {}) => {
    doc.setFont(font, style); doc.setFontSize(size * k); doc.setTextColor(...color);
    const lines = doc.splitTextToSize(String(text), W - indent);
    doc.text(lines, PAGE.m + indent, y + size * k);
    y += lines.length * size * k * 1.25 + gap * k;
  };
  put(`nm7 ${words.cheat}: ${course}`, { size: 10, color: [90, 90, 110] });
  put(title, { style: 'bold', size: 18, gap: 10 });
  put(words.key, { style: 'bold', size: 13 });
  for (const p of sheet.keyPoints) put(`- ${p}`, { indent: 8, gap: 3 });
  y += 6 * k;
  put(words.syntax, { style: 'bold', size: 13 });
  for (const s of sheet.syntax) {
    put(s.code, { font: 'courier', size: 10, indent: 8, gap: 1 });
    if (s.note) put(s.note, { size: 10, indent: 8, color: [90, 90, 110] });
  }
  y += 6 * k;
  put(words.mistakes, { style: 'bold', size: 13 });
  for (const m of sheet.mistakes) {
    put(`- ${m.mistake}`, { indent: 8, gap: 1 });
    put(`${words.fix}: ${m.fix}`, { size: 10, indent: 18, color: [21, 128, 61] });
  }
  return y;
}

/** Makes the one-page PDF: a jsPDF document (the caller saves it). `jsPDF` is passed in so tests run it in Node. */
export function cheatSheetDoc(jsPDF, data) {
  for (const k of [1, 0.9, 0.8, 0.7, 0.62]) {
    const doc = new jsPDF({ unit: 'pt', format: 'a4' });
    if (draw(doc, data, k) <= PAGE.h - PAGE.m || k === 0.62) return doc;
  }
  return null; // not reached
}

/** Download PDF: loads jsPDF, makes the page and saves it. */
export async function downloadCheatSheet(data, lessonId) {
  const [{ jsPDF }, { saveBlob }] = await Promise.all([import('jspdf'), import('../../fileDownload')]);
  saveBlob(cheatSheetDoc(jsPDF, data).output('blob'), pdfName(lessonId));
}
