// College bulk invite: an .xlsx student list read in the browser with no spreadsheet library. An .xlsx is a zip of
// XML files; fflate (MIT, already used for ZIP exports) unzips it and the first sheet's cells are read here: shared
// strings, inline strings, numbers and booleans. Formulas give their saved value. Loaded on demand (columns.js).
import { unzipSync, strFromU8 } from 'fflate';

const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
const decode = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos);/gi, (_, e) => {
  if (e[0] === '#') return String.fromCodePoint(e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  return ENT[e.toLowerCase()];
});

/** All the text of the <t> elements inside a piece of XML (a shared string can be split into runs). */
const texts = (xml) => {
  const plain = xml.replace(/<rPh\b[\s\S]*?<\/rPh>/g, ''); // phonetic hints are not part of the value
  return [...plain.matchAll(/<t\b[^>]*>([\s\S]*?)<\/t>|<t\b[^>]*\/>/g)].map((m) => decode(m[1] || '')).join('');
};

const colIndex = (ref) => {
  const letters = (ref.match(/^[A-Z]+/) || ['A'])[0];
  let n = 0;
  for (const ch of letters) n = n * 26 + (ch.charCodeAt(0) - 64);
  return n - 1;
};

const attr = (tag, name) => (tag.match(new RegExp(`\\b${name}="([^"]*)"`)) || [])[1];

function firstSheetPath(files) {
  const wb = files['xl/workbook.xml'];
  const rels = files['xl/_rels/workbook.xml.rels'];
  if (wb && rels) {
    const sheet = wb.match(/<sheet\b[^>]*>/);
    const rid = sheet && (attr(sheet[0], 'r:id') || attr(sheet[0], 'id'));
    const rel = rid && [...rels.matchAll(/<Relationship\b[^>]*>/g)].map((m) => m[0]).find((r) => attr(r, 'Id') === rid);
    const target = rel && attr(rel, 'Target');
    if (target) {
      const path = target.startsWith('/') ? target.slice(1) : `xl/${target.replace(/^\.\//, '')}`;
      if (files[path]) return path;
    }
  }
  return Object.keys(files).filter((n) => /^xl\/worksheets\/[^/]+\.xml$/.test(n)).sort()[0];
}

/** The first sheet of an .xlsx as rows of cell strings. Throws an Error with plain words if it isn't one. */
export function readXlsx(bytes) {
  let raw;
  try {
    raw = unzipSync(bytes, { filter: (f) => f.name.startsWith('xl/') && f.name.endsWith('.xml') || f.name.endsWith('.rels') });
  } catch {
    throw new Error('This file couldn’t be opened as an .xlsx. Save it again from Excel or Google Sheets, or upload a .csv.');
  }
  const files = Object.fromEntries(Object.entries(raw).map(([k, v]) => [k, strFromU8(v)]));
  const path = firstSheetPath(files);
  if (!path) throw new Error('This .xlsx has no sheet we can read. Upload a .csv instead.');
  const shared = [...(files['xl/sharedStrings.xml'] || '').matchAll(/<si\b[^>]*>([\s\S]*?)<\/si>/g)].map((m) => texts(m[1]));
  const rows = [];
  for (const rm of files[path].matchAll(/<row\b([^>]*?)\/>|<row\b([^>]*)>([\s\S]*?)<\/row>/g)) {
    const at = Number(attr(rm[1] || rm[2] || '', 'r')) || rows.length + 1;
    const row = [];
    for (const cm of (rm[3] || '').matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
      const head = cm[1];
      const body = cm[2] || '';
      const ref = attr(head, 'r');
      const i = ref ? colIndex(ref) : row.length;
      const type = attr(head, 't') || 'n';
      const v = (body.match(/<v>([\s\S]*?)<\/v>/) || [])[1];
      let value = '';
      if (type === 's') value = shared[Number(v)] ?? '';
      else if (type === 'inlineStr') value = texts(body);
      else if (type === 'b') value = v === '1' ? 'TRUE' : 'FALSE';
      else if (v != null) {
        value = decode(v);
        if (type === 'n' && /e/i.test(value) && Number.isSafeInteger(Number(value))) value = String(Number(value));
      }
      while (row.length < i) row.push('');
      row[i] = value;
    }
    while (rows.length < at - 1) rows.push([]);
    rows.push(row);
  }
  return rows;
}
