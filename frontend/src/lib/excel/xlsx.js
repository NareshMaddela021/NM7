// nm7 Courses, Excel for data analysts: "Download this sheet (.xlsx)", made in the browser with no library. An .xlsx
// file is a zip of a few XML files; this writes the smallest set Excel and Google Sheets open: the workbook, one sheet
// (text inline, numbers, formulas with their worked-out value so the file shows numbers even before it recalculates),
// number formats (₹, %, dates) and a bold header row. The zip is stored (no compression), so only CRC-32 is needed.
import { makeSheet } from './sheet.js';
import { addr, parseRef } from './refs.js';
import { isErr } from './values.js';

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
  // XML 1.0 refuses most control characters
  .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ''); // eslint-disable-line no-control-regex

let CRC_TABLE = null;
function crc32(bytes) {
  if (!CRC_TABLE) {
    CRC_TABLE = new Uint32Array(256);
    for (let n = 0; n < 256; n += 1) {
      let c = n;
      for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
      CRC_TABLE[n] = c >>> 0;
    }
  }
  let c = 0xFFFFFFFF;
  for (let i = 0; i < bytes.length; i += 1) c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}

/** A stored zip of { name: text } (UTF-8). */
export function zip(files) {
  const enc = new TextEncoder();
  const parts = [];
  const central = [];
  let offset = 0;
  const u16 = (n) => [n & 0xFF, (n >>> 8) & 0xFF];
  const u32 = (n) => [n & 0xFF, (n >>> 8) & 0xFF, (n >>> 16) & 0xFF, (n >>> 24) & 0xFF];
  for (const [name, text] of Object.entries(files)) {
    const data = enc.encode(text);
    const nm = enc.encode(name);
    const crc = crc32(data);
    // version 20, flag 0x0800 (UTF-8 names), method 0 (stored), time/date 1 Jan 2026 00:00
    const head = [...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(0x5C21), ...u32(crc), ...u32(data.length), ...u32(data.length), ...u16(nm.length), ...u16(0)];
    const local = new Uint8Array([...u32(0x04034B50), ...head, ...nm]);
    parts.push(local, data);
    central.push(new Uint8Array([...u32(0x02014B50), ...u16(20), ...head, ...u16(0), ...u16(0), ...u16(0), ...u32(0), ...u32(offset), ...nm]));
    offset += local.length + data.length;
  }
  const size = central.reduce((n, c) => n + c.length, 0);
  const end = new Uint8Array([...u32(0x06054B50), ...u16(0), ...u16(0), ...u16(central.length), ...u16(central.length), ...u32(size), ...u32(offset), ...u16(0)]);
  const all = [...parts, ...central, end];
  const out = new Uint8Array(all.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of all) { out.set(p, at); at += p.length; }
  return out;
}

const BUILTIN = { General: 0, '0': 1, '0.00': 2, '#,##0': 3, '#,##0.00': 4, '0%': 9, '0.00%': 10 };

