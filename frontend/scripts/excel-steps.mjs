// nm7 Courses, Excel for data analysts: writes every Excel lesson's recorded steps into its file (the generator
// approach). Each lesson lists actions per step; this plays them on the real spreadsheet engine
// (src/lib/excel/recorder.js) and stores the snapshots, so every number, formula and arrow on screen is what the
// engine worked out. src/lib/excel/excelLessons.test.js plays them again and checks the files match.
//   node scripts/excel-steps.mjs           fill every lesson file
//   node scripts/excel-steps.mjs --check   change nothing; exit 1 when a file is not what the engine gives
//   node scripts/excel-steps.mjs --explain '<sheet json>' '=FORMULA' [cell]   print the tracker lines of a formula
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { fillLesson, lessonText } from '../src/lib/excel/steps.js';
import { makeSheet } from '../src/lib/excel/sheet.js';
import { explain } from '../src/lib/excel/explain.js';

const DIR = fileURLToPath(new URL('../src/content/courses/excel/lessons/', import.meta.url));
const args = process.argv.slice(2);

if (args[0] === '--explain') {
  const s = makeSheet(JSON.parse(args[1] || '{}'));
  for (const line of explain(s, args[2], args[3] || 'A1')) console.log(line);
} else {
  const check = args[0] === '--check';
  const only = args.find((a) => !a.startsWith('--'));
  let bad = 0;
  for (const name of readdirSync(DIR).filter((f) => f.endsWith('.json') && (!only || f.startsWith(only))).sort()) {
    const path = DIR + name;
    const was = readFileSync(path, 'utf8');
    const now = lessonText(fillLesson(JSON.parse(was)));
    if (was === now) continue;
    if (check) { bad += 1; console.error(`${name}: not what the engine gives (run node scripts/excel-steps.mjs)`); } else { writeFileSync(path, now); console.log(`filled ${name}`); }
  }
  if (bad) process.exit(1);
}
