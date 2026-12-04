// P2 speed: the English strings of src/i18n/home.json and pages.json are no longer one block in the main bundle (they
// were ~25 KB of it, most of them for pages the visitor never opens). Keys are taken in groups (the first two parts
// of the key: "co.pub", "jobs.exp", "nav.jobs" ...). Every source file that names a key ('co.pub.title',
// `jobs.exp.${e}`, ['nav.jobs', ...]; all of the "jobs.*" groups for `jobs.${k}` or 'jobs.' + k) gets one import
// added at its top by this plugin: `virtual:nm7-en/use?<file>&<groups>`, a module of its own that adds just those
// groups' strings to the English table (src/i18n/en.js) when it runs. So the strings a file needs are always there
// before its code runs, and travel inside that file's own bundle (no extra request): the main bundle keeps only the
// strings its own files use. A group two bundles both need is in both (adding it twice is harmless).
// `virtual:nm7-en/all` loads every group (tests).
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const PREFIX = 'virtual:nm7-en/';
const FILES = ['src/i18n/home.json', 'src/i18n/pages.json'];

const groupOf = (key) => key.split('.').slice(0, 2).join('.');

/** { group: { key: text } } of the English strings in the given string files. */
export function englishGroups(tables) {
  const out = {};
  for (const t of tables) for (const [k, v] of Object.entries(t.en || {})) (out[groupOf(k)] ||= {})[k] = v;
  return out;
}

const escape = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

/** The groups whose keys a source text names: a quote or backtick, the key's first part, a dot, then its second part
 * (or, when that is not written out in full, every group it can be). */
export function groupsUsed(code, groups) {
  const firsts = [...new Set(groups.map((g) => g.split('.')[0]))];
  if (!firsts.length) return [];
  const known = new Set(groups);
  const re = new RegExp(`['"\`](${firsts.map(escape).join('|')})\\.([A-Za-z0-9_]*)(\\$\\{)?`, 'g');
  const out = new Set();
  for (const [, first, second, open] of code.matchAll(re)) {
    // `simple.q${i}` or `jobs.${k}`: the second part is only partly written, so every group it can be
    if (open || !second) groups.filter((g) => g.startsWith(`${first}.${second}`)).forEach((g) => out.add(g));
    else if (known.has(`${first}.${second}`)) out.add(`${first}.${second}`);
  }
  return [...out].sort();
}

export default function enStrings({ root = process.cwd() } = {}) {
  const files = FILES.map((f) => resolve(root, f));
  const store = resolve(root, 'src/i18n/en.js');
  let groups = null;
  const load = () => (groups ||= englishGroups(files.map((f) => JSON.parse(readFileSync(f, 'utf8')))));
  return {
    name: 'nm7-en-strings',
    enforce: 'pre',
    resolveId(id) { return id.startsWith(PREFIX) ? `\0${id}` : null; },
    load(id) {
      if (!id.startsWith(`\0${PREFIX}`)) return null;
      files.forEach((f) => this.addWatchFile(f));
      const all = load();
      const what = id.slice(PREFIX.length + 1);
      const wanted = what === 'all' ? Object.keys(all) : (what.split('&')[1] || '').split(',');
      const strings = Object.assign({}, ...wanted.map((g) => all[g] || {}));
      return `import { EN } from ${JSON.stringify(store)};\nObject.assign(EN, ${JSON.stringify(strings)});\n`;
    },
    transform(code, id) {
      const file = id.split('?')[0];
      if (id.startsWith('\0') || file.includes('/node_modules/') || !file.startsWith(resolve(root, 'src')) || !/\.(m?js|jsx)$/.test(file) || file === store) return null;
      const used = groupsUsed(code, Object.keys(load()));
      if (!used.length) return null;
      const from = file.slice(resolve(root).length).replace(/[^\w/.-]/g, '_');
      return { code: `import '${PREFIX}use?${from}&${used.join(',')}';${code}`, map: null };
    },
    handleHotUpdate({ file }) { if (files.includes(file)) groups = null; },
  };
}
