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
import { localCourse, useLocalCourse } from './localStore';
import { questionState } from './questionStore';
import { COURSE_ID } from './sources';
import { LIVE } from '../../../../services/http';

const grandCache = { p: null };
const examCache = { p: null };
function loadGrands() {
  if (!grandCache.p) grandCache.p = import('../../../../lib/lessons/exam').then((m) => m.loadGrandList(COURSE_ID)).then((r) => r?.chapters || {}, () => { grandCache.p = null; return {}; });
  return grandCache.p;
}
function loadExamSummary() {
  if (!examCache.p) examCache.p = import('../../../../lib/lessons/exam').then((m) => m.loadExams()).then((r) => r?.exams?.[COURSE_ID] || null, () => { examCache.p = null; return null; });
  return examCache.p;
}
/** For tests: forget what was loaded. */
export const _resetProgress = () => { grandCache.p = null; examCache.p = null; questionKinds.clear(); };

/** Which course coding questions each lesson has, once loaded ({ practice: [ids], assignment: [ids] }). */
const questionKinds = new Map();
export const rememberQuestions = (lessonId, list) => {
  const kinds = { practice: [], assignment: [] };
  for (const q of list || []) (q.kind === 'assignment' ? kinds.assignment : kinds.practice).push(q.id);
  questionKinds.set(lessonId, kinds);
};
const allSolved = (ids, local) => ids.length > 0 && ids.every((id) => questionState(local, id).solved);

/** The course's progress: { loading, isDone(item), exam, reload, markLocal(lessonId, step), grandPassed(n) }. */
export function useCourseProgress(items) {
  const lessons = useLessons();
  const local = useLocalCourse();
  const [grands, setGrands] = useState({});
  const [exam, setExam] = useState(null);
  const [extra, setExtra] = useState({}); // steps recorded on this visit: { lessonId: [steps] }, { grand: { n: true } }
  const [tick, setTick] = useState(0);
  const [videos, setVideos] = useState({}); // { lessonId: url } of the lessons with an uploaded video
  useEffect(() => {
    let on = true;
    loadVideoMap(COURSE_ID).then((v) => on && setVideos(v || {}));
    loadGrands().then((g) => on && setGrands(g));
    loadExamSummary().then((x) => on && setExam(x));
    return () => { on = false; };
  }, []);
  const { reload } = lessons;
  const reloadAll = useCallback(() => {
    reload?.();
    grandCache.p = null; examCache.p = null;
    loadGrands().then(setGrands);
    loadExamSummary().then(setExam);
  }, [reload]);
  const markLocal = useCallback((lessonId, step) => setExtra((e) => (e[lessonId]?.includes(step) ? e : { ...e, [lessonId]: [...(e[lessonId] || []), step] })), []);
  const markGrand = useCallback((n) => setExtra((e) => ({ ...e, grand: { ...(e.grand || {}), [n]: true } })), []);
  const isDone = useCallback((item) => {
    const steps = (id) => [...(lessons.steps?.[id] || []), ...(extra[id] || [])];
    switch (item.kind) {
      case 'start': return !!local.start[item.startId];
      case 'topic': return !!local.intro[item.chapter] || (!!item.firstLesson && steps(item.firstLesson).includes('topic'));
      case 'lesson': {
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
  }, [lessons.steps, lessons.quizzes, local, extra, grands, exam, videos, tick]); // eslint-disable-line react-hooks/exhaustive-deps
  // the exam row: the server's lock (PR #593), or worked out from the chapters' items without one
  const chapters = useMemo(() => [...new Set(items.filter((i) => i.chapter).map((i) => i.chapter))], [items]);
  const examView = useMemo(() => {
    const complete = chapters.filter((n) => items.filter((i) => i.chapter === n).every(isDone)).length;
    if (exam && typeof exam === 'object') {
      return { ...exam, locked: exam.locked === true, chapters_done: Number.isFinite(exam.chapters_done) ? exam.chapters_done : complete, chapters_total: Number.isFinite(exam.chapters_total) ? exam.chapters_total : chapters.length };
    }
    return { locked: complete < chapters.length, chapters_done: complete, chapters_total: chapters.length, passed: false, local: true };
  }, [exam, chapters, items, isDone]);
  return {
    loading: !!lessons.loading, isDone, exam: examView, reload: reloadAll, markLocal, markGrand,
    lessonsDone: lessons.done || {}, refresh: () => setTick((n) => n + 1),
  };
}

/* ---------- one lesson's data and its steps ---------- */

const lessonCache = new Map();
/** A lesson's file (with Admin's uploaded video) and extras (with its intros), cached for the visit: { lesson, extras } (lesson null: not there). */
export function loadLessonData(lessonId) {
  if (!lessonCache.has(lessonId)) {
    lessonCache.set(lessonId, Promise.all([
      loadLesson(COURSE_ID, lessonId).then(withOverrides, () => null),
      loadExtras(COURSE_ID, lessonId).catch(() => null),
      loadLessonIntros(COURSE_ID, lessonId).catch(() => ({})),
      loadVideoMap(COURSE_ID), // AV: the lesson's video uploaded from Admin (replaces "Video coming soon")
    ]).then(([lesson, x, ix, vids]) => ({ lesson: withVideo(lesson, vids) || null, extras: { ...(x || {}), lessonIntro: ix?.lessonIntro || null, topicIntro: ix?.topicIntro || null } }), () => ({ lesson: null, extras: {} })));
  }
  return lessonCache.get(lessonId);
}
export const _resetLessonData = () => lessonCache.clear();

/** One lesson on screen: { data: { lesson, extras } | undefined, state: { steps, quiz, assignment, note, watch },
 *  record(step, body, mark), markRead(steps), setNote, watchLive, setWatchLive }. Recording a step saves it for the
 *  account (lib/lessons/stepStore); once every
 *  step the lesson has is done, the lesson completes (POST /done, 5 points once), as on the lesson page. */
export function useLessonRecord(lessonId, progress) {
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
    loadLessonData(lessonId).then((d) => on && setData(d));
    loadLessonState(lessonId).then((r) => on && setState({ loading: false, steps: r?.steps || [], quiz: r?.quiz || null, assignment: r?.assignment || null, note: r?.note || null, watch: r?.watch || null }), () => on && setState((s) => ({ ...s, loading: false })));
    return () => { on = false; };
  }, [lessonId]);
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
