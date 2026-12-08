// Mock company tests: the pieces the pages share. The server (backend/app/seek/mock) runs the test: it picks the
// questions, keeps the section clock, refuses late answers and marks everything; the browser only shows what it gets,
// counts down from the time left the server sent, and autosaves.
import { aptTopicById } from '../aptitude';
import { topicById as codingTopicById } from '../coding';
import { sqlTopicById } from '../sql';

/** The palette states of a question: flagged for review, answered, skipped (seen, no answer) or not visited yet. */
export const PALETTE = [
  ['answered', 'Answered'],
  ['skipped', 'Skipped'],
  ['flagged', 'Flagged for review'],
  ['not-visited', 'Not visited'],
];

/** One question's palette state. A flagged question counts as flagged whether answered or not. */
export function paletteState(item) {
  if (item.flagged) return 'flagged';
  if (item.choice !== null && item.choice !== undefined) return 'answered';
  return item.visited ? 'skipped' : 'not-visited';
}

/** { answered, skipped, flagged, 'not-visited' } for a section's items. */
export function paletteCounts(items) {
  const out = Object.fromEntries(PALETTE.map(([k]) => [k, 0]));
  for (const x of items) out[paletteState(x)] += 1;
  return out;
}

/** The question map's own state (the map marks a flag separately): 'answered', 'skipped' or undefined. */
export const mapState = (x) => (x.choice !== null && x.choice !== undefined ? 'answered' : x.visited ? 'skipped' : undefined);

/** The local moment a section ends: the time left the server sent, counted from when its answer arrived. Only this
 *  difference is used, never the browser's own date, so a wrong clock on the phone changes nothing. */
export const endsAt = (remainingMs, receivedAt) => receivedAt + Math.max(0, Number(remainingMs) || 0);
/** Whole seconds left until `end` (0 once it has passed). */
export const secondsLeft = (end, nowMs) => Math.max(0, Math.ceil((end - nowMs) / 1000));

export const KIND_NAME = { aptitude: 'Aptitude', verbal: 'Verbal', coding: 'Coding', sql: 'SQL', essay: 'Essay' };

/** The kinds a test card lists: a coding section with an SQL question lists SQL too. */
export const testKinds = (sections) => [...new Set(sections.flatMap((s) => (s.sql ? (s.count > s.sql ? [s.kind, 'sql'] : ['sql']) : [s.kind])))].map((k) => KIND_NAME[k]);

/** A section's size for the card: "20", "2 problems", "1 problem, 1 SQL query" or "1 essay". */
export function sectionSize(s) {
  if (s.kind === 'essay') return `${s.count} ${s.count === 1 ? 'essay' : 'essays'}`;
  if (s.kind !== 'coding') return String(s.count);
  const code = s.count - (s.sql || 0);
  const parts = [];
  if (code) parts.push(`${code} ${code === 1 ? 'problem' : 'problems'}`);
  if (s.sql) parts.push(`${s.sql} SQL ${s.sql === 1 ? 'query' : 'queries'}`);
  return parts.join(', ');
}

/** The line under a company pattern-style test's title. Text only: no logo or branding. */
export const affiliationNote = (company) => (company ? `Pattern-style practice test, not affiliated with ${company}. Based on reported 2026 patterns; real tests may differ.` : '');

/** "Not included yet: Essay, Communication round." (empty when the test has everything). */
export const notIncludedLine = (list) => (list?.length ? `Not included yet: ${list.join(', ')}.` : '');

/** The section indexes that share section idx's timer (its block), or just idx. */
export function blockOf(sections, idx) {
  const b = sections?.[idx]?.block;
  if (!b) return [idx];
  return sections.map((s, i) => (s.block === b ? i : -1)).filter((i) => i >= 0);
}

/** A test card's rows: each section, with the sections of a shared-timer block marked so the time cell spans them. */
export function sectionRows(test) {
  const blocks = Object.fromEntries((test.blocks || []).map((b) => [b.id, b]));
  return test.sections.map((s, k) => {
    const b = s.block ? blocks[s.block] : null;
    const first = !b || test.sections[k - 1]?.block !== s.block;
    const span = b ? test.sections.filter((x) => x.block === s.block).length : 1;
    return { ...s, blockName: b?.name || '', first, span };
  });
}

/** My finished attempts per test, for the history: the best score, the last few percentages (oldest first, for the
 *  trend) and how many. `attempts` come newest first; a running attempt has no score yet and is left out. Tests in the
 *  order of their newest attempt. */
export function historyByTest(attempts, last = 5) {
  const out = new Map();
  for (const a of attempts || []) {
    if (a.status !== 'finished' || a.max == null) continue;
    const id = a.testId || a.name;
    if (!out.has(id)) out.set(id, { testId: id, name: a.name, count: 0, best: null, recent: [] });
    const g = out.get(id);
    g.count += 1;
    const pct = a.pct ?? (a.max ? Math.round((100 * a.score) / a.max) : 0);
    if (!g.best || pct > g.best.pct || (pct === g.best.pct && a.score > g.best.score)) g.best = { id: a.id, score: a.score, max: a.max, pct, at: a.at };
    if (g.recent.length < last) g.recent.push(pct);
  }
  return [...out.values()].map((g) => ({ ...g, trend: [...g.recent].reverse(), recent: undefined }));
}

