// nm7 Courses: the animation engine, pure functions only (no React, no browser APIs). A lesson is JSON data
// (content/courses/README.md has the format); this file turns its steps into scene states and animation frames.
//
// A scene state holds what is on screen: the sample tables (shown or not, each row with a mark), the query being
// typed, the result table, lines between rows, GROUP BY buckets and, for the architecture scene, the app screen,
// the server's SQL and the pill that flew last. Each step lists its new part as `actions` (and a Guess step its
// `reveal`, played after the answer). The state at the end of a step is every earlier action applied in order, so:
//   - jumping to a step shows the end state of the step before it at once (earlier parts jump to their end state),
//   - then only the step's own actions are played as frames (expand), each frame a whole state plus `fx`: the
//     short-lived animation of single things (a row loading in, a row landing, a shake, a crossed-out row ...),
//   - with prefers-reduced-motion nothing is expanded: the step's end state is shown (the same steps, no movement).
// An unknown action, table, row or column throws, so a typo in a lesson fails its test (lessons.test.js).

export { LABELS, LABEL_ALIASES, labelOf, withLabels } from './labels.js';
export const SCENES = ['tables', 'arch'];
/** Row marks: lit (picked or found), scan (the row being matched), match (green), miss (no match), dim, out (crossed
 *  out by a filter), gone (slid away), stale (old data on screen), fresh (just reloaded). */
export const MARKS = ['', 'lit', 'scan', 'match', 'miss', 'dim', 'out', 'gone', 'stale', 'fresh'];
export const BOXES = ['app', 'server', 'db'];
export const SCREENS = ['empty', 'skeleton', 'cards'];
/** Every action type the engine knows (README: "Actions"). */
export const ACTIONS = ['show', 'hide', 'type', 'highlight', 'mark', 'unmark', 'scan', 'link', 'result', 'clearResult',
  'emit', 'filter', 'group', 'rank', 'set', 'check', 'wait', 'pill', 'screen'];

const MS = { show: 260, perRow: 70, type: 34, erase: 14, hl: 700, mark: 380, scanStart: 320, scan: 360, link: 380,
  result: 320, shake: 520, land: 680, cross: 620, leave: 520, drop: 440, rank: 420, set: 760, pill: 1150, card: 130, unmark: 220 };
export const TIMING = MS;

const clone = (x) => JSON.parse(JSON.stringify(x));
const fail = (msg) => { throw new Error(`lesson engine: ${msg}`); };

/* ---------- the sample tables as SQL ---------- */

/** One value as an SQL literal: NULL, a number, 1 / 0 for true / false, else quoted text. */
export function sqlValue(v) {
  if (v === null || v === undefined) return 'NULL';
  if (typeof v === 'boolean') return v ? '1' : '0';
  if (typeof v === 'number') return Number.isFinite(v) ? String(v) : 'NULL';
  return `'${String(v).replace(/'/g, "''")}'`;
}

/* ---------- how a value shows in a result table ---------- */

// The SQL course's one rule for numbers in every result table (cheat sheets, coding question examples, lesson step
// tables, Try it, the course editor's result pane and Show tables), so a column never reads 9.4 on one row and 9 on
// the next. SQLite keeps 9.0 in a REAL column, but sql.js hands it to JavaScript as the number 9 and drops the ".0".
// So a column counts as REAL when it is one of the course databases' REAL columns (REAL_COLUMNS; content.test.js keeps
// the list equal to the databases' meta) or when any of its values has decimals. In a REAL column a whole number
// shows with one decimal place, as SQLite prints it (9.0); every other value shows as it is (9.4, 120.75, 'CSE'); a
// cell with no value shows NULL. Display only: checks compare the values themselves (lib/sql/sqlcore.js sameCell).
// It lives here because the lesson page already loads this file: a module of its own would be one more chunk.

/** The REAL columns of the 7 SQL course databases. */
export const REAL_COLUMNS = ['cgpa', 'interest_rate', 'rating'];

