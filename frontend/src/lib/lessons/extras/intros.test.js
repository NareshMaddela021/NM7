// nm7 Courses, PR L6-SQL: the topic intros and lesson intro cards (content/courses/<course>/intros/, format in
// content/courses/EXTRAS.md). Every SQL chapter has a topic intro and every SQL lesson an intro card; each file keeps
// the format; 'You need' points only at earlier lessons; every picture plays in the SQL scene engine and its result
// is exactly what its SQL returns in sql.js (the same SQLite as Try it).
import { createRequire } from 'node:module';
import { beforeAll, describe, expect, it } from 'vitest';
import { runAll, sameResult } from '../../sql/sqlcore';
import { setupSql } from '../engine';
import { courseById } from '../index';
import { MAX_CARD_WORDS, validateLessonIntro, validatePicture, validateTopicIntro } from './introValidate';
import { cardWords, chapterOpenedBy, hasIntroFile, loadIntro, loadLessonIntros } from './intros';
import { pictureState } from './picture';
import { TOPIC_COURSES } from './topicCourses';
import { extrasParts } from './index';

const require = createRequire(import.meta.url);
const INTROS = import.meta.glob('../../../content/courses/*/intros/*.json', { eager: true, import: 'default' });
const FILES = Object.entries(INTROS).map(([path, x]) => {
  const [, course, file] = path.match(/courses\/([^/]+)\/intros\/([^/]+)\.json$/);
  return { path, course, file, x, topic: /-ch\d+$/.test(file) };
});
const SQL_COURSE = courseById('sql');

let SQL;
beforeAll(async () => {
  const init = require('sql.js/dist/sql-wasm.js');
  SQL = await init({ locateFile: (f) => require.resolve(`sql.js/dist/${f}`) });
});
const lower = (cols) => cols.map((c) => String(c).toLowerCase());
/** Runs a picture's SQL on its own tables. */
function run(pic) {
  const db = new SQL.Database();
  try {
    const r = runAll(db, setupSql({ tables: pic.tables }), pic.sql);
    return r;
  } finally { db.close(); }
}
function checkPicture(pic, where) {
  expect(validatePicture(pic, where)).toEqual([]);
  expect(() => pictureState(pic)).not.toThrow();
  if (!pic.sql) return;
  const got = run(pic);
  expect(got.error, `${where}: ${pic.sql}`).toBeUndefined();
  if (!pic.result) return;
  expect(lower(pic.result.columns), where).toEqual(lower(got.columns));
  expect(sameResult(pic.result, got, !!pic.ordered), `${where}: shown ${JSON.stringify(pic.result.rows)}, SQL ${JSON.stringify(got.rows)}`).toBe(true);
}

describe('SQL is complete', () => {
  it('every SQL chapter has a topic intro (10)', () => {
    expect(SQL_COURSE.chapters).toHaveLength(10);
    for (const ch of SQL_COURSE.chapters) expect(hasIntroFile('sql', ch.id), ch.id).toBe(true);
  });
  it('every SQL lesson has an intro card (61)', () => {
    expect(SQL_COURSE.lessons).toHaveLength(61);
    for (const l of SQL_COURSE.lessons) expect(hasIntroFile('sql', l.id), l.id).toBe(true);
  });
  it('the course page lists Topic intro rows exactly for the courses whose every chapter has one', () => {
    const full = [...new Set(FILES.filter((f) => f.topic).map((f) => f.course))]
      .filter((id) => courseById(id).chapters.every((ch) => hasIntroFile(id, ch.id)));
    expect([...TOPIC_COURSES].sort()).toEqual(full.sort());
  });
  it('every intro file belongs to a chapter or a planned lesson', () => {
    for (const f of FILES) {
      const c = courseById(f.course);
      expect(c, f.path).toBeTruthy();
      const ok = f.topic ? c.chapters.some((ch) => ch.id === f.file) : c.lessons.some((l) => l.id === f.file);
      expect(ok, f.path).toBe(true);
    }
  });
});

describe.each(FILES.filter((f) => f.topic).map((f) => [`${f.course}/${f.file}`, f]))('topic intro %s', (_, { file, x, course }) => {
  it('keeps the format', () => expect(validateTopicIntro(x, file)).toEqual([]));
  it('See it and the types draw in the scene engine and show what the SQL returns', () => {
    checkPicture(x.picture, 'picture');
    x.types.forEach((t, k) => { if (t.picture) checkPicture(t.picture, `types[${k}].picture`); });
  });
  it('In this chapter: the chapter has lessons to list', () => {
    expect(courseById(course).chapters.find((c) => c.id === file).lessons.length).toBeGreaterThan(0);
  });
});

