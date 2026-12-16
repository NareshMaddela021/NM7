// nm7 Courses, PR L6-SQL: the rules every topic intro and lesson intro file keeps (content/courses/EXTRAS.md). Used by
// intros.test.js on every file; returns a list of problems (empty when the file is fine). The SQL of a picture is run
// by the test itself (sql.js); here only the shape and the engine.
import { pictureState } from './picture';
import { cardWords } from './intros';

export const MAX_CARD_WORDS = 170; // the lesson intro card reads in about a minute
const text = (v, max = 400) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
const NO_LINKS = /https?:|www\.|\.com\b/i;

/** A picture's problems ('' prefix: where). */
export function validatePicture(pic, where = 'picture') {
  const bad = [];
  if (!pic || typeof pic !== 'object') return [`${where}: missing`];
  const known = ['tables', 'show', 'sql', 'result', 'ordered', 'links', 'marks', 'caption'];
  for (const k of Object.keys(pic)) if (!known.includes(k)) bad.push(`${where}: unknown key ${k}`);
  if (!Array.isArray(pic.tables) || pic.tables.length < 1 || pic.tables.length > 3) bad.push(`${where}.tables: 1 to 3 small tables`);
  for (const t of pic.tables || []) {
    if (!text(t?.name, 40) || !Array.isArray(t?.columns) || !Array.isArray(t?.rows)) { bad.push(`${where}.tables: { name, columns, rows }`); continue; }
    if (t.rows.length > 6) bad.push(`${where}.tables.${t.name}: at most 6 rows (a small picture)`);
    if (t.columns.length > 5) bad.push(`${where}.tables.${t.name}: at most 5 columns`);
    if (t.rows.some((r) => !Array.isArray(r) || r.length !== t.columns.length)) bad.push(`${where}.tables.${t.name}: every row has a cell per column`);
  }
  if (pic.result && !text(pic.sql, 600)) bad.push(`${where}: a result needs its sql`);
  if (pic.caption !== undefined && !text(pic.caption, 200)) bad.push(`${where}.caption`);
  try { pictureState(pic); } catch (e) { bad.push(`${where}: ${e.message}`); }
  return bad;
}

/** A lesson intro card ({ lesson, name, definition, when, picture, example, needs, usedIn }). `order`: the course's
 *  lesson ids in order (course.json), to check that 'You need' points only at earlier lessons. */
export function validateLessonIntro(x, lessonId, order) {
  const bad = [];
  if (!x || typeof x !== 'object') return ['not an object'];
  if (x.lesson !== lessonId) bad.push(`lesson must be "${lessonId}"`);
  const known = ['lesson', 'name', 'definition', 'when', 'picture', 'example', 'needs', 'usedIn'];
  for (const k of Object.keys(x)) if (!known.includes(k)) bad.push(`unknown key ${k}`);
  if (!text(x.name, 48)) bad.push('name: what X is called, up to 48 characters');
  if (!text(x.definition, 180)) bad.push('definition: one line, up to 180 characters');
  if (!text(x.when, 180)) bad.push('when: one line, up to 180 characters');
  if (!text(x.example, 240)) bad.push('example: a real example, up to 240 characters');
  if (!text(x.usedIn, 160)) bad.push('usedIn: a real use, up to 160 characters');
  const at = order.indexOf(lessonId);
  if (at < 0) bad.push('the lesson is not in its course.json');
  if (!Array.isArray(x.needs) || x.needs.length > 2) bad.push('needs: 0 to 2 lesson ids');
  else {
    if (x.needs.length === 0 && at > 0) bad.push('needs: an earlier lesson (only the first lesson needs none)');
    for (const id of x.needs) {
      const k = order.indexOf(id);
      if (k < 0) bad.push(`needs: ${id} is not a lesson of this course`);
      else if (k >= at) bad.push(`needs: ${id} is not an earlier lesson`);
    }
  }
  bad.push(...validatePicture(x.picture));
  if (cardWords(x) > MAX_CARD_WORDS) bad.push(`too long for a 1-minute card: ${cardWords(x)} words (at most ${MAX_CARD_WORDS})`);
  if (NO_LINKS.test(JSON.stringify(x))) bad.push('no links out: all learning stays inside nm7');
  return bad;
}

/** A chapter's topic intro ({ chapter, name, what, why, example, picture, types, keywords }). */
export function validateTopicIntro(x, chapterId) {
  const bad = [];
  if (!x || typeof x !== 'object') return ['not an object'];
  if (x.chapter !== chapterId) bad.push(`chapter must be "${chapterId}"`);
  const known = ['chapter', 'name', 'what', 'why', 'example', 'picture', 'types', 'keywords'];
  for (const k of Object.keys(x)) if (!known.includes(k)) bad.push(`unknown key ${k}`);
  if (!text(x.name, 48)) bad.push('name');
  if (!text(x.what, 200)) bad.push('what: one line, up to 200 characters');
  if (!Array.isArray(x.why) || x.why.length < 1 || x.why.length > 4 || !x.why.every((w) => text(w, 240))) bad.push('why: 1 to 4 lines');
  if (!text(x.example, 400)) bad.push('example: a real-life example');
  bad.push(...validatePicture(x.picture, 'picture'));
  if (!x.picture?.sql) bad.push('picture: See it shows the SQL');
  if (!Array.isArray(x.types) || x.types.length < 1 || x.types.length > 8) bad.push('types: 1 to 8');
  (x.types || []).forEach((t, k) => {
    if (!text(t?.name, 48) || !text(t?.line, 220)) bad.push(`types[${k}]: { name, line }`);
    if (t?.picture !== undefined) bad.push(...validatePicture(t.picture, `types[${k}].picture`));
  });
  if (!Array.isArray(x.keywords) || x.keywords.length < 3 || x.keywords.length > 10) bad.push('keywords: 3 to 10');
  (x.keywords || []).forEach((w, k) => { if (!text(w?.word, 40) || !text(w?.meaning, 200)) bad.push(`keywords[${k}]: { word, meaning }`); });
  if (NO_LINKS.test(JSON.stringify(x))) bad.push('no links out: all learning stays inside nm7');
  return bad;
}
