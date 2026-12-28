// SQL course mode (PR CM1), pure: the course as one list of items, in the order a student does them, and the address
// of each item. The course sidebar shows them grouped in rows: Start here, Chapter 1..10 and Course exam.
//   Start here     the order's startHere items (video, reading, syllabus, quiz)
//   Chapter n      Introduction (the chapter's topic intro); per lesson: Video, Cheat sheet, MCQ practice, Coding
//                  practice, Assignment; then Grand assignment and Chapter quiz
//   Course exam    one item, locked until every chapter is complete (the server says so; PR #593)
// Addresses keep the course's existing links working (a lesson's address, ?part=, the topic and grand pages):
//   /me/courses/sql/start/<id>                 a Start here item
//   /me/courses/sql/topic/<chapter id>         a chapter's Introduction
//   /me/courses/sql/<lesson id>?part=<part>    a lesson item (watch, cheatsheet, quiz, practise, assignment);
//                                              &q=<question number> opens one coding question in the workspace
//                                              (1.5.1, or 1.5.a for the assignment; an old &q=<question id> link
//                                              still opens it and is replaced by the number)
//   /me/courses/sql/grand/<chapter id>         a chapter's Grand assignment
//   /me/courses/sql/quiz/<chapter id>          a chapter's Chapter quiz
//   /me/courses/sql/exam                       the Course exam
import MINUTES from '../../../../content/sqlcourse/minutes.json';
import { CHQUIZ_EACH, EXAM, TOPIC, VIDEO_PLAN, videoMinutes } from '../../../../lib/sqlcourse/minutes';
import { QUIZ_QUESTIONS, quizSize } from '../../../../lib/lessons/quizLite';
import { videoOf } from '../../../../lib/lessons/videos';

export const BASE = '/me/courses/sql';
const SQL_BASE = BASE;
export const LESSON_PARTS = ['watch', 'cheatsheet', 'quiz', 'practise', 'assignment'];
/** How long each item takes, in minutes, worked out from the content in one place (lib/sqlcourse/minutes.js says how;
 *  content/sqlcourse/minutes.json holds each lesson's and chapter's figures): the video's own length once uploaded
 *  (nothing before: 0 and no time shown; VIDEO_PLAN only for an uploaded video whose length is not known), the cheat sheet by its words, MCQ practice by its questions, coding practice and the
 *  assignment by each problem's level, the grand assignment by its checks, the chapter quiz by its questions, the
 *  course exam its time limit. ITEM_MINUTES is the fallback for a lesson or chapter minutes.json does not list yet. */
export const ITEM_MINUTES = { topic: TOPIC, watch: VIDEO_PLAN, cheatsheet: 2, quiz: 4, practise: 38, assignment: 8, grand: 20, chquiz: 5, exam: EXAM };
/** One item's minutes. part: a lesson part or 'grand' / 'chquiz'; id: the lesson id or the chapter number; vids: the
 *  uploaded videos map ({ id: { url, durationS } }, lib/lessons/videos.js): a Video is its uploaded length, 0 without
 *  one. */
export function itemMinutes(part, id, vids = {}) {
  if (part === 'watch') return videoTime(vids, id, ITEM_MINUTES.watch).minutes;
  const known = part === 'grand' || part === 'chquiz' ? MINUTES.chapters?.[id] : MINUTES.lessons?.[id];
  return Number.isFinite(known?.[part]) ? known[part] : ITEM_MINUTES[part];
}
/** A chapter quiz's minutes: a long-format quiz (the Aptitude course's 15 questions) takes its questions times
 *  CHQUIZ_EACH; the others as itemMinutes says. */
const chquizMinutes = (quiz, n) => (quizSize(quiz).questions !== QUIZ_QUESTIONS ? quizSize(quiz).questions * CHQUIZ_EACH : itemMinutes('chquiz', n));
/** Each part's short name (the title line and the workspace). */
export const PART_NAME = { topic: 'Introduction', watch: 'Video', cheatsheet: 'Cheat Sheet', quiz: 'MCQ Practice', practise: 'Coding Practice', assignment: 'Assignment', grand: 'Grand Assignment', chquiz: 'Chapter Quiz', exam: 'Course Exam' };
/** Each item's name in the sidebar, as the mock words it: "3.2 INNER JOIN", "INNER JOIN | Cheat Sheet", "MCQ Practice",
 *  "Coding Practice · 3.2", "Assignment · 3.2". */