describe.each(FILES.filter((f) => !f.topic).map((f) => [`${f.course}/${f.file}`, f]))('lesson intro %s', (_, { file, x, course }) => {
  const order = courseById(course).lessons.map((l) => l.id);
  it('keeps the format, and You need points at earlier lessons', () => expect(validateLessonIntro(x, file, order)).toEqual([]));
  it('reads in about a minute', () => expect(cardWords(x)).toBeLessThanOrEqual(MAX_CARD_WORDS));
  it('its picture draws in the scene engine and shows what the SQL returns', () => checkPicture(x.picture, 'picture'));
});

describe('the rules', () => {
  const order = SQL_COURSE.lessons.map((l) => l.id);
  const good = () => JSON.parse(JSON.stringify(INTROS['../../../content/courses/sql/intros/sql-3-2.json']));
  it('You need must be an earlier lesson of the course', () => {
    expect(validateLessonIntro(good(), 'sql-3-2', order)).toEqual([]);
    expect(validateLessonIntro({ ...good(), needs: ['sql-3-3'] }, 'sql-3-2', order)).toContain('needs: sql-3-3 is not an earlier lesson');
    expect(validateLessonIntro({ ...good(), needs: ['sql-3-2'] }, 'sql-3-2', order)).toContain('needs: sql-3-2 is not an earlier lesson');
    expect(validateLessonIntro({ ...good(), needs: ['dsa-1-1'] }, 'sql-3-2', order)).toContain('needs: dsa-1-1 is not a lesson of this course');
    expect(validateLessonIntro({ ...good(), needs: [] }, 'sql-3-2', order)).toContain('needs: an earlier lesson (only the first lesson needs none)');
  });
  it('required fields, its own id, no unknown keys, a short card', () => {
    const x = good();
    delete x.definition;
    expect(validateLessonIntro(x, 'sql-3-2', order)).toContain('definition: one line, up to 180 characters');
    expect(validateLessonIntro(good(), 'sql-3-3', order)).toContain('lesson must be "sql-3-3"');
    expect(validateLessonIntro({ ...good(), extra: 1 }, 'sql-3-2', order)).toContain('unknown key extra');
    expect(validateLessonIntro({ ...good(), example: 'word '.repeat(60).trim() }, 'sql-3-2', order)).toContain('example: a real example, up to 240 characters');
  });
  it('a picture with a bad table or row fails in the engine', () => {
    const pic = good().picture;
    expect(validatePicture({ ...pic, marks: [{ table: 'nope', rows: [0], as: 'match' }] }).join()).toMatch(/no table "nope"/);
    expect(validatePicture({ ...pic, links: [[[pic.tables[0].name, 99], [pic.tables[0].name, 0]]] }).join()).toMatch(/no row 99/);
    expect(validatePicture({ ...pic, result: { columns: ['a'], rows: [[1]] }, sql: undefined })).toContain('picture: a result needs its sql');
  });
  it('a topic intro needs its types and key words', () => {
    const t = JSON.parse(JSON.stringify(INTROS['../../../content/courses/sql/intros/sql-ch3.json']));
    expect(validateTopicIntro(t, 'sql-ch3')).toEqual([]);
    expect(validateTopicIntro({ ...t, keywords: [] }, 'sql-ch3')).toContain('keywords: 3 to 10');
    expect(validateTopicIntro({ ...t, types: [] }, 'sql-ch3')).toContain('types: 1 to 8');
    expect(validateTopicIntro(t, 'sql-ch4')).toContain('chapter must be "sql-ch4"');
  });
});

describe('loading', () => {
  it('the topic intro comes with a chapter\'s first lesson only', async () => {
    expect(chapterOpenedBy('sql', 'sql-3-1')?.id).toBe('sql-ch3');
    expect(chapterOpenedBy('sql', 'sql-3-2')).toBeNull();
    const first = await loadLessonIntros('sql', 'sql-3-1');
    expect(first.topicIntro.chapter).toBe('sql-ch3');
    expect(first.lessonIntro.lesson).toBe('sql-3-1');
    const later = await loadLessonIntros('sql', 'sql-3-2');
    expect(later.topicIntro).toBeNull();
    expect(extrasParts({ ...later })).toMatchObject({ intro: true, topic: false });
    expect(extrasParts({ ...first })).toMatchObject({ intro: true, topic: true });
  });
  it('a lesson of another course has none yet', async () => {
    expect(await loadIntro('dsa', 'dsa-1-1')).toBeNull();
    expect(await loadLessonIntros('dsa', 'dsa-1-1')).toEqual({ lessonIntro: null, topicIntro: null });
  });
});
