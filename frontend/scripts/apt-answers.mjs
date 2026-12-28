// Aptitude course: work out the answers of your own lessons from their solve specs (lib/aptitudecourse/solve.js, the
// generic verifier) and show them, so no answer is ever typed by hand.
//   node scripts/apt-answers.mjs aptitude-n1-6 aptitude-n19-2          show each question's worked-out answer
//   node scripts/apt-answers.mjs --write aptitude-n1-6                  also store it in the course file
//   node scripts/apt-answers.mjs --write aptitude-q21                   a chapter quiz: its keys in backend quiz_keys.json
//   node scripts/apt-answers.mjs --write exam                           the course exam bank (courses/aptitude/exam.json)
// It exits with 1 when a spec gives no single answer (the reason is printed) or, without --write, when a stored
// answer differs. Then run the lesson's tests: npx vitest run src/lib/aptitudecourse -t aptitude-n1-6
// (content/courses/aptitude/WRITING.md, "Every answer is worked out").
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { show, solveSpec } from '../src/lib/aptitudecourse/solve.js';

const DIR = fileURLToPath(new URL('../src/content/aptitudecourse/lessons/', import.meta.url));
const QUIZ_DIR = fileURLToPath(new URL('../src/content/courses/aptitude/quizzes/', import.meta.url));
const EXAM = fileURLToPath(new URL('../src/content/courses/aptitude/exam.json', import.meta.url));
const KEYS = fileURLToPath(new URL('../../backend/app/lessons/quiz_keys.json', import.meta.url));
const args = process.argv.slice(2);
const write = args.includes('--write');
const ids = args.filter((a) => !a.startsWith('--'));
if (!ids.length) {
  console.error('Name your lessons: node scripts/apt-answers.mjs [--write] aptitude-n1-6 aptitude-q21 exam ...');
  process.exit(2);
}
let bad = 0;

/** Works out each { label, spec, q, stored } and, with --write, stores the answer with set(); returns how many changed. */
function work(rows) {
  let changed = 0;
  for (const r of rows) {
    try {
      const got = solveSpec(r.spec || {}, r.q);
      const said = r.q.type === 'choice' ? `${got.answer} (${r.q.options[got.answer]})` : show(got.value ?? got.answer);
      const same = r.q.type === 'choice' ? r.stored === got.answer : Math.abs(r.stored - got.answer) <= (r.q.tolerance || 0) + 1e-9;
      if (!same) {
        if (write) { r.set(got.answer); changed += 1; } else bad += 1;
      }
      console.log(`${r.label.padEnd(16)} ${String(r.spec?.kind).padEnd(8)} ${said}${same ? '' : write ? '   (stored now)' : `   DIFFERS: stored ${r.stored}`}`);
    } catch (e) {
      bad += 1;
      console.log(`${r.label.padEnd(16)} ${String(r.spec?.kind).padEnd(8)} NO ANSWER: ${e.message}`);
    }
  }
  return changed;
}

const json = (v, indent) => `${JSON.stringify(v, null, indent)}\n`;
let keys = null;
for (const id of ids) {
  if (/^aptitude-q\d+$/.test(id)) {
    // a chapter quiz: the questions are in the app, the keys (answer, why, solve) only on the server
    keys ||= JSON.parse(readFileSync(KEYS, 'utf8'));
    const quiz = JSON.parse(readFileSync(`${QUIZ_DIR}${id}.json`, 'utf8'));
    const key = keys.quizzes[id] || [];
    const rows = quiz.questions.map((x, k) => ({
      label: `${id} ${k + 1}`, spec: key[k]?.solve, q: { type: 'choice', options: x.options }, stored: key[k]?.answer,
      set: (a) => { key[k].answer = a; },
    }));
    const changed = work(rows);
    if (changed) writeFileSync(KEYS, json(keys, 2));
    console.log(`${id}: ${rows.length} questions${changed ? `, ${changed} answers stored` : ''}\n`);
  } else if (id === 'exam') {
    const bank = JSON.parse(readFileSync(EXAM, 'utf8'));
    const rows = bank.questions.map((x) => ({
      label: x.id, spec: x.solve, q: { type: 'choice', options: x.options }, stored: x.answer, set: (a) => { x.answer = a; },
    }));
    const changed = work(rows);
    if (changed) writeFileSync(EXAM, json(bank, 2));
    console.log(`exam: ${rows.length} questions${changed ? `, ${changed} answers stored` : ''}\n`);
  } else {
    const path = `${DIR}${id}.json`;
    const file = JSON.parse(readFileSync(path, 'utf8'));
    const rows = (file.questions || []).map((q) => ({ label: q.display, spec: q.solve, q, stored: q.answer, set: (a) => { q.answer = a; } }));
    const changed = work(rows);
    if (changed) writeFileSync(path, json(file, 1));
    console.log(`${id}: ${rows.length} questions${changed ? `, ${changed} answers stored` : ''}\n`);
  }
}
process.exit(bad ? 1 : 0);
