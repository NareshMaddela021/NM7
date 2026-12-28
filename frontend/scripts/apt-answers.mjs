// Aptitude course: work out the answers of your own lessons from their solve specs (lib/aptitudecourse/solve.js, the
// generic verifier) and show them, so no answer is ever typed by hand.
//   node scripts/apt-answers.mjs aptitude-n1-6 aptitude-n19-2          show each question's worked-out answer
//   node scripts/apt-answers.mjs --write aptitude-n1-6                  also store it in the course file
// It exits with 1 when a spec gives no single answer (the reason is printed) or, without --write, when a stored
// answer differs. Then run the lesson's tests: npx vitest run src/lib/aptitudecourse -t aptitude-n1-6
// (content/courses/aptitude/WRITING.md, "Every answer is worked out").
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { show, solveSpec } from '../src/lib/aptitudecourse/solve.js';

const DIR = fileURLToPath(new URL('../src/content/aptitudecourse/lessons/', import.meta.url));
const args = process.argv.slice(2);
const write = args.includes('--write');
const ids = args.filter((a) => !a.startsWith('--'));
if (!ids.length) {
  console.error('Name your lessons: node scripts/apt-answers.mjs [--write] aptitude-n1-6 ...');
  process.exit(2);
}
let bad = 0;
for (const id of ids) {
  const path = `${DIR}${id}.json`;
  const file = JSON.parse(readFileSync(path, 'utf8'));
  let changed = 0;
  for (const q of file.questions || []) {
    try {
      const got = solveSpec(q.solve || {}, q);
      const said = q.type === 'choice' ? `${got.answer} (${q.options[got.answer]})` : show(got.value ?? got.answer);
      const same = q.type === 'choice' ? q.answer === got.answer : Math.abs(q.answer - got.answer) <= (q.tolerance || 0) + 1e-9;
      if (!same) {
        if (write) { q.answer = got.answer; changed += 1; } else bad += 1;
      }
      console.log(`${q.display.padEnd(16)} ${q.solve.kind.padEnd(8)} ${said}${same ? '' : write ? '   (stored now)' : `   DIFFERS: stored ${q.answer}`}`);
    } catch (e) {
      bad += 1;
      console.log(`${q.display.padEnd(16)} ${String(q.solve?.kind).padEnd(8)} NO ANSWER: ${e.message}`);
    }
  }
  if (changed) writeFileSync(path, `${JSON.stringify(file, null, 1)}\n`);
  console.log(`${id}: ${(file.questions || []).length} questions${changed ? `, ${changed} answers stored` : ''}\n`);
}
process.exit(bad ? 1 : 0);
