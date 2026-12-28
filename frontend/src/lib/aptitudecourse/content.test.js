// Aptitude course (PR APT-L): the course shell and every finished lesson. The order (content/aptitudecourse/order.json)
// has the 120 lessons in 22 chapters with the exact numbers and titles of the videos (videos.txt lists them as Upload
// many reads them), every lesson tagged with the exams it is asked in; course.json lists the same; the 46 lessons of
// Aptitude, visually keep their ids in their new places. A finished lesson (its course file with "finished": true)
// has its step-through (aptLessons.test.js checks the scenes), new words Telugu first, its extras and its course file
// (./check.js). Chapter 21 is taught in English only.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/aptitude/course.json';
import ORDER from '../../content/aptitudecourse/order.json';
import { courseFileProblems, extrasProblems, wordsProblems } from './check';
import { solveSpec } from './solve';
import { CHAPTERS, EXAMS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/aptitudecourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/aptitude/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/aptitude/extras/*.json', { eager: true, import: 'default' }));
const OLD_QUIZZES = byName(import.meta.glob('../../content/courses/aptitude/quizzes/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
const VIDEOS = readFileSync(fileURLToPath(new URL('../../content/aptitudecourse/videos.txt', import.meta.url)), 'utf8').split('\n').filter(Boolean);
const TELUGU = /[\u0C00-\u0C7F]/;
const BANNED = /[\u2190-\u21FF\u2300-\u23FF\u2460-\u24FF\u25A0-\u25FF\u2600-\u27BF\u2900-\u297F\u2B00-\u2BFF\u{1F000}-\u{1FAFF}]|\uFE0F|\u20E3/u;
const CHAPTER_NAMES = ['Number basics', 'Number system', 'Algebra', 'Sequences and number series', 'Percentages and money', 'Ratios and averages', 'Time and work', 'Speed, distance and time', 'Interest', 'Counting and chance', 'Geometry', 'Mensuration', 'Trigonometry', 'Verbal reasoning basics', 'Clocks and calendars', 'Puzzles and arrangements', 'Logic', 'Data sufficiency', 'Non-verbal reasoning', 'Data interpretation', 'English for aptitude tests', 'Test strategy'];
const LESSON_COUNTS = [8, 7, 4, 4, 6, 7, 4, 6, 4, 5, 5, 3, 2, 8, 2, 6, 7, 2, 7, 7, 14, 2];
// the first course's lessons and the new place of each (old id, new number); every one of the 46 has its place
const OLD_PLACES = {
  'aptitude-0-1': '1.1', 'aptitude-0-2': '1.2', 'aptitude-0-3': '1.3', 'aptitude-0-4': '1.4', 'aptitude-0-5': '1.5',
  'aptitude-1-1': '2.2', 'aptitude-1-2': '2.3', 'aptitude-1-3': '2.4', 'aptitude-1-4': '2.5',
  'aptitude-2-1': '5.1', 'aptitude-2-2': '5.2', 'aptitude-2-3': '5.3', 'aptitude-2-4': '5.4', 'aptitude-2-5': '5.5',
  'aptitude-3-1': '6.1', 'aptitude-3-2': '6.2', 'aptitude-3-3': '6.3', 'aptitude-3-4': '6.4', 'aptitude-3-5': '6.5',
  'aptitude-4-1': '7.1', 'aptitude-4-2': '7.2', 'aptitude-4-3': '7.3', 'aptitude-4-4': '7.4',
  'aptitude-5-1': '8.1', 'aptitude-5-2': '8.2', 'aptitude-5-3': '8.3', 'aptitude-5-4': '8.4', 'aptitude-5-5': '8.5',
  'aptitude-6-1': '9.1', 'aptitude-6-2': '9.2', 'aptitude-6-3': '9.3',
  'aptitude-7-1': '10.1', 'aptitude-7-2': '10.2', 'aptitude-7-3': '10.3', 'aptitude-7-4': '10.4',
  'aptitude-8-1': '14.1', 'aptitude-8-2': '14.2', 'aptitude-8-3': '14.3', 'aptitude-8-4': '14.4', 'aptitude-8-5': '16.1', 'aptitude-8-6': '17.1',
  'aptitude-9-1': '20.1', 'aptitude-9-2': '20.2', 'aptitude-9-3': '20.3', 'aptitude-10-1': '22.1', 'aptitude-10-2': '22.2',
};

describe('the course shape', () => {
  it('no Start here, Chapters 1 to 22, 120 lessons: 120 video slots', () => {
    expect(ORDER.startHere).toEqual([]);
    expect(CHAPTERS.map((c) => c.n)).toEqual(Array.from({ length: 22 }, (_, k) => k + 1));
    expect(CHAPTERS.map((c) => c.lessons.length)).toEqual(LESSON_COUNTS);
    expect(lessonsInOrder()).toHaveLength(120);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => expect(l.display).toBe(`${c.n}.${k + 1}`));
    expect(CHAPTERS.every((c) => c.lang === 'aptitude' && c.id === `aptitude-ch${c.n}`)).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('aptitude-n3-2')).toBe('3.2 Quadratic equations, bank style');
    expect(courseTotals()).toMatchObject({ lessons: 120, chapters: 22 });
  });

  it('chapter names, and lesson numbers and titles exactly as the videos are named (videos.txt)', () => {
    expect(CHAPTERS.map((c) => c.title)).toEqual(CHAPTER_NAMES);
    expect(VIDEOS).toHaveLength(120);
    expect(lessonsInOrder().map((l) => `${l.display} ${l.title}`)).toEqual(VIDEOS);
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
  });

  it('the 46 first lessons keep their ids in their new places; every new id is aptitude-n<chapter>-<n>', () => {
    for (const [id, display] of Object.entries(OLD_PLACES)) expect(lessonEntry(id)?.display, id).toBe(display);
    for (const l of lessonsInOrder()) if (!OLD_PLACES[l.id]) expect(l.id).toBe(`aptitude-n${l.display.replace('.', '-')}`);
    expect(new Set(lessonsInOrder().map((l) => l.id)).size).toBe(120);
    // the first course's step files are all still here, numbered as their new places
    for (const [id, display] of Object.entries(OLD_PLACES)) expect(`${STEPS[id]?.chapter}.${STEPS[id]?.n}`, id).toBe(display);
  });

  it('every lesson is tagged with the exams it is asked in', () => {
    expect(EXAMS.map((e) => e.id)).toEqual(['placements', 'banking', 'ssc', 'railways']);
    for (const l of lessonsInOrder()) {
      expect(l.exams.length, l.id).toBeGreaterThan(0);
      expect(l.exams.every((e) => EXAMS.some((x) => x.id === e)), l.id).toBe(true);
      expect(new Set(l.exams).size, l.id).toBe(l.exams.length);
    }
    expect(lessonEntry('aptitude-n3-2').exams).toEqual(['banking']);
    for (const l of CHAPTERS[20].lessons) expect(l.exams, l.id).toEqual(['placements', 'banking', 'ssc', 'railways']);
    for (const e of EXAMS) expect(lessonsInOrder().filter((l) => l.exams.includes(e.id)).length, e.id).toBeGreaterThan(20);
  });

  it('every chapter names its 15-question quiz; the 11 old quizzes keep their files on the chapters that hold their lessons', () => {
    expect(COURSE.chapters.map((c) => c.quiz)).toEqual(CHAPTERS.map((c) => `aptitude-q${20 + c.n}`));
    for (const c of COURSE.chapters) expect(OLD_QUIZZES[c.quiz]?.questions, c.quiz).toHaveLength(15);
    // the interim quizzes of Aptitude, visually: learners' passes stay counted on the server (backend CERT_QUIZZES)
    const old = Object.entries(OLD_QUIZZES).filter(([id]) => Number(id.replace('aptitude-q', '')) <= 10);
    expect(old.map(([, q]) => q.chapter)).toEqual(expect.arrayContaining([1, 2, 5, 6, 7, 8, 9, 10, 17, 20, 22]));
    expect(old).toHaveLength(11);
    for (const [id, q] of old) expect(q.questions, id).toHaveLength(5);
  });

  it('every file belongs to a lesson in order.json; 3.2 (the sample) and the three part 2 templates are finished', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    for (const id of ['aptitude-n3-2', 'aptitude-n1-6', 'aptitude-n19-2', 'aptitude-n21-2']) expect(FINISHED, id).toContain(id);
    // a finished lesson is always a new one (aptitude-n...): the 46 lessons of Aptitude, visually stay as they are
    for (const id of FINISHED) expect(id).toMatch(/^aptitude-n\d+-\d+$/);
  });
});

// a chapter's 15-question quiz (aptitude-q21 for Chapter 1 to aptitude-q42 for Chapter 22; WRITING.md section 7): its
// keys sit on the server (backend/app/lessons/quiz_keys.json), each with the solve spec that works its answer out
const QUIZ_KEYS = JSON.parse(readFileSync(fileURLToPath(new URL('../../../../backend/app/lessons/quiz_keys.json', import.meta.url)), 'utf8')).quizzes;
const LONG_QUIZZES = Object.entries(OLD_QUIZZES).filter(([id]) => Number(id.replace('aptitude-q', '')) >= 21);
describe.each(LONG_QUIZZES.length ? LONG_QUIZZES : [['(none yet)', null]])('chapter quiz %s', (qid, quiz) => {
  it('15 questions over its chapter\'s lessons, no answers in the file, every key worked out by its solve spec', () => {
    if (!quiz) return;
    expect(quiz.id).toBe(qid);
    expect(Number(qid.replace('aptitude-q', '')) - 20).toBe(quiz.chapter);
    expect(quiz.questions).toHaveLength(15);
    const lessons = CHAPTERS[quiz.chapter - 1].lessons.map((l) => l.id);
    for (const x of quiz.questions) {
      expect(lessons, x.q).toContain(x.lesson);
      expect(x.answer, x.q).toBeUndefined();
      expect(x.options.length >= 4 && x.options.length <= 5, x.q).toBe(true);
    }
    const keys = QUIZ_KEYS[qid];
    expect(keys).toHaveLength(15);
    keys.forEach((k, i) => {
      expect(k.why, `${qid} ${i + 1}`).toBeTruthy();
      expect(solveSpec(k.solve || {}, { type: 'choice', options: quiz.questions[i].options }).answer, `${qid} ${i + 1}`).toBe(k.answer);
    });
    // simple English, no Telugu (the quiz is not a lesson's words), no arrows or emoji; the right option moves around
    const texts = quiz.questions.flatMap((x) => [x.q, x.code || '', ...x.options]);
    for (const t of texts) expect(TELUGU.test(t) || BANNED.test(t), t).toBe(false);
    expect(new Set(keys.map((k) => k.answer)).size, qid).toBeGreaterThanOrEqual(3);
  });
});

// the course exam (WRITING.md section 7): a bank of 60 over all 22 chapters, every answer worked out by its solve spec
const BANK = JSON.parse(readFileSync(fileURLToPath(new URL('../../content/courses/aptitude/exam.json', import.meta.url)), 'utf8'));
describe('the course exam bank', () => {
  it('60 questions over all 22 chapters, papers of 40 in 60 minutes, every answer worked out by its solve spec', () => {
    expect(BANK.questions).toHaveLength(60);
    expect(BANK.settings).toMatchObject({ minutes: 60, count: 40 });
    const per = Object.fromEntries(CHAPTERS.map((c) => [c.id, BANK.questions.filter((q) => q.chapter === c.id).length]));
    for (const c of CHAPTERS) expect(per[c.id], c.id).toBeGreaterThanOrEqual(2);
    for (const q of BANK.questions) {
      expect(CHAPTERS.find((c) => c.id === q.chapter).lessons.map((l) => l.id), q.id).toContain(q.lesson);
      expect(solveSpec(q.solve || {}, { type: 'choice', options: q.options }).answer, q.id).toBe(q.answer);
      for (const t of [q.q, ...q.options]) expect(TELUGU.test(t) || BANNED.test(t), t).toBe(false);
    }
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 questions (4 Easy, 4 Medium, 2 Hard) and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words Telugu first (English in Chapter 21)', () => {
    const s = STEPS[id];
    expect(s, `${id}: content/courses/aptitude/lessons/${id}.json`).toBeTruthy();
    expect(s.steps.length).toBeGreaterThanOrEqual(4);
    expect(s.steps.length).toBeLessThanOrEqual(7);
    expect(s.steps.filter((x) => x.label === 'guess')).toHaveLength(1);
    expect(s.steps.filter((x) => x.label === 'mistake')).toHaveLength(1);
    if (lessonEntry(id).chapter === 21) {
      // Chapter 21 is taught in English only: its new words are { en, meaning }, no Telugu anywhere
      expect(JSON.stringify(s)).not.toMatch(TELUGU);
      expect(s.words.length >= 1 && s.words.length <= 5 && s.words.every((w) => w.te === undefined && w.en && w.meaning)).toBe(true);
    } else expect(wordsProblems(s.words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs, each MCQ answer worked out by its solve spec', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
    if (id === 'aptitude-n3-2') return; // the sample, written before MCQs had solve specs (lesson files are never changed)
    for (const m of EXTRAS[id].quiz) expect(solveSpec(m.solve || {}, { type: 'choice', options: m.options }).answer, m.q).toBe(m.answer);
  });
  it('no emoji, arrows or links anywhere, and Telugu only in the new words', () => {
    for (const x of [COURSE_FILES[id], EXTRAS[id], STEPS[id]]) {
      expect(JSON.stringify(x)).not.toMatch(BANNED);
      expect(JSON.stringify(x)).not.toMatch(/https?:|www\./);
    }
    expect(JSON.stringify({ ...STEPS[id], words: [] })).not.toMatch(TELUGU);
    expect(JSON.stringify([COURSE_FILES[id], EXTRAS[id]])).not.toMatch(/<->|->|<-|=>/);
    expect(JSON.stringify([COURSE_FILES[id], EXTRAS[id]])).not.toMatch(TELUGU);
  });
});
