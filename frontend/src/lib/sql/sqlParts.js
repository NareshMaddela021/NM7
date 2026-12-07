// SQL Debug, part 2: Run selected and Run a CTE. A small top-level scanner over SQL text (brackets, 'strings',
// "identifiers", `identifiers`, [identifiers], -- and /* */ comments) that finds the CTE names of a WITH query and
// turns a selection in the editor into one runnable, read-only SELECT. No browser APIs here.

/** The message for a selection that is not one whole query. */
export const SELECT_FULL = 'Select a full SELECT to run.';
/** The message for a selection that would change the tables. */
export const READ_ONLY = 'Run selected only runs a SELECT (or WITH ... SELECT); it never changes the tables.';
const WRITES = new Set(['INSERT', 'UPDATE', 'DELETE', 'REPLACE', 'CREATE', 'DROP', 'ALTER', 'PRAGMA', 'ATTACH', 'DETACH', 'VACUUM', 'REINDEX', 'ANALYZE', 'BEGIN', 'COMMIT', 'END', 'ROLLBACK', 'SAVEPOINT', 'RELEASE', 'UPSERT']);

/** Splits SQL into tokens { t: 'ws' | 'comment' | 'str' | 'qid' | 'word' | 'punct', v, at, end, depth } (depth: the
 *  bracket depth the token sits at; a '(' has the depth outside it). null when a string, quoted identifier or block
 *  comment is not closed, or the round brackets do not balance. */
export function scanSql(src) {
  const s = String(src ?? '');
  const out = [];
  let i = 0;
  let depth = 0;
  const closeAt = (close, from, doubled) => { // index after the closing quote, or -1; '' inside counts as one
    let j = from;
    while (j < s.length) {
      if (s[j] === close) { if (doubled && s[j + 1] === close) { j += 2; continue; } return j + 1; }
      j += 1;
    }
    return -1;
  };
  const push = (t, end) => { out.push({ t, v: s.slice(i, end), at: i, end, depth }); i = end; };
  while (i < s.length) {
    const c = s[i];
    const d = s[i + 1];
    if (/\s/.test(c)) { let j = i; while (j < s.length && /\s/.test(s[j])) j += 1; push('ws', j); continue; }
    if (c === '-' && d === '-') { const j = s.indexOf('\n', i); push('comment', j < 0 ? s.length : j); continue; }
    if (c === '/' && d === '*') { const j = s.indexOf('*/', i + 2); if (j < 0) return null; push('comment', j + 2); continue; }
    if (c === "'" || c === '"' || c === '`' || c === '[') {
      const j = c === '[' ? closeAt(']', i + 1, false) : closeAt(c, i + 1, true);
      if (j < 0) return null;
      push(c === "'" ? 'str' : 'qid', j);
      continue;
    }
    if (/[\w$]/.test(c) || c > '\u007f') { let j = i; while (j < s.length && (/[\w$]/.test(s[j]) || s[j] > '\u007f')) j += 1; push('word', j); continue; }
    if (c === ')') { depth -= 1; if (depth < 0) return null; }
    push('punct', i + 1);
    if (c === '(') depth += 1;
  }
  return depth === 0 ? out : null;
}

const code = (tokens) => tokens.filter((x) => x.t !== 'ws' && x.t !== 'comment');
const kw = (x, w) => x?.t === 'word' && x.v.toUpperCase() === w;
const unquote = (x) => (x.t === 'qid' ? (x.v[0] === '[' ? x.v.slice(1, -1) : x.v.slice(1, -1).replace(x.v[0] === '"' ? /""/g : /``/g, x.v[0])) : x.v);
/** The index (in toks) of the ')' that closes the '(' at toks[k], or -1. */
const closing = (toks, k) => {
  for (let j = k + 1; j < toks.length; j += 1) if (toks[j].v === ')' && toks[j].depth === toks[k].depth) return j;
  return -1;
};

/** The CTEs of a query that starts with WITH (comments before it are fine):
 *  { recursive, ctes: [{ name, raw, at, end }], from, main } (raw: the name as typed; at / end: where the CTE starts
 *  and where its closing bracket ends in the text; from: where the first CTE starts; main: the first word after the
 *  CTEs, e.g. SELECT), or null when it does not start with WITH or cannot be read safely. */
export function cteNames(sql) {
  const all = scanSql(sql);
  if (!all) return null;
  const t = code(all);
  if (!kw(t[0], 'WITH')) return null;
  let k = 1;
  const recursive = kw(t[k], 'RECURSIVE');
  if (recursive) k += 1;
  const ctes = [];
  for (;;) {
    const n = t[k];
    if (!n || (n.t !== 'word' && n.t !== 'qid') || n.depth !== 0) return null;
    if (n.t === 'word' && ['AS', 'SELECT', 'WITH', 'RECURSIVE'].includes(n.v.toUpperCase())) return null;
    k += 1;
    if (t[k]?.v === '(') { // a column list: name(a, b)
      const j = closing(t, k);
      if (j < 0) return null;
      k = j + 1;
    }
    if (!kw(t[k], 'AS')) return null;
    k += 1;
    if (kw(t[k], 'NOT')) k += 1;
    if (kw(t[k], 'MATERIALIZED')) k += 1;
    if (t[k]?.v !== '(') return null;
    const j = closing(t, k);
    if (j < 0 || j === k + 1) return null; // no body
    const name = unquote(n);
    if (!name || ctes.some((c) => c.name.toLowerCase() === name.toLowerCase())) return null;
    ctes.push({ name, raw: n.v, at: n.at, end: t[j].end });
    k = j + 1;
    if (t[k]?.v === ',') { k += 1; continue; }
    break;
  }
  const main = t[k]?.t === 'word' ? t[k].v.toUpperCase() : '';
  if (!main) return null;
  return { recursive, ctes, from: ctes[0].at, main };
}

/** The query that shows one CTE's rows: WITH [RECURSIVE] <every CTE up to and including it> SELECT * FROM <name>. */
export function cteQuery(sql, info, i) {
  const c = info?.ctes?.[i];
  if (!c) return '';
  return `WITH ${info.recursive ? 'RECURSIVE ' : ''}${String(sql).slice(info.from, c.end)}\nSELECT * FROM ${c.raw}`;
}

/** A selection made runnable: comments and spaces at the ends, one trailing semicolon and the brackets around a
 *  selected subquery are dropped. -> { sql } | { error } (SELECT_FULL for a fragment, READ_ONLY for a change). */
export function normalizeSelection(text) {
  const all = scanSql(text);
  if (!all) return { error: SELECT_FULL };
  let t = code(all);
  if (t.length && t[t.length - 1].v === ';') t = t.slice(0, -1);
  while (t.length >= 2 && t[0].v === '(' && closing(t, 0) === t.length - 1) t = t.slice(1, -1);
  if (!t.length) return { error: SELECT_FULL };
  const base = t[0].depth;
  const first = t[0].t === 'word' ? t[0].v.toUpperCase() : '';
  if (WRITES.has(first)) return { error: READ_ONLY };
  if (t.some((x) => x.v === ';' && x.depth === base)) return { error: SELECT_FULL }; // more than one statement
  const sql = String(text).slice(t[0].at, t[t.length - 1].end);
  if (first === 'SELECT') return { sql };
  if (first === 'WITH') {
    const info = cteNames(sql);
    if (!info) return { error: SELECT_FULL };
    if (WRITES.has(info.main)) return { error: READ_ONLY };
    return info.main === 'SELECT' ? { sql } : { error: SELECT_FULL };
  }
  return { error: SELECT_FULL };
}
