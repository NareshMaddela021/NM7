// SQL course: writes content/sqlcourse/minutes.json, how long each lesson part and each chapter's grand assignment
// and quiz take, from the content itself (lib/sqlcourse/minutes.js says how). The course mode sidebar reads it
// (pages/me/courses/mode/items.js). content.test.js fails when the file is out of step.
//
//   node scripts/sqlcourse-minutes.mjs            write it
//   node scripts/sqlcourse-minutes.mjs --check    change nothing; exit 1 when it is out of step
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { buildMinutes } from '../src/lib/sqlcourse/minutes.js';

const at = (rel) => fileURLToPath(new URL(rel, import.meta.url));
const json = (rel) => (existsSync(at(rel)) ? JSON.parse(readFileSync(at(rel), 'utf8')) : null);
const DIRS = { extras: 'courses/sql/extras', questions: 'sqlcourse/questions', grand: 'courses/sql/grand', quiz: 'courses/sql/quizzes' };
const OUT = at('../src/content/sqlcourse/minutes.json');

const minutes = buildMinutes(json('../src/content/sqlcourse/order.json'), json('../src/content/courses/sql/course.json'),
  (kind, id) => json(`../src/content/${DIRS[kind]}/${id}.json`));
const out = `${JSON.stringify(minutes, null, 2)}\n`;
const now = existsSync(OUT) ? readFileSync(OUT, 'utf8') : '';
if (process.argv.includes('--check')) {
  if (out !== now) { console.error('content/sqlcourse/minutes.json is out of step (run node scripts/sqlcourse-minutes.mjs)'); process.exit(1); }
  console.log('minutes.json is in step');
} else if (out !== now) { writeFileSync(OUT, out); console.log('wrote content/sqlcourse/minutes.json'); } else console.log('minutes.json is in step');
