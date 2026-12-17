// nm7 Courses, PR L6-SQL: a topic intro as a PDF, made in the browser from the same words (Download as PDF on the
// topic intro page). Its own chunk with jsPDF, loaded only on the click. The picture's tables, the SQL and the result
// are drawn as small text tables (the lines between rows stay on the page). Built-in PDF fonts: plain ASCII only, so
// characters they lack are swapped for plain ones.

/** The PDF's blocks in order (pure, for the tests): [{ kind: 'title' | 'h' | 'p' | 'li' | 'code' | 'table', ... }]. */
export function topicBlocks({ intro, course, chapter }) {
  const out = [];
  out.push({ kind: 'title', text: `${course.title}: chapter ${chapter.n}, ${intro.name}` });
  out.push({ kind: 'h', text: 'What is it?' }, { kind: 'p', text: intro.what });
  out.push({ kind: 'h', text: 'Why do we need it?' }, ...intro.why.map((w) => ({ kind: 'li', text: w })));
  out.push({ kind: 'h', text: 'A real-life example' }, { kind: 'p', text: intro.example });
  out.push({ kind: 'h', text: 'See it' });
  const pic = intro.picture;
  for (const name of pic.show || pic.tables.map((x) => x.name)) {
    const tb = pic.tables.find((x) => x.name === name);
    if (tb) out.push({ kind: 'table', name: tb.name, columns: tb.columns.map((c) => c[0]), rows: tb.rows });
  }
  if (pic.sql) out.push({ kind: 'code', text: pic.sql });
  if (pic.result) out.push({ kind: 'table', name: 'result', columns: pic.result.columns, rows: pic.result.rows });
  if (pic.caption) out.push({ kind: 'p', text: pic.caption });
  out.push({ kind: 'h', text: 'The types' }, ...intro.types.map((x) => ({ kind: 'li', text: `${x.name}: ${x.line}` })));
  out.push({ kind: 'h', text: 'Key words' }, ...intro.keywords.map((w) => ({ kind: 'li', text: `${w.word}: ${w.meaning}` })));
  out.push({ kind: 'h', text: 'In this chapter' }, ...chapter.lessons.map((l) => ({ kind: 'li', text: `${chapter.n}.${l.n} ${l.title}` })));
  out.push({ kind: 'li', text: 'Grand assignment: one bigger task at the end of the chapter, checked automatically.' });
  return out;
}

const plain = (s) => String(s ?? 'NULL').replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/[–—]/g, '-').replace(/₹/g, 'Rs.')
  .replace(/[^\x20-\x7e\n]/g, '');

/** Draws the blocks on an A4 jsPDF document; returns the number of pages. */
export function drawTopic(doc, blocks) {
  const L = 48;
  const W = 595 - 2 * L;
  const BOTTOM = 800;
  let y = 64;
  const room = (h) => { if (y + h > BOTTOM) { doc.addPage(); y = 56; } };
  const lines = (text, size, font = 'helvetica', style = 'normal') => {
    doc.setFont(font, style); doc.setFontSize(size);
    return doc.splitTextToSize(plain(text), W);
  };
  for (const b of blocks) {
    if (b.kind === 'title') {
      const ls = lines(b.text, 18, 'helvetica', 'bold');
      room(ls.length * 22); doc.text(ls, L, y); y += ls.length * 22 + 6;
    } else if (b.kind === 'h') {
      room(34); y += 10; doc.setFont('helvetica', 'bold'); doc.setFontSize(13); doc.text(plain(b.text), L, y); y += 18;
    } else if (b.kind === 'p' || b.kind === 'li') {
      const ls = lines(b.kind === 'li' ? `- ${b.text}` : b.text, 10.5);
      room(ls.length * 14); doc.text(ls, L, y); y += ls.length * 14 + 4;
    } else if (b.kind === 'code') {
      const ls = lines(b.text, 9.5, 'courier');
      room(ls.length * 12 + 10); doc.setFillColor(242, 240, 250); doc.rect(L - 6, y - 11, W + 12, ls.length * 12 + 8, 'F');
      doc.setTextColor(30); doc.text(ls, L, y); y += ls.length * 12 + 8;
    } else if (b.kind === 'table') {
      const cw = Math.min(110, W / Math.max(1, b.columns.length));
      room((b.rows.length + 2) * 13 + 6);
      doc.setFont('helvetica', 'bold'); doc.setFontSize(9.5); doc.text(plain(b.name), L, y); y += 13;
      b.columns.forEach((c, k) => doc.text(plain(c).slice(0, 18), L + k * cw, y)); y += 3;
      doc.setDrawColor(200); doc.line(L, y, L + cw * b.columns.length, y); y += 10;
      doc.setFont('courier', 'normal');
      for (const r of b.rows) { r.forEach((v, k) => doc.text(plain(v).slice(0, 18), L + k * cw, y)); y += 12; }
      y += 6;
    }
  }
  doc.setFont('helvetica', 'normal'); doc.setFontSize(8); doc.setTextColor(120);
  const pages = doc.getNumberOfPages();
  for (let p = 1; p <= pages; p += 1) { doc.setPage(p); doc.text(`nm7 Courses  ${p} / ${pages}`, L, 828); }
  return pages;
}

/** The file name: nm7-<course>-chapter-<n>-topic-intro.pdf */
export const topicFileName = (course, chapter) => `nm7-${course.id}-chapter-${chapter.n}-topic-intro.pdf`;

function save(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

export async function downloadTopicPdf({ intro, course, chapter }) {
  const { jsPDF } = await import('jspdf');
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });
  drawTopic(doc, topicBlocks({ intro, course, chapter }));
  save(doc.output('blob'), topicFileName(course, chapter));
}
