// nm7 Courses, Git and GitHub basics: the practice GitHub, inside nm7. A pure model like model.js: repositories with
// branches and commits, pushes from the practice terminal, pull requests with reviews and comments, merging, and a
// "live site" that shows the main branch's index.html. Nothing here talks to the real GitHub: no account, no network.
// The repository addresses look like Git remote addresses (HUB_ADDRESS) but are only ever read by this model.
//
// hub:  { user, repos: { '<owner>/<name>': repo } }
// repo: { owner, name, about, main: 'main', branches: { name: id }, commits: { id: commit }, prs: [pr], site: bool,
//         seq, script: [{ on: 'pr-open' | 'pr-update', review: { by, state, text } }] }
// pr:   { n, title, text, from, into, by, state: 'open' | 'merged' | 'closed', head, reviews: [{ by, state, text }],
//         comments: [{ by, text }], merge: id | null }
// Review states: approve, changes (changes requested), comment.
import { diff3 } from './diff';
import { makeCommit } from './commit';

export const HUB_ADDRESS = 'https://practice.nm7.si/hub/';
const URL_RE = /^(?:https:\/\/)?practice\.nm7\.si\/hub\/([A-Za-z0-9-]{1,39})\/([A-Za-z0-9._-]{1,60}?)(?:\.git)?\/?$/;

/** { owner, repo } from a practice address, or null. */
export function parseHubUrl(url) {
  const m = URL_RE.exec(String(url || '').trim());
  return m ? { owner: m[1], repo: m[2] } : null;
}
export const hubUrl = (owner, name) => `${HUB_ADDRESS}${owner}/${name}.git`;
const key = (owner, name) => `${owner}/${name}`;
const clone = (x) => JSON.parse(JSON.stringify(x));

export function newHub({ user = 'you', repos = [] } = {}) {
  const hub = { user, repos: {} };
  for (const r of repos) createRepo(hub, r);
  return hub;
}
export const hubRepo = (hub, owner, name) => hub?.repos?.[key(owner, name)] || null;

const reach = (commits, id) => {
  const seen = new Set();
  const todo = id ? [id] : [];
  while (todo.length) {
    const c = todo.pop();
    if (!c || seen.has(c) || !commits[c]) continue;
    seen.add(c);
    todo.push(...commits[c].parents);
  }
  return seen;
};
const maxSeq = (commits) => Math.max(0, ...Object.values(commits).map((c) => c.seq || 0));

/**
 * Create a repository (mutates hub). files: the first commit's files (a README is a common first file); commits made
 * by `by` (default the hub user). Returns the repo.
 */
export function createRepo(hub, { name, owner = hub.user, about = '', files = null, by = 'You', site = false, script = [], history = [] }) {
  const repo = { owner, name, about, main: 'main', branches: {}, commits: {}, prs: [], site, seq: 0, script };
  hub.repos[key(owner, name)] = repo;
  if (files) hubCommit(hub, owner, name, 'main', { by, msg: 'Initial commit', files });
  for (const h of history) hubCommit(hub, owner, name, h.branch || 'main', h);
  return repo;
}

/** Someone commits on the practice GitHub (a teammate, or the web editor): files are changed paths (null deletes). */
export function hubCommit(hub, owner, name, branch, { by = 'Teammate', msg, files = {} }) {
  const repo = hubRepo(hub, owner, name);
  const parent = repo.branches[branch] ?? repo.branches[repo.main] ?? null;
  const tree = { ...(parent ? repo.commits[parent].tree : {}) };
  for (const [p, t] of Object.entries(files)) { if (t === null) delete tree[p]; else tree[p] = t; }
  repo.seq = Math.max(repo.seq, maxSeq(repo.commits)) + 1;
  const c = makeCommit(repo.commits, { msg, parents: parent ? [parent] : [], tree, lane: branch, by, seq: repo.seq });
  repo.commits[c.id] = c;
  repo.branches[branch] = c.id;
  updatePrs(hub, repo, branch);
  return c;
}

/** Everything a fetch or clone gets: { commits, branches, main } (copies). */
export function hubCommits(hub, owner, name) {
  const r = hubRepo(hub, owner, name);
  return { commits: clone(r.commits), branches: { ...r.branches }, main: r.main };
}