const lessonItemTitle = (part, l, practise = 'Coding Practice') => ({
  watch: `${l.display} ${l.title}`.trim(),
  cheatsheet: `${l.title} | Cheat Sheet`,
  quiz: 'MCQ Practice',
  practise: `${practise} · ${l.display}`,
  assignment: `Assignment · ${l.display}`,
}[part]);
/** The screen that draws each item (a to f of the plan). */
const SCREEN = { topic: 'intro', watch: 'video', cheatsheet: 'reading', quiz: 'mcq', practise: 'coding', assignment: 'assignment', grand: 'grand', chquiz: 'chquiz', exam: 'exam' };
const START_SCREEN = { video: 'video', reading: 'reading', syllabus: 'syllabus', quiz: 'mcq' };
/** The type icon on each item's row: video, read, pen, code or lock. */
const ICON = { topic: 'read', watch: 'video', cheatsheet: 'read', quiz: 'pen', practise: 'code', assignment: 'code', grand: 'code', chquiz: 'pen', exam: 'lock' };
const START_ICON = { video: 'video', reading: 'read', syllabus: 'read', quiz: 'pen' };
/** The items where Mark as complete is offered (the ones you watch or read; the others are done by solving). */
export const MARKABLE = ['video', 'reading', 'syllabus', 'intro'];
/** Parts a link may still name from the old lesson page: they open the lesson's Video. */
const PART_ALIAS = { intro: 'watch', understand: 'watch', topic: 'watch', try: 'practise', practice: 'practise' };

/** A video item's real length (Plan SQL-COURSE-FIX B5, 15), from the uploaded videos map (lib/lessons/videos.js, GET
 *  /api/public/course-videos/sql?detail=1): { video: true when one is uploaded, durationS: the file's length or null,
 *  minutes: that length rounded to the minute for the totals (lib/sqlcourse/minutes.js videoMinutes; `guess` only for
 *  an uploaded video whose length is not known; 0 without a video: nothing to watch, and no time shown) }. */
function videoTime(vids, id, guess) {
  const v = videoOf(vids, id);
  return { video: !!v, durationS: v?.durationS ?? null, minutes: v ? (v.durationS ? videoMinutes(v.durationS) : guess) : 0 };
}

/** The course's items, flat and in order, from the order (sources.js loadOrder), the catalog (chapter ids and
 *  quizzes by chapter number) and the uploaded videos (`vids`, { id: { url, durationS } }: each video item's length). */
/** cfg (PLAN DSA-BEGINNER, courseConfig.js): the course's address (base), whether its chapters open with an
 *  Introduction (topics; SQL yes, DSA no) and its chapter id prefix. Left out: the SQL course.
 *  PLAN PY: cfg.noCode lists the chapters with no code (the Python course's Chapter 0, Before you code): their lessons
 *  have no Assignment, their Practise is named Exercises (picture exercises, or typing tasks in the editor) and the
 *  chapter has no Grand Assignment. cfg.noGrand: no chapter has one; cfg.practiseName: the Practise item's name. */
