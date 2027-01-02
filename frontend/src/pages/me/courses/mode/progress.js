// SQL course mode (PR CM1): which items are done, from what the course already records (the rules are unchanged: a
// lesson completes when every step it has is done, lib/lessons/steps.js, and its 5 points are given once):
//   a lesson's items     the lesson's saved steps (GET /api/me/lessons steps): Video = understand or watch, Cheat
//                        sheet, MCQ practice = quiz, Coding practice = practise, Assignment; a complete lesson has
//                        every item done. Coding practice and Assignment also count once every course coding question
//                        of that kind is solved here (CM4's set, kept in this browser: localStore.js)
//   Introduction         the chapter's topic intro read (the Topic step of its first lesson), or read here
//   Grand assignment     passed (GET /api/me/grand-assignments)
//   Chapter quiz         passed (GET /api/me/lessons quizzes)
//   Course exam          passed; locked until every chapter is complete (GET /api/me/course-exams, PR #593). Without
//                        the server (the preview build) the lock is worked out here from the chapters' items.
//   Start here           read or passed here (localStore.js)
// Plan SQL-COURSE-FIX (A1): a lesson part is Done only from its own real completion, never from the lesson being
// complete (a lesson finished on an older rule keeps its points, exam lock and certificate, but its parts show what was
// really done). The server works the steps out from the real records (backend steps.py real_steps): MCQ practice at
// full marks, Coding practice with every course practice question solved, the Assignment with its course question
// passed, the Video of an uploaded video completed with 90% really watched (POST .../steps/watch {watchedS, durationS,
// complete}; the state's watch {pct, done}). A lesson with no uploaded video yet:
// its Video item is the lesson's points and playground, done once marked read (understand). The course coding
// questions kept in this browser count only in the preview build (no server).
// useLessonRecord records a lesson's steps (saveStep) and completes the lesson once all of them are done.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useLessons, finishLesson } from '../../../../lib/lessons/store';
import { loadVideoMap, videoOf, withVideo } from '../../../../lib/lessons/videos';
import { loadLessonState, saveStep } from '../../../../lib/lessons/stepStore';
import { applicableSteps, lessonComplete } from '../../../../lib/lessons/steps';
import { loadLesson } from '../../../../lib/lessons/load';
import { loadExtras } from '../../../../lib/lessons/extras';
import { loadLessonIntros } from '../../../../lib/lessons/extras/intros';
import { withOverrides } from '../../../../lib/lessons';
import { localCourse, storeOf } from './localStore';
import { questionState } from './questionStore';
import { COURSE_ID } from './sources';
import { LIVE } from '../../../../services/http';

// PLAN DSA-BEGINNER: the course mode serves SQL and DSA; each loader and cache is per course (courseId, 'sql' when
// left out). DSA also reads its Start here quick check (GET /api/me/dsacourse/start): passed, chapter 1 counts as done
// (skipped by the check: app/lessons/finished.py decides the same on the server), and it can still be opened.
const grandCache = new Map();
const examCache = new Map();
const startCache = new Map();
function loadGrands(courseId = COURSE_ID) {
  if (!grandCache.has(courseId)) grandCache.set(courseId, import('../../../../lib/lessons/exam').then((m) => m.loadGrandList(courseId)).then((r) => r?.chapters || {}, () => { grandCache.delete(courseId); return {}; }));
  return grandCache.get(courseId);
}
function loadExamSummary(courseId = COURSE_ID) {
  if (!examCache.has(courseId)) examCache.set(courseId, import('../../../../lib/lessons/exam').then((m) => m.loadExams()).then((r) => r?.exams?.[courseId] || null, () => { examCache.delete(courseId); return null; }));
  return examCache.get(courseId);
}
function loadSkip(courseId) {
  if (!CODE.includes(courseId) || !SKIPS[courseId]) return Promise.resolve(false); // a course with no quick check skips nothing
  if (!startCache.has(courseId)) startCache.set(courseId, import('../../../../lib/dsacourse/kits').then((m) => m.kitOf(courseId).api.loadStart()).then((r) => !!r?.check?.passed, () => { startCache.delete(courseId); return false; }));
  return startCache.get(courseId);
}
/** DSA: the chapter the quick check skips. */
export const SKIPPED_CHAPTER = 1;
/** PLAN PY: the code courses (a Start here quick check, a course file per lesson): the chapter each check skips and
 *  the check's id (lib/dsacourse/kits.js says the same; this file stays free of the course files). */
