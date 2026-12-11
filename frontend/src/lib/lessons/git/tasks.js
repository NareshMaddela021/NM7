// nm7 Courses, Git and GitHub basics: tasks in the practice terminal (a lesson's Try it and every practice task use
// this one format, documented in content/courses/README.md, "Git and GitHub basics"). A task starts from a setup
// (files, commands run silently, an optional practice GitHub), lists goals the student's world must reach, and gives
// hints for the usual mistakes. Everything is judged here in the browser on the simulated Git (model.js); the tests
// run each task's solution (it must pass) and its wrong try (it must not, and must get a hint from the rules).
import { MARKER, ancestors, currentBranch, fileState as fileStateOf, headId, headTree, isIgnored, newWorld, resolve, run, runAll, status, treeOf } from './model';
import { activeDays, hubHistory, hubRepo, hubTree, liveSite, newHub, profileReadme, reviewStatus, textOf } from './hub';

/**
 * The starting world of a task or lesson: { files, folder, run: [commands], hub: { user, repos: [...] }, merge }.
 * `merge` (a branch name) starts in the middle of a merge conflict: after `run`, git merge <merge> is run and must stop
 * on a conflict (it throws otherwise, so a start never silently misses the conflict it promises).
 */
export function setupWorld(start = {}) {
  const hub = start.hub ? newHub(start.hub) : null;
  let w = runAll(newWorld({ files: start.files || {}, hub, folder: start.folder }), start.run || [], { strict: true }).world;
  if (start.merge) {
    const r = run(w, `git merge ${start.merge}`);
    if (r.code !== 'conflict') throw new Error(`start.merge: git merge ${start.merge} did not stop on a conflict`);
    w = r.world;
  }
  w.repo.last = null;
  return w;
}

const has = (text, want) => text !== undefined && (want === undefined || String(text).toLowerCase().includes(String(want).toLowerCase()));
const re = (s) => new RegExp(s, 'i');

/** The practice GitHub repository a task works with: the one origin points at, or the first one. */
export function taskHubRepo(world) {
  if (!world.hub) return null;
  const at = world.repo.remotes.origin;
  if (at) return hubRepo(world.hub, at.owner, at.repo);
  return Object.values(world.hub.repos)[0] || null;
}

/**
 * Is a check true for this world? ctx: { history: [command lines typed], start: the starting world }.
 * One key per check (see README). { not: check } turns any check round.
 */
