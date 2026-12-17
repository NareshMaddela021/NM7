// SQL course mode (PR CM3), plan rule 2: nothing in the course may use SQL that is taught later in the course order.
// This is the checker the test (rule2.test.js) runs over every SQL course content file. It is test-side code only: no
// page imports it, so it never ships in the app.
//
// TEACHES maps each SQL keyword or function to the lesson that teaches it (internal lesson id; its place comes from
// content/sqlcourse/order.json). A use is a violation when the place it appears in comes before that lesson.
//
// What is checked: only SQL. Code fields (queries a student sees: Watch's typed queries, Try it, cheat sheet syntax,
// assignment starter and solution, pictures, exam and grand assignment queries, course questions) are checked word by
// word, case-insensitive. Prose (narration, quiz questions and options, explanations, hints, prompts) is checked for
// SQL inside backticks and for UPPERCASE keyword tokens (that is how the course writes SQL in a sentence). A sentence
// that clearly marks a plain-English forward mention ("later", "two lessons on", "in chapter 4", "you will learn ...")
// is allowed. Hidden checkers that students never see (a step's own check `sql`, a Guess `verify`, `check` actions,
// `exec`, check patterns, hint regexes) are not checked.

/** keyword -> the lesson that teaches it. code: a regex for code (case-insensitive); prose: the UPPERCASE form in a
 *  sentence (case-sensitive), when the word can be written in prose at all. */
