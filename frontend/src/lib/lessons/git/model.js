// nm7 Courses, Git and GitHub basics: a small, pure Git that runs in the browser. Nothing here touches a real Git, the
// student's files or the network: a "world" is plain data ({ repo, hub }) and every command returns a new world and
// the lines the terminal prints. The lesson scenes, the Try it terminal, the practice tasks and the tests all run this
// same model, so a graph, a file box or a goal check can never disagree with what the commands did.
//
// repo: { inited, files (the working folder: path -> text), index (the staging area: a full snapshot, like Git's),
//         commits: { id: { id, msg, parents, tree, lane, by, seq } }, branches: { name: id }, head: { ref } | { id },
//         merging: null | { theirs, name, conflicts: [path] }, remotes: { origin: { owner, repo } },
//         tracking: { 'origin/main': id }, upstream: { main: 'origin' }, seq, user, last }
// hub:  the practice GitHub (hub.js): { user, repos: { name: { ... } } }; null when a lesson has none.
//
// Commit ids are 7 hex characters made from the commit's content and a counter, so the same commands always give the
// same ids (tests and lessons stay stable). Commands: see COMMANDS at the bottom and help().
import { makeCommit } from './commit';
import { diff3, lineDiff } from './diff';
import { HUB_ADDRESS, commentPr, createRepo, forkRepo, hubCommit, hubCommits, hubPush, hubRepo, mergePr, openPr, parseHubUrl, pinRepo, reviewPr, setAbout, setBio, unpinRepo } from './hub';

export const PROMPT_USER = 'you';
export const MARKER = /^(<{7}|={7}|>{7})( |$)/m;

/* ---------- world ---------- */

export function newRepo(files = {}, user = 'You') {
  return { inited: false, files: { ...files }, index: {}, commits: {}, branches: {}, head: { ref: 'main' }, merging: null,
    remotes: {}, tracking: {}, upstream: {}, seq: 0, user, last: null, folder: 'project' };
}
export const newWorld = ({ files = {}, hub = null, folder } = {}) => ({ repo: { ...newRepo(files), ...(folder ? { folder } : {}) }, hub });
const clone = (x) => JSON.parse(JSON.stringify(x));

/* ---------- reading the repo ---------- */

export const headId = (repo) => (repo.head.id !== undefined ? repo.head.id : repo.branches[repo.head.ref] || null);
export const currentBranch = (repo) => (repo.head.id !== undefined ? null : repo.head.ref);
export const treeOf = (repo, id) => (id && repo.commits[id] ? repo.commits[id].tree : {});
export const headTree = (repo) => treeOf(repo, headId(repo));

/** Every commit reachable from `id` (itself included), as a Set. */
export function ancestors(repo, id) {
  const seen = new Set();
  const todo = id ? [id] : [];
  while (todo.length) {
    const c = todo.pop();
    if (!c || seen.has(c) || !repo.commits[c]) continue;
    seen.add(c);
    todo.push(...repo.commits[c].parents);
  }
  return seen;
}
export const isAncestor = (repo, a, b) => !a || ancestors(repo, b).has(a);

/** The best common ancestor of a and b (the newest one both reach). */
export function mergeBase(repo, a, b) {
  const A = ancestors(repo, a);
  const common = [...ancestors(repo, b)].filter((c) => A.has(c));
  return common.sort((x, y) => repo.commits[y].seq - repo.commits[x].seq)[0] || null;
}

/** Commits reachable from HEAD, newest first. */
export function history(repo, from = headId(repo)) {
  return [...ancestors(repo, from)].map((id) => repo.commits[id]).sort((a, b) => b.seq - a.seq);
}

/** Resolve a name: a branch, origin/<branch>, HEAD, HEAD~n, or a commit id (or its start). */
export function resolve(repo, name) {
  if (!name) return null;
  const m = /^(.*?)(~(\d*)|\^+)$/.exec(name);
  if (m) {
    let id = resolve(repo, m[1]);
    const n = m[2].startsWith('~') ? Number(m[3] || 1) : m[2].length;
    for (let k = 0; k < n && id; k += 1) id = repo.commits[id]?.parents[0] || null;
    return id;
  }
  if (name === 'HEAD' || name === '@') return headId(repo);
  if (repo.branches[name] !== undefined) return repo.branches[name];
  if (repo.tracking[name] !== undefined) return repo.tracking[name];
  if (/^[0-9a-f]{4,7}$/.test(name)) {
    const hit = Object.keys(repo.commits).filter((id) => id.startsWith(name));
    return hit.length === 1 ? hit[0] : null;
  }
  return null;
}

const keysOf = (...objs) => [...new Set(objs.flatMap((o) => Object.keys(o || {})))].sort();

/* ---------- .gitignore (G3) ---------- */