export function buildItems(order, course, vids = {}, cfg = {}) {
  const BASE = cfg.base || SQL_BASE;
  const topics = cfg.topics !== false;
  const prefix = cfg.id || 'sql';
  const items = [];
  for (const s of order?.startHere || []) {
    const screen = START_SCREEN[s.kind] || 'reading';
    const time = s.kind === 'video' ? videoTime(vids, s.id, s.minutes || 3) : { minutes: s.minutes || 3 };
    items.push({ key: `start:${s.id}`, group: 'start', kind: 'start', part: s.kind, screen, startId: s.id, title: s.title, ...time, icon: START_ICON[s.kind] || 'read', path: `${BASE}/start/${s.id}` });
  }
  for (const ch of order?.chapters || []) {
    const cat = course?.chapters.find((c) => c.n === ch.n) || null;
    const chId = cat?.id || `${prefix}-ch${ch.n}`;
    const group = `ch:${ch.n}`;
    const base = { group, chapter: ch.n, chapterId: chId };
    if (topics) items.push({ ...base, key: `topic:${ch.n}`, kind: 'topic', part: 'topic', screen: SCREEN.topic, title: `Introduction: ${ch.title}`, minutes: ITEM_MINUTES.topic, icon: ICON.topic, path: `${BASE}/topic/${chId}`, firstLesson: ch.lessons[0]?.id || null });
    const noCode = (cfg.noCode || []).includes(ch.n);
    const parts = noCode ? LESSON_PARTS.filter((x) => x !== 'assignment') : LESSON_PARTS;
    for (const l of ch.lessons) {
      for (const part of parts) {
        items.push({
          ...base, key: `${l.id}:${part}`, kind: 'lesson', part, screen: SCREEN[part], lessonId: l.id, display: l.display, lessonTitle: l.title,
          title: lessonItemTitle(part, l, noCode ? 'Exercises' : cfg.practiseName), // (practiseName: the Prompt engineering course's Prompt challenges)
          ...(part === 'watch' ? videoTime(vids, l.id, ITEM_MINUTES.watch) : { minutes: itemMinutes(part, l.id) }), icon: ICON[part], path: `${BASE}/${l.id}?part=${part}`,
          ...(l.exams ? { exams: l.exams } : {}), // the exams it is asked in (the Aptitude course's filter, PR APT-L)
        });
      }
    }
    // cfg.noGrand: a course with no grand assignments at all (the Prompt engineering course)
    if (!noCode && !cfg.noGrand) items.push({ ...base, key: `grand:${ch.n}`, kind: 'grand', part: 'grand', screen: SCREEN.grand, title: `Grand Assignment ${ch.n}`, minutes: itemMinutes('grand', ch.n), icon: ICON.grand, path: `${BASE}/grand/${chId}` });
    items.push({ ...base, key: `chquiz:${ch.n}`, kind: 'chquiz', part: 'chquiz', screen: SCREEN.chquiz, quizId: cat?.quiz || null, title: `Chapter ${ch.n} Quiz`, minutes: chquizMinutes(cat?.quiz, ch.n), icon: ICON.chquiz, path: `${BASE}/quiz/${chId}` });
  }
  items.push({ key: 'exam', group: 'exam', kind: 'exam', part: 'exam', screen: SCREEN.exam, title: PART_NAME.exam, minutes: ITEM_MINUTES.exam, icon: ICON.exam, path: `${BASE}/exam` });
  return items;
}

/** The sidebar's rows: Start here, each chapter and the Course exam, each with its items. */
export function buildRows(order, items) {
  const rows = [{ id: 'start', title: 'Start here', items: items.filter((i) => i.group === 'start') }];
  for (const ch of order?.chapters || []) rows.push({ id: `ch:${ch.n}`, n: ch.n, title: ch.title, db: ch.db || [], items: items.filter((i) => i.group === `ch:${ch.n}`) });
  rows.push({ id: 'exam', title: 'Course exam', items: items.filter((i) => i.group === 'exam') });
  return rows;
}

/** The item an address opens: { key, q } (q: a coding question in the workspace), { lesson } (a lesson with no part
 *  named: its first item not done), { root: true } (the course's own address: the next item to do) or null. */
export function itemOfLocation(pathname, search = '', items = [], base = SQL_BASE, redirects = {}) {
  const BASE = base;
  const rest = String(pathname || '').replace(/\/+$/, '').slice(BASE.length).split('/').filter(Boolean);
  // a lesson id folded into another (order.json redirects, PLAN DSA-BEGINNER): its address opens the lesson it joined
  if (rest[0] && redirects[rest[0]]) rest[0] = redirects[rest[0]];
  const qs = new URLSearchParams(search || '');
  const byPath = (path) => items.find((i) => i.path === path)?.key || null;
  if (!rest.length) return { root: true };
  if (rest[0] === 'start' && rest[1]) return { key: byPath(`${BASE}/start/${rest[1]}`) };
  if (rest[0] === 'topic' && rest[1]) return { key: byPath(`${BASE}/topic/${rest[1]}`) };
  if (rest[0] === 'grand' && rest[1]) return { key: byPath(`${BASE}/grand/${rest[1]}`) };
  if (rest[0] === 'quiz' && rest[1]) return { key: byPath(`${BASE}/quiz/${rest[1]}`) };
  if (rest[0] === 'exam') return { key: 'exam' };
  const lesson = rest[0];
  const asked = qs.get('part');
  // the old lesson page opened a chapter's two parts on a lesson's address
  if (asked === 'grand' || asked === 'chquiz') {
    const it = items.find((i) => i.lessonId === lesson);
    return it ? { key: `${asked}:${it.chapter}` } : { key: null };
  }
  const part = PART_ALIAS[asked] || asked;
  if (!items.some((i) => i.lessonId === lesson)) return { key: null };
  if (part && LESSON_PARTS.includes(part)) return { key: `${lesson}:${part}`, q: qs.get('q') || null };
  return { lesson };
}

