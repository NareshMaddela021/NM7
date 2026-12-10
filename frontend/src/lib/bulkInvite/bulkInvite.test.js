// College bulk invite, the browser side of the upload: CSV parsing (quotes, semicolons, a BOM), .xlsx reading
// (shared strings, inline strings, numbers, a compressed file like Excel's, gaps between cells), the column guesses
// (Branch is the department, Year of passing the batch, Roll No the roll number), the template and the CSV escaping.
// Made-up students only.
import { describe, expect, it } from 'vitest';
import { strToU8, zipSync } from 'fflate';
import { FIELDS, MAX_ROWS, guessMapping, parseCsv, readFile, rowsFromTable, templateCsv, toCsv } from './columns';
import { readXlsx } from './readXlsx';
import { zip } from '../excel/xlsx';

const WB = '<workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Students" sheetId="1" r:id="rId1"/></sheets></workbook>';
const RELS = '<Relationships><Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/></Relationships>';
const SHARED = '<sst><si><t>Roll No</t></si><si><t>Student Name</t></si><si><r><t>Email</t></r><r><t xml:space="preserve"> ID</t></r></si><si><t>Branch</t></si><si><t>Year of Passing</t></si><si><t>Asha &amp; Rao</t></si><si><t>Electrical</t></si></sst>';
const SHEET = '<worksheet><sheetData>'
  + '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c><c r="C1" t="s"><v>2</v></c><c r="D1" t="s"><v>3</v></c><c r="E1" t="s"><v>4</v></c><c r="F1" t="inlineStr"><is><t>Mobile</t></is></c></row>'
  + '<row r="2"><c r="A2"><v>21001</v></c><c r="B2" t="s"><v>5</v></c><c r="C2" t="inlineStr"><is><t>asha@example.com</t></is></c><c r="D2" t="s"><v>6</v></c><c r="E2"><v>2026</v></c><c r="F2"><v>9.87654321E9</v></c></row>'
  + '<row r="4"><c r="A4" t="str"><f>A2+1</f><v>21002</v></c><c r="C4" t="inlineStr"><is><t>ravi@example.com</t></is></c><c r="E4" t="b"><v>1</v></c></row>'
  + '</sheetData></worksheet>';
const FILES = { 'xl/workbook.xml': WB, 'xl/_rels/workbook.xml.rels': RELS, 'xl/sharedStrings.xml': SHARED, 'xl/worksheets/sheet1.xml': SHEET };

describe('CSV', () => {
  it('reads quotes, commas inside quotes, CRLF and a BOM', () => {
    const t = parseCsv('\uFEFFRoll No,Name,Email\r\n21A01,"Rao, Asha","a@example.com"\r\n21A02,"Ravi ""RK"" Kumar",r@example.com\r\n');
    expect(t).toEqual([['Roll No', 'Name', 'Email'], ['21A01', 'Rao, Asha', 'a@example.com'], ['21A02', 'Ravi "RK" Kumar', 'r@example.com']]);
  });
  it('picks a semicolon or tab separator from the header', () => {
    expect(parseCsv('a;b;c\n1;2;3')).toEqual([['a', 'b', 'c'], ['1', '2', '3']]);
    expect(parseCsv('a\tb\n1\t2')).toEqual([['a', 'b'], ['1', '2']]);
  });
  it('quotes cells that would run as a formula, and the template has every column', () => {
    const text = toCsv([['=1+2', '+91', '-x', '@me', 'plain, comma']]);
    expect(text).toBe('\uFEFF\'=1+2,\'+91,\'-x,\'@me,"plain, comma"\r\n');
    const tpl = parseCsv(templateCsv());
    expect(tpl[0]).toEqual(FIELDS);
    expect(tpl).toHaveLength(3);
    expect(tpl.flat().join(' ')).toMatch(/example\.com/);
  });
});

describe('xlsx', () => {
  it('reads the first sheet: shared and inline strings, numbers, saved formula values, gaps', () => {
    const t = readXlsx(zip(FILES));
    expect(t[0]).toEqual(['Roll No', 'Student Name', 'Email ID', 'Branch', 'Year of Passing', 'Mobile']);
    expect(t[1]).toEqual(['21001', 'Asha & Rao', 'asha@example.com', 'Electrical', '2026', '9876543210']);
    expect(t[2]).toEqual([]); // row 3 is missing in the file
    expect(t[3]).toEqual(['21002', '', 'ravi@example.com', '', 'TRUE']);
  });
  it('reads a compressed file like the ones Excel saves', () => {
    const bytes = zipSync(Object.fromEntries(Object.entries(FILES).map(([k, v]) => [k, strToU8(v)])), { level: 6 });
    expect(readXlsx(bytes)[1][2]).toBe('asha@example.com');
  });
  it('says so in words when the file is not an xlsx', () => {
    expect(() => readXlsx(new Uint8Array([1, 2, 3, 4]))).toThrow(/couldn’t be opened as an .xlsx/);
  });
});

describe('column mapping', () => {
  it('guesses the common college headers', () => {
    const m = guessMapping(['Roll No', 'Student Name', 'Email ID', 'Branch', 'Year of Passing', 'Mobile']);
    expect(m).toEqual({ roll_no: 0, name: 1, email: 2, department: 3, batch: 4, phone: 5 });
    expect(guessMapping(['Name', 'Regd. No.', 'Dept', 'Batch', 'Mail'])).toEqual({ roll_no: 1, name: 0, email: 4, department: 2, batch: 3, phone: -1 });
    expect(guessMapping(['roll_no', 'name', 'email', 'department', 'batch', 'phone'])).toEqual({ roll_no: 0, name: 1, email: 2, department: 3, batch: 4, phone: 5 });
  });
  it('leaves a field unmapped when no header fits, and never uses a column twice', () => {
    const m = guessMapping(['Email', 'Something else']);
    expect(m.email).toBe(0);
    expect(m.name).toBe(-1);
    expect(new Set(Object.values(m).filter((i) => i >= 0)).size).toBe(Object.values(m).filter((i) => i >= 0).length);
  });
  it('turns the table into rows with the mapping, skipping empty rows', () => {
    const t = readXlsx(zip(FILES));
    const rows = rowsFromTable(t, guessMapping(t[0]));
    expect(rows).toHaveLength(2);
    expect(rows[0]).toEqual({ roll_no: '21001', name: 'Asha & Rao', email: 'asha@example.com', department: 'Electrical', batch: '2026', phone: '9876543210' });
  });
});

describe('readFile', () => {
  const file = (name, text) => ({ name, size: text.length, text: async () => text, arrayBuffer: async () => new TextEncoder().encode(text).buffer });
  it('reads a CSV and refuses other types and too many rows', async () => {
    const r = await readFile(file('list.csv', 'roll_no,name\n1,A\n'));
    expect(r.table).toHaveLength(2);
    await expect(readFile(file('list.xls', 'x'))).rejects.toThrow(/\.xlsx or \.csv/);
    await expect(readFile(file('list.csv', 'roll_no\n'))).rejects.toThrow(/no student rows/);
    const many = `roll_no\n${Array.from({ length: MAX_ROWS + 1 }, (_, i) => i + 1).join('\n')}`;
    await expect(readFile(file('big.csv', many))).rejects.toThrow(/Upload up to 5000/);
  });
  it('loads the xlsx reader only for an xlsx', async () => {
    const bytes = zip(FILES);
    const f = { name: 'list.xlsx', size: bytes.length, arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length) };
    const r = await readFile(f);
    expect(r.fileName).toBe('list.xlsx');
    expect(r.table[1][1]).toBe('Asha & Rao');
  });
});
