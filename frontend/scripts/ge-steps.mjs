// GenAI engineering course: writes each Understand step's frames (src/lib/gecourse/frames.js) into
// src/content/courses/ge/lessons/<id>.json, so nobody writes frames by hand. (No token counts: the practice is Python.)
//   node scripts/ge-steps.mjs               fill every file
//   node scripts/ge-steps.mjs ge-7-2        fill only this lesson
//   node scripts/ge-steps.mjs --check       change nothing; exit 1 when a file is not what this gives
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { fillFrames } from '../src/lib/gecourse/frames.js';

const STEPS = fileURLToPath(new URL('../src/content/courses/ge/lessons/', import.meta.url));
const list = (dir) => { try { return readdirSync(dir).filter((f) => f.endsWith('.json')).sort(); } catch { return []; } };
const text = (x) => `${JSON.stringify(x, null, 1)}\n`;

/** A step-through file with every step's frames. */
export const fillSteps = (lesson) => fillFrames(lesson);

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const check = args.includes('--check');
  const only = args.filter((a) => !a.startsWith('--')).map((a) => `${a}.json`);
  let bad = 0;
  for (const name of list(STEPS).filter((f) => !only.length || only.includes(f))) {
    const was = readFileSync(STEPS + name, 'utf8');
    const now = text(fillSteps(JSON.parse(was)));
    if (was === now) continue;
    if (check) { bad += 1; console.error(`content/courses/ge/lessons/${name}: frames are not what lib/gecourse/frames.js gives (run node scripts/ge-steps.mjs)`); } else { writeFileSync(STEPS + name, now); console.log(`filled content/courses/ge/lessons/${name}`); }
  }
  if (bad) process.exit(1);
}
