// Project mode (/playground/project): the file tree. A project is a list of files { path, text } ("src/util.py") and
// a list of folders (so an empty folder stays). These helpers are pure (no React): the page and the tests use them.
// The rules match the server (backend app/playground/projects.py): each part of a path uses letters, numbers, dots,
// dashes and underscores (max 40), at most DEPTH folders deep, a name once per folder (any case), no "..".

export const DEPTH = 4;
export const MAX_FILES = 60;
export const MAX_FOLDERS = 30;
export const MAX_CHARS = 300_000;
const PART = /^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,39}$/;

/** A path as the server keeps it, or '' when it isn't allowed. */
export function cleanPath(p) {
  const parts = String(p || '').trim().replace(/^\/+|\/+$/g, '').split('/');
  if (!parts[0] || parts.length > DEPTH + 1) return '';
  return parts.every((x) => PART.test(x) && x !== '.' && x !== '..') ? parts.join('/') : '';
}

export const baseName = (p) => String(p).split('/').pop();
export const dirName = (p) => String(p).split('/').slice(0, -1).join('/');
export const join = (dir, name) => (dir ? `${dir}/${name}` : name);
const lc = (s) => s.toLowerCase();
const under = (p, dir) => lc(p).startsWith(`${lc(dir)}/`);

/** Every folder of the project: the ones kept, plus the parents of every file and folder. */
export function allFolders(files, folders = []) {
  const out = new Set();
  const addParents = (p) => { const parts = p.split('/'); for (let i = 1; i < parts.length; i++) out.add(parts.slice(0, i).join('/')); };
  folders.forEach((d) => { out.add(d); addParents(d); });
  files.forEach((f) => addParents(f.path));
  return [...out].sort();
}

/** The tree for the side panel: [{ type: 'folder', path, name, children }, { type: 'file', path, name }], folders
 * first, then files, each in name order. */
export function buildTree(files, folders = []) {
  const root = { children: [] };
  const nodes = { '': root };
  for (const d of allFolders(files, folders)) {
    const node = { type: 'folder', path: d, name: baseName(d), children: [] };
    nodes[d] = node;
    (nodes[dirName(d)] || root).children.push(node);
  }
  for (const f of files) (nodes[dirName(f.path)] || root).children.push({ type: 'file', path: f.path, name: baseName(f.path) });
  const sort = (n) => {
    n.children.sort((a, b) => (a.type === b.type ? a.name.localeCompare(b.name) : a.type === 'folder' ? -1 : 1));
    n.children.forEach((c) => c.children && sort(c));
  };
  sort(root);
  return root.children;
}

/** Is this name free in the project (no file or folder with it, any case)? */
export const taken = (files, folders, path) => files.some((f) => lc(f.path) === lc(path)) || allFolders(files, folders).some((d) => lc(d) === lc(path));

/** Adds a file or a folder. Returns { files, folders } or { error: 'name' | 'taken' | 'limit' }. */
export function add(files, folders, path, kind = 'file', text = '') {
  const p = cleanPath(path);
  if (!p) return { error: 'name' };
  if (taken(files, folders, p)) return { error: 'taken' };
  if (kind === 'folder') {
    if (folders.length >= MAX_FOLDERS) return { error: 'limit' };
    return { files, folders: [...folders, p] };
  }
  if (files.length >= MAX_FILES) return { error: 'limit' };
  return { files: [...files, { path: p, text }], folders };
}

/** Renames (or moves) a file or a folder with everything in it. Returns { files, folders, map } (old path -> new
 * path for every file that moved) or { error }. */
export function rename(files, folders, from, to) {
  const p = cleanPath(to);
  if (!p) return { error: 'name' };
  const caseOnly = lc(p) === lc(from); // "Main.py" -> "main.py"
  if (!caseOnly && taken(files, folders, p)) return { error: 'taken' };
  if (!caseOnly && under(p, from)) return { error: 'name' }; // a folder can't go inside itself
  const move = (x) => (x === from ? p : under(x, from) ? p + x.slice(from.length) : x);
  if (files.some((f) => move(f.path).split('/').length > DEPTH + 1)) return { error: 'name' };
  const map = {};
  const nf = files.map((f) => { const n = move(f.path); if (n !== f.path) map[f.path] = n; return n === f.path ? f : { ...f, path: n }; });
  return { files: nf, folders: folders.map(move), map };
}

/** Deletes a file, or a folder with everything in it. */
export function remove(files, folders, path) {
  return {
    files: files.filter((f) => f.path !== path && !under(f.path, path)),
    folders: folders.filter((d) => d !== path && !under(d, path)),
  };
}

export const totalChars = (files) => files.reduce((n, f) => n + f.text.length, 0);

/** The file a project runs first. */
export const ENTRY = { python: 'main.py', javascript: 'main.js', web: 'index.html' };

export const STARTERS = {
  python: {
    files: [
      { path: 'main.py', text: '# The project runs main.py. Files in folders can be imported: from lib.greet import hello\nfrom lib.greet import hello\n\nname = input()\nprint(hello(name))\n' },
      { path: 'lib/__init__.py', text: '' },
      { path: 'lib/greet.py', text: 'def hello(name):\n    return f"Hello, {name}!"\n' },
    ],
    tests: [{ name: 'Says hello', stdin: 'Asha', expected: 'Hello, Asha!', hidden: false }],
  },
  javascript: {
    files: [
      { path: 'main.js', text: "// The project runs main.js. Other files can be imported: import { hello } from './lib/greet.js'\nimport { hello } from './lib/greet.js';\n\nconst name = readLine();\nconsole.log(hello(name));\n" },
      { path: 'lib/greet.js', text: 'export const hello = (name) => `Hello, ${name}!`;\n' },
    ],
    tests: [{ name: 'Says hello', stdin: 'Ravi', expected: 'Hello, Ravi!', hidden: false }],
  },
  web: {
    files: [
      { path: 'index.html', text: '<!-- The project opens index.html. CSS and JS files are linked as usual. -->\n<link rel="stylesheet" href="css/style.css">\n<main>\n  <h1>My project</h1>\n  <button id="go">Count</button> <span id="n">0</span>\n</main>\n<script src="js/app.js"></script>\n' },
      { path: 'css/style.css', text: 'body { font-family: system-ui, sans-serif; margin: 24px; }\nh1 { color: #4338ca; }\n' },
      { path: 'js/app.js', text: "let n = 0;\ndocument.getElementById('go').addEventListener('click', () => {\n  n += 1;\n  document.getElementById('n').textContent = n;\n  console.log('Clicked', n);\n});\n" },
    ],
    tests: [],
  },
};

export const starterProject = (lang) => {
  const s = STARTERS[lang] || STARTERS.python;
  return { files: s.files.map((f) => ({ ...f })), folders: [], tests: s.tests.map((t) => ({ ...t })) };
};
