// SQL Practice content: 10 topics x 50 problems (content/sql/problems/<topic>.json, built and checked by
// scripts/sql/build_topic.py) on 12 practice datasets (content/sql/datasets/<id>.json). Topic and dataset files load
// only when needed, so the Practice home stays small.
import TOPICS_FILE from '../../content/sql/topics.json';
import { sameResult } from './sqlcore';

const PROBLEM_FILES = import.meta.glob('../../content/sql/problems/*.json', { import: 'default' });
const DATASET_FILES = import.meta.glob('../../content/sql/datasets/*.json', { import: 'default' });
const fileId = (path) => path.split('/').pop().replace(/\.json$/, '');
const LIVE_TOPICS = new Set(Object.keys(PROBLEM_FILES).map(fileId));

export const PLAN = TOPICS_FILE.plan;
export const PER_TOPIC = PLAN.easy + PLAN.medium + PLAN.hard;
/** [{ id, n, name, line, live }] — live: its problems are in the app. */
export const SQL_TOPICS = TOPICS_FILE.topics.map((t, k) => ({ ...t, n: k + 1, live: LIVE_TOPICS.has(t.id) }));
export const SQL_LIVE = SQL_TOPICS.some((t) => t.live);
export const sqlTopicById = (id) => SQL_TOPICS.find((t) => t.id === id) || null;
/** "sql-joins-m4" -> "joins". */
export const topicOfId = (id) => (/^sql-([a-z0-9-]+)-[emh]\d+$/.exec(String(id || ''))?.[1]) || '';

const cache = new Map();
const load = (files, dir, id) => {
  const path = `../../content/sql/${dir}/${id}.json`;
  if (!files[path]) return Promise.resolve(null);
  const key = `${dir}/${id}`;
  if (!cache.has(key)) cache.set(key, files[path]().catch((e) => { cache.delete(key); throw e; }));
  return cache.get(key);
};
export const loadTopic = (id) => load(PROBLEM_FILES, 'problems', id).then((x) => x || []);
export const loadDataset = (id) => load(DATASET_FILES, 'datasets', id);
export async function loadProblem(id) {
  const list = await loadTopic(topicOfId(id));
  return list.find((p) => p.id === id) || null;
}

/** The problems before and after this one in its topic's list (for Previous / Next). */
export function sqlNeighbours(list, id) {
  const i = (list || []).findIndex((x) => x.id === id);
  if (i < 0) return { prev: null, next: null };
  return { prev: list[i - 1] || null, next: list[i + 1] || null };
}

/** After a topic's last problem: the first Easy problem of the next live topic (topics still Soon are skipped), or
 *  null after the last live topic. */
export async function sqlNextTopicStart(topicId) {
  const at = SQL_TOPICS.findIndex((t) => t.id === topicId);
  if (at < 0) return null;
  const t = SQL_TOPICS.slice(at + 1).find((x) => x.live);
  if (!t) return null;
  const list = await loadTopic(t.id);
  return list.find((x) => x.level === 'easy') || list[0] || null;
}

/** A problem's "Similar questions": [{ id, title, level }] for its `similar` ids, in their order. Ids that do not resolve,
 *  or that are in a topic that is not live (its problems are not in the app yet), are left out. */
export async function loadSimilar(p) {
  const ids = [...new Set((p?.similar || []).filter((id) => id && id !== p.id))];
  const topics = [...new Set(ids.map(topicOfId))].filter((t) => sqlTopicById(t)?.live);
  const lists = new Map(await Promise.all(topics.map(async (t) => [t, await loadTopic(t).catch(() => [])])));
  return ids.map((id) => (lists.get(topicOfId(id)) || []).find((x) => x.id === id)).filter(Boolean).map(({ id, title, level }) => ({ id, title, level }));
}

/** Solved problems per topic, from the solved ids: { select: 3, joins: 0, ... }. */
export function solvedPerTopic(solved) {
  const n = Object.fromEntries(SQL_TOPICS.map((t) => [t.id, 0]));
  for (const id of solved || []) { const t = topicOfId(id); if (t in n) n[t] += 1; }
  return n;
}

/** The rows of one run: the dataset's schema, then its visible or hidden rows, then the problem's extra rows. */
export function setupOf(ds, base = 'visible', extra = '') {
  const rows = base === 'visible' ? ds.visible : ds.hidden?.[base] || '';
  return `${ds.schema}\n${rows}\n${extra || ''}`;
}
/** Run = the visible rows; Submit = the visible rows and every hidden run. */
export const setupsFor = (p, ds, kind) => [setupOf(ds), ...(kind === 'submit' ? (p.checks || []).map((c) => setupOf(ds, c.base, c.extra)) : [])];

/** Per run ok / wrong / error, and the verdict: Accepted, Wrong answer, Error. */
export function judgeRuns(runs, ordered) {
  const cases = runs.map((r) => ({ ...r, ok: !r.got?.error && !r.expected?.error && sameResult(r.got, r.expected, ordered) }));
  const firstBad = cases.findIndex((c) => !c.ok);
  const passed = cases.filter((c) => c.ok).length;
  const verdict = firstBad < 0 ? 'accepted' : cases[firstBad].got?.error ? 'error' : 'wrong';
  return { cases, firstBad, passed, total: cases.length, verdict };
}

export const STARTER = '-- Write your SQL here (SQLite)\n';
