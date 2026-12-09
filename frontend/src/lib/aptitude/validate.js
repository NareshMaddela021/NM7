// Checks one Placement aptitude topic file (the same rules as scripts/aptitude/build_topic.py, minus the maths):
// used by content/aptitude/aptitudeTopics.test.js on every questions/*.json in the app. Returns a list of problems
// (empty = fine). Not imported by the app.
import TOPICS_FILE from '../../content/aptitude/topics.json';

export const BANNED_WORDS = /indiabix|prepinsta|geeksforgeeks|javatpoint|lofoya|sawaal|freshersworld|asked by \w|https?:|www\./i;
// the same characters noEmoji.test.js bans: arrows, symbols used as icons, emoji, VS16, keycap
export const BANNED_CHARS = /[\u2190-\u21FF\u2300-\u23FF\u2460-\u24FF\u25A0-\u25FF\u2600-\u27BF\u2900-\u297F\u2B00-\u2BFF\u{1F000}-\u{1FAFF}]|\uFE0F|\u20E3/u;
const LEVEL = { e: 'easy', m: 'medium', h: 'hard' };
const TEXT_KEYS = ['text', 'solution', 'shortcut'];
/** A pseudocode snippet: shown as written in a monospace block, so it must fit a phone (see build_topic.py). */
export const CODE_LIMITS = { lines: 40, width: 72 };
const CHARTS = ['bar', 'line', 'pie'];

/** The option as compared for "distinct": lower case, no spaces, commas, rupee signs or a final full stop. */
export const normOption = (s) => String(s).toLowerCase().replace(/rs\.?|₹|inr/g, '').replace(/[\s,]/g, '').replace(/\.$/, '');

function checkData(q, say) {
  const d = q.data;
  if (!d || typeof d !== 'object') return say('data must be { table } or { chart }');
  if (d.table) {
    const t = d.table;
    if (!Array.isArray(t.columns) || t.columns.length < 2) say('table needs 2+ columns');
    if (!Array.isArray(t.rows) || !t.rows.length) say('table needs rows');
    for (const r of t.rows || []) if (!Array.isArray(r) || r.length !== (t.columns || []).length) say('a table row has the wrong number of cells');
    if (!t.caption) say('table needs a caption');
  }
  if (d.chart) {
    const c = d.chart;
    if (!CHARTS.includes(c.type)) say(`chart type must be ${CHARTS.join(' / ')}`);
    if (!c.title) say('chart needs a title');
    if (!Array.isArray(c.labels) || c.labels.length < 2) say('chart needs 2+ labels');
    if (!Array.isArray(c.series) || !c.series.length) say('chart needs a series');
    if (c.type === 'pie' && (c.series || []).length !== 1) say('a pie chart has exactly one series');
    for (const s of c.series || []) {
      if (!s.name) say('every series needs a name');
      if (!Array.isArray(s.values) || s.values.length !== (c.labels || []).length) say(`series ${s.name} needs one value per label`);
      if ((s.values || []).some((v) => typeof v !== 'number' || !Number.isFinite(v) || v < 0)) say(`series ${s.name} values must be numbers >= 0`);
    }
  }
  if (!d.table && !d.chart) say('data must be { table } or { chart }');
}

function checkCode(code, say) {
  if (typeof code !== 'string' || !code.trim()) return say('a pseudocode question needs code');
  const lines = code.split('\n');
  if (code.includes('\t') || lines.length > CODE_LIMITS.lines || lines.some((l) => l.length > CODE_LIMITS.width) || code !== code.replace(/^\n+|\n+$/g, '')) {
    say(`code: no tabs, at most ${CODE_LIMITS.lines} lines of at most ${CODE_LIMITS.width} characters, no blank first or last line`);
  }
}

/** Problems in one topic file. full: also the planned counts (40 / 40 / 20, or the topic's own "plan") and the answer
 *  spread (off for the test fixture). */
