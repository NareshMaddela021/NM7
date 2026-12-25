// Prompt engineering course: writes what the lesson files need from the tokenizer, so nobody counts tokens by hand.
//   - each Understand step's prompt token count and its frames (src/lib/pecourse/frames.js), in
//     src/content/courses/pe/lessons/<id>.json
//   - each prompt challenge's refTokens (the model prompt's count), in src/content/pecourse/lessons/<id>.json
// The count is exact (gpt-tokenizer, cl100k_base), the same one the practice page and Practice > Prompt challenges use.
// The AI product management course (--course pm) the same way: its practice tasks' refTokens
// (src/content/pmcourse/lessons/), and its step-throughs' frames with its own view names and no token count
// (src/content/courses/pm/lessons/, frames.js PM_VIEWS).
//   node scripts/pe-steps.mjs               fill every file
//   node scripts/pe-steps.mjs pe-2-1        fill only this lesson
//   node scripts/pe-steps.mjs --course pm   the AI product management course's files
//   node scripts/pe-steps.mjs --course pb   the Power BI course's files (the same way, frames.js PB_VIEWS)
//   node scripts/pe-steps.mjs --check       change nothing; exit 1 when a file is not what this gives
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { countTokens } from 'gpt-tokenizer/encoding/cl100k_base';
import { fillFrames, PB_VIEWS, PM_VIEWS } from '../src/lib/pecourse/frames.js';

const dirOf = (rel) => fileURLToPath(new URL(`../src/content/${rel}/`, import.meta.url));
const list = (dir) => { try { return readdirSync(dir).filter((f) => f.endsWith('.json')).sort(); } catch { return []; } };
const text = (x) => `${JSON.stringify(x, null, 1)}\n`;
const count = (s) => (String(s || '').trim() ? countTokens(s) : 0);

/** A step-through file with every step's tokens and frames. */
export function fillSteps(lesson) {
  return fillFrames({ ...lesson, steps: (lesson.steps || []).map((s) => ({ ...s, tokens: count((s.prompt || []).join('\n')) })) });
}
/** A lesson's course file with every prompt challenge's refTokens. */
export function fillProblems(file) {
  return { ...file, questions: (file.questions || []).map((q) => (q.type === 'prompt' ? { ...q, refTokens: count(q.reference) } : q)) };
}
/** The AI product management course's step-through: frames with its view names, no token count. */
export const fillPmSteps = (lesson) => fillFrames(lesson, PM_VIEWS);
/** The Power BI course's step-through: frames with its view names (the measure, what the report shows), no count. */
export const fillPbSteps = (lesson) => fillFrames(lesson, PB_VIEWS);

const COURSES = {
  pe: [[dirOf('courses/pe/lessons'), fillSteps], [dirOf('pecourse/lessons'), fillProblems]],
  pm: [[dirOf('courses/pm/lessons'), fillPmSteps], [dirOf('pmcourse/lessons'), fillProblems]],
  pb: [[dirOf('courses/pb/lessons'), fillPbSteps], [dirOf('pbcourse/lessons'), fillProblems]],
};

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const check = args.includes('--check');
  const at = args.indexOf('--course');
  const course = at >= 0 ? args[at + 1] : 'pe';
  if (!COURSES[course]) { console.error(`--course pe, pm or pb, not ${course}`); process.exit(2); }
  const only = args.filter((a, k) => !a.startsWith('--') && (at < 0 || k !== at + 1)).map((a) => `${a}.json`);
  let bad = 0;
  for (const [dir, fill] of COURSES[course]) {
    for (const name of list(dir).filter((f) => !only.length || only.includes(f))) {
      const was = readFileSync(dir + name, 'utf8');
      const now = text(fill(JSON.parse(was)));
      if (was === now) continue;
      if (check) { bad += 1; console.error(`${dir.split('/src/')[1]}${name}: not what the tokenizer gives (run node scripts/pe-steps.mjs --course ${course})`); } else { writeFileSync(dir + name, now); console.log(`filled ${dir.split('/src/')[1]}${name}`); }
    }
  }
  if (bad) process.exit(1);
}
