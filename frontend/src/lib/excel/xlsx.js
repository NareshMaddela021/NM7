// nm7 Courses, Excel for data analysts: "Download this sheet (.xlsx)", made in the browser with no library. An .xlsx
// file is a zip of a few XML files; this writes the smallest set Excel and Google Sheets open: the workbook, one sheet
// (text inline, numbers, formulas with their worked-out value so the file shows numbers even before it recalculates),
// number formats (₹, %, dates) and a bold header row. The zip is stored (no compression), so only CRC-32 is needed.
import { makeSheet } from './sheet.js';
import { addr, parseRef } from './refs.js';
import { isErr } from './values.js';
import { crc32, zip, XLSX_TYPE } from './zip.js';

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
  // XML 1.0 refuses most control characters
  .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ''); // eslint-disable-line no-control-regex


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

export { parseRef, zip, XLSX_TYPE };