const CODE = ['dsa', 'py', 'js', 'pe', 'ge', 'ag', 'pm', 'da', 'st', 'pb', 'excel', 'aptitude', 'ml', 'dl', 'nl', 'mlops'];
const SKIPS = { dsa: { chapter: 1, check: 'dsa-start-check' }, py: { chapter: 0, check: 'py-start-check' }, js: { chapter: 0, check: 'js-start-check' } }; // (Prompt engineering, GenAI engineering, Agentic AI, AI product management, Data analysis: no quick check, nothing skipped)
/** PR EXCEL-L, PR APT-L: the courses moved into course mode whose lessons finished before keep every part done (the
 *  Excel course: a lesson completed on the old lesson page, its lesson_progress record, shows all its parts done, also
 *  when the lesson has gained parts since, like 6.4; the Aptitude course: a lesson of Aptitude, visually completed on the
 *  old lesson page shows all its parts done in its new place, also the parts it gained, like the Cheat sheet). The SQL
 *  course is not one of them (A1: its parts show what was done). */
const KEEP_DONE = ['excel', 'aptitude'];
/** For tests: forget what was loaded. */
export const _resetProgress = () => { grandCache.clear(); examCache.clear(); startCache.clear(); questionKinds.clear(); };

/** Which course coding questions each lesson has, once loaded ({ practice: [ids], assignment: [ids] }). */
const questionKinds = new Map();
export const rememberQuestions = (lessonId, list) => {
  const kinds = { practice: [], assignment: [] };
  for (const q of list || []) (q.kind === 'assignment' ? kinds.assignment : kinds.practice).push(q.id);
  questionKinds.set(lessonId, kinds);
};
const allSolved = (ids, local) => ids.length > 0 && ids.every((id) => questionState(local, id).solved);