/** A push (mutates hub): { ok, same, from, newBranch }. Refused (ok false) when the hub's branch has commits the push lacks. */
export function hubPush(hub, owner, name, branch, tip, localCommits) {
  const repo = hubRepo(hub, owner, name);
  const was = repo.branches[branch];
  if (was === tip) return { ok: true, same: true, from: was };
  if (was !== undefined && !reach(localCommits, tip).has(was)) return { ok: false };
  for (const id of reach(localCommits, tip)) if (!repo.commits[id]) repo.commits[id] = clone(localCommits[id]);
  repo.seq = Math.max(repo.seq, maxSeq(repo.commits));
  repo.branches[branch] = tip;
  updatePrs(hub, repo, branch);
  return { ok: true, same: false, from: was ?? null, newBranch: was === undefined };
}

/** The repo's files on a branch (default main). */
export const hubTree = (repo, branch = repo?.main) => (repo && repo.branches[branch] ? repo.commits[repo.branches[branch]].tree : {});
/** Commits on a branch, newest first. */
export const hubHistory = (repo, branch = repo?.main) => [...reach(repo.commits, repo.branches[branch])].map((id) => repo.commits[id]).sort((a, b) => b.seq - a.seq);

/** The live site: what main's index.html shows (tags taken out), or null when the repo has no site. */
export function liveSite(repo) {
  if (!repo?.site) return null;
  const html = hubTree(repo)['index.html'];
  return html === undefined ? '' : textOf(html);
}
export const textOf = (html) => String(html).replace(/<[^>]*>/g, ' ').replace(/[ \t]+/g, ' ').split('\n').map((l) => l.trim()).filter(Boolean).join('\n');

/* ---------- pull requests ---------- */

/** Commits on `from` that `into` does not have. */
export function aheadOf(repo, from, into) {
  const base = reach(repo.commits, repo.branches[into]);
  return [...reach(repo.commits, repo.branches[from])].filter((id) => !base.has(id)).map((id) => repo.commits[id]).sort((a, b) => a.seq - b.seq);
}

function scripted(repo, pr, on) {
  for (const s of repo.script || []) if (s.on === on && (!s.from || s.from === pr.from) && s.review) pr.reviews.push({ ...s.review });
  for (const s of repo.script || []) if (s.on === on && (!s.from || s.from === pr.from) && s.comment) pr.comments.push({ ...s.comment });
}
function updatePrs(hub, repo, branch) {
  for (const pr of repo.prs) {
    if (pr.state === 'open' && pr.from === branch && pr.head !== repo.branches[branch]) {
      pr.head = repo.branches[branch];
      scripted(repo, pr, 'pr-update');
    }
  }
}

/** Open a pull request (mutates hub): { ok, pr } or { ok: false, error }. */
export function openPr(hub, owner, name, { from, into, title, text = '', by = hub.user }) {
  const repo = hubRepo(hub, owner, name);
  if (!repo) return { ok: false, error: 'no-repo' };
  into = into || repo.main;
  if (repo.branches[from] === undefined) return { ok: false, error: 'no-branch' };
  if (from === into) return { ok: false, error: 'same-branch' };
  if (!aheadOf(repo, from, into).length) return { ok: false, error: 'nothing-to-compare' };
  if (!String(title || '').trim()) return { ok: false, error: 'no-title' };
  if (repo.prs.some((p) => p.state === 'open' && p.from === from && p.into === into)) return { ok: false, error: 'already-open' };
  const pr = { n: repo.prs.length + 1, title: String(title).trim(), text, from, into, by, state: 'open', head: repo.branches[from], reviews: [], comments: [], merge: null };
  repo.prs.push(pr);
  scripted(repo, pr, 'pr-open');
  return { ok: true, pr };
}

export const prOf = (repo, n) => repo?.prs.find((p) => p.n === n) || null;

export function commentPr(hub, owner, name, n, { by = hub.user, text }) {
  const pr = prOf(hubRepo(hub, owner, name), n);
  if (!pr || !String(text || '').trim()) return { ok: false, error: !pr ? 'no-pr' : 'empty' };
  pr.comments.push({ by, text: String(text).trim() });
  return { ok: true, pr };
}

