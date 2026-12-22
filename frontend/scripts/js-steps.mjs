// nm7 Courses, JavaScript course: writes every JavaScript lesson's recorded steps into its file, the twin of
// scripts/py-steps.mjs. Each lesson names its example programs and, per step, which moments of the run it plays; this
// runs the programs here, statement by statement (src/lib/jscourse/trace.js), and stores the snapshots, so the
// step-through shows what JavaScript really does. src/lib/jscourse/steps.test.js runs them again and checks the files.
//   node scripts/js-steps.mjs                  fill every lesson file
//   node scripts/js-steps.mjs js-2-4 js-2-5    fill only these lessons
//   node scripts/js-steps.mjs --check          change nothing; exit 1 when a file is not what the runs give
//   node scripts/js-steps.mjs --show 'let x = 1\nconsole.log(x)' [input]   print a run, numbered (to pick trace ranges)
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { fillJsLesson, jsLessonText, recordJs } from '../src/lib/jscourse/trace.js';

const DIR = fileURLToPath(new URL('../src/content/courses/js/lessons/', import.meta.url));
const list = () => { try { return readdirSync(DIR); } catch { return []; } }; // no lesson written yet
const args = process.argv.slice(2);
if (args[0] === '--show') {
  const { frames } = await recordJs(args[1].replace(/\\n/g, '\n'), (args[2] || '').replace(/\\n/g, '\n'));
  frames.forEach((f, k) => console.log(`${String(k).padStart(3)} ${f.line.padEnd(4)} ${f.vars.map(([n, v]) => `${n}=${JSON.stringify(v)}`).join(' ')} | ${JSON.stringify(f.views[0].lines)}${f.views[0].error ? ` ERROR ${f.views[0].error}` : ''}`));
} else {
  const check = args[0] === '--check';
  const only = args.filter((a) => !a.startsWith('--')).map((a) => `${a}.json`);
  let bad = 0;
  for (const name of list().filter((f) => f.endsWith('.json') && (!only.length || only.includes(f))).sort()) {
    const path = DIR + name;
    const was = readFileSync(path, 'utf8');
    const now = jsLessonText(await fillJsLesson(JSON.parse(was)));
    if (was === now) continue;
    if (check) { bad += 1; console.error(`${name}: not what the runs give (run node scripts/js-steps.mjs)`); } else { writeFileSync(path, now); console.log(`filled ${name}`); }
  }
  if (bad) process.exit(1);
}
