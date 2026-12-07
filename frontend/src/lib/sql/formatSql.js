// The SQL Practice page's Format button, written here so no formatter has to load. It only changes the case of
// keywords and the spaces and line breaks between words: string literals ('it''s', E'..', $$..$$), quoted identifiers
// ("x", `x`, [x]) and comments (-- and /* */) are copied exactly as typed. Major clauses (WITH, SELECT, FROM, WHERE,
// GROUP BY, HAVING, ORDER BY, LIMIT, the JOIN kinds, UNION / INTERSECT / EXCEPT, VALUES, SET) start a new line, and a
// subquery or CTE body in brackets is indented by 2 spaces. Brackets that are not subqueries (function calls, IN
// lists, OVER (...)) stay on one line. Formatting twice gives the same text.

const KEYWORDS = new Set(`
  select from where group by having order limit offset join inner left right full outer cross natural on using as
  and or not in is null like ilike glob between exists case when then else end distinct all union intersect except
  with recursive asc desc insert into values update set delete create table view index drop alter add column
  primary key foreign references default unique check constraint over partition rows range unbounded preceding
  following current row nulls first last true false cast filter window if replace returning conflict do nothing
  interval escape collate any some lateral fetch next only ties
`.trim().split(/\s+/));

const JOIN_LEAD = new Set(['INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS', 'NATURAL']);
const BREAK_ALWAYS = new Set(['SELECT', 'WHERE', 'HAVING', 'LIMIT', 'UNION', 'INTERSECT', 'EXCEPT', 'VALUES', 'SET', 'WITH', 'INSERT', 'UPDATE', 'DELETE', 'WINDOW', 'RETURNING']);

/** Splits SQL into tokens: { t: 'ws' | 'line' | 'block' | 'str' | 'qid' | 'word' | 'punct', v }. Never loses text. */
export function tokenizeSql(src) {
  const s = String(src ?? '');
  const out = [];
  let i = 0;
  const push = (t, end) => { out.push({ t, v: s.slice(i, end) }); i = end; };
  const until = (close, from, doubled) => { // index after the closing quote; '' or "" inside count as one character
    let j = from;
    while (j < s.length) {
      if (s[j] === close) { if (doubled && s[j + 1] === close) { j += 2; continue; } return j + 1; }
      j += 1;
    }
    return s.length;
  };
  while (i < s.length) {
    const c = s[i];
    const d = s[i + 1];
    if (/\s/.test(c)) { let j = i; while (j < s.length && /\s/.test(s[j])) j += 1; push('ws', j); continue; }
    if (c === '-' && d === '-') { const j = s.indexOf('\n', i); push('line', j < 0 ? s.length : j); continue; }
    if (c === '/' && d === '*') { const j = s.indexOf('*/', i + 2); push('block', j < 0 ? s.length : j + 2); continue; }
    if ((c === 'E' || c === 'e') && d === "'" && !/[\w$]/.test(s[i - 1] || '')) { // PostgreSQL E'..' with \' inside
      let j = i + 2;
      while (j < s.length && s[j] !== "'") j += s[j] === '\\' ? 2 : 1;
      if (s[j + 1] === "'") { j = until("'", j + 2, true) - 1; }
      push('str', Math.min(s.length, j + 1));
      continue;
    }
    if (c === "'") { push('str', until("'", i + 1, true)); continue; }
    if (c === '"') { push('qid', until('"', i + 1, true)); continue; }
    if (c === '`') { push('qid', until('`', i + 1, true)); continue; }
    if (c === '[') { push('qid', until(']', i + 1, false)); continue; }
    if (c === '$') {
      const m = /^\$([A-Za-z_]\w*)?\$/.exec(s.slice(i));
      if (m) { const j = s.indexOf(m[0], i + m[0].length); push('str', j < 0 ? s.length : j + m[0].length); continue; }
    }
    if (/[\w$]/.test(c) || c > '\u007f') { let j = i; while (j < s.length && (/[\w$]/.test(s[j]) || s[j] > '\u007f')) j += 1; push('word', j); continue; }
    push('punct', i + 1);
  }
  return out;
}

const isCode = (tok) => tok && tok.t !== 'ws' && tok.t !== 'line' && tok.t !== 'block';