export function check(world, c, ctx = {}) {
  const repo = world.repo;
  if (c.not) return !check(world, c.not, ctx);
  if (c.all) return c.all.every((x) => check(world, x, ctx));
  if (c.any) return c.any.some((x) => check(world, x, ctx));
  const tip = (b) => (b ? resolve(repo, b) : headId(repo));
  const s = () => status(repo);
  if ('inited' in c) return repo.inited === c.inited;
  if ('clean' in c) { const x = s(); return (!x.staged.length && !x.changed.length && !x.untracked.length && !repo.merging) === c.clean; }
  if ('staged' in c) return [].concat(c.staged).every((p) => s().staged.some((x) => x.path === p));
  if ('nothingStaged' in c) return !s().staged.length === c.nothingStaged;
  if ('untracked' in c) return [].concat(c.untracked).every((p) => s().untracked.includes(p));
  if ('changed' in c) return [].concat(c.changed).every((p) => s().changed.some((x) => x.path === p));
  if ('tracked' in c) return [].concat(c.tracked).every((p) => repo.index[p] !== undefined);
  if ('file' in c) return has(repo.files[c.file], c.has) && (c.lacks === undefined || !has(repo.files[c.file], c.lacks));
  if ('noFile' in c) return repo.files[c.noFile] === undefined;
  if ('committed' in c) {
    const t = treeOf(repo, tip(c.branch));
    return has(t[c.committed], c.has) && (c.lacks === undefined || !has(t[c.committed], c.lacks));
  }
  if ('notCommitted' in c) return treeOf(repo, tip(c.branch))[c.notCommitted] === undefined;
  if ('commits' in c) return ancestors(repo, tip(c.branch)).size === c.commits;
  if ('commitsMin' in c) return ancestors(repo, tip(c.branch)).size >= c.commitsMin;
  if ('headMsg' in c) { const id = tip(c.branch); return !!id && re(c.headMsg).test(repo.commits[id].msg); }
  if ('anyMsg' in c) return [...ancestors(repo, tip(c.branch))].some((id) => re(c.anyMsg).test(repo.commits[id].msg));
  if ('mergeCommit' in c) { const id = tip(c.branch); return (!!id && repo.commits[id].parents.length > 1) === c.mergeCommit; }
  // `branch` on its own is the check; beside another key (committed, hubFile, mergeCommit ...) it names that key's branch.
  if ('branch' in c && Object.keys(c).length === 1) return repo.branches[c.branch] !== undefined;
  if ('noBranch' in c) return repo.branches[c.noBranch] === undefined;
  if ('branches' in c) return Object.keys(repo.branches).length === c.branches;
  if ('on' in c) return currentBranch(repo) === c.on;
  if ('detached' in c) return (repo.head.id !== undefined) === c.detached;
  if ('merged' in c) { const a = tip(c.merged); const b = tip(c.into || 'main'); return !!a && !!b && ancestors(repo, b).has(a); }
  if ('merging' in c) return !!repo.merging === c.merging;
  if ('noMarkers' in c) return repo.files[c.noMarkers] !== undefined && !MARKER.test(repo.files[c.noMarkers]);
  if ('unchanged' in c) return ctx.start ? resolve(ctx.start.repo, c.unchanged) === resolve(repo, c.unchanged) : true;
  if ('ran' in c) return (ctx.history || []).some((h) => re(c.ran).test(h));
  if ('opened' in c || 'shown' in c) {
    if (!ctx.start) return false;
    const want = resolve(ctx.start.repo, c.opened || c.shown);
    const re2 = c.opened ? /^git (?:checkout|switch --detach) (\S+)$/ : /^git show (\S+)$/;
    return (ctx.history || []).some((h) => { const m = re2.exec(h.trim()); return !!m && !!want && resolve(ctx.start.repo, m[1]) === want; });
  }
  if ('headIs' in c) return ctx.start ? headId(repo) === resolve(ctx.start.repo, c.headIs) : false;
  if ('sameAsHead' in c) return repo.files[c.sameAsHead] === headTree(repo)[c.sameAsHead];
  if ('remote' in c) return !!repo.remotes[c.remote];
  if ('upstream' in c) return !!repo.upstream[c.upstream];
  if ('pushed' in c) { const r = taskHubRepo(world); return !!r && repo.branches[c.pushed] !== undefined && r.branches[c.pushed] === repo.branches[c.pushed]; }
  if ('hubBranch' in c) { const r = taskHubRepo(world); return !!r && r.branches[c.hubBranch] !== undefined; }
  if ('noHubBranch' in c) { const r = taskHubRepo(world); return !!r && r.branches[c.noHubBranch] === undefined; }
  if ('hubFile' in c) { const r = taskHubRepo(world); return !!r && has(hubTree(r, c.branch)[c.hubFile], c.has); }
  if ('upToDate' in c) { const b = c.upToDate; return repo.branches[b] !== undefined && repo.tracking[`origin/${b}`] === repo.branches[b]; }
  if ('pr' in c) {
    const r = taskHubRepo(world);
    const want = c.pr || {};
    return !!r && r.prs.some((p) => (!want.state || p.state === want.state) && (!want.from || p.from === want.from)
      && (!want.review || reviewStatus(p) === want.review) && (!want.comments || p.comments.length >= want.comments));
  }
  if ('site' in c) { const r = taskHubRepo(world); return has(liveSite(r) ?? undefined, c.site); }
  if ('cloned' in c) return !!repo.remotes.origin && repo.inited === c.cloned;
  // G3: .gitignore, stash and the profile (Show your work)
  if ('ignored' in c) return [].concat(c.ignored).every((p) => isIgnored(repo, p));
  if ('stashed' in c) return (repo.stash || []).length === c.stashed;
  const hub = world.hub;
  if ('pinned' in c) { const p = hub?.profile?.pinned || []; return typeof c.pinned === 'number' ? p.length >= c.pinned : p.includes(c.pinned); }
  if ('bio' in c) return !!hub?.profile?.bio && has(hub.profile.bio, c.bio || undefined);
  if ('profileReadme' in c) { const t = profileReadme(hub); return t !== null && has(t, c.profileReadme || undefined); }
  if ('about' in c) { const r = c.repo ? hubRepo(hub, hub?.user, c.repo) : taskHubRepo(world); return !!r?.about && has(r.about, c.about || undefined); }
  if ('forked' in c) return !!hubRepo(hub, hub?.user, c.forked)?.forkOf;
  if ('activeDays' in c) return !!hub && activeDays(hub) >= c.activeDays;
  if ('hubRepo' in c) return !!hubRepo(hub, hub?.user, c.hubRepo);
  throw new Error(`unknown git check: ${JSON.stringify(c)}`);
}
export const CHECK_KEYS = ['not', 'all', 'any', 'inited', 'clean', 'staged', 'nothingStaged', 'untracked', 'changed', 'tracked', 'file', 'noFile',
  'committed', 'notCommitted', 'commits', 'commitsMin', 'headMsg', 'anyMsg', 'branch', 'noBranch', 'branches', 'on', 'detached', 'merged',
  'mergeCommit', 'merging', 'noMarkers', 'unchanged', 'ran', 'opened', 'shown', 'headIs', 'sameAsHead', 'remote', 'upstream', 'pushed', 'hubBranch', 'noHubBranch',
  'hubFile', 'upToDate', 'pr', 'site', 'cloned', 'ignored', 'stashed', 'pinned', 'bio', 'profileReadme', 'about', 'forked', 'activeDays', 'hubRepo'];