export const TEACHES = [
  // 1.1 How websites and apps talk to a database: the first query a student reads and writes (SELECT ... FROM).
  // 1.4 SELECT goes deeper (columns, expressions, ROUND).
  { word: 'SELECT', lesson: 'sql-1-1', code: /\bselect\b/i, prose: /\bSELECT\b/ },
  { word: 'FROM', lesson: 'sql-1-1', code: /\bfrom\b/i, prose: /\bFROM\b/ },
  { word: 'typeof', lesson: 'sql-1-types', code: /\btypeof\s*\(/i, prose: null },
  { word: 'ROUND', lesson: 'sql-1-3', code: /\bround\s*\(/i, prose: /\bROUND\b/ },
  { word: 'ORDER BY', lesson: 'sql-1-4', code: /\border\s+by\b/i, prose: /\bORDER BY\b/ },
  { word: 'LIMIT', lesson: 'sql-1-4', code: /\blimit\b/i, prose: /\bLIMIT\b/ },
  { word: 'DESC', lesson: 'sql-1-4', code: /\bdesc\b/i, prose: /\bDESC\b/ },
  { word: 'ASC', lesson: 'sql-1-4', code: /\basc\b/i, prose: /\bASC\b/ },
  { word: 'DISTINCT', lesson: 'sql-1-5', code: /\bdistinct\b/i, prose: /\bDISTINCT\b/ },
  // AS as a column or table alias (CAST(x AS ...), WITH name AS ( and CREATE VIEW name AS are their own lessons, later)
  { word: 'AS', lesson: 'sql-1-6', code: /\bas\b(?!\s*\()/i, prose: /\bAS\b/ },
  { word: 'WHERE', lesson: 'sql-2-1', code: /\bwhere\b/i, prose: /\bWHERE\b/ },
  { word: 'AND', lesson: 'sql-2-2', code: /\band\b/i, prose: /\bAND\b/ },
  { word: 'OR', lesson: 'sql-2-2', code: /\bor\b/i, prose: /\bOR\b/ },
  { word: 'NOT', lesson: 'sql-2-2', code: /\bnot\b/i, prose: /\bNOT\b/ },
  { word: 'NULL', lesson: 'sql-2-5', code: /\bnull\b/i, prose: /\bNULL\b/ },
  { word: 'IS NULL', lesson: 'sql-2-6', code: /\bis\s+(not\s+)?null\b/i, prose: /\bIS (NOT )?NULL\b/ },
  { word: 'IN', lesson: 'sql-2-3', code: /\bin\s*\(/i, prose: /\bIN\b/ },
  { word: 'BETWEEN', lesson: 'sql-2-3', code: /\bbetween\b/i, prose: /\bBETWEEN\b/ },
  { word: 'LIKE', lesson: 'sql-2-4', code: /\blike\b/i, prose: /\bLIKE\b/ },
  { word: 'CASE', lesson: 'sql-1-7', code: /\bcase\b/i, prose: /\bCASE\b/ },
  { word: 'WHEN', lesson: 'sql-1-7', code: /\bwhen\b/i, prose: /\bWHEN\b/ },
  { word: 'THEN', lesson: 'sql-1-7', code: /\bthen\b/i, prose: /\bTHEN\b/ },
  { word: 'ELSE', lesson: 'sql-1-7', code: /\belse\b/i, prose: /\bELSE\b/ },
  { word: 'COALESCE', lesson: 'sql-7-5', code: /\b(coalesce|ifnull)\s*\(/i, prose: /\b(COALESCE|IFNULL)\b/ },
  { word: 'NULLIF', lesson: 'sql-7-5', code: /\bnullif\s*\(/i, prose: /\bNULLIF\b/ },
  { word: 'JOIN', lesson: 'sql-3-2', code: /\bjoin\b/i, prose: /\bJOIN\b/ },
  { word: 'ON', lesson: 'sql-3-2', code: /\bjoin\b[\s\S]*\bon\b/i, prose: /\bON\b/ },
  { word: 'LEFT JOIN', lesson: 'sql-3-3', code: /\bleft\s+(outer\s+)?join\b/i, prose: /\bLEFT (OUTER )?JOIN\b/ },
  { word: 'RIGHT JOIN', lesson: 'sql-3-5', code: /\bright\s+(outer\s+)?join\b/i, prose: /\bRIGHT (OUTER )?JOIN\b/ },
  { word: 'FULL JOIN', lesson: 'sql-3-5', code: /\bfull\s+(outer\s+)?join\b/i, prose: /\bFULL (OUTER )?JOIN\b/ },
  { word: 'CROSS JOIN', lesson: 'sql-3-5', code: /\bcross\s+join\b/i, prose: /\bCROSS JOIN\b/ },
  { word: 'COUNT', lesson: 'sql-4-1', code: /\bcount\s*\(/i, prose: /\bCOUNT\b/ },
  { word: 'SUM', lesson: 'sql-4-1', code: /\bsum\s*\(/i, prose: /\bSUM\b/ },
  { word: 'AVG', lesson: 'sql-4-1', code: /\bavg\s*\(/i, prose: /\bAVG\b/ },
  { word: 'MIN', lesson: 'sql-4-1', code: /\bmin\s*\(/i, prose: /\bMIN\b/ },
  { word: 'MAX', lesson: 'sql-4-1', code: /\bmax\s*\(/i, prose: /\bMAX\b/ },
  { word: 'GROUP BY', lesson: 'sql-4-2', code: /\bgroup\s+by\b/i, prose: /\bGROUP BY\b/ },
  { word: 'GROUP_CONCAT', lesson: 'sql-4-2', code: /\bgroup_concat\s*\(/i, prose: /\bGROUP_CONCAT\b/ },
  { word: 'HAVING', lesson: 'sql-4-3', code: /\bhaving\b/i, prose: /\bHAVING\b/ },
  { word: 'subquery', lesson: 'sql-5-1', code: /\(\s*select\b/i, prose: null },
  { word: 'EXISTS', lesson: 'sql-3-7', code: /\bexists\b/i, prose: /\bEXISTS\b/ },
  { word: 'WITH', lesson: 'sql-5-3', code: /(^|;)\s*with\b|\bwith\s+\w+\s*(\([^)]*\))?\s*as\s*\(/i, prose: /\bWITH\b/ },
  { word: 'UNION', lesson: 'sql-5-5', code: /\bunion\b/i, prose: /\bUNION\b/ },
  { word: 'INTERSECT', lesson: 'sql-5-6', code: /\bintersect\b/i, prose: /\bINTERSECT\b/ },
  { word: 'EXCEPT', lesson: 'sql-5-6', code: /\bexcept\b/i, prose: /\bEXCEPT\b/ },
  { word: 'RECURSIVE', lesson: 'sql-5-4', code: /\brecursive\b/i, prose: /\bRECURSIVE\b/ },
  { word: 'VIEW', lesson: 'sql-5-views', code: /\bview\b/i, prose: /\b(CREATE|DROP) VIEW\b/ },
  { word: 'OVER', lesson: 'sql-6-1', code: /\bover\s*\(/i, prose: /\bOVER\b/ },
  { word: 'PARTITION BY', lesson: 'sql-6-2', code: /\bpartition\s+by\b/i, prose: /\bPARTITION BY\b/ },
  { word: 'ROW_NUMBER', lesson: 'sql-6-3', code: /\b(row_number|dense_rank|rank)\s*\(/i, prose: /\b(ROW_NUMBER|DENSE_RANK|RANK)\b/ },
  { word: 'NTILE', lesson: 'sql-6-4', code: /\bntile\s*\(/i, prose: /\bNTILE\b/ },
  { word: 'ROWS BETWEEN', lesson: 'sql-6-5', code: /\b(rows|range)\s+between\b|\bunbounded\b|\bpreceding\b|\bfollowing\b/i, prose: /\b(UNBOUNDED|PRECEDING|FOLLOWING)\b/ },
  { word: 'LAG', lesson: 'sql-6-6', code: /\b(lag|lead)\s*\(/i, prose: /\b(LAG|LEAD)\b/ },
  { word: 'date functions', lesson: 'sql-7-1', code: /\b(strftime|julianday|date|datetime)\s*\(/i, prose: /\b(STRFTIME|JULIANDAY|DATETIME)\b/ },
  { word: 'text functions', lesson: 'sql-7-3', code: /\b(upper|lower|trim|ltrim|rtrim|substr|substring|replace|length|instr)\s*\(|\|\|/i, prose: /\b(UPPER|LOWER|TRIM|LTRIM|RTRIM|SUBSTR|INSTR|LENGTH)\b/ },
  { word: 'CAST', lesson: 'sql-7-3', code: /\bcast\s*\(/i, prose: /\bCAST\b/ },
  { word: 'CREATE TABLE', lesson: 'sql-8-ddl', code: /\bcreate\s+(temp\s+|temporary\s+)?table\b/i, prose: /\bCREATE TABLE\b/ },
  { word: 'ALTER TABLE', lesson: 'sql-8-ddl', code: /\balter\s+table\b/i, prose: /\bALTER TABLE\b/ },
  { word: 'DROP TABLE', lesson: 'sql-8-ddl', code: /\bdrop\s+table\b/i, prose: /\bDROP TABLE\b/ },
  { word: 'PRIMARY KEY', lesson: 'sql-8-3', code: /\bprimary\s+key\b/i, prose: /\bPRIMARY KEY\b/ },
  { word: 'INSERT', lesson: 'sql-8-1', code: /\binsert\b/i, prose: /\bINSERT\b/ },
  { word: 'UPDATE', lesson: 'sql-8-1', code: /\bupdate\b/i, prose: /\bUPDATE\b/ },
  { word: 'DELETE', lesson: 'sql-8-1', code: /\bdelete\b/i, prose: /\bDELETE\b/ },
  { word: 'UNIQUE', lesson: 'sql-8-3', code: /\bunique\b/i, prose: /\bUNIQUE\b/ },
  { word: 'CHECK', lesson: 'sql-8-2', code: /\bcheck\s*\(/i, prose: /\bCHECK\b/ },
  { word: 'DEFAULT', lesson: 'sql-8-2', code: /\bdefault\b/i, prose: /\bDEFAULT\b/ },
  { word: 'FOREIGN KEY', lesson: 'sql-8-4', code: /\bforeign\s+key\b|\breferences\b/i, prose: /\b(FOREIGN KEY|REFERENCES)\b/ },
  // 8.3 All types of keys explains SQLite's INSERT OR IGNORE (skip a row that breaks a key); 8.6 Upserts teaches the rest
  { word: 'INSERT OR IGNORE', lesson: 'sql-8-3', code: /\binsert\s+or\s+ignore\b/i, prose: /\bINSERT OR IGNORE\b/ },
  { word: 'ON CONFLICT', lesson: 'sql-8-5', code: /\bon\s+conflict\b|\bexcluded\.|\binsert\s+or\s+replace\b/i, prose: /\b(ON CONFLICT|EXCLUDED|INSERT OR REPLACE)\b/ },
  { word: 'transactions', lesson: 'sql-8-6', code: /\b(begin|commit|rollback|savepoint)\b/i, prose: /\b(BEGIN|COMMIT|ROLLBACK|SAVEPOINT)\b/ },
  { word: 'INDEX', lesson: 'sql-9-1', code: /\bindex\b/i, prose: /\bCREATE (UNIQUE )?INDEX\b/ },
  // 9.1 How an index works introduces EXPLAIN QUERY PLAN (SCAN or SEARCH); 9.4 Reading a query plan goes deeper
  { word: 'EXPLAIN', lesson: 'sql-9-1', code: /\bexplain\b/i, prose: /\bEXPLAIN\b/ },
  { word: 'OFFSET', lesson: 'sql-10-3', code: /\boffset\b/i, prose: /\bOFFSET\b/ },
];

/** The line 1.1 ends its server step with (plan: "1.1 add the line You will learn each part of this later."): the query
 *  that step types is a marked preview of the whole course, so its typed SQL is not checked. Only Watch steps can use
 *  it, and the test keeps it to lesson 1.1. */
export const PREVIEW = 'You will learn each part of this later.';

/** A sentence that clearly says it is a forward mention in plain English (a chapter list line, "Chapter 2: Filtering
 *  and NULL", names what is coming). */
export const FORWARD = /^\s*Chapter \d+: |\b(later|lessons? (on|ahead|from now)|next lessons?|next chapter|coming up|in chapter \d+|chapter \d+ (shows|teaches|covers)|you will (learn|meet|see)|you'll (learn|meet|see)|comes? later|is for later)\b/i;

const SENTENCE = /[^.!?\n]+(?:[.!?]+(?=\s|$)|\n|$)/g;
// Strings, comments and quoted names in code are not SQL words ('Pune OR Goa' is a value).
const stripCode = (sql) => String(sql).replace(/--[^\n]*/g, ' ').replace(/'(?:[^']|'')*'/g, "''").replace(/"[^"]*"/g, '""');

/** The words of TEACHES a piece of code uses. */
export function wordsInCode(sql) {
  const text = stripCode(sql);
  return TEACHES.filter((k) => k.code.test(text)).map((k) => k.word);
}

/** The words a piece of prose uses as SQL: inside `backticks` (as code), and UPPERCASE tokens outside a sentence that
 *  marks a plain-English forward mention. */
export function wordsInProse(text) {
  const s = String(text || '');
  const out = new Set();
  for (const m of s.matchAll(/`([^`]+)`/g)) for (const w of wordsInCode(m[1])) out.add(w);
  const rest = s.replace(/`[^`]+`/g, ' ').replace(/'(?:[^'\n]){0,40}'/g, "''");
  for (const sentence of rest.match(SENTENCE) || []) {
    if (FORWARD.test(sentence)) continue;
    for (const k of TEACHES) if (k.prose && k.prose.test(sentence)) out.add(k.word);
  }
  return [...out];
}

/** Is a quiz option SQL code ("SELECT name FROM students;")? A list of clause names ("SELECT, FROM, WHERE") is too. */
export const looksLikeCode = (s) => /^\s*(SELECT|WITH|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|BEGIN|EXPLAIN)\b/.test(String(s)) || /;\s*$/.test(String(s));

/** keyword -> its teaching place (index in the course order), from lessonsInOrder ([{id}]). */
export function teachingPlaces(order) {
  const at = new Map(order.map((l, i) => [l.id, i]));
  const out = new Map();
  for (const k of TEACHES) {
    if (!at.has(k.lesson)) throw new Error(`TEACHES ${k.word}: no lesson ${k.lesson} in the course order`);
    out.set(k.word, at.get(k.lesson));
  }
  return out;
}

/** The violations in a list of pieces [{ file, path, place, kind: 'code' | 'prose', text }]: [{ file, path, word,
 *  place, taught }] where the word is taught after the piece's place. */
export function violations(pieces, places) {
  const out = [];
  for (const p of pieces) {
    if (p.preview) continue;
    const words = p.kind === 'code' ? wordsInCode(p.text) : wordsInProse(p.text);
    for (const w of words) {
      const taught = places.get(w);
      if (taught > p.place) out.push({ file: p.file, path: p.path, word: w, place: p.place, taught });
    }
  }
  return out;
}

/* ---------- turning content files into pieces ---------- */

// Hidden checkers students never see (see the top of this file).
const HIDDEN = new Set(['verify', 'exec', 'checks', 'expect', 'when', 'answer', 'id', 'lesson', 'chapter', 'course',
  'topic', 'scene', 'label', 'practice', 'needs', 'level', 'engine', 'kind', 'type', 'tables', 'columns', 'rows',
  'result', 'marks', 'links', 'show', 'ordered', 'orderMatters', 'db', 'display', 'arch', 'video', 'minutes', 'n']);
// Fields that hold SQL code.
const CODE = new Set(['sql', 'starter', 'solution', 'code', 'query']);

/** Walks a content object and yields its student-visible strings as pieces. A step's own `sql` (its hidden result
 *  check) is skipped; a `type` action's `sql` is what the student sees typed. */
export function piecesOf(obj, { file, place }) {
  const out = [];
  const walk = (x, path, key, parent, preview = false) => {
    if (typeof x === 'string') {
      // a step's own `sql` is its hidden check; a typed query (`type` action) and a picture's query are shown
      if (key === 'sql' && parent && parent.type !== 'type' && !('tables' in parent)) return;
      const kind = CODE.has(key) || (key === 'answer' && path.includes('tutorial')) || (key === 'options' && looksLikeCode(x)) ? 'code' : 'prose';
      out.push({ file, path, place, kind, text: x, preview: preview && kind === 'code' && /\.actions\.\d+\.sql$/.test(path) });
      return;
    }
    if (Array.isArray(x)) { x.forEach((v, i) => walk(v, `${path}.${i}`, key, parent, preview)); return; }
    if (x && typeof x === 'object') {
      if (x.type === 'check') return;
      const pv = preview || (/^steps\.\d+$/.test(path) && typeof x.text === 'string' && x.text.includes(PREVIEW));
      for (const [k, v] of Object.entries(x)) {
        const at = path ? `${path}.${k}` : k;
        if (k === 'checks' && Array.isArray(v)) { v.forEach((c, i) => c?.label && walk(c.label, `${at}.${i}.label`, 'label', c)); continue; }
        if (k === 'answer' && typeof v === 'string') { walk(v, at, k, x); continue; }
        if (HIDDEN.has(k)) continue;
        walk(v, at, k, x, pv);
      }
    }
  };
  walk(obj, '', '', null);
  return out;
}
