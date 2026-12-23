// Prompt engineering course: writes what the lesson files need from the tokenizer, so nobody counts tokens by hand.
//   - each Understand step's prompt token count and its frames (src/lib/pecourse/frames.js), in
//     src/content/courses/pe/lessons/<id>.json
//   - each prompt challenge's refTokens (the model prompt's count), in src/content/pecourse/lessons/<id>.json
// The count is exact (gpt-tokenizer, cl100k_base), the same one the practice page and Practice > Prompt challenges use.
//   node scripts/pe-steps.mjs               fill every file
//   node scripts/pe-steps.mjs pe-2-1        fill only this lesson
//   node scripts/pe-steps.mjs --check       change nothing; exit 1 when a file is not what this gives
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { countTokens } from 'gpt-tokenizer/encoding/cl100k_base';
import { fillFrames } from '../src/lib/pecourse/frames.js';

const STEPS = fileURLToPath(new URL('../src/content/courses/pe/lessons/', import.meta.url));
const PROBLEMS = fileURLToPath(new URL('../src/content/pecourse/lessons/', import.meta.url));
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

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const check = args.includes('--check');
  const only = args.filter((a) => !a.startsWith('--')).map((a) => `${a}.json`);
  let bad = 0;
  for (const [dir, fill] of [[STEPS, fillSteps], [PROBLEMS, fillProblems]]) {
    for (const name of list(dir).filter((f) => !only.length || only.includes(f))) {
      const was = readFileSync(dir + name, 'utf8');
      const now = text(fill(JSON.parse(was)));
      if (was === now) continue;
      if (check) { bad += 1; console.error(`${dir.split('/src/')[1]}${name}: not what the tokenizer gives (run node scripts/pe-steps.mjs)`); } else { writeFileSync(dir + name, now); console.log(`filled ${dir.split('/src/')[1]}${name}`); }
    }
  }
  if (bad) process.exit(1);
}
