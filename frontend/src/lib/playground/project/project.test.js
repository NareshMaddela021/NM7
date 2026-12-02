import { execFileSync, spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { transform } from 'sucrase';
import { add, allFolders, buildTree, cleanPath, remove, rename, starterProject, STARTERS } from './tree';
import { bundleJs, bundlePython, bundleWeb, resolve } from './bundle';
import { jsTests, pyTests, readResults, sameOutput } from './testrun';
import { unzipProject, zipProject } from './zip';
import { strToU8, zipSync } from 'fflate';

const cjs = (code) => transform(code, { transforms: ['imports'], disableESTransforms: true }).code;
/** Runs a bundled JS program the way the engine does (readLine / console passed in) and returns what it printed. */
function runJs(code, input = '') {
  const out = [];
  const lines = input.split('\n');
  let at = 0;
  const readLine = () => (at < lines.length ? lines[at++] : null);
  new Function('console', 'readLine', 'prompt', code)({ log: (...a) => out.push(a.join(' ')), error: () => {} }, readLine, readLine);
  return out;
}
const python = (code, input = '') => execFileSync('python3', ['-I', '-c', code], { input, encoding: 'utf8' });
const tmp = '__import__("tempfile").mkdtemp()';

describe('the file tree', () => {
  const files = [{ path: 'main.py', text: '' }, { path: 'lib/util.py', text: 'x' }, { path: 'lib/deep/a.py', text: '' }];
  it('checks names like the server', () => {
    expect(cleanPath('lib/util.py')).toBe('lib/util.py');
    expect(cleanPath('/lib/util.py/')).toBe('lib/util.py');
    for (const bad of ['../x', 'a/../b', 'a b.py', 'a/b/c/d/e/f.py', '', '.', 'x/./y']) expect(cleanPath(bad), bad).toBe('');
  });
  it('builds folders first, then files, and keeps empty folders', () => {
    expect(allFolders(files, ['data'])).toEqual(['data', 'lib', 'lib/deep']);
    const tree = buildTree(files, ['data']);
    expect(tree.map((n) => n.name)).toEqual(['data', 'lib', 'main.py']);
    expect(tree[1].children.map((n) => n.name)).toEqual(['deep', 'util.py']);
  });
  it('adds, renames (folders with everything in them) and deletes', () => {
    expect(add(files, [], 'LIB/UTIL.PY').error).toBe('taken');
    expect(add(files, [], 'lib').error).toBe('taken');
    expect(add(files, [], 'x y').error).toBe('name');
    expect(add(files, [], 'src/app.py').files.at(-1)).toEqual({ path: 'src/app.py', text: '' });
    const r = rename(files, [], 'lib', 'src/lib');
    expect(r.files.map((f) => f.path)).toEqual(['main.py', 'src/lib/util.py', 'src/lib/deep/a.py']);
    expect(r.map).toEqual({ 'lib/util.py': 'src/lib/util.py', 'lib/deep/a.py': 'src/lib/deep/a.py' });
    expect(rename(files, [], 'lib', 'lib/inner').error).toBe('name'); // not inside itself
    expect(rename(files, [], 'main.py', 'lib/util.py').error).toBe('taken');
    expect(rename(files, [], 'main.py', 'Main.py').files[0].path).toBe('Main.py');
    expect(rename(files, [], 'lib', 'a/b/c/lib').error).toBe('name'); // too deep for lib/deep/a.py
    expect(remove(files, ['lib/empty'], 'lib')).toEqual({ files: [files[0]], folders: [] });
  });
  it('starters are copies', () => {
    const a = starterProject('python');
    a.files[0].text = 'changed';
    expect(STARTERS.python.files[0].text).not.toBe('changed');
  });
});

describe('running a project in the existing engines', () => {
  it('JavaScript: modules with import / export and require, main.js first, only project files', () => {
    const files = [
      { path: 'main.js', text: "import { twice } from './lib/math.js';\nconst { greet } = require('./lib/greet');\nconsole.log(greet(readLine()), twice(21));" },
      { path: 'lib/math.js', text: 'export const twice = (n) => 2 * n;' },
      { path: 'lib/greet.js', text: "module.exports = { greet: (n) => 'Hi ' + n };" },
    ];
    expect(runJs(bundleJs(files, cjs), 'Asha')).toEqual(['Hi Asha 42']);
    expect(() => runJs(bundleJs([{ path: 'main.js', text: "require('fs')" }], cjs))).toThrow(/only the project's own files/);
    expect(() => bundleJs([{ path: 'a.js', text: '' }], cjs)).toThrow(/main\.js/);
    expect(resolve('src/main.js', '../x', new Set(['x.js']))).toBe('x.js');
    expect(resolve('main.js', '../../etc/passwd', new Set(['x.js']))).toBe('');
  });
  it('Python: files are written, main.py runs, folders import, tracebacks name the project files', () => {
    const files = STARTERS.python.files;
    expect(python(bundlePython(files, 'main.py', tmp), 'Asha\n')).toBe('Hello, Asha!\n');
    const bad = [{ path: 'main.py', text: 'import lib.oops\n' }, { path: 'lib/__init__.py', text: '' }, { path: 'lib/oops.py', text: 'x = 1 / 0\n' }];
    let err = '';
    try { python(bundlePython(bad, 'main.py', tmp)); } catch (e) { err = String(e.stderr); }
    expect(err).toMatch(/RuntimeError: Traceback \(most recent call last\):/);
    expect(err).toMatch(/File "lib\/oops.py", line 1/);
    expect(err).toMatch(/ZeroDivisionError/);
    expect(bundlePython([{ path: 'main.py', text: 'import pandas as pd\nfrom sklearn import tree\n' }])).toMatch(/if False:[\s\S]*import pandas[\s\S]*import sklearn/);
  });
  it('web: linked CSS and JS files are put inline, other links stay', () => {
    const html = bundleWeb(STARTERS.web.files);
    expect(html).toContain('<style>body {');
    expect(html).toContain("<script>let n = 0;");
    expect(html).not.toContain('href="css/style.css"');
    expect(bundleWeb([{ path: 'index.html', text: '<link rel="stylesheet" href="https://x.test/a.css"><script src="nope.js"></script>' }])).toContain('https://x.test/a.css');
  });
});

describe('test cases', () => {
  const tests = [{ name: 'one', stdin: 'Asha', expected: 'Hello, Asha!' }, { name: 'two', stdin: 'Ravi', expected: 'Hello, Somebody!' }];
  it('compare like the server: trailing spaces and blank lines do not count', () => {
    expect(sameOutput('a  \nb\n\n', 'a\nb')).toBe(true);
    expect(sameOutput('a\nb', 'a\nc')).toBe(false);
  });
  it('JavaScript: one run, every test with its own input and fresh modules', () => {
    const lines = runJs(jsTests(STARTERS.javascript.files, tests, cjs)).map((text) => ({ stream: 'stdout', text }));
    const r = readResults(lines, tests);
    expect(r.map((x) => x.passed)).toEqual([true, false]);
    expect(r[1].got).toBe('Hello, Ravi!');
  });
  it('Python: one run, every test with its own input', () => {
    const lines = python(pyTests(STARTERS.python.files, tests, tmp)).split('\n').map((text) => ({ text }));
    const r = readResults(lines, tests);
    expect(r.map((x) => x.passed)).toEqual([true, false]);
    expect(readResults([], tests)[0]).toMatchObject({ passed: false, error: 'Did not finish' });
  });
});

describe('ZIP', () => {
  it('round trip keeps files and empty folders', () => {
    const files = [{ path: 'main.py', text: 'print("నమస్తే")' }, { path: 'lib/a.py', text: '' }];
    const r = unzipProject(zipProject(files, ['data']));
    expect(r.files).toEqual(files);
    expect(r.folders).toEqual(['data']);
  });
  it('takes off a single top folder, leaves out binary files and bad names', () => {
    const z = zipSync({ 'repo-main/main.js': strToU8('x'), 'repo-main/logo.png': new Uint8Array([137, 80, 0, 1]), 'repo-main/../evil.js': strToU8('y'), 'repo-main/.git/config': strToU8('z') });
    const r = unzipProject(z);
    expect(r.files.map((f) => f.path)).toEqual(['main.js']);
    expect(r.skipped.map((s) => s.why).sort()).toEqual(['binary', 'name']);
  });
  it('refuses what is not a project', () => {
    expect(unzipProject(new Uint8Array([1, 2, 3])).error).toBe('bad');
    expect(unzipProject(new Uint8Array(3 * 1024 * 1024)).error).toBe('big');
    expect(unzipProject(zipSync({ 'a.png': new Uint8Array([0, 1]) })).error).toBe('empty');
  });
});

// Run on the sample Python project, in a local Python (NM7_PYTHON, else python3) the way engine-py.js runs the bundle:
// main.py imports lib/greet.py and reads the Input box. Skipped when there is no Python.
const PY_BIN = process.env.NM7_PYTHON || 'python3';
const HAS_PYTHON = spawnSync(PY_BIN, ['-c', 'import sys']).status === 0;
describe.skipIf(!HAS_PYTHON)('Run on the sample Python project (local Python)', () => {
  it('prints hello(input()) from main.py through lib/greet.py', () => {
    const code = bundlePython(STARTERS.python.files, 'main.py', '__import__("tempfile").mkdtemp()');
    const r = spawnSync(PY_BIN, ['-c', code], { input: 'Asha\n', encoding: 'utf8' });
    expect(r.stderr).toBe('');
    expect(r.stdout).toBe('Hello, Asha!\n');
  });
});
