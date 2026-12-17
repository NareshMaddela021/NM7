// SQL course (Plan SQLP): the checks content.test.js runs over the course text. Test code only: no page imports it.
//   - textsOf: every string of a JSON file, with where it is and whether it is SQL (by its key);
//   - spellingProblems: the words the course never uses (record, field, American spellings) and emojis or arrows;
//   - nameProblems: table and column names in the text that the lesson's database does not have.
// content/sqlcourse/WRITING.md (section 7) says what is checked; keep it in step.

/** Keys whose string values are SQL (the rest is prose). */
const SQL_KEYS = new Set(['sql', 'code', 'solution', 'starter', 'answer']);

/** Every string in a JSON value: [{ path, text, sql }]. */
export function textsOf(value, path = '', key = '') {
  if (typeof value === 'string') return [{ path, text: value, sql: SQL_KEYS.has(key) }];
  if (Array.isArray(value)) return value.flatMap((v, i) => textsOf(v, `${path}[${i}]`, key));
  if (value && typeof value === 'object') return Object.entries(value).flatMap(([k, v]) => textsOf(v, `${path}.${k}`, k));
  return [];
}

// The course writes British English and says row, column and table (WRITING.md section 4). Words written in capitals
// (SQL such as EXPLAIN ANALYZE) are not checked.
const BANNED = [
  [/\brecords?\b/gi, 'say row, not record'],
  [/\bfields?\b/gi, 'say column, not field'],
  [/\b(colors?|colored|coloring)\b/gi, 'colour'],
  [/\b(behaviors?|behavioral)\b/gi, 'behaviour'],
  [/\b(centers?|centered)\b/gi, 'centre'],
  [/\b(organiz\w*)\b/gi, 'organise'],
  [/\b(analyz\w*)\b/gi, 'analyse'],
  [/\b(favorites?)\b/gi, 'favourite'],
  [/\b(catalogs?)\b/gi, 'catalogue'],
  [/\b(canceled|canceling)\b/gi, 'cancelled, cancelling'],
  [/\b(labeled|labeling)\b/gi, 'labelled, labelling'],
  [/\b(modeled|modeling)\b/gi, 'modelled, modelling'],
  [/\b(traveled|traveling|traveler)\b/gi, 'travelled, travelling'],
  [/\b(practiced|practicing)\b/gi, 'practise is the verb: practised, practising'],
  [/\bto practice\b/gi, 'practise is the verb: to practise'],
  [/\b(optimiz\w*)\b/gi, 'optimise'],
  [/\b(summariz\w*)\b/gi, 'summarise'],
  [/\b(categoriz\w*)\b/gi, 'categorise'],
  [/\b(normaliz\w*)\b/gi, 'normalise'],
];
const PICTURES = /[\u2190-\u21FF\u2700-\u27BF\u2B00-\u2BFF\u{1F000}-\u{1FAFF}\u2713\u2714\u2717\u2718\u2705\u274C]/u;

/** The spelling and term problems in one text: ['"word": why']. */
export function spellingProblems(text) {
  const out = [];
  for (const [re, why] of BANNED) {
    for (const m of String(text).matchAll(re)) {
      const w = m[0];
      if (w === w.toUpperCase()) continue; // SQL in capitals
      out.push(`"${w}": ${why}`);
    }
  }
  if (PICTURES.test(text)) out.push('an emoji, arrow or tick: write words instead');
  return out;
}

// SQL words and functions that may stand where a name does (lower case).
const SQL_WORDS = new Set(`select from where and or not null is in between like glob case when then else end as on join inner left
right full outer cross natural using group by order having limit offset distinct all union intersect except exists with
recursive over partition rows range preceding following unbounded current row asc desc nulls first last insert into values
update set delete create table view index unique primary key foreign references check default constraint alter add column
rename to drop if begin commit rollback transaction savepoint release explain query plan pragma analyze vacuum conflict
ignore replace abort fail cascade restrict temp temporary integer int text real numeric blob boolean date datetime time
count sum avg min max total round abs length lower upper trim ltrim rtrim substr substring instr coalesce ifnull nullif
iif cast strftime julianday printf format typeof random rank lag lead ntile changes true false filter window collate nocase
autoincrement rowid oid main sqlite_master sqlite_schema sqlite_sequence row_number dense_rank percent_rank cume_dist
first_value last_value nth_value group_concat string_agg last_insert_rowid total_changes current_date current_time
current_timestamp foreign_keys table_info table_list index_list index_info foreign_key_list foreign_key_check
integrity_check user_version journal_mode sqlite_version json_extract json_object json_array json_group_array unixepoch
char hex quote zeroblob likely unlikely`.split(/\s+/));