/** The course's progress: { loading, isDone(item), exam, reload, markLocal(lessonId, step), grandPassed(n) }. */
export function useCourseProgress(items, courseId = COURSE_ID) {
  const lessons = useLessons();
  const local = storeOf(courseId).useLocalCourse();
  const [skipServer, setSkip] = useState(false); // DSA: the quick check passed on the account
  const [grands, setGrands] = useState({});
  const [exam, setExam] = useState(null);
  const [extra, setExtra] = useState({}); // steps recorded on this visit: { lessonId: [steps] }, { grand: { n: true } }
  const [tick, setTick] = useState(0);
  const [videos, setVideos] = useState({}); // { lessonId: url } of the lessons with an uploaded video
  useEffect(() => {
    let on = true;
    loadVideoMap(courseId).then((v) => on && setVideos(v || {}));
    loadGrands(courseId).then((g) => on && setGrands(g));
    loadExamSummary(courseId).then((x) => on && setExam(x));
    loadSkip(courseId).then((x) => on && setSkip(!!x));
    return () => { on = false; };
  }, [courseId]);
  const { reload } = lessons;
  const reloadAll = useCallback(() => {
    reload?.();
    grandCache.delete(courseId); examCache.delete(courseId); startCache.delete(courseId);
    loadGrands(courseId).then(setGrands);
    loadExamSummary(courseId).then(setExam);
    loadSkip(courseId).then((x) => setSkip(!!x));
  }, [reload, courseId]);
  // DSA: the quick check passed (on the account, or here in the preview build) skips chapter 1
  const skips = SKIPS[courseId];
  const skip = !!skips && (skipServer || (!LIVE && (local.quiz[skips.check] || []).some((a) => a.passed === true)));
  const markLocal = useCallback((lessonId, step) => setExtra((e) => (e[lessonId]?.includes(step) ? e : { ...e, [lessonId]: [...(e[lessonId] || []), step] })), []);
  const markGrand = useCallback((n) => setExtra((e) => ({ ...e, grand: { ...(e.grand || {}), [n]: true } })), []);
  const isDone = useCallback((item) => {
    const steps = (id) => [...(lessons.steps?.[id] || []), ...(extra[id] || [])];
    if (skip && item.chapter === skips.chapter && item.kind !== 'start') return true;
    switch (item.kind) {
      case 'start': return !!local.start[item.startId] || (skip && item.part === 'quiz');
      case 'topic': return !!local.intro[item.chapter] || (!!item.firstLesson && steps(item.firstLesson).includes('topic'));
      case 'lesson': {
        if (KEEP_DONE.includes(courseId) && lessons.done?.[item.lessonId]) return true;
        const s = steps(item.lessonId);
        if (item.part === 'watch') return s.includes(videoOf(videos, item.lessonId) ? 'watch' : 'understand');
        const kinds = !LIVE && questionKinds.get(item.lessonId); // the preview build: no server marks them
        if (item.part === 'practise') return s.includes('practise') || (!!kinds && allSolved(kinds.practice, local));
        if (item.part === 'assignment') return s.includes('assignment') || (!!kinds && allSolved(kinds.assignment, local));
        return s.includes(item.part);
      }
      case 'grand': return !!grands[item.chapterId]?.passed || !!extra.grand?.[item.chapter];
      case 'chquiz': return !!item.quizId && !!lessons.quizzes?.[item.quizId]?.passed;
      case 'exam': return !!exam?.passed;
      default: return false;
    }
  }, [lessons.steps, lessons.quizzes, lessons.done, courseId, local, extra, grands, exam, videos, skip, tick]); // eslint-disable-line react-hooks/exhaustive-deps
  // the exam row: the server's lock (PR #593), or worked out from the chapters' items without one
  const chapters = useMemo(() => [...new Set(items.filter((i) => Number.isInteger(i.chapter)).map((i) => i.chapter))], [items]); // (PLAN PY: chapter 0 too)
  const examView = useMemo(() => {
    const complete = chapters.filter((n) => items.filter((i) => i.chapter === n).every(isDone)).length;
    if (exam && typeof exam === 'object') {
      return { ...exam, locked: exam.locked === true, chapters_done: Number.isFinite(exam.chapters_done) ? exam.chapters_done : complete, chapters_total: Number.isFinite(exam.chapters_total) ? exam.chapters_total : chapters.length };
    }
    return { locked: complete < chapters.length, chapters_done: complete, chapters_total: chapters.length, passed: false, local: true };
  }, [exam, chapters, items, isDone]);
  return {
    loading: !!lessons.loading, isDone, exam: examView, reload: reloadAll, markLocal, markGrand, skip, setSkip,
    lessonsDone: lessons.done || {}, refresh: () => setTick((n) => n + 1),
  };
}

/* ---------- one lesson's data and its steps ---------- */

const lessonCache = new Map();
/** A lesson's file (with Admin's uploaded video) and extras (with its intros), cached for the visit: { lesson, extras } (lesson null: not there). */
/** DSA (PLAN DSA-BEGINNER): a lesson's course file (intro card and problems, lib/dsacourse/load.js) is its intro. */
const courseFile = (courseId, lessonId) => (CODE.includes(courseId) ? import('../../../../lib/dsacourse/kits').then((m) => m.kitOf(courseId).load.loadCourseFile(lessonId)).catch(() => null) : Promise.resolve(null));
export function loadLessonData(lessonId, courseId = COURSE_ID) {
  const k = `${courseId}:${lessonId}`;
  if (!lessonCache.has(k)) {
    lessonCache.set(k, Promise.all([
      loadLesson(courseId, lessonId).then(withOverrides, () => null),
      loadExtras(courseId, lessonId).catch(() => null),
      loadLessonIntros(courseId, lessonId).catch(() => ({})),
      loadVideoMap(courseId), // AV: the lesson's video uploaded from Admin (replaces "Video coming soon")
      courseFile(courseId, lessonId),
    ]).then(([lesson, x, ix, vids, file]) => ({
      lesson: withVideo(lesson, vids) || null,
      extras: { ...(x || {}), lessonIntro: ix?.lessonIntro || file?.intro || null, topicIntro: ix?.topicIntro || null },
      ...(file ? { course: file } : {}),
    }), () => ({ lesson: null, extras: {} })));
  }
  return lessonCache.get(k);
}
export const _resetLessonData = () => lessonCache.clear();