/** One line for a trend: 'up', 'down' or 'flat' from the first to the last of the recent scores. */
export function trendWord(trend) {
  if (!trend || trend.length < 2) return '';
  const d = trend[trend.length - 1] - trend[0];
  return d > 0 ? 'up' : d < 0 ? 'down' : 'flat';
}

const rowsLine = (r) => (r?.error ? '' : `${r.total ?? r.rows?.length ?? 0} rows, ${r.columns?.length ?? 0} columns`);

/** An SQL Submit result as the server keeps it (the SQL practice judge's judgeRuns on the sample rows and every hidden
 *  dataset): datasets passed of all, the verdict and each dataset's name with the expected and returned row counts,
 *  or the error. `name(k, n)` names dataset k of n hidden ones. */
export function sqlSubmission(judged, name) {
  const n = judged.total - 1;
  return {
    passed: judged.passed,
    total: judged.total,
    verdict: judged.verdict === 'accepted' && judged.passed === judged.total ? 'accepted' : judged.verdict === 'error' ? 'error' : 'wrong',
    cases: judged.cases.slice(0, 30).map((c, k) => ({
      ok: !!c.ok,
      input: name(k, n),
      expected: c.expected?.error ? '' : rowsLine(c.expected),
      got: c.got?.error ? '' : rowsLine(c.got),
      error: String(c.got?.error || '').slice(0, 300),
    })),
  };
}

/** The practice page for a topic of the report (aptitude topic page at the level answered wrong most, the coding topic
 *  or the SQL topic). */
export function practiceLink(kind, topic, level) {
  if (kind === 'sql') return sqlTopicById(topic) ? `/me/practice/sql?topic=${encodeURIComponent(topic)}` : '/me/practice/sql';
  if (kind === 'coding') return codingTopicById(topic) ? `/me/practice/coding?topic=${encodeURIComponent(topic)}` : '/me/practice/coding';
  if (!aptTopicById(topic)) return '/me/practice/aptitude';
  return `/me/practice/aptitude/${encodeURIComponent(topic)}${level ? `?level=${level}` : ''}`;
}

/** A topic's name for the report. */
export const topicName = (kind, topic) => (kind === 'sql' ? sqlTopicById(topic)?.name : kind === 'coding' ? codingTopicById(topic)?.name : aptTopicById(topic)?.name) || topic;

/** The most weak topics a report shows. */
export const WEAK_MAX = 5;

/** The weak topics of a report, weakest first (lowest share right, then the most answered), at most `max`, each with
 *  its name and the practice page to open. The server decides which topics are weak each time the report is read:
 *  only answered questions count, a topic needs at least 2 answered and under 60% right of them (a coding or SQL
 *  problem counts as answered once submitted). */
export function weakTopics(report, max = WEAK_MAX) {
  return (report?.topics || [])
    .filter((t) => t.weak)
    .sort((a, b) => a.pct - b.pct || (b.answered ?? b.total) - (a.answered ?? a.total))
    .slice(0, max)
    .map((t) => ({ ...t, name: topicName(t.kind, t.topic), to: practiceLink(t.kind, t.topic, t.level) }));
}

/** A report section's questions not answered (coding and SQL: problems not submitted), from its questions. */
export const sectionSkipped = (s) => (s.kind === 'essay' ? (s.essay?.text?.trim() ? 0 : 1) : s.kind === 'coding' ? (s.problems || []).filter((p) => !p.result).length : (s.items || []).filter((x) => x.choice === null || x.choice === undefined).length);

/** Questions (and coding problems) skipped of all in a report: { skipped, total, answered }. */
export function skippedCount(report) {
  let skipped = 0;
  let total = 0;
  for (const s of report?.sections || []) {
    const list = s.items || s.problems || [];
    total += s.count ?? list.length;
    skipped += s.skipped ?? sectionSkipped(s);
  }
  return { skipped, total, answered: total - skipped };
}

/** The note above the weak topics when over half the test was skipped (null otherwise). */
export function skippedNote(report) {
  const { skipped, total } = skippedCount(report);
  if (!total || skipped * 2 <= total) return null;
  return `You skipped ${skipped} of ${total} questions. There are no minus marks, so answer every question next time.`;
}

/** Counts leaving the test: a tab switch (the page becomes hidden) and leaving full screen (after being in it).
 *  Warnings only: onEvent('tab' | 'fullscreen') is all it does. Returns the clean-up function. */
export function watchHonesty(doc, onEvent) {
  if (!doc?.addEventListener) return () => {};
  let wasFull = !!doc.fullscreenElement;
  const vis = () => { if (doc.visibilityState === 'hidden') onEvent('tab'); };
  const full = () => {
    const now = !!doc.fullscreenElement;
    if (wasFull && !now) onEvent('fullscreen');
    wasFull = now;
  };
  doc.addEventListener('visibilitychange', vis);
  doc.addEventListener('fullscreenchange', full);
  return () => { doc.removeEventListener('visibilitychange', vis); doc.removeEventListener('fullscreenchange', full); };
}

/** How many sections "Submit test" ends: the current one (every section of its shared-timer block) and the later ones. */
export function sectionsLeft(sections) {
  return (sections || []).filter((s) => s.state !== 'done').length;
}

/** The "Submit test" confirm. */
export function submitTestText(n) {
  return `You have ${n} ${n === 1 ? 'section' : 'sections'} left. Unanswered questions score 0. Submit the whole test now?`;
}

/** "45 min" or "1 h 55 min". */
export function minutes(seconds) {
  const m = Math.round((Number(seconds) || 0) / 60);
  return m >= 60 ? `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`;
}