/** Each goal's state: [bool]. */
export const goalsDone = (task, world, ctx) => (task.goals || []).map((g) => check(world, g.check, ctx));
export const solved = (task, world, ctx) => goalsDone(task, world, ctx).every(Boolean);

/**
 * The hint for where the student is: the first rule that fits, else the task's hint. A rule's `when`:
 * { cmd: regex } (the last command typed), { code: error code } (what the last command answered, model.js codes),
 * { check: check } (true now), { goal: index } (that goal is not done yet).
 */
export function hintFor(task, world, ctx = {}) {
  const last = world.repo.last;
  const done = goalsDone(task, world, ctx);
  for (const h of task.hints || []) {
    const w = h.when || {};
    if (w.cmd && last?.cmd && re(w.cmd).test(last.cmd)) return h.text;
    if (w.code && last?.code === w.code) return h.text;
    if (w.check && check(world, w.check, ctx)) return h.text;
    if (Number.isInteger(w.goal) && done[w.goal] === false && !w.cmd && !w.code && !w.check) return h.text;
  }
  return task.hint || 'Read the goals again and type git status to see where you are.';
}
/** Which rule gave the hint (-1 for the task's own hint): the tests use it. */
export function hintRule(task, world, ctx = {}) {
  const text = hintFor(task, world, ctx);
  return (task.hints || []).findIndex((h) => h.text === text);
}

/** Play a list of commands from the task's start: { world, ctx, results }. */
export function playTask(task, lines) {
  const start = setupWorld(task.start);
  const r = runAll(start, lines, { task });
  return { world: r.world, ctx: { history: lines.filter((l) => typeof l === 'string'), start }, results: r.results };
}

/* ---------- what the scenes and the terminal show ---------- */