/** The item after / before `key` (null at the end / start). */
export function nextItem(items, key) {
  const i = items.findIndex((x) => x.key === key);
  return i < 0 ? null : items[i + 1] || null;
}
export function prevItem(items, key) {
  const i = items.findIndex((x) => x.key === key);
  return i <= 0 ? null : items[i - 1];
}

/** The workspace's Previous / Next ({ path, title } or null) on a coding question or the assignment: the question
 *  before / after in the list, else the course unit before / after (so the top always reads Previous / Next). */
export function questionNav(items, item, list, at) {
  const unit = (x) => (x ? { path: x.path, title: x.title } : null);
  const q = (x) => ({ path: questionPath(item, x), title: `${x.display} ${x.title}` });
  return {
    prev: at > 0 ? q(list[at - 1]) : unit(prevItem(items, item.key)),
    next: at >= 0 && at < list.length - 1 ? q(list[at + 1]) : unit(nextItem(items, item.key)),
  };
}

/** The first item not done (the course's own address opens it), or the first item. */
export const firstOpen = (items, isDone) => items.find((i) => i.kind !== 'exam' && !isDone(i)) || items[0] || null;

/** { done, total, minutes } of a list of items. */
export function countOf(list, isDone) {
  return { done: list.filter(isDone).length, total: list.length, minutes: list.reduce((n, i) => n + (i.minutes || 0), 0) };
}

/** "13 hrs 45 mins", "1 hr", "5 mins": a time, worded as the mock words it. */
export function timeText(minutes) {
  const m = Math.max(0, Math.round(minutes || 0));
  const h = Math.floor(m / 60);
  const r = m % 60;
  const hs = h ? `${h} hr${h > 1 ? 's' : ''}` : '';
  const ms = r || !h ? `${r} min${r === 1 ? '' : 's'}` : '';
  return [hs, ms].filter(Boolean).join(' ');
}

/** "5:12": a video's length (B5: the real one, never a guess). */
export const clockText = (s) => { const n = Math.max(0, Math.round(s || 0)); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };
/** The time shown on an item's row and title: a video's real length ("5:12"), nothing for a video whose length is not
 *  known (or that is not uploaded), else the item's minutes ("10 mins"). */
export const itemTime = (item) => (item.icon === 'video' ? (item.durationS ? clockText(item.durationS) : '') : timeText(item.minutes));

/** A coding question's number in its address: the number the student sees ("1.5.1"; the lesson's assignment,
 *  shown as "Assignment 1.5", is "1.5.a"). The stable internal id (sql-1-4-q5, which saved progress uses) stays out of
 *  the address; a question without a number keeps its id. */
export function questionSlug(question) {
  const shown = String(question?.display || '').trim();
  if (question?.kind === 'assignment') {
    const n = shown.match(/(\d+(?:\.\d+)+)/);
    return n ? `${n[1]}.a` : question.id;
  }
  return /^\d+(\.\d+)+$/.test(shown) ? shown : question?.id;
}
/** The question an address's q= names: by its number, or by its internal id (links made before numbers were used). */
export const questionOf = (list, q) => (q ? (list || []).find((x) => questionSlug(x) === q) || (list || []).find((x) => x.id === q) || null : null);
/** A coding question's workspace address (a question object; an id string still works for old callers). */
const baseOf = (item) => (item.path ? String(item.path).split('?')[0].replace(/\/[^/]+$/, '') : BASE);
export const questionPath = (item, question) => `${baseOf(item)}/${item.lessonId}?part=${item.part}&q=${encodeURIComponent(typeof question === 'string' ? question : questionSlug(question))}`;
