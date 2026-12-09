// nm7 Courses, DSA visually: writes every DSA lesson's recorded steps into its file (the generator approach).
// Each lesson names its runs (an algorithm recorder and its input) and, per step, which snapshots it plays; this runs
// the recorders (src/lib/lessons/dsa/recorders.js) and stores the snapshots, so boxes and pointers are exactly what the
// algorithm did. src/lib/lessons/dsa/dsaLessons.test.js runs the recorders again and checks the files match.
//   node scripts/dsa-steps.mjs           fill every lesson file
//   node scripts/dsa-steps.mjs --check   change nothing; exit 1 when a file is not what the recorders give
//   node scripts/dsa-steps.mjs --show binarySearch '{"a":[3,8,12],"target":8}' [variant]   print a run, numbered
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { fillLesson, lessonText } from '../src/lib/lessons/dsa/steps.js';
import { record } from '../src/lib/lessons/dsa/recorders.js';

const DIR = fileURLToPath(new URL('../src/content/courses/dsa/lessons/', import.meta.url));
const args = process.argv.slice(2);

if (args[0] === '--show') {
  const { trace, other } = record({ algo: args[1], input: JSON.parse(args[2] || '{}'), ...(args[3] ? { variant: args[3] } : {}) });
  trace.forEach((f, k) => console.log(`${String(k).padStart(3)} ${f.line.padEnd(10)} checks=${f.checks} ${f.vars.map(([n, v]) => `${n}=${JSON.stringify(v)}`).join(' ')}`));
  console.log(`other (the simple way): ${other}`);
} else {
  const check = args[0] === '--check';
  let bad = 0;
  for (const name of readdirSync(DIR).filter((f) => f.endsWith('.json')).sort()) {
    const path = DIR + name;
    const was = readFileSync(path, 'utf8');
    const now = lessonText(fillLesson(JSON.parse(was)));
    if (was === now) continue;
    if (check) { bad += 1; console.error(`${name}: not what the recorders give (run node scripts/dsa-steps.mjs)`); } else { writeFileSync(path, now); console.log(`filled ${name}`); }
  }
  if (bad) process.exit(1);
}
