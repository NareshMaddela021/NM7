// College test hall (PR T): small pure helpers for the staff pages and the student's test page. The server
// (backend/app/college/testhall.py) decides everything that counts: who may act, the papers, the timer and the marks;
// these only arrange what it sends.

/** How many easy / medium / hard questions a section has (Mixed: 40 / 40 / 20, as on the server). */
export function levelMix(count, level) {
  const n = Math.max(0, Number(count) || 0);
  if (level !== 'mixed') return { [level]: n };
  const hard = Math.floor(n * 0.2 + 0.5);
  const easy = Math.ceil((n - hard) / 2);
  const out = { easy, medium: n - hard - easy, hard };
  return Object.fromEntries(Object.entries(out).filter(([, v]) => v));
}

/** The live totals: sections, questions, suggested minutes and the maximum marks (catalog from the server). */
export function totals(sections, catalog) {
  const by = Object.fromEntries((catalog || []).map((c) => [c.key, c]));
  let questions = 0; let minutes = 0; let marks = 0; let n = 0;
  for (const s of sections) {
    const c = by[s.key];
    if (!c) continue;
    const count = Math.max(0, Number(s.count) || 0);
    n += 1;
    questions += count;
    minutes += Math.ceil(count * c.minutesEach);
    marks += count * c.marks;
  }
  return { sections: n, questions, minutes, marks };
}

/** Which level of a section the bank can't fill (null when it can). */
export function shortOf(section, catalog) {
  const c = (catalog || []).find((x) => x.key === section.key);
  if (!c) return null;
  const mix = levelMix(section.count, section.level);
  const lv = Object.keys(mix).find((k) => (c.bank?.[k] || 0) < mix[k]);
  return lv ? { level: lv, have: c.bank?.[lv] || 0 } : null;
}

export const istToday = (days = 0) => new Date(Date.now() + days * 86400000 + 5.5 * 3600000).toISOString().slice(0, 10);

export const emptyForm = () => ({
  name: '', groupIds: [], batch: '', dept: '', day: istToday(1), openTime: '10:00', closeTime: '13:00', minutes: 60,
  sections: [{ key: 'quant', count: 10, level: 'mixed' }, { key: 'logical', count: 10, level: 'mixed' }],
  tabLimit: 3, shuffle: true, blockCopy: true, showScore: false, cutoff: 60,
});

export const formFrom = (t) => ({
  name: t.name, groupIds: t.groupIds || [], batch: t.batch ?? '', dept: t.dept || '', day: t.day, openTime: t.openTime,
  closeTime: t.closeTime, minutes: t.minutes, sections: t.sections.map((s) => ({ key: s.key, count: s.count, level: s.level })),
  tabLimit: t.rules.tabLimit, shuffle: t.rules.shuffle, blockCopy: t.rules.blockCopy, showScore: t.rules.showScore, cutoff: t.cutoff,
});

/** The JSON body for POST / PUT /api/org/{org}/test-hall. */
export const formBody = (f) => ({
  name: f.name.trim(), groupIds: f.groupIds, batch: f.batch === '' ? null : Number(f.batch), dept: f.dept, day: f.day,
  openTime: f.openTime, closeTime: f.closeTime, minutes: Number(f.minutes),
  sections: f.sections.map((s) => ({ key: s.key, count: Number(s.count), level: s.level })),
  tabLimit: Number(f.tabLimit), shuffle: !!f.shuffle, blockCopy: !!f.blockCopy, showScore: !!f.showScore, cutoff: Number(f.cutoff),
});

/** "12 min" / "1 h 5 min" / "45 s" */
export function timeUsed(seconds) {
  if (seconds == null) return '';
  const s = Math.max(0, Math.round(seconds));
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
}

/** The countdown: "mm:ss", or "h:mm:ss" past an hour. */
export function clock(ms) {
  const s = Math.max(0, Math.ceil((ms || 0) / 1000));
  const h = Math.floor(s / 3600); const m = Math.floor((s % 3600) / 60); const r = s % 60;
  const two = (n) => String(n).padStart(2, '0');
  return h ? `${h}:${two(m)}:${two(r)}` : `${two(m)}:${two(r)}`;
}

/** The milliseconds left by the server's clock: its deadline less its "now", less the time since the answer came. */
export const msLeft = (deadline, serverNow, receivedAt, at = Date.now()) => deadline - serverNow - (at - receivedAt);

// ---------- the Excel file ----------

const FORMULA_STARTS = ['=', '+', '-', '@', '\t', '\r'];

/** A text cell that would run as a formula in a spreadsheet gets a leading quote (the same rule as the server). */
export const safeCell = (v) => (typeof v === 'string' && FORMULA_STARTS.includes(v.charAt(0)) ? `'${v}` : v);

const xml = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
  .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ''); // eslint-disable-line no-control-regex

const colName = (i) => { let s = ''; let n = i + 1; while (n) { const r = (n - 1) % 26; s = String.fromCharCode(65 + r) + s; n = Math.floor((n - 1) / 26); } return s; };

/** The files of a one-sheet .xlsx: numbers as numbers, every text cell as plain text (never a formula). */
export function sheetFiles(head, rows, name = 'Results') {
  const NS = 'http://schemas.openxmlformats.org';
  const cell = (v, r, c, bold) => {
    const a = `${colName(c)}${r + 1}`;
    const s = bold ? ' s="1"' : '';
    if (typeof v === 'number' && Number.isFinite(v)) return `<c r="${a}"${s}><v>${v}</v></c>`;
    if (v == null || v === '') return '';
    return `<c r="${a}"${s} t="inlineStr"><is><t xml:space="preserve">${xml(safeCell(String(v)))}</t></is></c>`;
  };
  const all = [head, ...rows];
  const body = all.map((row, r) => `<row r="${r + 1}">${row.map((v, c) => cell(v, r, c, r === 0)).join('')}</row>`).join('');
  const sheet = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="${NS}/spreadsheetml/2006/main"><sheetData>${body}</sheetData></worksheet>`;
  const styles = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<styleSheet xmlns="${NS}/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs></styleSheet>`;
  const safe = xml(String(name).replace(/[\\/?*[\]:]/g, ' ').slice(0, 31) || 'Results');
  return {
    '[Content_Types].xml': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="${NS}/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>`,
    '_rels/.rels': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="${NS}/package/2006/relationships"><Relationship Id="rId1" Type="${NS}/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>`,
    'xl/workbook.xml': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="${NS}/spreadsheetml/2006/main" xmlns:r="${NS}/officeDocument/2006/relationships"><sheets><sheet name="${safe}" sheetId="1" r:id="rId1"/></sheets></workbook>`,
    'xl/_rels/workbook.xml.rels': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="${NS}/package/2006/relationships"><Relationship Id="rId1" Type="${NS}/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="${NS}/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>`,
    'xl/worksheets/sheet1.xml': sheet,
    'xl/styles.xml': styles,
  };
}

/** Save the results as <name>.xlsx in the browser. The zip writer (lib/excel/xlsx.js) loads only when asked. */
export async function saveResults(data) {
  const { zip, XLSX_TYPE } = await import('./excel/xlsx.js');
  const bytes = zip(sheetFiles(data.head, data.rows, 'Results'));
  const blob = new Blob([bytes], { type: XLSX_TYPE });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${String(data.name || 'test-results').replace(/^'/, '').replace(/[^A-Za-z0-9-_]+/g, '-')}-results.xlsx`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
