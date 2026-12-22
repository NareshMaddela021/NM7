// nm7 Courses, Python course (PLAN PY): writes every Python lesson's recorded steps into its file. Each lesson names
// its example programs and, per step, which moments of the run it plays; this runs the programs in python3 line by
// line (src/lib/pycourse/trace.js) and stores the snapshots, so the step-through shows what Python really does.
// src/lib/pycourse/steps.test.js runs them again and checks the files match.
//   node scripts/py-steps.mjs           fill every lesson file
//   node scripts/py-steps.mjs py-2-4 py-2-5   fill only these lessons
//   node scripts/py-steps.mjs --check   change nothing; exit 1 when a file is not what the runs give
//   node scripts/py-steps.mjs --show 'x = 1\nprint(x)' [input]   print a run, numbered (to pick trace ranges)
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { TRACER, fillPyLesson, pyLessonText } from '../src/lib/pycourse/trace.js';

const DIR = fileURLToPath(new URL('../src/content/courses/py/lessons/', import.meta.url));
const run = (code, input = '', files = null) => {
  const r = spawnSync('python3', ['-I', '-c', TRACER], { input: JSON.stringify({ code, input, files }), encoding: 'utf8', timeout: 60000 });
  if (r.status !== 0) throw new Error(r.stderr || 'python3 failed');
  return JSON.parse(r.stdout);
};
const args = process.argv.slice(2);
if (args[0] === '--show') {
  const { frames } = run(args[1].replace(/\\n/g, '\n'), (args[2] || '').replace(/\\n/g, '\n'));
  frames.forEach((f, k) => console.log(`${String(k).padStart(3)} ${f.line.padEnd(4)} ${f.vars.map(([n, v]) => `${n}=${JSON.stringify(v)}`).join(' ')} | ${JSON.stringify(f.views[0].lines)}${f.views[0].error ? ` ERROR ${f.views[0].error}` : ''}`));
} else {
  const check = args[0] === '--check';
  const only = args.filter((a) => !a.startsWith('--')).map((a) => `${a}.json`);
  let bad = 0;
  for (const name of readdirSync(DIR).filter((f) => f.endsWith('.json') && (!only.length || only.includes(f))).sort()) {
    const path = DIR + name;
    const was = readFileSync(path, 'utf8');
    const now = pyLessonText(fillPyLesson(JSON.parse(was), run));
    if (was === now) continue;
    if (check) { bad += 1; console.error(`${name}: not what the runs give (run node scripts/py-steps.mjs)`); } else { writeFileSync(path, now); console.log(`filled ${name}`); }
  }
  if (bad) process.exit(1);
}
