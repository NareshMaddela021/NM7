// Role programs (Learning > Programs, /me/role-programs): one program per role bundles every course it needs, in
// order (content/programs/programs.json; backend/app/roleprograms keeps a copy and the same rules in rules.py).
//   pathOf(program, progress, certs, built)  the student's path: each step's status (done | now | next | locked |
//                                            soon), its lessons done of total, and the overall numbers
//   useRolePrograms()   GET /api/me/role-programs on the live site (with the price, buyable, owned and the role
//                       certificate); the preview build works the same view out from this browser's lessons
//   statusText(step)    the pill: Completed / Continue · x of y / Opens after <course> / Locked / Coming soon
// Every course is free on its own: the order is guidance on the program page only; course pages are never locked.
import { useEffect, useState } from 'react';
import FILE from '../content/programs/programs.json';
import { LIVE, http } from '../services/http';
import { courseById, lessonPath, progressOf } from './lessons';
import { useLessons } from './lessons/store';

export const CAPSTONE = 'capstone';
export const PROGRAMS = FILE.programs;
export const programById = (id) => PROGRAMS.find((p) => p.id === id) || null;
export const BASE = '/me/role-programs';
export const programPath = (id) => `${BASE}/${id}`;

export const titleOf = (id, p) => (id === CAPSTONE ? `Final project: ${p.name} capstone` : FILE.courses[id]?.title || id);
export const aboutOf = (id) => (id === CAPSTONE ? FILE.capstone.about : FILE.courses[id]?.about || '');

/** The courses built in nm7 Courses (a placeholder or the capstone is Coming soon; a course listed while it is still
 *  being written stays a placeholder, and Coming soon, until it leaves the placeholders list). */
export const builtCourses = () => new Set(PROGRAMS.flatMap((p) => p.courses.map((s) => s.id)).filter((id) => id !== CAPSTONE && courseById(id) && !FILE.placeholders.includes(id)));

/** The path (backend app/roleprograms/rules.py path(), the same rules): finished anywhere counts everywhere; the first
 *  built required course not finished is Continue; an optional one opens once the required courses before it are
 *  finished and never blocks; the next built one Opens after the current; later ones are Locked; a course not built
 *  (and the capstone) is Coming soon whatever the order and never blocks. */
export function pathOf(p, progress = {}, certs = {}, built = builtCourses()) {
  const steps = p.courses.map((s) => {
    const id = s.id;
    const isBuilt = id !== CAPSTONE && built.has(id);
    const pr = isBuilt ? progress[id] || {} : {};
    const total = Number(pr.total) || 0;
    const finished = isBuilt && (!!pr.finished || !!certs[id]?.earned);
    return { id, title: titleOf(id, p), about: aboutOf(id), optional: !!s.optional, built: isBuilt, done: finished ? total : Number(pr.done) || 0, total, finished, status: finished ? 'done' : isBuilt ? '' : 'soon', after: null };
  });
  const open = steps.map((s, i) => (s.status === '' ? i : -1)).filter((i) => i >= 0);
  const cur = open.find((i) => !steps[i].optional);
  for (const i of open) {
    const st = steps[i];
    if (st.optional && (cur === undefined || cur > i)) st.status = 'now';
    else if (i === cur) st.status = 'now';
  }
  const nxt = cur === undefined ? undefined : open.find((i) => i > cur && steps[i].status === '');
  for (const i of open) {
    const st = steps[i];
    if (st.status) continue;
    if (i === nxt) { st.status = 'next'; st.after = steps[cur].title; } else st.status = 'locked';
  }
  const req = steps.filter((s) => s.built && !s.optional);
  const lessonsDone = req.reduce((a, s) => a + s.done, 0);
  const lessonsTotal = req.reduce((a, s) => a + s.total, 0);
  return {
    steps, lessonsDone, lessonsTotal, percent: lessonsTotal ? Math.round((lessonsDone * 100) / lessonsTotal) : 0,
    finished: steps.filter((s) => s.finished).length, courses: steps.length,
    lessons: steps.filter((s) => s.built).reduce((a, s) => a + s.total, 0), started: steps.some((s) => s.done > 0),
  };
}

/** The pill's words for a step. */
export function statusText(s) {
  if (s.status === 'done') return 'Completed';
  if (s.status === 'now') return `Continue · ${s.done} of ${s.total}`;
  if (s.status === 'next') return `Opens after ${s.after}`;
  if (s.status === 'soon') return 'Coming soon';
  return 'Locked';
}

/** Where "Try lesson 1 free" goes: the first live lesson of the program's first built course. */
export function firstLessonPath(courseId) {
  const c = courseId && courseById(courseId);
  const l = c?.lessons.find((x) => x.live);
  return l ? lessonPath(c.id, l.id) : null;
}

/** The first built course of a program. */
export const firstCourseOf = (p, built = builtCourses()) => p.courses.find((s) => built.has(s.id))?.id || null;

/** The preview build's view (no API): the same shape as GET /api/me/role-programs, from this browser's lessons; no
 *  price (Price coming soon), nothing owned, no certificate. */
export function localView(done = {}) {
  const built = builtCourses();
  const progress = Object.fromEntries([...built].map((id) => {
    const pr = progressOf(courseById(id).lessons, done);
    return [id, { ...pr, finished: pr.total > 0 && pr.done === pr.total }];
  }));
  return {
    paymentsOn: false,
    programs: PROGRAMS.map((p) => {
      const path = pathOf(p, progress, {}, built);
      const req = p.courses.filter((s) => !s.optional && built.has(s.id));
      return {
        id: p.id, name: p.name, line: p.line, does: p.does, skills: p.skills, pay: p.pay, price: null, buyable: false, owned: false,
        firstCourse: firstCourseOf(p, built), ...path,
        certificate: { earned: false, title: `${p.name} certificate`, passMark: 85, coursesWithCertificate: 0, coursesNeeded: req.length, capstone: false },
      };
    }),
  };
}

/** { loading, error, data: { programs, paymentsOn }, reload }. */
export function useRolePrograms() {
  const lessons = useLessons();
  const [st, setSt] = useState({ loading: LIVE, error: '', data: null });
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    http('/api/me/role-programs').then((data) => on && setSt({ loading: false, error: '', data }), (e) => on && setSt({ loading: false, error: e.message || 'Could not load the programs.', data: null }));
    return () => { on = false; };
  }, [n]);
  const reload = () => setN((x) => x + 1);
  if (!LIVE) return { loading: lessons.loading, error: '', data: lessons.loading ? null : localView(lessons.done), reload: lessons.reload };
  return { ...st, reload };
}