/** One lesson on screen: { data: { lesson, extras } | undefined, state: { steps, quiz, assignment, note, watch },
 *  record(step, body, mark), markRead(steps), setNote, watchLive, setWatchLive }. Recording a step saves it for the
 *  account (lib/lessons/stepStore); once every
 *  step the lesson has is done, the lesson completes (POST /done, 5 points once), as on the lesson page. */
export function useLessonRecord(lessonId, progress, courseId = COURSE_ID) {
  const [data, setData] = useState(undefined);
  const [state, setState] = useState({ loading: true, steps: [], quiz: null, assignment: null, note: null, watch: null });
  const finishing = useRef(false);
  // the Video on screen: how much of it was really watched (VideoScreen's tracker; Mark as complete waits for 90 per
  // cent): { key, has, watchedS, durationS, pct, complete() } | null
  const [watchLive, setWatchLive] = useState(null);
  useEffect(() => {
    let on = true;
    setData(undefined);
    setState({ loading: true, steps: [], quiz: null, assignment: null, note: null, watch: null });
    finishing.current = false;
    if (!lessonId) return undefined;
    loadLessonData(lessonId, courseId).then((d) => on && setData(d));
    loadLessonState(lessonId).then((r) => on && setState({ loading: false, steps: r?.steps || [], quiz: r?.quiz || null, assignment: r?.assignment || null, note: r?.note || null, watch: r?.watch || null }), () => on && setState((s) => ({ ...s, loading: false })));
    return () => { on = false; };
  }, [lessonId, courseId]);
  const maybeFinish = useCallback(async (steps) => {
    if (!data?.lesson || finishing.current || progress?.lessonsDone?.[lessonId]) return;
    const applicable = applicableSteps(data.lesson, data.extras);
    const done = Object.fromEntries(steps.map((k) => [k, true]));
    if (!lessonComplete(applicable, done)) return;
    finishing.current = true;
    try { await finishLesson(lessonId, 0); } catch { finishing.current = false; }
    progress?.reload?.();
  }, [data, lessonId, progress]);
  const record = useCallback(async (step, body = {}, mark = null) => {
    try {
      const r = await saveStep(lessonId, step, body, mark);
      if (r?.steps) {
        setState((s) => ({ ...s, steps: r.steps, quiz: r.quiz ?? s.quiz, assignment: r.assignment ?? s.assignment, watch: r.watch ?? s.watch }));
        if (r.steps.includes(step)) progress?.markLocal?.(lessonId, step);
        maybeFinish(r.steps);
      }
      return r;
    } catch (e) {
      return { error: e?.code || 'failed', message: e?.message || '' };
    }
  }, [lessonId, progress, maybeFinish]);
  /** Mark as complete on the Video: the reading and watching steps the lesson has (the course mode shows the lesson's
   *  intro and step-through as its Video until real videos come). */
  const markRead = useCallback(async (steps) => {
    if (!data?.lesson) return;
    const applicable = applicableSteps(data.lesson, data.extras);
    for (const k of steps.filter((s) => applicable.includes(s) && !state.steps.includes(s))) await record(k);
  }, [data, state.steps, record]);
  const setNote = (note) => setState((s) => ({ ...s, note }));
  return { data, state, record, markRead, setNote, watchLive, setWatchLive };
}

/** Is the lesson's course coding set known here (for the tests and the coding screen). */
export const knownQuestions = (lessonId) => questionKinds.get(lessonId) || null;
export { localCourse };
