// SQL course mode (PR CM3), plan rule 2: every SQL course content file as rule2.js pieces, each at its place in the
// course order. Test-side code only (node:fs): no page imports it.
//   lesson, lesson intro card, extras (cheat sheet, quiz, assignment), course questions: the lesson's own place;
//   topic intro, chapter quiz (questions and the server's explanations), grand assignment: the end of the chapter;
//   course exam: each question at the end of the chapter it is tagged with;
//   Start here: the first lesson's place (its first query is SELECT ... FROM, as 1.1 shows).
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { piecesOf } from './rule2.js';

const at = (rel) => fileURLToPath(new URL(rel, import.meta.url));
const SQL_DIR = at('../../content/courses/sql/');
const COURSE_DIR = at('../../content/sqlcourse/');
const KEYS = at('../../../../backend/app/lessons/quiz_keys.json');
const read = (p) => JSON.parse(readFileSync(p, 'utf8'));
const list = (dir) => (existsSync(dir) ? readdirSync(dir).filter((f) => f.endsWith('.json')).sort() : []);

/** [{ id }] in course order and { chapter n: place of its last lesson } from order.json. */
export function placesFrom(order) {
  const lessons = order.chapters.flatMap((c) => c.lessons);
  const place = new Map(lessons.map((l, i) => [l.id, i]));
  let i = -1;
  const chapterEnd = {};
  for (const c of order.chapters) { i += c.lessons.length; chapterEnd[c.n] = i; }
  return { lessons, place, chapterEnd };
}

/** Every piece of every SQL course content file. */
export function allPieces(order) {
  const { place, chapterEnd } = placesFrom(order);
  const out = [];
  const add = (obj, file, p) => out.push(...piecesOf(obj, { file, place: p }));
  const lessonPlace = (id, file) => {
    if (!place.has(id)) throw new Error(`${file}: lesson ${id} is not in the course order`);
    return place.get(id);
  };
  for (const dir of ['lessons', 'extras']) {
    for (const f of list(`${SQL_DIR}${dir}`)) add(read(`${SQL_DIR}${dir}/${f}`), `${dir}/${f}`, lessonPlace(f.slice(0, -5), f));
  }
  for (const f of list(`${SQL_DIR}intros`)) {
    const id = f.slice(0, -5);
    const ch = /^sql-ch(\d+)$/.exec(id);
    add(read(`${SQL_DIR}intros/${f}`), `intros/${f}`, ch ? chapterEnd[ch[1]] : lessonPlace(id, f));
  }
  for (const f of list(`${SQL_DIR}quizzes`)) {
    const q = read(`${SQL_DIR}quizzes/${f}`);
    add(q.questions, `quizzes/${f}`, chapterEnd[q.chapter]);
  }
  const keys = read(KEYS).quizzes;
  for (const [quiz, key] of Object.entries(keys)) {
    const m = /^sql-q(\d+)$/.exec(quiz);
    if (m) add(key.map((k) => ({ why: k.why })), `backend quiz_keys.json ${quiz}`, chapterEnd[m[1]]);
  }
  for (const f of list(`${SQL_DIR}grand`)) {
    const g = read(`${SQL_DIR}grand/${f}`);
    add(g, `grand/${f}`, chapterEnd[/^sql-ch(\d+)$/.exec(g.chapter)[1]]);
  }
  for (const q of read(`${SQL_DIR}exam.json`).questions) {
    add(q, `exam.json ${q.id}`, chapterEnd[/^sql-ch(\d+)$/.exec(q.chapter)[1]]);
  }
  for (const f of list(`${COURSE_DIR}questions`)) {
    const q = read(`${COURSE_DIR}questions/${f}`);
    add(q.questions, `sqlcourse/questions/${f}`, lessonPlace(q.lesson, f));
  }
  for (const f of list(`${COURSE_DIR}start`)) add(read(`${COURSE_DIR}start/${f}`), `sqlcourse/start/${f}`, 0);
  return out;
}
