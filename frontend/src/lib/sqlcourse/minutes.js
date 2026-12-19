// SQL course: how long each course item takes, worked out from the content (PLAN SQL-COURSE-FIX 15). The course mode
// sidebar adds these up for the course, each chapter and each item (pages/me/courses/mode/items.js), so all three
// always agree. The figures, in minutes:
//   Video            the uploaded video's own length (Admin > Lesson videos, course_videos.duration_s), rounded to
//                    the minute; until a lesson has one, 0 (nothing to watch: the course mode shows no time for
//                    it); VIDEO_PLAN (6) only for an uploaded video whose length could not be read
//   Cheat sheet      its words (key points, syntax lines and notes, mistakes and fixes, and each cell of the results
//                    under the queries, read like a word) at READ_WPM (200) words a minute, at least READ_MIN (2)
//   MCQ practice     MCQ_EACH (0.8) a question: 5 questions about 4
//   Coding practice  each problem by its level: PROBLEM (Easy 2, Medium 4, Hard 7)
//   Assignment       by its level: ASSIGNMENT (Easy 5, Medium 8, Hard 12): it is submitted and checked, so read twice
//   Introduction     TOPIC (3), as before
//   Grand assignment GRAND_BASE (10) plus GRAND_PER_CHECK (2) for each of its checks
//   Chapter quiz     CHQUIZ_EACH (1) a question
//   Course exam      its real time limit (75)
// scripts/sqlcourse-minutes.mjs writes content/sqlcourse/minutes.json with these figures (everything but the video,
// which is known only when it is uploaded); content.test.js fails when the file is out of step.

export const VIDEO_PLAN = 6;
export const READ_WPM = 200;
export const READ_MIN = 2;
export const MCQ_EACH = 0.8;
export const PROBLEM = { Easy: 2, Medium: 4, Hard: 7 };
export const ASSIGNMENT = { Easy: 5, Medium: 8, Hard: 12 };
export const TOPIC = 3;
export const GRAND_BASE = 10;
export const GRAND_PER_CHECK = 2;
export const CHQUIZ_EACH = 1;
export const EXAM = 75;

const words = (s) => String(s || '').split(/\s+/).filter(Boolean).length;

/** A cheat sheet's words: key points, every syntax line and its note (and its result's cells), every mistake and its
 *  fix. */
export const cheatWords = (sheet) => (sheet?.keyPoints || []).reduce((n, x) => n + words(x), 0)
  + (sheet?.syntax || []).reduce((n, x) => n + words(x.code) + words(x.note) + (x.result?.rows || []).reduce((c, r) => c + r.length, 0), 0)
  + (sheet?.mistakes || []).reduce((n, x) => n + words(x.mistake) + words(x.fix), 0);

/** { cheatsheet, quiz, practise, assignment } of one lesson. extras: its extras file; questions: its questions file. */
export function lessonMinutes(extras, questions) {
  const qs = questions?.questions || [];
  return {
    cheatsheet: Math.max(READ_MIN, Math.ceil(cheatWords(extras?.cheatSheet) / READ_WPM)),
    quiz: Math.ceil((extras?.quiz?.length || 0) * MCQ_EACH),
    practise: qs.filter((q) => q.kind === 'practice').reduce((n, q) => n + (PROBLEM[q.level] || PROBLEM.Medium), 0),
    assignment: qs.filter((q) => q.kind === 'assignment').reduce((n, q) => n + (ASSIGNMENT[q.level] || ASSIGNMENT.Medium), 0),
  };
}

/** { grand, chquiz } of one chapter. grand: its grand assignment file; quiz: its chapter quiz file. */
export const chapterMinutes = (grand, quiz) => ({
  grand: GRAND_BASE + GRAND_PER_CHECK * (grand?.checks?.length || 0),
  chquiz: Math.ceil((quiz?.questions?.length || 0) * CHQUIZ_EACH),
});

/** An uploaded video's minutes: its length (seconds) rounded to the minute, at least 1; VIDEO_PLAN when its length is
 *  not known (a lesson with no uploaded video counts 0: pages/me/courses/mode/items.js). */
export const videoMinutes = (seconds) => (Number.isFinite(seconds) && seconds > 0 ? Math.max(1, Math.round(seconds / 60)) : VIDEO_PLAN);

export const MINUTES_NOTE = 'SQL course: minutes per lesson part and per chapter, written by frontend/scripts/sqlcourse-minutes.mjs from the content (lib/sqlcourse/minutes.js says how; do not edit by hand). Videos are not here: their length comes from the upload (0 until one is uploaded).';

/** The whole minutes.json. order: content/sqlcourse/order.json; course: content/courses/sql/course.json (each chapter's
 *  id and quiz id); files: (kind, id) => that file's JSON or null, kind 'extras' | 'questions' | 'grand' | 'quiz'. */
export function buildMinutes(order, course, files) {
  const lessons = {};
  const chapters = {};
  for (const ch of order.chapters) {
    for (const l of ch.lessons) lessons[l.id] = lessonMinutes(files('extras', l.id), files('questions', l.id));
    const cat = course.chapters.find((c) => c.n === ch.n || c.id === `sql-ch${ch.n}`);
    chapters[ch.n] = chapterMinutes(cat && files('grand', cat.id), cat?.quiz && files('quiz', cat.quiz));
  }
  return { _note: MINUTES_NOTE, lessons, chapters };
}