/** For each column, whether it holds decimals. columns: names (a "s.cgpa" header counts as cgpa); rows: arrays. */
export const realColumns = (columns, rows) => columns.map((c, j) => REAL_COLUMNS.includes(String(c).toLowerCase().split('.').pop())
  || rows.some((r) => typeof r?.[j] === 'number' && !Number.isInteger(r[j])));

/** One cell as text: NULL, a whole number in a REAL column with ".0", else the value as it is. */
export const cellText = (v, real) => (v == null ? 'NULL' : real && Number.isInteger(v) ? v.toFixed(1) : String(v));

/** CREATE TABLE and INSERT statements for the lesson's tables (Try it and the tests run on exactly this). */
export function setupSql(lesson) {
  return (lesson.tables || []).map((t) => {
    const cols = t.columns.map(([n, type]) => `${n} ${type || 'TEXT'}`).join(', ');
    const create = `CREATE TABLE ${t.name} (${cols});`;
    if (!t.rows.length) return create;
    const rows = t.rows.map((r) => `(${r.map(sqlValue).join(', ')})`).join(',\n');
    return `${create}\nINSERT INTO ${t.name} VALUES\n${rows};`;
  }).join('\n');
}

/* ---------- states ---------- */

export function initialState(lesson) {
  const tables = {};
  for (const t of lesson.tables || []) {
    tables[t.name] = { name: t.name, columns: t.columns.map(([n]) => n), shown: false,
      rows: t.rows.map((cells, i) => ({ id: `${t.name}:${i}`, cells: [...cells], st: '' })) };
  }
  return { tables, order: [], query: { text: '', hl: -1 }, server: '', result: null, links: [], buckets: null,
    arch: { screen: 'empty', pill: null }, seq: 0 };
}

const tableOf = (s, name) => (name === 'result' ? (s.result || fail('no result table yet')) : s.tables[name] || fail(`no table "${name}"`));
const rowAt = (t, i) => t.rows[i] || fail(`no row ${i} in ${t.name || 'result'}`);
const refId = (s, ref) => (Array.isArray(ref) && ref.length === 2 ? rowAt(tableOf(s, ref[0]), ref[1]).id : fail(`bad row reference ${JSON.stringify(ref)}`));
const colIndex = (t, col) => {
  const k = typeof col === 'number' ? col : t.columns.indexOf(col);
  return k >= 0 && k < t.columns.length ? k : fail(`no column "${col}" in ${t.name || 'result'}`);
};
const indexes = (a) => (Array.isArray(a.rows) ? a.rows : Number.isInteger(a.row) ? [a.row] : fail(`${a.type} needs rows`));
/** The result rows still on screen (a filtered row slides away and is gone). */
export const visibleRows = (result) => (result ? result.rows.filter((r) => r.st !== 'gone') : []);

const frame = (s, ms, fx = {}) => ({ s, ms, fx });