/** The XML files of a workbook with one sheet from a sheet spec (lesson / task format) and a title. */
export function workbookFiles(spec, { name = 'Sheet1', bold = [] } = {}) {
  const sheet = makeSheet(spec);
  const { rows, cols } = sheet.size();
  const fmts = [];
  const fmtId = (f) => {
    if (!f) return 0;
    if (BUILTIN[f] !== undefined) return BUILTIN[f];
    let k = fmts.indexOf(f);
    if (k < 0) { fmts.push(f); k = fmts.length - 1; }
    return 164 + k;
  };
  const xfs = [[0, false]];
  const style = (f, b) => {
    const id = fmtId(f);
    let k = xfs.findIndex(([x, y]) => x === id && y === b);
    if (k < 0) { xfs.push([id, b]); k = xfs.length - 1; }
    return k;
  };
  const boldSet = new Set(bold);
  const xmlRows = [];
  for (let r = 0; r < rows; r += 1) {
    const cells = [];
    for (let c = 0; c < cols; c += 1) {
      const a = addr(c, r);
      const raw = sheet.input(a);
      if (raw === undefined) continue;
      const s = style(sheet.fmt.get(a), boldSet.has(a) || (r === 0 && typeof raw === 'string' && !raw.startsWith('=')));
      const sAttr = s ? ` s="${s}"` : '';
      if (typeof raw === 'string' && raw.startsWith('=')) {
        const v = sheet.value(a);
        const f = `<f>${esc(raw.slice(1))}</f>`;
        if (typeof v === 'number') cells.push(`<c r="${a}"${sAttr}>${f}<v>${v}</v></c>`);
        else if (typeof v === 'boolean') cells.push(`<c r="${a}"${sAttr} t="b">${f}<v>${v ? 1 : 0}</v></c>`);
        else if (isErr(v)) cells.push(`<c r="${a}"${sAttr} t="e">${f}<v>${esc(v.code)}</v></c>`);
        else cells.push(`<c r="${a}"${sAttr} t="str">${f}<v>${esc(v ?? '')}</v></c>`);
      } else if (typeof raw === 'number') cells.push(`<c r="${a}"${sAttr}><v>${raw}</v></c>`);
      else if (typeof raw === 'boolean') cells.push(`<c r="${a}"${sAttr} t="b"><v>${raw ? 1 : 0}</v></c>`);
      else cells.push(`<c r="${a}"${sAttr} t="inlineStr"><is><t xml:space="preserve">${esc(raw)}</t></is></c>`);
    }
    if (cells.length) xmlRows.push(`<row r="${r + 1}">${cells.join('')}</row>`);
  }
  const widths = Array.from({ length: cols }, (_, c) => {
    let w = 8;
    for (let r = 0; r < rows; r += 1) w = Math.max(w, sheet.text(addr(c, r)).length + 2);
    return `<col min="${c + 1}" max="${c + 1}" width="${Math.min(w, 40)}" customWidth="1"/>`;
  });
  const NS = 'http://schemas.openxmlformats.org';
  const sheetXml = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="${NS}/spreadsheetml/2006/main" xmlns:r="${NS}/officeDocument/2006/relationships">`
    + `${cols ? `<cols>${widths.join('')}</cols>` : ''}<sheetData>${xmlRows.join('')}</sheetData></worksheet>`;
  const stylesXml = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<styleSheet xmlns="${NS}/spreadsheetml/2006/main">`
    + (fmts.length ? `<numFmts count="${fmts.length}">${fmts.map((f, k) => `<numFmt numFmtId="${164 + k}" formatCode="${esc(f)}"/>`).join('')}</numFmts>` : '')
    + '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
    + '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
    + '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
    + '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
    + `<cellXfs count="${xfs.length}">${xfs.map(([id, b]) => `<xf numFmtId="${id}" fontId="${b ? 1 : 0}" fillId="0" borderId="0" xfId="0"${id ? ' applyNumberFormat="1"' : ''}${b ? ' applyFont="1"' : ''}/>`).join('')}</cellXfs>`
    + '</styleSheet>';
  const safe = esc(String(name).replace(/[\\/?*[\]:]/g, ' ').slice(0, 31) || 'Sheet1');
  return {
    '[Content_Types].xml': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Types xmlns="${NS}/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>`,
    '_rels/.rels': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="${NS}/package/2006/relationships"><Relationship Id="rId1" Type="${NS}/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>`,
    'xl/workbook.xml': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<workbook xmlns="${NS}/spreadsheetml/2006/main" xmlns:r="${NS}/officeDocument/2006/relationships"><sheets><sheet name="${safe}" sheetId="1" r:id="rId1"/></sheets><calcPr fullCalcOnLoad="1"/></workbook>`,
    'xl/_rels/workbook.xml.rels': `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="${NS}/package/2006/relationships"><Relationship Id="rId1" Type="${NS}/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="${NS}/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>`,
    'xl/worksheets/sheet1.xml': sheetXml,
    'xl/styles.xml': stylesXml,
  };
}

/** The .xlsx bytes of a sheet spec. */
export const xlsxBytes = (spec, opts) => zip(workbookFiles(spec, opts));

export const XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';

/** Save a sheet spec as <file>.xlsx in the browser (nothing is sent anywhere). */
export function downloadSheet(spec, file, opts) {
  const blob = new Blob([xlsxBytes(spec, opts)], { type: XLSX_TYPE });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${String(file || 'nm7-sheet').replace(/[^A-Za-z0-9-_]+/g, '-')}.xlsx`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** For tests: read a stored zip back into { name: text }. */
export function unzip(bytes) {
  const dec = new TextDecoder();
  const out = {};
  let at = 0;
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  while (at + 30 <= bytes.length && v.getUint32(at, true) === 0x04034B50) {
    const size = v.getUint32(at + 18, true);
    const nlen = v.getUint16(at + 26, true);
    const name = dec.decode(bytes.subarray(at + 30, at + 30 + nlen));
    const data = bytes.subarray(at + 30 + nlen, at + 30 + nlen + size);
    if (crc32(data) !== v.getUint32(at + 14, true)) throw new Error(`bad CRC for ${name}`);
    out[name] = dec.decode(data);
    at += 30 + nlen + size;
  }
  return out;
}

export { parseRef };
