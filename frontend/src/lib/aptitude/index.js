// Placement aptitude practice: 26 topics in six groups (content/aptitude/topics.json), 100 questions per topic
// (40 / 40 / 20) unless a topic sets its own "plan" (Pseudocode: 300; Cloud: 60; AI literacy: 40), in
// content/aptitude/questions/<topic>.json (built and checked by scripts/aptitude/build_topic.py), and the reading
// passages (content/aptitude/passages/<topic>.json). Topic files load only when opened, so Practice stays small.
// Every question has the same shape; a pseudocode question also carries "code" (shown monospace, as written), and so
// may a technical one (an SQL query with its tables, or a short code snippet).
//
// A topic is "available" when its questions file is in the app, and "live" when it is also listed in LIVE_TOPICS (a
// topic switches on with "live": true on its own line in topics.json, so content PRs never touch the same line).
// Practice home shows the Placement aptitude card only while at least one topic is live; a topic page and
// /me/practice/aptitude/test?topic=<id> still open an available topic that is not live (for review and tests).
import TOPICS_FILE from '../../content/aptitude/topics.json';
import EXTRA_FILE from '../../content/aptitude/extra/topics.json';

const fileId = (path) => path.split('/').pop().replace(/\.json$/, '');
const byId = (files) => Object.fromEntries(Object.entries(files).map(([p, load]) => [fileId(p), load]));
let QUESTION_FILES = byId(import.meta.glob('../../content/aptitude/questions/*.json', { import: 'default' }));
let PASSAGE_FILES = byId(import.meta.glob('../../content/aptitude/passages/*.json', { import: 'default' }));
// Course-only sets (content/aptitude/extra): topics the 26 do not cover, for Aptitude, visually's Practise. Same question
// format; they open on the topic page and save answers like the rest, but are not counted in the 2,700, the topic list,
// tests or mocks.
let EXTRA_QUESTION_FILES = byId(import.meta.glob('../../content/aptitude/extra/questions/*.json', { import: 'default' }));

/** Topic ids switched on for everyone (empty until the first content PR sets "live": true in topics.json). */
export let LIVE_TOPICS = new Set(TOPICS_FILE.topics.filter((t) => t.live).map((t) => t.id));

/** The shared easy / medium / hard plan (40 / 40 / 20) and its total; a topic may set its own (see planOf). */
export const PLAN = TOPICS_FILE.plan;
export const PER_TOPIC = PLAN.easy + PLAN.medium + PLAN.hard;
/** The Pseudocode topic's id (mock tests draw from it by this id; its questions have the usual shape plus "code"). */
export const PSEUDOCODE_TOPIC = 'pseudocode';
export const GROUPS = TOPICS_FILE.groups;
export const LEVELS = ['easy', 'medium', 'hard'];
export const LEVEL_NAME = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };
export const LETTERS = ['A', 'B', 'C', 'D'];
/** Test sets: a mixed set across the live topics, or one topic. */
export const TEST_KINDS = {
  mixed: { count: 20, seconds: 25 * 60, name: 'Mixed test' },
  topic: { count: 10, seconds: 12 * 60, name: 'Topic test' },
};
const sum = (plan) => plan.easy + plan.medium + plan.hard;
const BASE_TOPICS = TOPICS_FILE.topics.map((t, k) => ({
  id: t.id, group: t.group, name: t.name, line: t.line, intro: t.intro || '', n: k + 1, plan: t.plan || PLAN, total: sum(t.plan || PLAN),
}));
/** { easy, medium, hard } for one topic (its own plan, else the shared one). */
export const planOf = (id) => BASE_TOPICS.find((t) => t.id === id)?.plan || PLAN;
/** Questions in every topic together (2,700: 23 topics of 100, Pseudocode's 300, Cloud's 60 and AI literacy's 40). */
export const TOTAL_QUESTIONS = BASE_TOPICS.reduce((n, t) => n + t.total, 0);