const globRe = (g) => new RegExp(`^${g.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '[^/]*').replace(/\?/g, '[^/]')}$`);
/** The .gitignore patterns of the working folder: [{ text, re, dir }] (blank lines and # comments left out). */
export function ignoreRules(repo) {
  return String(repo.files['.gitignore'] || '').split('\n').map((l) => l.trim()).filter((l) => l && !l.startsWith('#') && !l.startsWith('!'))
    .map((text) => { const dir = text.endsWith('/'); const g = text.replace(/^\//, '').replace(/\/$/, ''); return { text, re: globRe(g), dir }; });
}
/** The .gitignore line that makes Git skip `path` (null when none does). Like Git, a pattern matches the file name
 *  or any folder on its path; "logs/" matches only a folder. */
export function ignoredBy(repo, path) {
  const parts = String(path).split('/');
  for (const r of ignoreRules(repo)) {
    const names = r.dir ? parts.slice(0, -1) : parts;
    if (names.some((n) => r.re.test(n)) || (!r.dir && r.re.test(path))) return r.text;
  }
  return null;
}
/** Is `path` an untracked file that .gitignore hides? (A tracked file stays tracked: ignoring is for new files.) */
export const isIgnored = (repo, path) => repo.index[path] === undefined && repo.files[path] !== undefined && !!ignoredBy(repo, path);

/** git status as data: { staged: [{ path, kind }], changed: [{ path, kind }], untracked: [path], conflicts: [path] }. */
export function status(repo) {
  const head = headTree(repo);
  const staged = [];
  const changed = [];
  const untracked = [];
  for (const p of keysOf(head, repo.index)) {
    if (head[p] === repo.index[p]) continue;
    staged.push({ path: p, kind: head[p] === undefined ? 'new file' : repo.index[p] === undefined ? 'deleted' : 'modified' });
  }
  for (const p of keysOf(repo.index, repo.files)) {
    if (repo.index[p] === undefined) { if (repo.files[p] !== undefined && !ignoredBy(repo, p)) untracked.push(p); continue; }
    if (repo.files[p] === repo.index[p]) continue;
    changed.push({ path: p, kind: repo.files[p] === undefined ? 'deleted' : 'modified' });
  }
  return { staged, changed, untracked, conflicts: repo.merging ? [...repo.merging.conflicts] : [] };
}
export const isClean = (repo) => { const s = status(repo); return !s.staged.length && !s.changed.length && !s.untracked.length && !repo.merging; };

/** The state of one file for the file box: untracked | modified | staged | committed | conflict | deleted. */
export function fileState(repo, path) {
  if (repo.merging?.conflicts.includes(path)) return 'conflict';
  if (!repo.inited) return 'untracked';
  const head = headTree(repo);
  if (repo.index[path] === undefined) return repo.files[path] === undefined ? 'deleted' : ignoredBy(repo, path) ? 'ignored' : 'untracked';
  if (repo.files[path] !== repo.index[path]) return repo.files[path] === undefined ? 'deleted' : 'modified';
  if (head[path] !== repo.index[path]) return 'staged';
  return 'committed';
}

/* ---------- making commits ---------- */

function commitNow(repo, msg, parents) {
  repo.seq += 1;
  const c = makeCommit(repo.commits, { msg, parents: parents.filter(Boolean), tree: repo.index, lane: currentBranch(repo) || 'detached', by: repo.user, seq: repo.seq });
  repo.commits[c.id] = c;
  if (repo.head.id !== undefined) repo.head = { id: c.id };
  else repo.branches[repo.head.ref] = c.id;
  return c;
}

/* ---------- output helpers ---------- */

const out = (lines, tone = 'ok', code = '') => ({ lines: [].concat(lines).filter((l) => l !== null && l !== undefined), tone, code });
const err = (lines, code) => out(lines, 'err', code);
const refsAt = (repo, id) => {
  const refs = [];
  const cur = currentBranch(repo);
  if (repo.head.id === id) refs.push('HEAD');
  for (const [b, at] of Object.entries(repo.branches)) if (at === id) refs.push(b === cur ? `HEAD -> ${b}` : b);
  for (const [b, at] of Object.entries(repo.tracking)) if (at === id) refs.push(b);
  return refs;
};
export const short = (id) => (id ? id.slice(0, 7) : '');

/* ---------- moving between snapshots ---------- */

/** Paths whose uncommitted changes the move to `target` would overwrite. */
function blocked(repo, target) {
  const head = headTree(repo);
  return keysOf(head, target, repo.index, repo.files).filter((p) => {
    const local = repo.files[p] !== head[p] || repo.index[p] !== head[p];
    return local && target[p] !== head[p] && !(repo.files[p] === target[p] && repo.index[p] === target[p]);
  });
}
/** Move the working folder and staging area to `target`, keeping uncommitted changes that do not clash. */
function checkoutTree(repo, target) {
  const head = headTree(repo);
  const files = {};
  const index = {};
  for (const p of keysOf(head, target, repo.index, repo.files)) {
    const localF = repo.files[p] !== head[p];
    const localI = repo.index[p] !== head[p];
    const f = localF ? repo.files[p] : target[p];
    const i = localI ? repo.index[p] : target[p];
    if (f !== undefined) files[p] = f;
    if (i !== undefined) index[p] = i;
  }
  repo.files = files;
  repo.index = index;
}

/* ---------- the shell: words and redirects ---------- */

/** Split a command line into words, honouring "double" and 'single' quotes. */
export function words(line) {
  const outW = [];
  let cur = '';
  let q = null;
  let any = false;
  for (const ch of String(line)) {
    if (q) { if (ch === q) q = null; else cur += ch; continue; }
    if (ch === '"' || ch === "'") { q = ch; any = true; continue; }
    if (/\s/.test(ch)) { if (cur || any) outW.push(cur); cur = ''; any = false; continue; }
    if (ch === '>') { if (cur || any) outW.push(cur); cur = ''; any = false; if (outW[outW.length - 1] === '>') outW[outW.length - 1] = '>>'; else outW.push('>'); continue; }
    cur += ch;
  }
  if (q) return null;
  if (cur || any) outW.push(cur);
  return outW;
}

const PATH_OK = /^(?!\/)(?!.*\.\.)[\w.@-]+(\/[\w.@-]+)*$/;
const cleanText = (s) => String(s).replace(/\\n/g, '\n');

function shell(world, w) {
  const repo = world.repo;
  const [cmd, ...args] = w;
  if (cmd === 'ls') {
    const names = keysOf(repo.files);
    return out(names.length ? names.join('  ') : '(this folder is empty)');
  }
  if (cmd === 'cat') {
    if (!args[0]) return err('cat needs a file name, like: cat index.html', 'usage');
    if (repo.files[args[0]] === undefined) return err(`cat: ${args[0]}: No such file`, 'no-file');
    return out(repo.files[args[0]].split('\n'));
  }
  if (cmd === 'touch') {
    if (!args[0] || !PATH_OK.test(args[0])) return err('touch needs a file name, like: touch notes.txt', 'usage');
    for (const p of args) if (repo.files[p] === undefined) repo.files[p] = '';
    return out([]);
  }
  if (cmd === 'rm') {
    const p = args.filter((a) => !a.startsWith('-'))[0];
    if (!p || repo.files[p] === undefined) return err(`rm: ${p || ''}: No such file`, 'no-file');
    delete repo.files[p];
    return out([]);
  }
  if (cmd === 'echo') {
    const r = args.findIndex((a) => a === '>' || a === '>>');
    const text = cleanText(args.slice(0, r < 0 ? undefined : r).join(' '));
    if (r < 0) return out(text.split('\n'));
    const p = args[r + 1];
    if (!p || !PATH_OK.test(p)) return err('Write to a file name after >, like: echo "Hello" > notes.txt', 'usage');
    if (args[r] === '>>' && repo.files[p] !== undefined && repo.files[p] !== '') repo.files[p] = `${repo.files[p]}\n${text}`;
    else repo.files[p] = text;
    return out([]);
  }
  return null;
}

/** Write a file the way the file editor does (not a command, but it is logged in the terminal). */
export function writeFile(world, path, text) {
  const next = clone(world);
  if (text === null) delete next.repo.files[path];
  else next.repo.files[path] = String(text);
  return next;
}

/* ---------- git commands ---------- */

const NEED_INIT = 'fatal: not a git repository. Run git init first to start one in this folder.';
const flag = (args, ...names) => args.some((a) => names.includes(a));
const plain = (args) => args.filter((a) => !a.startsWith('-'));
function msgOf(args) {
  for (let k = 0; k < args.length; k += 1) {
    if (args[k] === '-m' || args[k] === '-am' || args[k] === '--message') return args[k + 1] ?? '';
    if (args[k].startsWith('--message=')) return args[k].slice(10);
  }
  return null;
}

function gitInit(world) {
  const repo = world.repo;
  if (repo.inited) return out('Reinitialized existing Git repository (nothing changed: it was already one).', 'warn', 'reinit');
  repo.inited = true;
  repo.head = { ref: 'main' };
  return out(`Initialized empty Git repository in ${repo.folder}/.git/`);
}

function gitAdd(world, args) {
  const repo = world.repo;
  const paths = plain(args);
  if (!paths.length) return err('Nothing specified, nothing added. Name a file (git add index.html) or use git add . for every change.', 'add-empty');
  const all = paths.includes('.') || flag(args, '-A', '--all');
  const force = flag(args, '-f', '--force');
  const skip = (p) => !force && repo.index[p] === undefined && repo.files[p] !== undefined && ignoredBy(repo, p);
  const named = all ? [] : paths.filter(skip);
  if (named.length) return err([`The following paths are ignored by your .gitignore file: ${named.join(', ')}`, 'Git will not add them. That is the point of .gitignore: secrets and big files stay on your computer.'], 'ignored');
  const targets = all ? keysOf(repo.files, repo.index).filter((p) => !skip(p)) : paths;
  const warn = [];
  for (const p of targets) {
    if (repo.files[p] === undefined && repo.index[p] === undefined) return err(`fatal: pathspec '${p}' did not match any files. Check the name with ls.`, 'no-path');
    if (repo.files[p] === undefined) delete repo.index[p];
    else repo.index[p] = repo.files[p];
    if (repo.merging?.conflicts.includes(p)) {
      if (MARKER.test(repo.files[p] || '')) warn.push(`${p} still has conflict markers (<<<<<<<, =======, >>>>>>>). Remove them, then add it again.`);
      else repo.merging.conflicts = repo.merging.conflicts.filter((x) => x !== p);
    }
  }
  return warn.length ? out(warn, 'warn', 'markers') : out([]);
}

function gitCommit(world, args, task) {
  const repo = world.repo;
  if (flag(args, '-a', '-am')) {
    for (const p of keysOf(repo.index)) {
      if (repo.files[p] === undefined) delete repo.index[p];
      else repo.index[p] = repo.files[p];
    }
  }
  let msg = msgOf(args);
  if (repo.merging) {
    if (repo.merging.conflicts.length) return err([`error: Committing is not possible because you have unmerged files: ${repo.merging.conflicts.join(', ')}.`, 'Fix the conflict in the file, then git add it.'], 'unmerged');
    const marked = keysOf(repo.index).filter((p) => MARKER.test(repo.index[p]));
    if (marked.length) return err(`${marked.join(', ')} still has conflict markers. Edit the file, remove them, git add it, then commit.`, 'markers');
    const c = commitNow(repo, msg || `Merge branch '${repo.merging.name}'`, [headId(repo), repo.merging.theirs]);
    repo.merging = null;
    return out(`[${currentBranch(repo) || 'detached HEAD'} ${short(c.id)}] ${c.msg}`);
  }
  if (msg === null) return err('Add a message with -m, like: git commit -m "Add contact page". (Real Git would open a text editor here.)', 'no-message');
  if (!msg.trim()) return err('Aborting commit due to empty commit message. Say what changed, like: git commit -m "Fix typo in title".', 'empty-message');
  const s = status(repo);
  if (!s.staged.length) {
    if (s.changed.length || s.untracked.length) {
      const names = [...s.changed.map((x) => x.path), ...s.untracked];
      return err(['nothing added to commit but there are changes in your folder:', ...names.map((n) => `    ${n}`), 'Stage them first with git add <file> (or git add .), then commit.'], 'nothing-staged');
    }
    return err('nothing to commit, working tree clean. Change a file first.', 'nothing-to-commit');
  }
  const first = !headId(repo);
  const c = commitNow(repo, msg, [headId(repo)]);
  const n = s.staged.length;
  const lines = [`[${currentBranch(repo) || 'detached HEAD'}${first ? ' (root-commit)' : ''} ${short(c.id)}] ${msg}`, ` ${n} file${n === 1 ? '' : 's'} changed`];
  if (task?.branchFirst && currentBranch(repo) === 'main') {
    lines.push('Careful: you committed straight on main. This is the common mistake: make a branch first (git switch -c <name>), then commit there.');
    return out(lines, 'warn', 'main-commit');
  }
  if (repo.head.id !== undefined) lines.push('You are not on a branch (detached HEAD): this commit has no branch name. git switch -c <name> keeps it.');
  return out(lines);
}

function gitStatus(world) {
  const repo = world.repo;
  const s = status(repo);
  const b = currentBranch(repo);
  const lines = [b ? `On branch ${b}` : `HEAD detached at ${short(headId(repo))}`];
  const up = b && repo.upstream[b] && repo.tracking[`${repo.upstream[b]}/${b}`] !== undefined ? `${repo.upstream[b]}/${b}` : null;
  if (up) {
    const mine = repo.branches[b];
    const theirs = repo.tracking[up];
    const ahead = [...ancestors(repo, mine)].filter((x) => !ancestors(repo, theirs).has(x)).length;
    const behind = [...ancestors(repo, theirs)].filter((x) => !ancestors(repo, mine).has(x)).length;
    lines.push(ahead && behind ? `Your branch and '${up}' have diverged (${ahead} and ${behind} different commits).`
      : ahead ? `Your branch is ahead of '${up}' by ${ahead} commit${ahead === 1 ? '' : 's'}. (use git push to send it)`
        : behind ? `Your branch is behind '${up}' by ${behind} commit${behind === 1 ? '' : 's'}. (use git pull to get it)`
          : `Your branch is up to date with '${up}'.`);
  }
  if (!headId(repo)) lines.push('No commits yet');
  if (repo.merging) {
    lines.push('You have unmerged paths. (fix conflicts and run git commit)');
    if (s.conflicts.length) lines.push('Unmerged paths:', ...s.conflicts.map((p) => `    both modified:   ${p}`));
  }
  const conflicted = new Set(s.conflicts);
  const st = s.staged.filter((x) => !conflicted.has(x.path));
  const ch = s.changed.filter((x) => !conflicted.has(x.path));
  if (st.length) lines.push('Changes to be committed:', ...st.map((x) => `    ${`${x.kind}:`.padEnd(12)}${x.path}`));
  if (ch.length) lines.push('Changes not staged for commit:', ...ch.map((x) => `    ${`${x.kind}:`.padEnd(12)}${x.path}`));
  if (s.untracked.length) lines.push('Untracked files: (use git add <file> to include them)', ...s.untracked.map((p) => `    ${p}`));
  if (!st.length && !ch.length && !s.untracked.length && !repo.merging) lines.push(headId(repo) ? 'nothing to commit, working tree clean' : 'nothing to commit (create a file and use git add)');
  return out(lines);
}

function gitLog(world, args) {
  const repo = world.repo;
  if (!headId(repo)) return err(`fatal: your current branch '${currentBranch(repo)}' does not have any commits yet`, 'no-commits');
  const list = history(repo);
  const one = flag(args, '--oneline');
  const lines = [];
  for (const c of list) {
    const refs = refsAt(repo, c.id);
    const r = refs.length ? ` (${refs.join(', ')})` : '';
    if (one) lines.push(`${short(c.id)}${r} ${c.msg}`);
    else lines.push(`commit ${short(c.id)}${r}`, `Author: ${c.by}`, ...(c.parents.length > 1 ? [`Merge: ${c.parents.map(short).join(' ')}`] : []), `    ${c.msg}`, '');
  }
  if (!one && lines[lines.length - 1] === '') lines.pop();
  return out(lines);
}

/** Lines of a diff between two snapshots: "diff --git a/<p>", then +added and -removed lines. */
export function diffLines(a, b) {
  const lines = [];
  for (const p of keysOf(a, b)) {
    if (a[p] === b[p]) continue;
    lines.push(`diff --git a/${p} b/${p}`);
    if (a[p] === undefined) lines.push('new file');
    if (b[p] === undefined) lines.push('deleted file');
    for (const d of lineDiff(a[p] ?? '', b[p] ?? '')) if (d.s !== 'same') lines.push(`${d.s === 'add' ? '+' : '-'}${d.t}`);
  }
  return lines;
}

function gitDiff(world, args) {
  const repo = world.repo;
  const staged = flag(args, '--staged', '--cached');
  const refs = plain(args);
  let a;
  let b;
  if (refs.length >= 2) {
    const x = resolve(repo, refs[0]);
    const y = resolve(repo, refs[1]);
    if (!x || !y) return err(`fatal: unknown name '${!x ? refs[0] : refs[1]}'. Use a branch name or a commit id from git log.`, 'bad-ref');
    a = treeOf(repo, x); b = treeOf(repo, y);
  } else if (refs.length === 1) {
    const x = resolve(repo, refs[0]);
    if (!x) return err(`fatal: unknown name '${refs[0]}'. Use a branch name or a commit id from git log.`, 'bad-ref');
    a = treeOf(repo, x); b = repo.files;
  } else if (staged) { a = headTree(repo); b = repo.index; } else {
    a = repo.index;
    b = Object.fromEntries(Object.entries(repo.files).filter(([p]) => repo.index[p] !== undefined));
  }
  const lines = diffLines(a, b);
  if (!lines.length && !staged && !refs.length && status(repo).staged.length) return out('(no unstaged changes; your staged changes show with git diff --staged)');
  return out(lines);
}

function gitBranch(world, args) {
  const repo = world.repo;
  const names = plain(args);
  if (flag(args, '-d', '-D', '--delete')) {
    const n = names[0];
    if (!n || repo.branches[n] === undefined) return err(`error: branch '${n || ''}' not found.`, 'no-branch');
    if (n === currentBranch(repo)) return err(`error: Cannot delete branch '${n}': you are on it. Switch to another branch first.`, 'delete-current');
    if (!flag(args, '-D') && !isAncestor(repo, repo.branches[n], headId(repo))) return err(`error: The branch '${n}' is not fully merged. Merge it first, or use -D to throw its work away.`, 'not-merged');
    const at = repo.branches[n];
    delete repo.branches[n];
    return out(`Deleted branch ${n} (was ${short(at)}).`);
  }
  if (!names.length) {
    const all = keysOf(repo.branches);
    if (!all.length) return out(headId(repo) ? [] : `(no branches yet: ${currentBranch(repo)} appears after your first commit)`);
    return out([...(repo.head.id !== undefined ? [`* (HEAD detached at ${short(repo.head.id)})`] : []), ...all.map((b) => `${b === currentBranch(repo) ? '* ' : '  '}${b}`)]);
  }
  return makeBranch(repo, names[0], names[1]);
}

const BRANCH_NAME = /^(?!-)(?!.*\.\.)(?!.*\/$)[A-Za-z0-9._/-]{1,40}$/;
function makeBranch(repo, name, from) {
  if (!BRANCH_NAME.test(name)) return err(`fatal: '${name}' is not a valid branch name. Use letters, numbers and dashes, like add-contact.`, 'bad-name');
  if (repo.branches[name] !== undefined) return err(`fatal: a branch named '${name}' already exists.`, 'branch-exists');
  const at = from ? resolve(repo, from) : headId(repo);
  if (!at) return err(from ? `fatal: unknown name '${from}'.` : `fatal: Not a valid object name: '${currentBranch(repo)}'. Make your first commit before creating a branch.`, 'no-commits');
  repo.branches[name] = at;
  return out([]);
}

function switchTo(repo, name, how) {
  if (repo.merging) return err('You are in the middle of a merge. Finish it (fix, git add, git commit) or run git merge --abort first.', 'merging');
  if (repo.branches[name] === undefined) {
    if (repo.tracking[`origin/${name}`] !== undefined) {
      repo.branches[name] = repo.tracking[`origin/${name}`];
      repo.upstream[name] = 'origin';
    } else if (how === 'checkout' && resolve(repo, name)) {
      const id = resolve(repo, name);
      const bad = blocked(repo, treeOf(repo, id));
      if (bad.length) return err([`error: Your changes to ${bad.join(', ')} would be overwritten. Commit them (or git restore them) first.`], 'dirty');
      checkoutTree(repo, treeOf(repo, id));
      repo.head = { id };
      return out([`Note: switching to '${name}'.`, `You are looking at an old snapshot (detached HEAD at ${short(id)}). Look around, then git switch main to come back.`], 'warn', 'detached');
    } else {
      return err(`fatal: invalid reference: ${name}. See your branches with git branch, or make one with git switch -c ${name}.`, 'no-branch');
    }
  }
  if (currentBranch(repo) === name) return out(`Already on '${name}'`);
  const target = treeOf(repo, repo.branches[name]);
  const bad = blocked(repo, target);
  if (bad.length) return err([`error: Your local changes to ${bad.join(', ')} would be overwritten by switching.`, 'Commit your changes (or git restore them) before you switch branches.'], 'dirty');
  checkoutTree(repo, target);
  repo.head = { ref: name };
  return out(`Switched to branch '${name}'`);
}

function gitSwitch(world, args, how = 'switch') {
  const repo = world.repo;
  const names = plain(args);
  const create = flag(args, '-c', '-b', '--create');
  if (how === 'checkout' && args[0] === '--') return gitRestore(world, args.slice(1));
  if (!names.length) return err(how === 'switch' ? 'Name a branch: git switch main, or git switch -c new-branch to make one.' : 'Name a branch: git checkout main, or git checkout -b new-branch to make one.', 'usage');
  if (create) {
    if (!headId(repo) && !repo.inited) return err(NEED_INIT, 'no-repo');
    if (!headId(repo)) {
      if (keysOf(repo.branches).length) return err('fatal: make a commit first.', 'no-commits');
      repo.head = { ref: names[0] };
      return out(`Switched to a new branch '${names[0]}'`);
    }
    const r = makeBranch(repo, names[0], names[1]);
    if (r.tone === 'err') return r;
    if (names[1]) {
      const sw = switchTo(repo, names[0], how);
      return sw.tone === 'err' ? sw : out(`Switched to a new branch '${names[0]}'`);
    }
    repo.head = { ref: names[0] };
    return out(`Switched to a new branch '${names[0]}'`);
  }
  if (how === 'checkout' && repo.files[names[0]] !== undefined && repo.branches[names[0]] === undefined) return gitRestore(world, names);
  return switchTo(repo, names[0], how);
}

/** Merge commit `theirs` into the current branch; `label` names it in messages. */
export function mergeInto(repo, theirs, label, { noFF = false } = {}) {
  const ours = headId(repo);
  if (repo.merging) return err('You are already in the middle of a merge. Finish it (fix, git add, git commit) or run git merge --abort.', 'merging');
  if (!theirs) return err(`merge: ${label} - not something we can merge. Check the name with git branch.`, 'no-branch');
  if (isAncestor(repo, theirs, ours)) return out('Already up to date.');
  if (!ours || (!noFF && isAncestor(repo, ours, theirs))) {
    const bad = blocked(repo, treeOf(repo, theirs));
    if (bad.length) return err(`error: Your local changes to ${bad.join(', ')} would be overwritten by merge. Commit them first.`, 'dirty');
    checkoutTree(repo, treeOf(repo, theirs));
    if (repo.head.id !== undefined) repo.head = { id: theirs }; else repo.branches[repo.head.ref] = theirs;
    const changed = keysOf(treeOf(repo, ours), treeOf(repo, theirs)).filter((p) => treeOf(repo, ours)[p] !== treeOf(repo, theirs)[p]);
    return out([`Updating ${short(ours) || '0000000'}..${short(theirs)}`, 'Fast-forward', ...changed.map((p) => ` ${p}`)]);
  }
  const s = status(repo);
  if (s.staged.length || s.changed.length) return err('error: Your local changes would be overwritten by merge. Commit them (or git restore them) first.', 'dirty');
  const base = treeOf(repo, mergeBase(repo, ours, theirs));
  const A = treeOf(repo, ours);
  const B = treeOf(repo, theirs);
  const tree = {};
  const conflicts = [];
  const files = { ...repo.files };
  for (const p of keysOf(base, A, B)) {
    const r = mergeFile(base[p], A[p], B[p], currentBranch(repo) || 'HEAD', label);
    if (r.conflict) { conflicts.push(p); files[p] = r.text; tree[p] = A[p] ?? ''; continue; }
    if (r.text === undefined) { delete files[p]; continue; }
    tree[p] = r.text;
    files[p] = r.text;
  }
  repo.index = tree;
  repo.files = files;
  if (conflicts.length) {
    repo.merging = { theirs, name: label, conflicts };
    return err([...conflicts.map((p) => `CONFLICT (content): Merge conflict in ${p}`), 'Automatic merge failed; fix conflicts and then commit the result.'], 'conflict');
  }
  const c = commitNow(repo, `Merge branch '${label}'`, [ours, theirs]);
  return out([`Merge made by the 'ort' strategy. (new merge commit ${short(c.id)})`]);
}

/** One file's three-way merge: { text } (undefined = deleted) or { conflict: true, text with markers }. */
export function mergeFile(base, ours, theirs, oursName = 'HEAD', theirsName = 'theirs') {
  if (ours === theirs) return { text: ours };
  if (theirs === base) return { text: ours };
  if (ours === base) return { text: theirs };
  if (ours === undefined || theirs === undefined) {
    return { conflict: true, text: `<<<<<<< ${oursName}\n${ours ?? '(deleted)'}\n=======\n${theirs ?? '(deleted)'}\n>>>>>>> ${theirsName}` };
  }
  const r = diff3(base ?? '', ours, theirs, oursName, theirsName);
  return r.conflict ? { conflict: true, text: r.text } : { text: r.text };
}

function gitMerge(world, args) {
  const repo = world.repo;
  if (flag(args, '--abort')) {
    if (!repo.merging) return err('fatal: There is no merge to abort.', 'no-merge');
    const head = headTree(repo);
    const theirsTree = treeOf(repo, repo.merging.theirs);
    const keep = Object.fromEntries(Object.entries(repo.files).filter(([p]) => !(p in head) && !(p in theirsTree)));
    repo.merging = null;
    repo.index = { ...head };
    repo.files = { ...head, ...keep };
    return out('Merge stopped: your files are back to how they were before git merge.');
  }
  const name = plain(args)[0];
  if (!name) return err('Name the branch to merge in, like: git merge add-contact', 'usage');
  if (name === currentBranch(repo)) return err(`You are on ${name}: switch to the branch that should receive the work first (git switch main), then git merge ${name}.`, 'self-merge');
  return mergeInto(repo, resolve(repo, name), name, { noFF: flag(args, '--no-ff') });
}

function gitRestore(world, args) {
  const repo = world.repo;
  const paths = plain(args);
  if (!paths.length) return err('Name the file to restore, like: git restore index.html', 'usage');
  const staged = flag(args, '--staged', '-S');
  const head = headTree(repo);
  const targets = paths.includes('.') ? keysOf(repo.files, repo.index, head) : paths;
  for (const p of targets) {
    if (staged) {
      if (head[p] === undefined && repo.index[p] === undefined) return err(`error: pathspec '${p}' did not match any file known to git`, 'no-path');
      if (head[p] === undefined) delete repo.index[p]; else repo.index[p] = head[p];
    } else {
      if (repo.index[p] === undefined) {
        if (paths.includes('.')) continue;
        return err(`error: pathspec '${p}' did not match any file known to git. (A new file Git has never seen cannot be restored: just delete it with rm.)`, 'no-path');
      }
      repo.files[p] = repo.index[p];
    }
  }
  return out([]);
}

function gitReset(world, args) {
  const repo = world.repo;
  const ref = plain(args)[0] || 'HEAD';
  const target = resolve(repo, ref);
  if (!target) return err(`fatal: ambiguous argument '${ref}': there is no commit there. Look at git log to see how far back you can go.`, 'bad-ref');
  if (repo.merging) repo.merging = null;
  if (repo.head.id !== undefined) repo.head = { id: target }; else repo.branches[repo.head.ref] = target;
  if (flag(args, '--soft')) return out(`HEAD is now at ${short(target)} ${repo.commits[target].msg} (your changes are kept and still staged)`);
  const untracked = Object.fromEntries(Object.entries(repo.files).filter(([p]) => repo.index[p] === undefined && treeOf(repo, target)[p] === undefined));
  repo.index = { ...treeOf(repo, target) };
  if (flag(args, '--hard')) {
    repo.files = { ...treeOf(repo, target), ...untracked };
    return out([`HEAD is now at ${short(target)} ${repo.commits[target].msg}`, 'Careful: --hard threw away every uncommitted change. --soft keeps your work.'], 'warn', 'hard');
  }
  return out(`Unstaged changes after reset. HEAD is now at ${short(target)} (your edits are still in the files)`);
}

function gitShow(world, args) {
  const repo = world.repo;
  const id = resolve(repo, plain(args)[0] || 'HEAD');
  if (!id) return err('fatal: no such commit. Pick an id from git log.', 'bad-ref');
  const c = repo.commits[id];
  return out([`commit ${short(id)}`, `Author: ${c.by}`, `    ${c.msg}`, '', ...diffLines(treeOf(repo, c.parents[0]), c.tree)]);
}

function gitConfig(world, args) {
  const repo = world.repo;
  const p = plain(args);
  if (p[0] === 'user.name' && p[1]) { repo.user = p[1]; return out([]); }
  if (p[0] === 'user.name') return out(repo.user);
  if (p[0] === 'user.email') return out([]);
  return out('This practice keeps only user.name (your name on commits).', 'warn', 'config');
}

/* ---------- G3: git rm, git stash, git rebase ---------- */

function gitRm(world, args) {
  const repo = world.repo;
  const paths = plain(args);
  if (!paths.length) return err('Name the file: git rm --cached secret.env stops tracking it and keeps it in your folder.', 'usage');
  const cached = flag(args, '--cached');
  for (const p of paths) if (repo.index[p] === undefined) return err(`fatal: pathspec '${p}' did not match any files Git tracks. Check the name with git status.`, 'no-path');
  for (const p of paths) { delete repo.index[p]; if (!cached) delete repo.files[p]; }
  return out([...paths.map((p) => `rm '${p}'`), cached ? 'The file stays in your folder; Git stops tracking it after your next commit.' : null]);
}

/** Paths whose working folder or staging area differ from HEAD (tracked files only: untracked files stay put). */
const localChanges = (repo) => { const head = headTree(repo); return keysOf(head, repo.index).filter((p) => repo.index[p] !== head[p] || (repo.files[p] !== head[p] && repo.index[p] !== undefined)); };

function gitStash(world, args) {
  const repo = world.repo;
  const sub = plain(args)[0] || 'push';
  repo.stash = repo.stash || [];
  if (sub === 'list') return out(repo.stash.map((s, k) => `stash@{${k}}: WIP on ${s.branch}: ${s.msg}`));
  if (sub === 'push' || sub === 'save') {
    if (repo.merging) return err('You are in the middle of a merge. Finish it or run git merge --abort first.', 'merging');
    if (!headId(repo)) return err('You do not have the initial commit yet. Commit first, then stash.', 'no-commits');
    const changed = localChanges(repo);
    if (!changed.length) return out('No local changes to save', 'warn', 'no-changes');
    const head = headTree(repo);
    const files = {};
    const index = {};
    for (const p of changed) { files[p] = repo.files[p] ?? null; index[p] = repo.index[p] ?? null; }
    repo.stash.unshift({ base: { ...head }, files, index, branch: currentBranch(repo) || 'detached', msg: repo.commits[headId(repo)].msg });
    for (const p of changed) {
      if (head[p] === undefined) { delete repo.index[p]; delete repo.files[p]; } else { repo.index[p] = head[p]; repo.files[p] = head[p]; }
    }
    return out([`Saved working directory and index state WIP on ${repo.stash[0].branch}: ${repo.stash[0].msg}`, 'Your folder is back to the last commit. git stash pop brings the changes back.']);
  }
  if (sub === 'drop') { if (!repo.stash.length) return err('No stash entries found.', 'no-stash'); repo.stash.shift(); return out('Dropped stash@{0}'); }
  if (sub === 'pop' || sub === 'apply') {
    if (!repo.stash.length) return err('No stash entries found. git stash saves your changes first.', 'no-stash');
    const s = repo.stash[0];
    const head = headTree(repo);
    const next = {};
    const bad = [];
    for (const p of keysOf(s.files)) {
      const want = s.files[p] ?? undefined;
      if (repo.files[p] !== head[p] && repo.files[p] !== want) { bad.push(p); continue; }
      const r = head[p] === s.base[p] ? { text: want } : mergeFile(s.base[p], head[p], want);
      if (r.conflict) { bad.push(p); continue; }
      next[p] = r.text;
    }
    if (bad.length) return err([`error: Your changes to ${bad.join(', ')} would clash with the stash.`, 'Commit or git restore them first, then pop again. The stash is kept.'], 'stash-conflict');
    for (const [p, text] of Object.entries(next)) {
      if (text === undefined) { delete repo.files[p]; delete repo.index[p]; continue; }
      repo.files[p] = text;
      if (s.base[p] === undefined && s.index[p] !== null && repo.index[p] === undefined) repo.index[p] = text; // a new staged file stays staged
    }
    if (sub === 'pop') repo.stash.shift();
    return out([`Your changes are back in ${keysOf(next).join(', ')}.`, sub === 'pop' ? 'Dropped stash@{0}' : 'The stash is kept (git stash drop removes it).']);
  }
  return err('Use git stash, git stash list, git stash pop or git stash drop.', 'usage');
}

function gitRebase(world, args) {
  const repo = world.repo;
  const name = plain(args)[0];
  const cur = currentBranch(repo);
  if (flag(args, '--abort')) return err('fatal: No rebase in progress.', 'no-rebase');
  if (!name) return err('Name the branch to put your commits on top of, like: git rebase main', 'usage');
  if (!cur) return err('You are not on a branch. git switch to your branch first.', 'detached');
  if (repo.merging) return err('You are in the middle of a merge. Finish it or run git merge --abort first.', 'merging');
  const onto = resolve(repo, name);
  if (!onto) return err(`fatal: invalid upstream '${name}'. See your branches with git branch.`, 'no-branch');
  const s = status(repo);
  if (s.staged.length || s.changed.length) return err('error: cannot rebase: You have unstaged changes. Commit them (or git stash them) first.', 'dirty');
  const ours = headId(repo);
  if (isAncestor(repo, onto, ours)) return out(`Current branch ${cur} is up to date.`);
  if (isAncestor(repo, ours, onto)) {
    checkoutTree(repo, treeOf(repo, onto));
    repo.branches[cur] = onto;
    return out([`Fast-forwarded ${cur} to ${name}.`]);
  }
  const base = ancestors(repo, onto);
  const mine = history(repo, ours).filter((c) => !base.has(c.id)).reverse();
  if (mine.some((c) => c.parents.length > 1)) return err('This practice rebases only plain commits, not merge commits. Use git merge instead.', 'rebase-merges');
  let tip = onto;
  let tree = { ...treeOf(repo, onto) };
  const made = [];
  for (const c of mine) {
    const before = treeOf(repo, c.parents[0]);
    const next = {};
    for (const p of keysOf(before, tree, c.tree)) {
      const r = mergeFile(before[p], tree[p], c.tree[p], name, cur);
      if (r.conflict) return err([`CONFLICT (content): ${p} changed on both ${name} and ${cur}.`, `This practice stops a rebase with a conflict, so nothing changed. Use git merge ${name} and fix the conflict there.`], 'rebase-conflict');
      if (r.text !== undefined) next[p] = r.text;
    }
    tree = next;
    repo.seq += 1;
    const n = makeCommit(repo.commits, { msg: c.msg, parents: [tip], tree, lane: cur, by: c.by, seq: repo.seq });
    repo.commits[n.id] = n;
    made.push(n);
    tip = n.id;
  }
  checkoutTree(repo, tree);
  repo.branches[cur] = tip;
  return out([`Successfully rebased and updated ${cur}.`, `${made.length} commit${made.length === 1 ? '' : 's'} copied on top of ${name}, with new ids: ${made.map((c) => short(c.id)).join(' ')}.`]);
}

/* ---------- remotes: the practice GitHub (hub.js) ---------- */

function gitRemote(world, args) {
  const repo = world.repo;
  const p = plain(args);
  if (p[0] === 'add') {
    const [, name, url] = p;
    if (!name || !url) return err('Use: git remote add origin <address of your repository>', 'usage');
    if (repo.remotes[name]) return err(`error: remote ${name} already exists.`, 'remote-exists');
    const at = parseHubUrl(url);
    if (!at) return err(`This practice only talks to nm7's practice GitHub. Copy the address from your repository page: ${HUB_ADDRESS}<owner>/<repo>.git`, 'bad-url');
    repo.remotes[name] = at;
    return out([]);
  }
  if (p[0] === 'remove' || p[0] === 'rm') {
    if (!repo.remotes[p[1]]) return err(`error: No such remote: '${p[1] || ''}'`, 'no-remote');
    delete repo.remotes[p[1]];
    return out([]);
  }
  const names = keysOf(repo.remotes);
  if (flag(args, '-v')) return out(names.flatMap((n) => [`${n}\t${HUB_ADDRESS}${repo.remotes[n].owner}/${repo.remotes[n].repo}.git (fetch)`, `${n}\t${HUB_ADDRESS}${repo.remotes[n].owner}/${repo.remotes[n].repo}.git (push)`]));
  return out(names);
}

function remoteOf(world, name) {
  const at = world.repo.remotes[name];
  if (!at) return { e: err(`fatal: '${name}' does not appear to be a git repository. Connect one first: git remote add ${name} <address>`, 'no-remote') };
  if (!world.hub) return { e: err('There is no practice GitHub in this exercise.', 'no-hub') };
  const r = hubRepo(world.hub, at.owner, at.repo);
  if (!r) return { e: err(`remote: Repository not found (${at.owner}/${at.repo}). Create it on Practice GitHub first.`, 'no-hub-repo') };
  return { at, r };
}

function gitPush(world, args) {
  const repo = world.repo;
  const p = plain(args);
  const cur = currentBranch(repo);
  const remote = p[0] || (cur && repo.upstream[cur]) || 'origin';
  const branch = p[1] || cur;
  const setUp = flag(args, '-u', '--set-upstream');
  if (!repo.remotes[remote]) return err(repo.inited && !keysOf(repo.remotes).length ? 'fatal: No configured push destination. Connect your repository first: git remote add origin <address>' : `fatal: '${remote}' does not appear to be a git repository.`, 'no-remote');
  if (!branch || repo.branches[branch] === undefined) return err(`error: src refspec ${branch || ''} does not match any. Make a commit first, or check the branch name.`, 'no-branch');
  if (!p[0] && !setUp && !repo.upstream[branch]) return err([`fatal: The current branch ${branch} has no upstream branch.`, `To push it and remember where it goes, use: git push -u origin ${branch}`], 'no-upstream');
  const { at, r, e } = remoteOf(world, remote);
  if (e) return e;
  if (r.locked && at.owner !== world.hub.user) return err([`remote: Permission to ${at.owner}/${at.repo} denied to ${world.hub.user}.`, `You cannot push to someone else's repository. Fork it on Practice GitHub, clone your fork, and push there.`], 'no-access');
  const res = hubPush(world.hub, at.owner, at.repo, branch, repo.branches[branch], repo.commits);
  if (!res.ok) return err([`To ${HUB_ADDRESS}${at.owner}/${at.repo}.git`, ` ! [rejected]        ${branch} -> ${branch} (fetch first)`, 'error: the practice GitHub has commits you do not have. Run git pull first, then push again.'], 'rejected');
  repo.tracking[`${remote}/${branch}`] = repo.branches[branch];
  if (setUp) repo.upstream[branch] = remote;
  const lines = [`To ${HUB_ADDRESS}${at.owner}/${at.repo}.git`, res.same ? 'Everything up-to-date' : `   ${res.from ? `${short(res.from)}..${short(repo.branches[branch])}` : '* [new branch]'}  ${branch} -> ${branch}`];
  if (setUp) lines.push(`branch '${branch}' set up to track '${remote}/${branch}'.`);
  if (res.newBranch && branch !== r.main) lines.push(`Open a pull request for '${branch}' on Practice GitHub.`);
  return out(lines);
}

function fetchFrom(world, remote) {
  const { at, e } = remoteOf(world, remote);
  if (e) return { e };
  const got = hubCommits(world.hub, at.owner, at.repo);
  let fresh = 0;
  for (const c of Object.values(got.commits)) if (!world.repo.commits[c.id]) { world.repo.commits[c.id] = clone(c); fresh += 1; }
  const seq = Math.max(world.repo.seq, ...Object.values(world.repo.commits).map((c) => c.seq || 0));
  world.repo.seq = seq;
  const moved = [];
  for (const [b, id] of Object.entries(got.branches)) {
    if (world.repo.tracking[`${remote}/${b}`] !== id) moved.push(b);
    world.repo.tracking[`${remote}/${b}`] = id;
  }
  return { fresh, moved };
}

function gitFetch(world, args) {
  const remote = plain(args)[0] || 'origin';
  const r = fetchFrom(world, remote);
  if (r.e) return r.e;
  return out(r.moved.length ? r.moved.map((b) => `From practice GitHub: ${remote}/${b} updated`) : 'Nothing new on the practice GitHub.');
}

function gitPull(world, args) {
  const repo = world.repo;
  const cur = currentBranch(repo);
  if (!cur) return err('You are not on a branch. git switch main first.', 'detached');
  const p = plain(args);
  const remote = p[0] || repo.upstream[cur] || (repo.remotes.origin ? 'origin' : null);
  if (!remote || !repo.remotes[remote]) return err('fatal: No remote to pull from. Connect one first: git remote add origin <address>', 'no-remote');
  const branch = p[1] || cur;
  const f = fetchFrom(world, remote);
  if (f.e) return f.e;
  const theirs = repo.tracking[`${remote}/${branch}`];
  if (theirs === undefined) return err(`fatal: couldn't find remote ref ${branch}. Push it first, or check the name.`, 'no-remote-branch');
  if (!p[0] && !repo.upstream[cur]) repo.upstream[cur] = remote;
  const m = mergeInto(repo, theirs, `${remote}/${branch}`);
  return { ...m, lines: [`From practice GitHub: ${remote}/${branch}`, ...m.lines] };
}

function gitClone(world, args) {
  const url = plain(args)[0];
  if (!url) return err(`Use: git clone ${HUB_ADDRESS}<owner>/<repo>.git`, 'usage');
  const at = parseHubUrl(url);
  if (!at) return err(`This practice only clones from nm7's practice GitHub: ${HUB_ADDRESS}<owner>/<repo>.git`, 'bad-url');
  if (world.repo.inited) return err('This practice folder already has a repository. Press Reset to start with an empty folder, then clone.', 'clone-here');
  if (!world.hub || !hubRepo(world.hub, at.owner, at.repo)) return err(`remote: Repository not found (${at.owner}/${at.repo}).`, 'no-hub-repo');
  const got = hubCommits(world.hub, at.owner, at.repo);
  const repo = newRepo({}, world.repo.user);
  repo.inited = true;
  repo.folder = at.repo;
  repo.commits = clone(got.commits);
  repo.seq = Math.max(0, ...Object.values(repo.commits).map((c) => c.seq || 0));
  repo.remotes.origin = at;
  for (const [b, id] of Object.entries(got.branches)) repo.tracking[`origin/${b}`] = id;
  const main = got.main;
  if (got.branches[main] !== undefined) {
    repo.branches[main] = got.branches[main];
    repo.upstream[main] = 'origin';
    repo.head = { ref: main };
    repo.index = { ...treeOf(repo, got.branches[main]) };
    repo.files = { ...repo.index };
  }
  world.repo = repo;
  return out([`Cloning into '${at.repo}'...`, `Done. You are now inside ${at.repo}, on ${main}, with ${Object.keys(repo.commits).length} commits.`]);
}

/* ---------- running a line ---------- */

const GIT = {
  init: gitInit, add: gitAdd, commit: gitCommit, status: gitStatus, log: gitLog, diff: gitDiff, branch: gitBranch,
  switch: (w, a) => gitSwitch(w, a, 'switch'), checkout: (w, a) => gitSwitch(w, a, 'checkout'), merge: gitMerge,
  restore: gitRestore, reset: gitReset, show: gitShow, config: gitConfig, remote: gitRemote, push: gitPush,
  pull: gitPull, fetch: gitFetch, clone: gitClone, rm: gitRm, stash: gitStash, rebase: gitRebase,
};
export const COMMANDS = Object.keys(GIT);
const NO_INIT_OK = new Set(['init', 'clone', 'config', 'status']);

export const HELP = [
  'Practice terminal: a safe, pretend Git. Nothing here touches a real computer or GitHub.',
  'Files:  ls   cat <file>   echo "text" > <file>   echo "more" >> <file>   touch <file>   rm <file>',
  'Start:  git init   git status   git add <file> | .   git commit -m "message"',
  'Look:   git log [--oneline]   git diff [--staged]   git show [id]',
  'Undo:   git restore <file>   git restore --staged <file>   git reset --soft HEAD~1   git rm --cached <file>',
  'Shelf:  git stash   git stash list   git stash pop   git rebase <branch>',
  'Branch: git branch [name]   git switch <name>   git switch -c <name>   git checkout -b <name>   git merge <name>',
  'Share:  git remote add origin <address>   git push -u origin main   git pull   git clone <address>',
  'Also:   clear (empty the screen)   help',
];

/**
 * Run one command line. Returns { world, lines, tone: ok | warn | err, code, cmd }. `task` (optional) turns on
 * task-only warnings (branchFirst: committing on main is the common mistake).
 */
export function run(world0, line, task = null) {
  const world = clone(world0);
  const cmd = String(line || '').trim();
  const done = (r) => { world.repo.last = { cmd, code: r.code, tone: r.tone }; return { world, cmd, ...r }; };
  if (!cmd) return { world: world0, cmd, lines: [], tone: 'ok', code: 'empty' };
  const w = words(cmd);
  if (!w) return done(err('A quote is not closed. Put the closing " at the end.', 'quote'));
  if (w[0] === 'help') return done(out(HELP));
  if (w[0] === 'clear') return done(out([], 'ok', 'clear'));
  if (w[0] === 'pwd') return done(out(`/home/${PROMPT_USER}/${world.repo.folder}`));
  if (w[0] === 'cd') return done(out(w[1] && w[1] !== '.' ? 'This practice has one folder, so you are already in the right place.' : [], 'warn', 'cd'));
  const sh = shell(world, w);
  if (sh) return done(sh);
  if (w[0] !== 'git') {
    if (w[0] === 'Git' || w[0] === 'GIT') return done(err(`Commands are lowercase: git ${w.slice(1).join(' ')}`, 'case'));
    return done(err(`${w[0]}: command not found. Type help to see what this practice terminal knows.`, 'unknown'));
  }
  const sub = w[1];
  if (!sub || sub === '--help' || sub === 'help') return done(out(HELP));
  if (sub === '--version' || sub === 'version') return done(out('git version 2 (nm7 practice)'));
  const fn = GIT[sub];
  if (!fn) {
    const near = COMMANDS.find((c) => c.startsWith(sub.slice(0, 2)));
    return done(err(`git: '${sub}' is not a git command here.${near ? ` Did you mean git ${near}?` : ''} Type help for the list.`, 'unknown-git'));
  }
  if (!world.repo.inited && !NO_INIT_OK.has(sub)) return done(err(NEED_INIT, 'no-repo'));
  if (sub === 'status' && !world.repo.inited) return done(err(NEED_INIT, 'no-repo'));
  return done(fn(world, w.slice(2), task));
}

/**
 * Something happens on the practice GitHub (a lesson step or a setup, not the student): { do: 'commit' | 'openPr' |
 * 'review' | 'comment' | 'merge', repo: 'owner/name', ... }. commit: branch, by, msg, files (a teammate's push);
 * openPr: from, into, title, text, by; review: n, by, state, text; comment: n, by, text; merge: n, by. G3, the
 * profile: pin / unpin (the repo), bio (name, bio), about (the repo's about line: about), fork (copy it to your name),
 * create (name, readme: a new repository of yours, like Create repository).
 * Returns { world, ok }.
 */
export function hubDo(world0, spec) {
  const world = clone(world0);
  const [owner, name] = String(spec.repo || '').split('/');
  if (world.hub && spec.do === 'create') { // G3: Create repository on Practice GitHub (name, readme: true for a first README)
    if (!/^[A-Za-z0-9._-]{1,60}$/.test(spec.name || '') || hubRepo(world.hub, world.hub.user, spec.name)) return { world: world0, ok: false };
    createRepo(world.hub, { name: spec.name, files: spec.readme ? { 'README.md': `# ${spec.name}` } : null });
    return { world, ok: true };
  }
  if (!world.hub || (spec.do !== 'bio' && !hubRepo(world.hub, owner, name))) return { world: world0, ok: false };
  const acts = {
    commit: () => { hubCommit(world.hub, owner, name, spec.branch || 'main', { by: spec.by, msg: spec.msg, files: spec.files || {} }); return true; },
    openPr: () => openPr(world.hub, owner, name, spec).ok,
    review: () => reviewPr(world.hub, owner, name, spec.n, spec).ok,
    comment: () => commentPr(world.hub, owner, name, spec.n, spec).ok,
    merge: () => mergePr(world.hub, owner, name, spec.n, spec).ok,
    pin: () => pinRepo(world.hub, name).ok,
    unpin: () => unpinRepo(world.hub, name).ok,
    bio: () => setBio(world.hub, spec).ok,
    about: () => setAbout(world.hub, owner, name, spec).ok,
    fork: () => forkRepo(world.hub, owner, name).ok,
  };
  const ok = acts[spec.do] ? acts[spec.do]() : false;
  return { world: ok ? world : world0, ok };
}

/** One run item: a command line, a file edit { write, text } or a practice GitHub event { hub: spec }. */
export function runItem(world, item, task = null) {
  if (typeof item === 'string') return run(world, item, task);
  if (item.hub) {
    const r = hubDo(world, item.hub);
    return { world: r.world, cmd: '', lines: [], tone: r.ok ? 'ok' : 'err', code: r.ok ? 'hub' : 'hub-failed' };
  }
  return { world: writeFile(world, item.write, item.text), cmd: '', lines: [], tone: 'ok', code: 'write' };
}

/** Run several lines in order (setups, lesson steps, tests). Throws on an error when `strict`. */
export function runAll(world, lines, { strict = false, task = null } = {}) {
  let cur = world;
  const results = [];
  for (const line of lines || []) {
    const r = runItem(cur, line, task);
    if (strict && r.tone === 'err') throw new Error(`"${typeof line === 'string' ? line : JSON.stringify(line)}" failed: ${r.lines.join(' / ')}`);
    results.push(r);
    cur = r.world;
  }
  return { world: cur, results };
}
