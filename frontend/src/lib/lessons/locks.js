// nm7 Courses for colleges (PR L4): week-by-week chapter unlock, the student's side. A college that gives a course
// with "Open chapters week by week" makes its chapters open on set days for the students of that assignment only
// (GET /api/me/course-assignments `locks`: { course: { chapter: 'YYYY-MM-DD' } }, only chapters not open yet; backend
// app/college/course_assign.py). A locked chapter shows "Chapter N opens on <date>". A lock never takes progress
// away: a lesson already finished stays open (and counted). Nothing is locked in the preview build or when the
// request fails, so nobody is ever stuck by an error. Read once per page load.
import { useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';

/** The day a lesson's chapter opens, or '' when it may be opened (no lock, an open chapter, or already done). */
export function lockedOn(locks, course, chapter, lessonId, done = {}) {
  if (lessonId && done[lessonId]) return '';
  return (locks?.[course] || {})[String(chapter)] || '';
}

/** "Chapter N opens on 4 Jan" (the same words as cc.locked in pages/org/collegeCourseStrings, kept here so the
 * course page does not load the college's words). */
export const opensText = (n, day) => `Chapter ${n} opens on ${new Date(`${day}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}`;

/** The day a chapter opens ('' when open). */
export const chapterOpensOn = (locks, course, chapter) => (locks?.[course] || {})[String(chapter)] || '';

let mine = null;
/** GET /api/me/course-assignments once per page load ({ courses, locks }); never fails (empty on an error). */
export function loadMyCourses() {
  if (!LIVE) return Promise.resolve({ courses: [], locks: {} });
  if (!mine) mine = http('/api/me/course-assignments').then((r) => ({ courses: r?.courses || [], locks: r?.locks || {} }), () => { mine = null; return { courses: [], locks: {} }; });
  return mine;
}
/** For tests: forget what was read. */
export function resetMyCourses() { mine = null; known = LIVE ? null : {}; }

let known = LIVE ? null : {};
/** My locks: { course: { chapter: day } }, or null while they are read (the preview build: {} at once). */
export function useCourseLocks() {
  const [locks, setLocks] = useState(known);
  useEffect(() => {
    if (locks) return undefined;
    let live = true;
    loadMyCourses().then((r) => { known = r.locks || {}; if (live) setLocks(known); });
    return () => { live = false; };
  }, [locks]);
  return locks;
}