/** The frames of one action from state `s` (the last frame's state is the action's end state; [] for no change). */
export function expand(s0, a) {
  if (!a || typeof a !== 'object') fail('an action must be an object');
  const s = clone(s0);
  switch (a.type) {
    case 'show': {
      const t = tableOf(s, a.table);
      t.shown = true;
      if (!s.order.includes(a.table)) s.order.push(a.table);
      return [frame(s, MS.show + MS.perRow * t.rows.length, Object.fromEntries(t.rows.map((r) => [r.id, 'enter'])))];
    }
    case 'hide': {
      tableOf(s, a.table).shown = false;
      s.order = s.order.filter((n) => n !== a.table);
      return [frame(s, MS.unmark)];
    }
    case 'type': {
      const target = a.target || 'query';
      if (target !== 'query' && target !== 'server') fail(`type target "${target}"`);
      if (typeof a.sql !== 'string') fail('type needs sql');
      const old = target === 'query' ? s.query.text : s.server;
      let p = 0;
      while (p < old.length && p < a.sql.length && old[p] === a.sql[p]) p += 1;
      const frames = [];
      const put = (text, ms) => {
        const n = clone(s);
        if (target === 'query') n.query = { text, hl: -1 }; else n.server = text;
        frames.push(frame(n, ms, { [target]: 'typing' }));
      };
      for (let k = old.length - 4; k > p; k -= 4) put(old.slice(0, k), MS.erase);
      if (old.length > p) put(old.slice(0, p), MS.erase);
      for (let k = p + 2; k < a.sql.length; k += 2) put(a.sql.slice(0, k), MS.type);
      put(a.sql, MS.type * 4);
      return frames;
    }
    case 'highlight': {
      const lines = Array.isArray(a.lines) ? a.lines : [a.line ?? -1];
      const count = s.query.text ? s.query.text.split('\n').length : 0;
      return lines.map((l) => {
        if (l !== -1 && (!Number.isInteger(l) || l < 0 || l >= count)) fail(`no query line ${l}`);
        s.query.hl = l;
        return frame(clone(s), MS.hl, l >= 0 ? { [`q:${l}`]: 'hl' } : {});
      });
    }
    case 'mark': {
      const t = tableOf(s, a.table);
      const as = a.as ?? 'lit';
      if (!MARKS.includes(as)) fail(`mark "${as}"`);
      const rows = indexes(a).map((i) => rowAt(t, i));
      if (a.oneByOne) return rows.map((r) => { r.st = as; return frame(clone(s), MS.mark, { [r.id]: 'pop' }); });
      rows.forEach((r) => { r.st = as; });
      return [frame(s, MS.mark, Object.fromEntries(rows.map((r) => [r.id, 'pop'])))];
    }
    case 'unmark': {
      const names = a.table ? [a.table] : Object.keys(s.tables);
      names.forEach((n) => tableOf(s, n).rows.forEach((r) => { if (r.st !== 'gone') r.st = ''; }));
      if (!a.table || a.links) s.links = [];
      return [frame(s, MS.unmark)];
    }
    case 'scan': {
      const left = tableOf(s, a.table);
      const right = tableOf(s, a.against);
      const l = rowAt(left, a.row);
      const matches = a.matches || [];
      matches.forEach((m) => rowAt(right, m));
      l.st = 'scan';
      const frames = [frame(clone(s), MS.scanStart, { [l.id]: 'pop' })];
      right.rows.forEach((r, j) => {
        if (r.st === 'gone') return;
        const hit = matches.includes(j);
        if (hit) {
          r.st = 'match';
          if (a.link !== false) s.links.push({ from: l.id, to: r.id });
        }
        frames.push(frame(clone(s), MS.scan, { [r.id]: hit ? 'pop' : 'scanning', ...(hit && a.link !== false ? { [`${l.id}>${r.id}`]: 'draw' } : {}) }));
      });
      if (!matches.length) { l.st = 'miss'; frames.push(frame(clone(s), MS.shake, { [l.id]: 'shake' })); }
      return frames;
    }
    case 'link': {
      const from = refId(s, a.from);
      const to = refId(s, a.to);
      s.links.push({ from, to });
      return [frame(s, MS.link, { [`${from}>${to}`]: 'draw' })];
    }
    case 'result': {
      if (!Array.isArray(a.columns) || !a.columns.length) fail('result needs columns');
      s.result = { columns: [...a.columns], rows: [] };
      for (const cells of a.rows || []) {
        if (cells.length !== a.columns.length) fail('a result row has the wrong number of cells');
        s.result.rows.push({ id: `r${s.seq += 1}`, cells: [...cells], st: '' });
      }
      return [frame(s, MS.result, { result: 'in' })];
    }
    case 'clearResult': {
      s.result = null;
      return [frame(s, MS.unmark)];
    }
    case 'emit': {
      const res = tableOf(s, 'result');
      if (!Array.isArray(a.rows) || !a.rows.length) fail('emit needs rows');
      const froms = a.from == null ? [] : Array.isArray(a.from[0]) ? a.from : a.rows.map(() => a.from);
      const frames = [];
      a.rows.forEach((cells, k) => {
        if (cells.length !== res.columns.length) fail('an emitted row has the wrong number of cells');
        const from = froms[k] ? refId(s, froms[k]) : null;
        const src = froms[k] ? rowAt(tableOf(s, froms[k][0]), froms[k][1]) : null;
        if (a.miss && src && src.st !== 'miss') { // a scan that found nothing has shaken it already
          src.st = 'miss';
          frames.push(frame(clone(s), MS.shake, { [src.id]: 'shake' }));
        }
        const id = `r${s.seq += 1}`;
        res.rows.push({ id, cells: [...cells], st: a.miss ? 'miss' : '', ...(from ? { from } : {}) });
        frames.push(frame(clone(s), MS.land, { [id]: 'land', count: 'bump' }));
      });
      return frames;
    }
    case 'filter': {
      const t = tableOf(s, a.table || 'result');
      const rows = indexes(a).map((i) => rowAt(t, i));
      rows.forEach((r) => { r.st = 'out'; });
      const crossed = frame(clone(s), MS.cross, Object.fromEntries(rows.map((r) => [r.id, 'cross'])));
      rows.forEach((r) => { r.st = 'gone'; });
      return [crossed, frame(s, MS.leave, { ...Object.fromEntries(rows.map((r) => [r.id, 'leave'])), count: 'bump' })];
    }
    case 'group': {
      const t = tableOf(s, a.table);
      const k = colIndex(t, a.by);
      s.buckets = { table: a.table, by: t.columns[k], groups: [] };
      return t.rows.filter((r) => r.st !== 'gone').map((r) => {
        const key = r.cells[k];
        let g = s.buckets.groups.find((x) => x.key === key);
        if (!g) { g = { key, rows: [] }; s.buckets.groups.push(g); }
        g.rows.push({ id: `b:${r.id}`, cells: [...r.cells] });
        r.st = 'dim';
        return frame(clone(s), MS.drop, { [`b:${r.id}`]: 'drop' });
      });
    }
    case 'rank': {
      const res = tableOf(s, 'result');
      if (!a.column || !Array.isArray(a.values)) fail('rank needs column and values');
      let k = res.columns.indexOf(a.column);
      if (k < 0) { res.columns.push(a.column); res.rows.forEach((r) => r.cells.push(null)); k = res.columns.length - 1; }
      const rows = visibleRows(res);
      if (a.values.length !== rows.length) fail('rank needs one value per result row');
      return rows.map((r, i) => { r.cells[k] = a.values[i]; return frame(clone(s), MS.rank, { [`${r.id}:${k}`]: 'pop' }); });
    }
    case 'set': {
      const t = tableOf(s, a.table);
      const r = rowAt(t, a.row);
      const k = colIndex(t, a.col);
      r.cells[k] = a.value;
      return [frame(s, MS.set, { [`${r.id}:${k}`]: 'flash' })];
    }
    case 'check':
      if (typeof a.sql !== 'string' || !a.sql.trim()) fail('check needs sql');
      return [];
    case 'wait':
      return [frame(s, Math.max(0, Math.min(4000, Number(a.ms) || 600)))];
    case 'pill': {
      if (!BOXES.includes(a.from) || !BOXES.includes(a.to) || a.from === a.to) fail(`pill from "${a.from}" to "${a.to}"`);
      if (!a.text) fail('pill needs text');
      s.arch.pill = { text: a.text, from: a.from, at: a.to, n: (s0.arch.pill?.n || 0) + 1 };
      return [frame(s, MS.pill, { pill: 'fly' })];
    }
    case 'screen': {
      if (!SCREENS.includes(a.as)) fail(`screen "${a.as}"`);
      s.arch.screen = a.as;
      const cards = a.as === 'cards' ? visibleRows(tableOf(s, 'result')) : [];
      return [frame(s, MS.result + MS.card * cards.length, a.as === 'cards' ? Object.fromEntries(cards.map((r) => [r.id, 'pop'])) : { screen: 'in' })];
    }
    default:
      return fail(`unknown action "${a.type}"`);
  }
}