export const isAvailable = (id) => !!QUESTION_FILES[id];
export const isLive = (id) => LIVE_TOPICS.has(id) && isAvailable(id);
/** [{ id, group, name, line, intro, n, plan, total, available, live }] */
export const aptTopics = () => BASE_TOPICS.map((t) => ({ ...t, available: isAvailable(t.id), live: isLive(t.id) }));
const EXTRA_TOPICS = EXTRA_FILE.topics.map((t) => ({ id: t.id, group: t.group, name: t.name, line: t.line, intro: '', n: 0, plan: t.plan, total: sum(t.plan), extra: true }));
/** The course-only topics: [{ id, name, line, plan, total, available, live: false, extra: true }]. */
export const extraTopics = () => EXTRA_TOPICS.map((t) => ({ ...t, available: !!EXTRA_QUESTION_FILES[t.id], live: false }));
/** One of the 26 topics, or a course-only one (its page opens for Aptitude, visually's Practise links). */
export const aptTopicById = (id) => aptTopics().find((t) => t.id === id) || extraTopics().find((t) => t.id === id) || null;
/** True when at least one topic is live (Practice home then opens the aptitude pages). */
export const aptLive = () => BASE_TOPICS.some((t) => isLive(t.id));
export const groupName = (g) => GROUPS.find((x) => x.id === g)?.name || g;
/** [{ id, name, topics: [...] }] in the order of topics.json. */
export const topicsByGroup = () => GROUPS.map((g) => ({ ...g, topics: aptTopics().filter((t) => t.group === g.id) }));

const ID = /^apt-([a-z0-9-]+)-([emh])(\d+)$/;
/** "apt-percentages-m4" -> "percentages". */
export const topicOfId = (id) => ID.exec(String(id || ''))?.[1] || '';
const LV = { e: 'easy', m: 'medium', h: 'hard' };
export const levelOfId = (id) => LV[ID.exec(String(id || ''))?.[2]] || '';
/** e1..e40, m1..m40, h1..h20 in that order. */
export const idOrder = (a, b) => {
  const x = ID.exec(a.id || a) || [];
  const y = ID.exec(b.id || b) || [];
  return 'emh'.indexOf(x[2]) - 'emh'.indexOf(y[2]) || Number(x[3]) - Number(y[3]);
};

const cache = new Map();
const load = (files, kind, id) => {
  if (!files[id]) return Promise.resolve(null);
  const key = `${kind}/${id}`;
  if (!cache.has(key)) cache.set(key, Promise.resolve().then(files[id]).catch((e) => { cache.delete(key); throw e; }));
  return cache.get(key);
};
/** The topic's questions in id order ([] when its file is not in yet). */
export const loadTopic = (id) => (QUESTION_FILES[id] ? load(QUESTION_FILES, 'q', id) : load(EXTRA_QUESTION_FILES, 'x', id)).then((x) => [...(x || [])].sort(idOrder));
/** { passageId: { title, text } } for reading comprehension ({} otherwise). */
export const loadPassages = (id) => load(PASSAGE_FILES, 'p', id).then((x) => x || {});

/** Tests only: other question / passage files and live topics in place of the real ones. */
export function _setSourcesForTests({ questions = {}, passages = {}, live = [], extra = {} } = {}) {
  QUESTION_FILES = Object.fromEntries(Object.entries(questions).map(([k, v]) => [k, () => Promise.resolve(v)]));
  EXTRA_QUESTION_FILES = Object.fromEntries(Object.entries(extra).map(([k, v]) => [k, () => Promise.resolve(v)]));
  PASSAGE_FILES = Object.fromEntries(Object.entries(passages).map(([k, v]) => [k, () => Promise.resolve(v)]));
  LIVE_TOPICS = new Set(live);
  cache.clear();
}