export function checkTopicFile(list, topic, { full = true, passages = {}, meta: given = null } = {}) {
  const out = [];
  const meta = given || TOPICS_FILE.topics.find((t) => t.id === topic); // given: a course-only topic (content/aptitude/extra)
  if (!meta) return [`${topic}: not a planned topic`];
  if (!Array.isArray(list)) return [`${topic}: the file must be a list`];
  const ids = new Set(list.map((q) => q.id));
  if (ids.size !== list.length) out.push(`${topic}: repeated ids`);
  const idRe = new RegExp(`^apt-${topic}-([emh])(\\d+)$`);
  const plan = meta.plan || TOPICS_FILE.plan;
  const di = meta.group === 'di';
  const code = meta.group === 'programming';
  const codeAllowed = code || meta.group === 'technical'; // technical questions may show SQL or a code snippet
  const rc = topic === 'reading-comprehension';
  if (full) {
    for (const lv of ['easy', 'medium', 'hard']) {
      const n = list.filter((q) => q.level === lv).length;
      if (n !== plan[lv]) out.push(`${topic}: ${n} ${lv} questions, planned ${plan[lv]}`);
    }
    for (const [k, lv] of Object.entries(LEVEL)) {
      for (let i = 1; i <= plan[lv]; i += 1) if (!ids.has(`apt-${topic}-${k}${i}`)) out.push(`${topic}: apt-${topic}-${k}${i} missing`);
    }
    const slots = [0, 0, 0, 0];
    list.forEach((q) => { if (Number.isInteger(q.answer)) slots[q.answer] = (slots[q.answer] || 0) + 1; });
    slots.forEach((n, k) => { const pct = n / Math.max(1, list.length); if (pct < 0.15 || pct > 0.35) out.push(`${topic}: answer ${'ABCD'[k]} is ${Math.round(pct * 100)}% of the topic (keep 15% to 35%)`); });
  }
  const perPassage = {};
  for (const q of list) {
    const say = (m) => out.push(`${q.id || '?'}: ${m}`);
    const m = idRe.exec(q.id || '');
    if (!m) { say(`id must look like apt-${topic}-e1`); continue; }
    if (q.topic !== topic) say('topic does not match the file');
    if (q.level !== LEVEL[m[1]]) say('level does not match the id');
    for (const k of TEXT_KEYS) if (typeof q[k] !== 'string' || !q[k].trim()) say(`${k} is missing`);
    if (!Array.isArray(q.options) || q.options.length !== 4) say('needs exactly 4 options');
    else {
      if (q.options.some((o) => typeof o !== 'string' || !o.trim())) say('an option is empty');
      if (new Set(q.options.map(normOption)).size !== 4) say('options are not distinct');
    }
    if (!Number.isInteger(q.answer) || q.answer < 0 || q.answer > 3) say('answer must be 0..3');
    if (!Array.isArray(q.hints) || q.hints.length !== 3 || q.hints.some((h) => typeof h !== 'string' || !h.trim())) say('needs 3 hints');
    const wrong = [0, 1, 2, 3].filter((k) => k !== q.answer);
    if (!q.mistake || !wrong.includes(q.mistake.option) || !String(q.mistake.text || '').trim()) say('mistake needs a wrong option and its text');
    const dk = Object.keys(q.distractors || {}).map(Number).sort();
    if (dk.join() !== wrong.join() || Object.values(q.distractors || {}).some((t) => !String(t).trim())) say('distractors must explain every wrong option');
    if (!Array.isArray(q.similar) || q.similar.length < 2 || q.similar.length > 3) say('needs 2 or 3 similar ids');
    for (const s of q.similar || []) if (s === q.id || !ids.has(s)) say(`similar ${s} is not another question in this topic`);
    if (!Number.isInteger(q.seconds) || q.seconds < 15 || q.seconds > 600) say('seconds must be 15..600');
    if (di) { if (!q.data) say('a DI question needs data'); else checkData(q, say); } else if (q.data) say('only DI questions carry data');
    if (code || (codeAllowed && q.code !== undefined)) checkCode(q.code, say); else if (q.code !== undefined) say('only pseudocode and technical questions carry code');
    if (rc) {
      if (!q.passage || !passages[q.passage]?.text) say(`passage ${q.passage} is not in passages/${topic}.json`);
      perPassage[q.passage] = (perPassage[q.passage] || 0) + 1;
    } else if (q.passage) say('only reading comprehension has passages');
    const all = JSON.stringify(q);
    if (BANNED_WORDS.test(all)) say(`names an outside site, a company or a link: ${all.match(BANNED_WORDS)[0]}`);
    if (BANNED_CHARS.test(all)) say('has an emoji, arrow or check mark');
  }
  if (rc && full) for (const [p, n] of Object.entries(perPassage)) if (n < 3 || n > 5) out.push(`${topic}: passage ${p} has ${n} questions (3 to 5)`);
  return out;
}