/** The state after one action (its last frame), and after a list of actions. */
export function apply(s, a) {
  const f = expand(s, a);
  return f.length ? f[f.length - 1].s : s;
}
export const applyAll = (s, actions = []) => actions.reduce(apply, s);

/** Frames for a list of actions: [{ s, ms, fx }] in order. */
export function framesOf(s, actions = []) {
  const out = [];
  let cur = s;
  for (const a of actions) {
    const f = expand(cur, a);
    out.push(...f);
    if (f.length) cur = f[f.length - 1].s;
  }
  return out;
}

/** Per step { before, pre, end }: the state when the step starts, after its actions, and after its reveal (a Guess
 *  step's reveal is played once it is answered; pre === end without one). */
export function buildStates(lesson) {
  let cur = initialState(lesson);
  return (lesson.steps || []).map((st) => {
    const before = cur;
    const pre = applyAll(before, st.actions);
    const end = applyAll(pre, st.reveal);
    cur = end;
    return { before, pre, end };
  });
}

/** What the tests verify, in order (lessons.test.js runs them in sql.js on the lesson's tables):
 *   { kind: 'exec', step, sql }                     a step's data change (UPDATE ...), run before its checks
 *   { kind: 'check', step, sql, ordered, result }   a step's `sql` (its end state) or a `check` action (that moment):
 *                                                   the result on screen must be exactly the query's rows
 *   { kind: 'table', step, name, columns, rows }    every table on screen at the end of a step holds the real rows
 *   { kind: 'guess', step, sql, answer }            a Guess with `verify`: its right option is the query's value */