/** 75 -> "1:15". */
export const clock = (s) => {
  const n = Math.max(0, Math.round(Number(s) || 0));
  const h = Math.floor(n / 3600);
  const m = Math.floor((n % 3600) / 60);
  const ss = String(n % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
};

/** A small seeded random number generator (the same seed gives the same test). */
export function rng(seed) {
  let a = (Number(seed) >>> 0) || 1;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const shuffle = (list, rand) => {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i -= 1) { const j = Math.floor(rand() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
};
/** How many easy / medium / hard questions a set of n has (40 / 40 / 20). */
export function levelMix(n) {
  const hard = Math.round(n * (PLAN.hard / PER_TOPIC));
  const easy = Math.ceil((n - hard) / 2);
  return { easy, medium: n - hard - easy, hard };
}

/** Picks a test set: pool = { topic: [questions] }. Mixed: across the topics in turn; topic: one topic. Each set
 *  follows the 40 / 40 / 20 level mix as far as the pool allows; never the same question twice. */
export function pickSet(pool, count, seed = Date.now()) {
  const rand = rng(seed);
  const topics = shuffle(Object.keys(pool).filter((t) => pool[t]?.length), rand);
  if (!topics.length) return [];
  const mix = levelMix(count);
  const levels = shuffle([...Array(mix.easy).fill('easy'), ...Array(mix.medium).fill('medium'), ...Array(mix.hard).fill('hard')], rand);
  const left = Object.fromEntries(topics.map((t) => [t, shuffle(pool[t], rand)]));
  const out = [];
  let turn = 0; // the topic whose turn it is (mixed sets go round the topics)
  const take = (match) => {
    for (let k = 0; k < topics.length; k += 1) {
      const t = topics[(turn + k) % topics.length];
      const at = left[t].findIndex(match);
      if (at >= 0) { turn = (turn + k + 1) % topics.length; return left[t].splice(at, 1)[0]; }
    }
    return null;
  };
  while (out.length < count) {
    const level = levels[out.length] || 'medium';
    const got = take((q) => q.level === level) || take(() => true);
    if (!got) break;
    out.push(got);
  }
  return out;
}

/** The result of a test. items = [{ q, choice (0..3 or null), seconds, flagged, seen? }].
 *  Score = right answers (no minus marks); accuracy = right of the answered; the average time is over every question.
 *  An unanswered question is "skipped" when it was shown and "not reached" when the time ran out (or the test was
 *  submitted) before it was shown (seen === false; tests saved before seen was kept count as skipped).
 *  "next" lists the weakest topics (lowest share right, then most not right) with the level got wrong or skipped most
 *  in each, and how many were wrong, skipped and not reached. */
export function scoreTest(items, usedSeconds) {
  const total = items.length;
  const answered = items.filter((x) => x.choice !== null && x.choice !== undefined);
  const right = answered.filter((x) => x.choice === x.q.answer).length;
  const notReached = items.filter((x) => stateOf(x) === 'not-reached').length;
  const spent = usedSeconds ?? items.reduce((s, x) => s + (x.seconds || 0), 0);
  const byTopic = new Map();
  for (const x of items) {
    const t = x.q.topic;
    const row = byTopic.get(t) || { topic: t, right: 0, wrong: 0, skipped: 0, notReached: 0, total: 0, levels: {} };
    const state = stateOf(x);
    row[state === 'not-reached' ? 'notReached' : state] += 1; row.total += 1;
    if (state !== 'right') row.levels[x.q.level] = (row.levels[x.q.level] || 0) + 1;
    byTopic.set(t, row);
  }
  const topics = [...byTopic.values()].map((r) => ({ ...r, pct: Math.round((r.right / r.total) * 100) }));
  const next = topics.filter((r) => r.right < r.total)
    .sort((a, b) => a.pct - b.pct || (b.total - b.right) - (a.total - a.right))
    .slice(0, 3)
    .map((r) => ({ topic: r.topic, level: LEVELS.reduce((best, lv) => ((r.levels[lv] || 0) > (r.levels[best] || 0) ? lv : best), 'easy'), wrong: r.wrong, skipped: r.skipped, notReached: r.notReached, pct: r.pct }));
  return {
    total,
    right,
    wrong: answered.length - right,
    skipped: total - answered.length - notReached,
    notReached,
    answered: answered.length,
    accuracy: answered.length ? Math.round((right / answered.length) * 100) : 0,
    usedSeconds: spent,
    avgSeconds: total ? Math.round(spent / total) : 0,
    topics,
    next,
  };
}
/** 'right' | 'wrong' | 'skipped' (shown, not answered) | 'not-reached' (never shown) for one test item. */
export const stateOf = (x) => (x.choice === null || x.choice === undefined ? (x.seen === false ? 'not-reached' : 'skipped') : x.choice === x.q.answer ? 'right' : 'wrong');

/** The label of a test item's state in the review. */
export const STATE_LABEL = { right: 'Right', wrong: 'Wrong', skipped: 'Skipped', 'not-reached': 'Not reached' };

/** "2 wrong, 3 skipped, 1 not reached" for a topic of the result (the parts that are not zero). */
export function notRightText(n) {
  return [[n.wrong, 'wrong'], [n.skipped, 'skipped'], [n.notReached, 'not reached']]
    .filter(([k]) => k > 0).map(([k, w]) => `${k} ${w}`).join(', ');
}

/** The questions sharing a passage (reading comprehension), in id order. */
export const passageGroup = (list, q) => (q?.passage ? list.filter((x) => x.passage === q.passage) : []);
