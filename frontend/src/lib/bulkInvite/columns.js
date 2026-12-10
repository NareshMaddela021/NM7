// College bulk invite: reading the uploaded student list in the browser. A CSV is read here; an .xlsx by
// ./readXlsx.js (loaded only when an .xlsx is picked, so the main bundle never carries it). The columns are guessed
// from the header row (Branch is the department, Year of passing the batch, Roll No the roll number) and the
// coordinator can change each guess. The server checks every row again (backend app/college/bulk_rules.py).

export const MAX_ROWS = 5000;
export const FIELDS = ['roll_no', 'name', 'email', 'department', 'batch', 'phone'];
export const FIELD_LABEL = { roll_no: 'Roll number', name: 'Name', email: 'Email', department: 'Department', batch: 'Batch (year of passing)', phone: 'Phone (optional)' };
export const REQUIRED = ['roll_no', 'name', 'email', 'department'];

// header words for each field, compared without case, spaces or punctuation; the first field that matches wins
const GUESS = [
  ['email', ['email', 'emailid', 'emailaddress', 'mail', 'mailid', 'studentemail', 'collegeemail', 'personalemail']],
  ['roll_no', ['rollno', 'rollnumber', 'roll', 'regno', 'registrationno', 'registrationnumber', 'regdno', 'hallticket', 'hallticketno', 'htno', 'enrollmentno', 'enrolmentno', 'enrollmentnumber', 'admissionno', 'usn', 'studentid', 'id']],
  ['name', ['name', 'studentname', 'fullname', 'nameofthestudent', 'candidatename', 'firstname']],
  ['department', ['department', 'dept', 'branch', 'stream', 'course', 'discipline', 'specialisation', 'specialization', 'programme', 'program']],
  ['batch', ['batch', 'yearofpassing', 'passingyear', 'passoutyear', 'graduationyear', 'yop', 'year', 'passout', 'batchyear']],
  ['phone', ['phone', 'phoneno', 'phonenumber', 'mobile', 'mobileno', 'mobilenumber', 'contact', 'contactno', 'contactnumber', 'whatsapp']],
];

export const squash = (s) => String(s ?? '').toLowerCase().replace(/[^a-z0-9]/g, '');

/** { field: column index or -1 } from the header row. Exact words first, then a header that contains one. */
export function guessMapping(headers) {
  const keys = headers.map(squash);
  const out = Object.fromEntries(FIELDS.map((f) => [f, -1]));
  const used = new Set();
  const pick = (test) => {
    for (const [field, words] of GUESS) {
      if (out[field] !== -1) continue;
      const i = keys.findIndex((k, j) => !used.has(j) && k && words.some((w) => test(k, w)));
      if (i !== -1) { out[field] = i; used.add(i); }
    }
  };
  pick((k, w) => k === w);
  pick((k, w) => w.length >= 4 && k.includes(w));
  return out;
}

/** The rows of a table (first row: headers) as { field: value } with the mapping; empty rows left out. */
export function rowsFromTable(table, mapping) {
  const out = [];
  for (const r of table.slice(1)) {
    if (!r.some((c) => String(c ?? '').trim())) continue;
    const row = {};
    for (const f of FIELDS) row[f] = mapping[f] >= 0 ? String(r[mapping[f]] ?? '').trim() : '';
    out.push(row);
  }
  return out;
}

/** CSV text (comma, semicolon or tab; quoted cells with "" inside) as rows of cells. */
export function parseCsv(text) {
  const s = String(text || '').replace(/^\uFEFF/, '');
  const first = s.split(/\r?\n/, 1)[0] || '';
  const count = (ch) => first.split(ch).length;
  const sep = [',', ';', '\t'].reduce((best, ch) => (count(ch) > count(best) ? ch : best), ',');
  const rows = [];
  let row = [];
  let cell = '';
  let quoted = false;
  for (let i = 0; i < s.length; i += 1) {
    const ch = s[i];
    if (quoted) {
      if (ch === '"' && s[i + 1] === '"') { cell += '"'; i += 1; } else if (ch === '"') quoted = false; else cell += ch;
    } else if (ch === '"' && cell === '') quoted = true;
    else if (ch === sep) { row.push(cell); cell = ''; } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && s[i + 1] === '\n') i += 1;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else cell += ch;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  return rows;
}

/** A spreadsheet cell must never run as a formula when the file is opened again. */
const safe = (v) => {
  const s = String(v ?? '');
  const t = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
  return /[",\n\r]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
};
export const toCsv = (rows) => `\uFEFF${rows.map((r) => r.map(safe).join(',')).join('\r\n')}\r\n`;

/** The downloadable template: the columns and two made-up students. */
export const templateCsv = () => toCsv([
  FIELDS,
  ['21A01', 'Asha Rao', 'asha.rao@example.com', 'CSE', '2026', ''],
  ['21A02', 'Ravi Kumar', 'ravi.kumar@example.com', 'ECE', '2026', '9876543210'],
]);

/** Reads a picked File: { table, fileName } or throws an Error with words for the coordinator. */
export async function readFile(file) {
  const name = file?.name || '';
  const ext = name.toLowerCase().split('.').pop();
  if (file.size > 8 * 1024 * 1024) throw new Error('This file is over 8 MB. Save the sheet with only the student list and try again.');
  let table;
  if (ext === 'csv' || ext === 'txt') table = parseCsv(await file.text());
  else if (ext === 'xlsx') {
    const { readXlsx } = await import('./readXlsx.js');
    table = readXlsx(new Uint8Array(await file.arrayBuffer()));
  } else throw new Error('Please upload an .xlsx or .csv file. Old .xls files: open in Excel and save as .xlsx.');
  table = table.filter((r) => r.some((c) => String(c ?? '').trim()));
  if (table.length < 2) throw new Error('This file has no student rows under the header row.');
  if (table.length - 1 > MAX_ROWS) throw new Error(`This file has ${table.length - 1} rows. Upload up to ${MAX_ROWS} at a time.`);
  return { table, fileName: name };
}