export function checksOf(lesson) {
  const out = [];
  let cur = initialState(lesson);
  (lesson.steps || []).forEach((st, step) => {
    if (st.exec) out.push({ kind: 'exec', step, sql: st.exec });
    if (st.guess?.verify) out.push({ kind: 'guess', step, sql: st.guess.verify, answer: st.guess.options[st.guess.answer] });
    for (const a of [...(st.actions || []), ...(st.reveal || [])]) {
      cur = apply(cur, a);
      if (a.type === 'check') out.push({ kind: 'check', step, sql: a.sql, ordered: a.ordered ?? !!lesson.ordered, result: shownResult(cur) });
    }
    if (st.sql) out.push({ kind: 'check', step, sql: st.sql, ordered: st.ordered ?? !!lesson.ordered, result: shownResult(cur) });
    for (const name of cur.order) {
      const t = cur.tables[name];
      out.push({ kind: 'table', step, name, columns: t.columns, rows: t.rows.map((r) => r.cells) });
    }
  });
  return out;
}

/** The result table as shown: { columns, rows } of the rows still on screen (null when there is none). */
export function shownResult(s) {
  return s.result ? { columns: [...s.result.columns], rows: visibleRows(s.result).map((r) => [...r.cells]) } : null;
}

/** How many steps change the result without a `sql` check (must be 0: every displayed result is verified). */
export function uncheckedResults(lesson) {
  const bad = [];
  let cur = initialState(lesson);
  (lesson.steps || []).forEach((st, step) => {
    let checkedAt = null;
    for (const a of [...(st.actions || []), ...(st.reveal || [])]) {
      const next = apply(cur, a);
      if (a.type === 'check') checkedAt = JSON.stringify(shownResult(cur));
      cur = next;
    }
    const before = step === 0 ? null : JSON.stringify(shownResult(applyAll(initialState(lesson), (lesson.steps || []).slice(0, step).flatMap((x) => [...(x.actions || []), ...(x.reveal || [])]))));
    const now = JSON.stringify(shownResult(cur));
    if (now !== before && now !== 'null' && !st.sql && checkedAt !== now) bad.push(step);
  });
  return bad;
}