/** True when the editor holds no SQL at all: only spaces, comments or semicolons. */
export function isBlankSql(src) {
  return !tokenizeSql(src).some((tok) => isCode(tok) && tok.v !== ';');
}

/** The formatted SQL, ending with one new line ('' for empty text). */
export function formatSql(src) {
  const toks = tokenizeSql(String(src ?? '').replace(/\r\n?/g, '\n'));
  const nextCode = (k) => { for (let j = k + 1; j < toks.length; j += 1) if (isCode(toks[j])) return toks[j]; return null; };
  const up = (tok) => (tok?.t === 'word' ? tok.v.toUpperCase() : '');
  let out = '';
  let frames = [];      // one per open bracket: true when it holds a subquery (indented)
  let depth = 0;        // how many subquery brackets are open
  let pendingNL = 0;    // 1: a new line before the next token; 2: a blank line
  let space = false;    // the source had spaces before the next token
  let prev = null;      // the last token written (comments too)
  let last = null;      // the last code token written, and the one before it
  let last2 = null;
  const atLineStart = () => !out || out.endsWith('\n');
  const indent = () => '  '.repeat(depth);
  const newline = (n = 1) => { if (!out) return; out = out.replace(/[ \t]+$/, ''); out += n > 1 && !out.endsWith('\n\n') ? (out.endsWith('\n') ? '\n' : '\n\n') : out.endsWith('\n') ? '' : '\n'; };
  const inQuery = () => !frames.length || frames[frames.length - 1];

  for (let k = 0; k < toks.length; k += 1) {
    const tok = toks[k];
    if (tok.t === 'ws') {
      space = true;
      if (/\n/.test(tok.v) && (prev?.t === 'line' || prev?.t === 'block')) pendingNL = Math.max(pendingNL, 1);
      continue;
    }
    const word = up(tok);
    const afterDot = prev?.v === '.' && !space;
    let breakBefore = false;
    if (tok.t === 'word' && !afterDot && inQuery()) {
      const n = up(nextCode(k));
      const before = up(last);
      if (BREAK_ALWAYS.has(word)) breakBefore = !(word === 'UPDATE' && before === 'DO'); // ON CONFLICT DO UPDATE SET
      else if (word === 'FROM') breakBefore = before !== 'DELETE' && !(before === 'DISTINCT' && ['IS', 'NOT'].includes(up(last2)));
      else if (word === 'GROUP' || word === 'ORDER') breakBefore = n === 'BY';
      else if (JOIN_LEAD.has(word)) breakBefore = n === 'JOIN' || n === 'OUTER';
      else if (word === 'JOIN') breakBefore = !JOIN_LEAD.has(before) && before !== 'OUTER';
    }
    if (tok.v === ')' && frames.length) {
      const sub = frames.pop();
      if (sub) { depth -= 1; pendingNL = 0; newline(); out += indent(); }
    }
    if (breakBefore || pendingNL) {
      newline(breakBefore ? Math.max(1, pendingNL) : pendingNL);
      out += indent();
    } else if (out && !atLineStart()) {
      const v = tok.v;
      const noSpace = v === ')' || v === ',' || v === ';' || prev?.v === '(';
      if (!noSpace && (space || prev?.v === ',')) out += ' ';
    } else if (atLineStart()) out += indent();
    pendingNL = 0;
    space = false;

    if (tok.t === 'word' && !afterDot && KEYWORDS.has(tok.v.toLowerCase())) out += word;
    else out += tok.v;

    if (tok.v === '(') {
      const n = up(nextCode(k));
      const sub = n === 'SELECT' || n === 'WITH';
      frames.push(sub);
      if (sub) depth += 1;
    }
    if (tok.t === 'line') pendingNL = 1;
    if (tok.v === ';') { frames = []; depth = 0; pendingNL = 2; }
    if (tok.v === ',' && /\n *\),$/.test(out)) pendingNL = 1; // a CTE ends: "), next AS (" goes on a new line
    if (isCode(tok)) { last2 = last; last = tok; }
    prev = tok;
  }
  out = out.split('\n').map((l) => l.replace(/[ \t]+$/, '')).join('\n').replace(/\n{3,}/g, '\n\n').trim();
  return out ? `${out}\n` : '';
}
