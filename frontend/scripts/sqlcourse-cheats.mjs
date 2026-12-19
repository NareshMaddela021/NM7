// SQL course: writes the result under every cheat sheet query (lib/sqlcourse/cheats.js says how) into the lesson's
// extras file, content/courses/sql/extras/<lesson>.json (cheatSheet.syntax[k].result). Each result is what SQLite
// gives for that query on the lesson's database, so a cheat sheet can never show rows its query does not return.
// content.test.js fails when a file is out of step.
//
//   node scripts/sqlcourse-cheats.mjs                 every lesson
//   node scripts/sqlcourse-cheats.mjs sql-1-4 ...     these lessons
//   node scripts/sqlcourse-cheats.mjs --check         change nothing; exit 1 when a file is out of step
import { createRequire } from 'node:module';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { cheatResults } from '../src/lib/sqlcourse/cheats.js';

const require = createRequire(import.meta.url);
const at = (rel) => fileURLToPath(new URL(rel, import.meta.url));
const XDIR = at('../src/content/courses/sql/extras/');
const DBDIR = at('../src/content/sqlcourse/db/');
const LESSON_DB = JSON.parse(readFileSync(`${DBDIR}lessons.json`, 'utf8'));

const args = process.argv.slice(2);
const check = args.includes('--check');
const only = args.filter((a) => !a.startsWith('--'));

const init = require('sql.js/dist/sql-wasm.js');
const SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });

let stale = 0;
for (const f of readdirSync(XDIR).filter((x) => x.endsWith('.json')).sort()) {
  const id = f.slice(0, -5);
  if (only.length && !only.includes(id)) continue;
  const text = readFileSync(`${XDIR}${f}`, 'utf8');
  const file = JSON.parse(text);
  const syntax = file.cheatSheet?.syntax;
  if (!Array.isArray(syntax) || !LESSON_DB[id]) continue;
  const results = cheatResults(SQL, readFileSync(`${DBDIR}${LESSON_DB[id]}.sql`, 'utf8'), syntax);
  syntax.forEach((s, k) => { if (results[k]) s.result = results[k]; else delete s.result; });
  const out = `${JSON.stringify(file, null, 2)}\n`;
  if (out === text) continue;
  stale += 1;
  if (check) console.error(`${f}: cheat sheet results out of step (run node scripts/sqlcourse-cheats.mjs ${id})`);
  else { writeFileSync(`${XDIR}${f}`, out); console.log(`wrote ${f}`); }
}
if (check && stale) process.exit(1);
if (!check) console.log(stale ? `${stale} file(s) updated` : 'every cheat sheet result is in step');