const strip = (sql) => String(sql)
  .replace(/--[^\n]*/g, ' ')
  .replace(/'(?:[^']|'')*'/g, "''")
  .replace(/"(?:[^"]|"")*"/g, '""');

/** What one SQL text makes up and refers to. */
export function sqlNames(sql) {
  const s = strip(sql);
  const made = new Set();
  const aliases = new Map(); // alias -> table
  const tables = [];
  const pairs = [];
  const under = [];
  const add = (re, k = 1) => { for (const m of s.matchAll(re)) made.add(m[k].toLowerCase()); };
  add(/\bWITH\s+(?:RECURSIVE\s+)?(\w+)/gi);
  add(/,\s*(\w+)\s*(?:\([^)]*\))?\s+AS\s*\(/gi);
  add(/\bCREATE\s+(?:TEMP(?:ORARY)?\s+)?(?:UNIQUE\s+)?(?:TABLE|VIEW|INDEX)\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)/gi);
  add(/\bAS\s+(\w+)/gi);
  add(/\bADD\s+(?:COLUMN\s+)?(\w+)/gi);
  add(/\bRENAME\s+(?:COLUMN\s+\w+\s+)?TO\s+(\w+)/gi);
  add(/\bSAVEPOINT\s+(\w+)/gi);
  for (const m of s.matchAll(/\bCREATE\s+(?:TEMP(?:ORARY)?\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?\w+\s*\(([\s\S]*?)\)\s*(?:;|$)/gi)) {
    for (const item of m[1].split(',')) { const w = item.trim().match(/^(\w+)/); if (w) made.add(w[1].toLowerCase()); }
  }
  // the columns a CTE or a view names: WITH t(a, b) AS
  for (const m of s.matchAll(/\b(\w+)\s*\(([\w\s,]+)\)\s+AS\s*\(/gi)) for (const w of m[2].split(',')) made.add(w.trim().toLowerCase());
  for (const m of s.matchAll(/\b(?:FROM|JOIN|INTO|UPDATE|TABLE|ON)\s+(\w+)(?:\s+(?:AS\s+)?(\w+))?/gi)) {
    const t = m[1].toLowerCase();
    if (SQL_WORDS.has(t) || /^\d/.test(t)) continue;
    // ON table(col) only in CREATE INDEX; ON a.x = b.y is a join condition
    if (/^on$/i.test(m[0].split(/\s+/)[0]) && !new RegExp(`\\bON\\s+${m[1]}\\s*\\(`, 'i').test(s)) continue;
    tables.push(t);
    const a = m[2]?.toLowerCase();
    if (a && !SQL_WORDS.has(a)) { aliases.set(a, t); made.add(a); }
  }
  // comma joins: FROM a x, b y
  for (const m of s.matchAll(/\bFROM\s+([\w\s,]+?)(?=\b(?:WHERE|GROUP|ORDER|LIMIT|JOIN|LEFT|RIGHT|INNER|FULL|CROSS|UNION|EXCEPT|INTERSECT|WINDOW)\b|[);]|$)/gi)) {
    const parts = m[1].split(',').map((x) => x.trim().split(/\s+/).filter((w) => !/^AS$/i.test(w))).filter((w) => w[0]);
    if (parts.length < 2) continue;
    for (const [t, a] of parts) {
      const tt = t.toLowerCase();
      if (SQL_WORDS.has(tt)) continue;
      tables.push(tt);
      if (a && !SQL_WORDS.has(a.toLowerCase())) { aliases.set(a.toLowerCase(), tt); made.add(a.toLowerCase()); }
    }
  }
  for (const m of s.matchAll(/(?<![\w.])([A-Za-z_]\w*)\.([A-Za-z_]\w*|\*)/g)) pairs.push([m[1].toLowerCase(), m[2].toLowerCase()]);
  for (const m of s.matchAll(/(?<![\w.])([a-z][a-z0-9]*_[a-z0-9_]+)(?![\w(])/g)) under.push(m[1]);
  return { made, aliases, tables, pairs, under };
}

/** What a prose text names: the code in backticks (read as SQL), table.column pairs and words with an underscore. */
export function proseNames(text) {
  const code = [...String(text).matchAll(/`([^`]+)`/g)].map((m) => m[1]);
  const rest = String(text)
    .replace(/`[^`]+`/g, ' ')
    .replace(/'(?:[^']|'')*'/g, "''")
    .replace(/\S+@\S+/g, ' ')
    .replace(/https?:\/\/\S+/g, ' ');
  const pairs = [...rest.matchAll(/(?<![\w.])([a-z][a-z0-9_]*)\.([a-z][a-z0-9_]+)(?![\w(]|\.\w)/g)].map((m) => [m[1], m[2]]);
  const under = [...rest.matchAll(/(?<![\w.])([a-z][a-z0-9]*_[a-z0-9_]+)(?![\w(])/g)].map((m) => m[1]);
  const words = code.filter((c) => /^[a-z][a-z0-9_]*$/.test(c));
  return { code, pairs, under, words };
}

/**
 * The names in a lesson's texts that its database does not have. meta: the database meta; texts: [{ path, text, sql }];
 * extra: names the lesson makes up on purpose (the questions file's "names"). Returns ['path: why'].
 */
export function nameProblems(meta, texts, extra = []) {
  const cols = new Map(meta.tables.map((t) => [t.name, new Set(t.columns.map((c) => c.name))]));
  const allCols = new Set(meta.tables.flatMap((t) => t.columns.map((c) => c.name)));
  // first pass: every name the lesson makes up anywhere (CTEs, aliases, new tables), so a later text may use it
  const parsed = texts.map((t) => {
    const sqls = t.sql ? [t.text] : proseNames(t.text).code;
    return { ...t, sqls: sqls.map(sqlNames), prose: t.sql ? null : proseNames(t.text) };
  });
  const made = new Set(extra.map((x) => x.toLowerCase()));
  const aliases = new Map();
  for (const p of parsed) for (const n of p.sqls) {
    n.made.forEach((x) => made.add(x));
    n.aliases.forEach((t, a) => { if (!aliases.has(a)) aliases.set(a, new Set()); aliases.get(a).add(t); });
  }
  const known = (w) => cols.has(w) || allCols.has(w) || made.has(w) || SQL_WORDS.has(w);
  const out = [];
  const pair = (where, [l, c]) => {
    if (c === '*') return;
    if (cols.has(l)) { if (!cols.get(l).has(c) && !made.has(c)) out.push(`${where}: ${l} has no column ${c}`); return; }
    if (aliases.has(l)) {
      const ok = [...aliases.get(l)].some((t) => !cols.has(t) || cols.get(t).has(c)) || made.has(c);
      if (!ok) out.push(`${where}: ${l}.${c}: no such column in ${[...aliases.get(l)].join(' or ')}`);
      return;
    }
    if (made.has(l) || SQL_WORDS.has(l)) return;
    out.push(`${where}: ${l}.${c}: ${l} is not a table of ${meta.id} or an alias`);
  };
  for (const p of parsed) {
    for (const n of p.sqls) {
      for (const t of n.tables) if (!cols.has(t) && !made.has(t)) out.push(`${p.path}: no table ${t} in ${meta.id}`);
      for (const x of n.pairs) pair(p.path, x);
      for (const w of n.under) if (!known(w)) out.push(`${p.path}: no table or column ${w} in ${meta.id}`);
    }
    if (p.prose) {
      for (const x of p.prose.pairs) if (cols.has(x[0]) || aliases.has(x[0]) || allCols.has(x[1]) || x[1].includes('_')) pair(p.path, x);
      for (const w of [...p.prose.under, ...p.prose.words]) if (!known(w)) out.push(`${p.path}: no table or column ${w} in ${meta.id}`);
    }
  }
  return [...new Set(out)];
}
