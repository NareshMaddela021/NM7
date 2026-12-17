// SQL course (Plan SQLP): writes the input and output of every example of the finished course lessons from the rows
// each example names (lib/sqlcourse/examples.js says how). The writer picks the rows and writes the why; this fills in
// the rest, so an example can never disagree with its solution. content.test.js fails when a file is out of step.
//
//   node scripts/sqlcourse-examples.mjs                 every finished lesson
//   node scripts/sqlcourse-examples.mjs sql-3-2 ...     these lessons (finished or not), e.g. while writing one
//   node scripts/sqlcourse-examples.mjs --check         change nothing; exit 1 when a file is out of step
import { createRequire } from 'node:module';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { makeExample } from '../src/lib/sqlcourse/examples.js';

const require = createRequire(import.meta.url);
const at = (rel) => fileURLToPath(new URL(rel, import.meta.url));
const QDIR = at('../src/content/sqlcourse/questions/');
const DBDIR = at('../src/content/sqlcourse/db/');

const args = process.argv.slice(2);
const check = args.includes('--check');
const only = args.filter((a) => !a.startsWith('--'));

const init = require('sql.js/dist/sql-wasm.js');
const SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
const dbs = new Map();
const dbOf = (id) => {
  if (!dbs.has(id)) dbs.set(id, { sql: readFileSync(`${DBDIR}${id}.sql`, 'utf8'), meta: JSON.parse(readFileSync(`${DBDIR}${id}.meta.json`, 'utf8')) });
  return dbs.get(id);
};

let stale = 0;
let errors = 0;
for (const f of readdirSync(QDIR).filter((x) => x.endsWith('.json')).sort()) {
  const id = f.slice(0, -5);
  const text = readFileSync(`${QDIR}${f}`, 'utf8');
  const file = JSON.parse(text);
  if (only.length ? !only.includes(id) : !file.finished) continue;
  for (const q of file.questions) {
    const { sql, meta } = dbOf(q.db);
    for (const [k, ex] of (q.examples || []).entries()) {
      if (!ex.rows) continue;
      const made = makeExample(SQL, sql, meta, q, ex);
      if (made.error) { errors += 1; console.error(`${q.id} example ${k + 1}: ${made.error}`); continue; }
      ex.input = made.input;
      ex.output = made.output;
    }
  }
  const out = `${JSON.stringify(file, null, 2)}\n`;
  if (out === text) continue;
  stale += 1;
  if (check) console.error(`${f}: examples out of step (run node scripts/sqlcourse-examples.mjs ${id})`);
  else { writeFileSync(`${QDIR}${f}`, out); console.log(`wrote ${f}`); }
}
if (errors || (check && stale)) process.exit(1);
if (!check) console.log(stale ? `${stale} file(s) updated` : 'every example is in step');