/** The repository tracker: { head, branch, branches: [{ name, at, msg }], commits, staged, changed, site, remote }. */
export function trackerOf(world, { site = false } = {}) {
  const repo = world.repo;
  const id = headId(repo);
  const s = status(repo);
  const hubR = taskHubRepo(world);
  let siteText = null;
  if (site) {
    if (hubR?.site) siteText = liveSite(hubR);
    else { const main = repo.branches.main; const html = main ? treeOf(repo, main)['index.html'] : undefined; siteText = html === undefined ? '' : textOf(html); }
  }
  return {
    inited: repo.inited,
    head: currentBranch(repo),
    detached: repo.head.id !== undefined ? repo.head.id : null,
    headMsg: id ? repo.commits[id].msg : '',
    branches: Object.keys(repo.branches).sort((a, b) => (a === 'main' ? -1 : b === 'main' ? 1 : a.localeCompare(b))).map((name) => ({ name, at: repo.branches[name], msg: repo.commits[repo.branches[name]]?.msg || '' })),
    commits: id ? ancestors(repo, id).size : 0,
    staged: s.staged.length,
    changed: s.changed.length + s.untracked.length,
    merging: repo.merging ? { name: repo.merging.name, conflicts: repo.merging.conflicts } : null,
    site: siteText,
    remote: repo.remotes.origin ? `${repo.remotes.origin.owner}/${repo.remotes.origin.repo}` : null,
  };
}

/**
 * A value a Guess step's answer is checked against (tests): verify { ask } on the step's end state. asks: commits
 * (on HEAD), branch (current), branches (how many), staged / changed / untracked (how many files), files (in the
 * folder), msg (HEAD's message), tip:<branch> (its message), state:<path> (file box state), lines:<path>, conflicts,
 * merge (yes / no); on the practice GitHub (the task's repository): pr (the newest pull request's state: open / merged
 * / closed / none), review (its review: approved / changes requested / no review), prComments (its comments).
 * G3: ignored (files .gitignore hides), tracked:<path> (yes / no), stash (entries), pinned (repositories on the
 * profile), days (active days on the contribution graph), profile (yes / no: a profile README), site (the live
 * site's first line).
 */
const lastPr = (world) => { const r = taskHubRepo(world); return r?.prs.length ? r.prs[r.prs.length - 1] : null; };

export function ask(world, what) {
  const repo = world.repo;
  const s = status(repo);
  const [k, arg] = String(what).split(':');
  const id = headId(repo);
  const answers = {
    commits: () => (id ? ancestors(repo, id).size : 0),
    branch: () => currentBranch(repo) || 'detached',
    branches: () => Object.keys(repo.branches).length,
    staged: () => s.staged.length,
    changed: () => s.changed.length,
    untracked: () => s.untracked.length,
    files: () => Object.keys(repo.files).length,
    msg: () => (id ? repo.commits[id].msg : ''),
    tip: () => repo.commits[repo.branches[arg]]?.msg || '',
    state: () => fileStateOf(repo, arg),
    lines: () => String(repo.files[arg] ?? '').split('\n').filter((l) => l !== '').length,
    conflicts: () => (repo.merging ? repo.merging.conflicts.length : 0),
    merge: () => (id && repo.commits[id].parents.length > 1 ? 'yes' : 'no'),
    ignored: () => Object.keys(repo.files).filter((p) => isIgnored(repo, p)).length,
    tracked: () => (repo.index[arg] !== undefined ? 'yes' : 'no'),
    stash: () => (repo.stash || []).length,
    pinned: () => (world.hub?.profile?.pinned || []).length,
    days: () => (world.hub ? activeDays(world.hub) : 0),
    profile: () => (profileReadme(world.hub) !== null ? 'yes' : 'no'),
    site: () => (liveSite(taskHubRepo(world)) ?? '').split('\n')[0],
    hubcommits: () => { const r = taskHubRepo(world); return r && r.branches[r.main] ? hubHistory(r).length : 0; },
    pr: () => lastPr(world)?.state || 'none',
    review: () => { const p = lastPr(world); const v = p ? reviewStatus(p) : 'none'; return v === 'approved' ? 'approved' : v === 'changes' ? 'changes requested' : 'no review'; },
    prComments: () => lastPr(world)?.comments.length || 0,
  };
  if (!answers[k]) throw new Error(`unknown ask: ${what}`);
  return String(answers[k]());
}
