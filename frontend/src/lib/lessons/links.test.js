// nm7 Courses K3: the connections and Admin's overrides. Every lesson link goes by id through the course plan and
// only to a live lesson; a hidden lesson disappears (and its progress stays); edited words change the words only,
// never the SQL, tables, Guess options or Try it's expected rows (so what lessons.test.js checked stays true).
// Written to hold whichever lessons are live: lessons 1.1 and 3.3 always are.
import { afterEach, describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/sql/course.json';
import TOPICS from '../../content/sql/topics.json';
import LINKS from '../../content/courses/sql/links.json';
import EXCEL from '../../content/courses/excel/course.json';
import OFFICE from '../../content/aptitude/questions/ms-office.json';
import { TEXT_PATH, applyText, courseById, lessonInfo, setOverrides, textFields, withOverrides } from './index';
import { COURSE_BLOCKS, EXCEL_BLOCKS, LESSON_TOPIC, MCQ_LESSON, continueCourse, courseTasks, lessonIdsForSql, lessonsForSql, liveLessons, mcqLesson, reviewLesson, topicLessons } from './links';

const FILES = import.meta.glob('../../content/courses/sql/lessons/*.json', { eager: true, import: 'default' });
const LESSONS = Object.values(FILES);
const PLANNED = COURSE.chapters.flatMap((c) => c.lessons.map((l) => l.id));
const L33 = FILES['../../content/courses/sql/lessons/sql-3-3.json'];
const course = () => courseById('sql');

afterEach(() => setOverrides(null));

describe('the course plan links every lesson to a practice topic', () => {
  it('links.json gives all 60 planned lessons a real SQL topic, and live lessons agree with it', () => {
    expect(Object.keys(LINKS.topic).sort()).toEqual([...PLANNED].sort());
    const topics = new Set(TOPICS.topics.map((t) => t.id));
    for (const [id, t] of Object.entries(LESSON_TOPIC)) expect(topics.has(t), id).toBe(true);
    for (const l of LESSONS) expect(LESSON_TOPIC[l.id], l.id).toBe(l.topic);
  });
  it('a topic lists its planned lessons in order; only live ones are live', () => {
    const joins = topicLessons('joins');
    expect(joins.map((l) => l.id)).toEqual(['sql-3-1', 'sql-3-2', 'sql-3-3', 'sql-3-4', 'sql-3-5', 'sql-3-6', 'sql-8-3', 'sql-10-2']); // Foreign keys, N+1 queries
    expect(joins.find((l) => l.id === 'sql-3-3')).toMatchObject({ live: true, to: '/me/courses/sql/sql-3-3', chapter: 3, n: 3, title: 'LEFT JOIN' });
    for (const l of joins) expect(l.live).toBe(!!lessonInfo('sql', l.id).live);
  });
  it('never links a lesson that is missing or not live', () => {
    expect(liveLessons(['sql-99-1', 'sql-3-3'])).toEqual([expect.objectContaining({ id: 'sql-3-3' })]);
    const notLive = PLANNED.filter((id) => !lessonInfo('sql', id).live);
    expect(liveLessons(notLive)).toEqual([]);
  });
});

describe('which lessons a query uses', () => {
  it('reads the idea from the SQL, most specific first', () => {
    expect(lessonIdsForSql('SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.id IS NULL')[0]).toBe('sql-3-3');
    expect(lessonIdsForSql('SELECT dept, COUNT(*) FROM emp GROUP BY dept HAVING COUNT(*) > 2').slice(0, 2)).toEqual(['sql-4-3', 'sql-4-2']);
    expect(lessonIdsForSql('SELECT name, RANK() OVER (PARTITION BY dept ORDER BY pay DESC) FROM emp')[0]).toBe('sql-6-3');
    expect(lessonIdsForSql('WITH t AS (SELECT 1) SELECT * FROM t')[0]).toBe('sql-5-3');
    expect(lessonIdsForSql('WITH RECURSIVE t(n) AS (SELECT 1) SELECT * FROM t')[0]).toBe('sql-5-4');
    expect(lessonIdsForSql('SELECT e.name FROM emp e JOIN emp m ON e.boss = m.id')).toContain('sql-3-6');
    expect(lessonIdsForSql("SELECT name FROM customers WHERE city = 'Pune'")).toEqual(['sql-2-1', 'sql-1-3']);
    expect(lessonIdsForSql('-- LEFT JOIN in a comment\nSELECT 1')).toEqual(['sql-1-3']);
    expect(lessonIdsForSql('')).toEqual([]);
  });
  it('links only live lessons, at most 2', () => {
    const got = lessonsForSql('SELECT c.name FROM customers c LEFT JOIN orders o ON o.cid = c.id WHERE o.id IS NULL ORDER BY c.name');
    expect(got.length).toBeLessThanOrEqual(2);
    expect(got[0].id).toBe('sql-3-3');
    expect(got.every((l) => l.live)).toBe(true);
  });
  it('a problem reviews the lesson on its own topic, else the first live one of the topic, else nothing', () => {
    expect(reviewLesson({ topic: 'joins', answer: 'SELECT * FROM a LEFT JOIN b ON a.id = b.aid' }).id).toBe('sql-3-3');
    const sel = reviewLesson({ topic: 'select', answer: "SELECT name FROM t WHERE x = 'y'" });
    expect(sel.live && LESSON_TOPIC[sel.id]).toBe('select');
    setOverrides({ hidden: PLANNED });
    expect(reviewLesson({ topic: 'joins', answer: 'SELECT * FROM a LEFT JOIN b ON a.id = b.aid' })).toBeNull();
    expect(topicLessons('joins').some((l) => l.live)).toBe(false);
  });
});

describe('course progress connections', () => {
  it('Continue your course: only once a lesson is done, the next live lesson not done', () => {
    expect(continueCourse({})).toBeNull();
    const c = continueCourse({ 'sql-1-1': 1 });
    expect(c.lesson.id).not.toBe('sql-1-1');
    expect(c.lesson.live).toBe(true);
    expect(c).toMatchObject({ done: 1, total: 60, course: { id: 'sql', to: '/me/courses/sql' } });
    const live = course().lessons.filter((l) => l.live).map((l) => l.id);
    expect(continueCourse(Object.fromEntries(live.map((id) => [id, 1])))).toBeNull();
  });
  it('Learning paths: an SQL step gets course tasks that link inside nm7 only', () => {
    expect(courseTasks({ id: 's3', title: 'Statistics for analytics' }, {})).toEqual([]);
    const tasks = courseTasks({ id: 's2', title: 'SQL for analytics' }, { 'sql-1-1': 1 });
    expect(tasks[0]).toMatchObject({ id: 'sql-ch1-3', text: 'Finish SQL course chapters 1 to 3', done: 1, total: 21, finished: false });
    for (const t of tasks) {
      expect(t.to.startsWith('/me/courses/sql')).toBe(true);
      expect(t.to).not.toMatch(/https?:|www\./);
      const id = t.to.split('/')[4];
      if (id) expect(lessonInfo('sql', id).live).toBe(true);
    }
    expect(tasks.length).toBeLessThanOrEqual(COURSE_BLOCKS.length);
    setOverrides({ hidden: PLANNED });
    expect(courseTasks({ id: 's2', title: 'SQL for analytics' }, {})).toEqual([]);
  });
});

describe('Excel connections (E3)', () => {
  const excel = () => courseById('excel');
  it('the MS Office MCQ links point at planned Excel lessons, for questions that exist', () => {
    const planned = new Set(EXCEL.chapters.flatMap((c) => c.lessons.map((l) => l.id)));
    const ids = new Set(OFFICE.map((q) => q.id));
    expect(Object.keys(MCQ_LESSON).length).toBeGreaterThan(40);
    for (const [qid, lid] of Object.entries(MCQ_LESSON)) {
      expect(ids.has(qid), qid).toBe(true);
      expect(planned.has(lid), lid).toBe(true);
    }
    expect(mcqLesson('apt-ms-office-m15')).toMatchObject({ id: 'excel-9-3', course: 'excel', to: '/me/courses/excel/excel-9-3' });
  });
  it('an Excel step gets three blocks of course tasks; a lesson link is always live', () => {
    const tasks = courseTasks({ id: 's1', title: 'Excel & data fundamentals' }, { 'excel-9-1': 1 });
    expect(tasks.map((t) => t.id)).toEqual(EXCEL_BLOCKS.filter(([a, b]) => excel().lessons.some((l) => l.live && l.chapter >= a && l.chapter <= b)).map(([a, b]) => `excel-ch${a}-${b}`));
    const last = tasks.find((t) => t.id === 'excel-ch9-11');
    expect(last).toMatchObject({ text: 'Finish Excel course chapters 9 to 11', done: 1, total: 13, finished: false, to: '/me/courses/excel/excel-9-2' });
    for (const t of tasks) { const id = t.to.split('/')[4]; if (id) expect(lessonInfo('excel', id).live).toBe(true); }
    expect(courseTasks({ id: 'x', title: 'SQL and Excel reporting' }, {}).map((t) => t.id)).toContain('sql-ch1-3');
  });
  it('Continue your course: the course of the latest lesson done; liveLessons reads any course', () => {
    expect(continueCourse({ 'excel-9-1': 5, 'sql-1-1': 2 })).toMatchObject({ course: { id: 'excel', to: '/me/courses/excel' }, total: 49 });
    expect(continueCourse({ 'excel-9-1': 1, 'sql-1-1': 2 }).course.id).toBe('sql');
    expect(liveLessons(['excel-9-1', 'sql-3-3']).map((l) => l.course)).toEqual(['excel', 'sql']);
  });
});

describe('Admin overrides', () => {
  it('a hidden lesson is not live anywhere, and the course counts follow', () => {
    const before = course().live;
    expect(lessonInfo('sql', 'sql-3-3').live).toBe(true);
    setOverrides({ hidden: ['sql-3-3'] });
    expect(lessonInfo('sql', 'sql-3-3')).toMatchObject({ live: false, hidden: true });
    expect(course().live).toBe(before - 1);
    expect(withOverrides(L33)).toBeNull();
    expect(lessonsForSql('SELECT * FROM a LEFT JOIN b ON a.id = b.aid').map((l) => l.id)).not.toContain('sql-3-3');
  });
  it('an edited title shows in the course plan too', () => {
    setOverrides({ text: { 'sql-3-3': { title: 'LEFT JOIN, kept rows' } } });
    expect(lessonInfo('sql', 'sql-3-3').title).toBe('LEFT JOIN, kept rows');
    expect(withOverrides(L33).title).toBe('LEFT JOIN, kept rows');
  });
  it('edited words change the words only, never the SQL, tables, options or expected rows', () => {
    const tricks = {
      goal: 'A new goal.',
      'steps.0.text': 'New narration.',
      'steps.0.sql': 'SELECT 1',
      'steps.0.actions': 'x',
      'tables.0.rows.0.0': 'x',
      'tables.0.name': 'x',
      'tryIt.solution': 'SELECT 1',
      'tryIt.expect.rows.0.0': 'x',
      'tryIt.starter': 'x',
      'steps.99.text': 'a step that is not there',
      'recap.99': 'a line that is not there',
      'keyPoints.1': 'An edited key point.',
      'keyPoints.9': 'a key point that is not there',
      ['__proto__']: 'x',
      'constructor.prototype.x': 'x',
    };
    const g = L33.steps.findIndex((s) => s.guess);
    tricks[`steps.${g}.guess.options.0`] = 'x';
    tricks[`steps.${g}.guess.question`] = 'A new question?';
    const before = JSON.stringify(L33);
    const out = applyText(L33, tricks);
    expect(JSON.stringify(L33)).toBe(before); // the file's object is never changed
    expect(out.goal).toBe('A new goal.');
    expect(out.steps[0].text).toBe('New narration.');
    expect(out.steps[g].guess.question).toBe('A new question?');
    expect(out.keyPoints[1]).toBe('An edited key point.');
    expect(out.keyPoints).toHaveLength(L33.keyPoints.length);
    const checked = (l) => JSON.stringify({ tables: l.tables, sql: l.steps.map((s) => [s.sql, s.exec, s.actions, s.guess?.options, s.guess?.answer, s.guess?.verify, s.reveal]), tryIt: [l.tryIt.starter, l.tryIt.solution, l.tryIt.expect, l.tryIt.ordered, l.tryIt.hints.map((h) => h.when)], steps: l.steps.length, recap: l.recap.length });
    expect(checked(out)).toBe(checked(L33));
    expect(({}).x).toBeUndefined();
  });
  it('every editable field of every lesson file is words; editing them all keeps what the tests check', () => {
    for (const l of LESSONS) {
      const fields = textFields(l);
      expect(fields.length).toBeGreaterThan(5);
      for (const f of fields) {
        expect(TEXT_PATH.test(f.path)).toBe(true);
        expect(f.path).not.toMatch(/(^|\.)(sql|exec|solution|starter|expect|rows|columns|options|answer|verify|when|tables|actions)(\.|$)/);
      }
      const out = applyText(l, Object.fromEntries(fields.map((f) => [f.path, `${f.value} (edited)`])));
      expect(textFields(out).every((f) => f.value.endsWith(' (edited)'))).toBe(true);
      const strip = (x) => JSON.stringify(x, (k, v) => (typeof v === 'string' && v.endsWith(' (edited)') ? v.slice(0, -9) : v));
      expect(strip(out)).toBe(JSON.stringify(l));
    }
  });
});