export const REVIEW_STATES = ['approve', 'changes', 'comment'];
export function reviewPr(hub, owner, name, n, { by = hub.user, state, text = '' }) {
  const pr = prOf(hubRepo(hub, owner, name), n);
  if (!pr || pr.state !== 'open') return { ok: false, error: 'no-pr' };
  if (!REVIEW_STATES.includes(state)) return { ok: false, error: 'bad-state' };
  if (by === pr.by && state !== 'comment') return { ok: false, error: 'own-pr' };
  pr.reviews.push({ by, state, text: String(text).trim() });
  return { ok: true, pr };
}

/** The latest review per reviewer decides: 'approved', 'changes' or 'none'. */
export function reviewStatus(pr) {
  const last = new Map();
  for (const r of pr.reviews) if (r.state !== 'comment') last.set(r.by, r.state);
  const s = [...last.values()];
  return s.includes('changes') ? 'changes' : s.includes('approve') ? 'approved' : 'none';
}

/** Can the pull request merge? { ok, conflicts: [path] }. */
export function canMerge(repo, pr) {
  if (!pr || pr.state !== 'open') return { ok: false, conflicts: [] };
  const conflicts = mergedTree(repo, pr).conflicts;
  return { ok: !conflicts.length, conflicts };
}

function mergedTree(repo, pr) {
  const a = repo.branches[pr.into];
  const b = repo.branches[pr.from];
  const A = reach(repo.commits, a);
  const base = [...reach(repo.commits, b)].filter((x) => A.has(x)).sort((x, y) => repo.commits[y].seq - repo.commits[x].seq)[0];
  const T = (id) => (id ? repo.commits[id].tree : {});
  const O = T(base);
  const TA = T(a);
  const TB = T(b);
  const tree = {};
  const conflicts = [];
  for (const p of [...new Set([...Object.keys(O), ...Object.keys(TA), ...Object.keys(TB)])].sort()) {
    const o = O[p];
    const x = TA[p];
    const y = TB[p];
    let r;
    if (x === y || y === o) r = x;
    else if (x === o) r = y;
    else if (x === undefined || y === undefined) { conflicts.push(p); continue; } else {
      const d = diff3(o ?? '', x, y);
      if (d.conflict) { conflicts.push(p); continue; }
      r = d.text;
    }
    if (r !== undefined) tree[p] = r;
  }
  return { tree, conflicts };
}

/** Merge a pull request (mutates hub) with a merge commit, like GitHub's Merge pull request button. */
export function mergePr(hub, owner, name, n, { by = hub.user } = {}) {
  const repo = hubRepo(hub, owner, name);
  const pr = prOf(repo, n);
  if (!pr || pr.state !== 'open') return { ok: false, error: 'no-pr' };
  const { tree, conflicts } = mergedTree(repo, pr);
  if (conflicts.length) return { ok: false, error: 'conflict', conflicts };
  repo.seq = Math.max(repo.seq, maxSeq(repo.commits)) + 1;
  const c = makeCommit(repo.commits, { msg: `Merge pull request #${pr.n} from ${owner}/${pr.from}`, parents: [repo.branches[pr.into], repo.branches[pr.from]], tree, lane: pr.into, by, seq: repo.seq });
  repo.commits[c.id] = c;
  repo.branches[pr.into] = c.id;
  pr.state = 'merged';
  pr.merge = c.id;
  return { ok: true, pr, commit: c };
}

export function closePr(hub, owner, name, n) {
  const pr = prOf(hubRepo(hub, owner, name), n);
  if (!pr || pr.state !== 'open') return { ok: false, error: 'no-pr' };
  pr.state = 'closed';
  return { ok: true, pr };
}

/** Delete a branch on the hub (after a merge). */
export function deleteHubBranch(hub, owner, name, branch) {
  const repo = hubRepo(hub, owner, name);
  if (!repo || branch === repo.main || repo.branches[branch] === undefined) return { ok: false };
  delete repo.branches[branch];
  return { ok: true };
}

/** A hub action on a world, as the terminal page uses them: returns a new world (the old one is never changed). */
export function hubAct(world, fn, ...args) {
  const next = clone(world);
  const res = fn(next.hub, ...args);
  return { world: next, res };
}
