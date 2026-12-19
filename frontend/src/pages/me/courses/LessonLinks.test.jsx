// @vitest-environment happy-dom
// nm7 Courses K3: the lesson links other pages show. SQL topic page: See how it works. SQL problem page: Review.
// Daily practice: Today's lesson. Home: Continue your course. Learning paths: course tasks. Mock report and SQL
// Challenge: Watch links. A lesson that isn't live is never linked. DSA, visually (D3): the Coding practice topic page,
// the coding problem page (Review, suggested after 2 wrong Submits), contest solutions, Today's lesson, Continue your
// course and a DSA step's course tasks. Fake data only.
import { afterEach, describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { ContinueCourseView, CourseTasks, HOW_MAX, HomeCourse, HomeCourseView, HowItWorks, LessonChips, ReviewLesson, TodayLesson, TopicLessons, byChapter } from './LessonLinks';
import { DailyView } from '../practice/DailyHome';
import { courseById, lessonInfo, setOverrides } from '../../../lib/lessons';
import { lessonsForSql, liveLessons, mcqLesson, topicLessons } from '../../../lib/lessons/links';
import { problemById } from '../../../lib/coding';
import Question from '../practice/problem/Question';
import { Solutions } from '../practice/ContestProblem';

afterEach(() => setOverrides(null));
const draw = (el) => { const host = document.createElement('div'); host.innerHTML = renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>); return host; };
const $ = (host, id) => host.querySelector(`[data-testid="${id}"]`);
const L33 = () => liveLessons(['sql-3-3'])[0];

describe('See how it works (SQL topic page)', () => {
  it('links the live lessons of the topic and counts the ones still to come', () => {
    const host = draw(<TopicLessons topic="joins" />);
    expect($(host, 'cx-topic-lessons').textContent).toContain('See how it works');
    const a = $(host, 'cx-topic-lesson-sql-3-3');
    expect(a.getAttribute('href')).toBe('/me/courses/sql/sql-3-3');
    expect(a.querySelector('.cx-how-num').textContent).toBe('3.3');
    expect(a.querySelector('.cx-how-title').textContent).toBe('LEFT JOIN');
    expect(a.querySelector('.cx-how-min').textContent).toBe('5 min');
    const all = topicLessons('joins');
    const links = host.querySelectorAll('a');
    expect(links.length).toBe(Math.min(HOW_MAX, all.filter((l) => l.live).length));
    const live = all.filter((l) => l.live).length;
    if (live > HOW_MAX) expect($(host, 'cx-topic-all').textContent).toBe(`Show all ${live} lessons`);
    const soon = all.length - live;
    if (soon) expect($(host, 'cx-topic-soon').textContent).toContain(`${soon} more`);
  });
  it('shows nothing for a topic with no live lesson', () => {
    setOverrides({ hidden: topicLessons('joins').map((l) => l.id) });
    expect(draw(<TopicLessons topic="joins" />).innerHTML).toBe('');
  });
});

describe('Review a lesson (SQL problem page)', () => {
  it('a plain link, or a suggestion after 2 wrong Submits', () => {
    expect(draw(<ReviewLesson lesson={L33()} />).textContent).toBe('Review: LEFT JOIN');
    const host = draw(<ReviewLesson lesson={L33()} nudge />);
    expect($(host, 'sq-review-nudge').textContent).toContain('Stuck?');
    expect($(host, 'sq-review-link').getAttribute('href')).toBe('/me/courses/sql/sql-3-3');
    expect(draw(<ReviewLesson lesson={null} nudge />).innerHTML).toBe('');
  });
});

describe("Today's lesson (Daily practice)", () => {
  const DAY = { day: '2026-12-09', items: [], done: 0, total: 5, streak: { current: 0, best: 0, freezeUsedThisWeek: false }, calendar: [] };
  it('shows the lesson the server picked when it is live, under the set', () => {
    const host = draw(<DailyView d={{ ...DAY, lesson: { course: 'sql', id: 'sql-3-3', done: false } }} />);
    expect($(host, 'dp-lesson').textContent).toContain('LEFT JOIN');
    expect($(host, 'dp-lesson-go').getAttribute('href')).toBe('/me/courses/sql/sql-3-3');
    const done = draw(<TodayLesson lesson={{ course: 'sql', id: 'sql-3-3', done: true }} />);
    expect($(done, 'dp-lesson-done').textContent).toBe('Done today');
    expect($(done, 'dp-lesson-go')).toBeNull();
  });
  it('shows nothing when not in a course or the lesson is not live here', () => {
    expect($(draw(<DailyView d={{ ...DAY, lesson: null }} />), 'dp-lesson')).toBeNull();
    expect(draw(<TodayLesson lesson={{ course: 'sql', id: 'sql-99-1', done: false }} />).innerHTML).toBe('');
    setOverrides({ hidden: ['sql-3-3'] });
    expect(draw(<TodayLesson lesson={{ course: 'sql', id: 'sql-3-3', done: false }} />).innerHTML).toBe('');
  });
});

describe('Continue your course (Home)', () => {
  it('only once a lesson is done, with the next live lesson', () => {
    expect(draw(<ContinueCourseView done={{}} />).innerHTML).toBe('');
    const host = draw(<ContinueCourseView done={{ 'sql-1-1': 1 }} />);
    expect($(host, 'home-course').textContent).toContain('SQL, step by step: 1 of 64 lessons done.');
    const to = $(host, 'home-course-go').getAttribute('href');
    expect(lessonInfo('sql', to.split('/').pop()).live).toBe(true);
  });
});

describe('Home course card: Start, then Continue, then nothing (PR H)', () => {
  const live = () => courseById('sql').lessons.filter((l) => l.live);
  it('0 lessons done: Start the SQL course with Lesson 1, its minutes and a Start button to it', () => {
    const host = draw(<HomeCourseView done={{}} />);
    const card = $(host, 'home-course-start');
    expect(card.textContent).toContain('Start the SQL course');
    expect(card.textContent).toContain('Lesson 1: How websites and apps talk to a database, 5 min');
    expect($(host, 'home-course-start-go').getAttribute('href')).toBe(`/me/courses/sql/${live()[0].id}`);
    expect($(host, 'home-course-start-go').textContent).toBe('Start');
    expect($(host, 'home-course')).toBeNull();
  });
  it('some done: the Continue your course card, unchanged, and no Start card', () => {
    const host = draw(<HomeCourseView done={{ 'sql-1-1': 1 }} />);
    expect($(host, 'home-course').textContent).toContain('Continue your course');
    expect($(host, 'home-course-start')).toBeNull();
  });
  it('every live lesson done: no card at all', () => {
    const done = Object.fromEntries(live().map((l) => [l.id, 1]));
    expect(draw(<HomeCourseView done={done} />).innerHTML).toBe('');
  });
  it('a hidden first lesson: Start points at the first lesson still live', () => {
    setOverrides({ hidden: [live()[0].id] });
    const first = live()[0];
    const host = draw(<HomeCourseView done={{}} />);
    expect($(host, 'home-course-start-go').getAttribute('href')).toBe(`/me/courses/sql/${first.id}`);
    expect($(host, 'home-course-start').textContent).toContain(first.title);
  });
});

describe('Course tasks (Learning paths)', () => {
  it('an SQL step gets Finish SQL course chapters 1 to 3; other steps get nothing', () => {
    const host = draw(<CourseTasks step={{ id: 's2', title: 'SQL for analytics' }} />);
    expect($(host, 'lp-course-task-sql-ch1-3').textContent).toContain('Finish SQL course chapters 1 to 3');
    for (const a of host.querySelectorAll('a')) expect(a.getAttribute('href').startsWith('/me/courses/sql')).toBe(true);
    expect(draw(<CourseTasks step={{ id: 's3', title: 'Data visualization (Power BI or Tableau)' }} />).innerHTML).toBe('');
  });
  it('the Data Analyst path\'s Excel step gets the Excel course tasks (E3)', () => {
    const host = draw(<CourseTasks step={{ id: 's1', title: 'Excel & data fundamentals' }} />);
    expect($(host, 'lp-course-task-excel-ch9-11').textContent).toContain('Finish Excel course chapters 9 to 11');
    for (const a of host.querySelectorAll('a')) expect(a.getAttribute('href').startsWith('/me/courses/excel')).toBe(true);
  });
});

describe('Excel connections (E3)', () => {
  it('Home: Continue picks the course of the latest lesson done', () => {
    const host = draw(<HomeCourseView done={{ 'sql-1-1': 100, 'excel-9-1': 200 }} />);
    expect($(host, 'home-course').textContent).toContain('Excel for data analysts');
    expect($(host, 'home-course-go').getAttribute('href')).toMatch(/^\/me\/courses\/excel\/excel-/);
    expect($(draw(<HomeCourseView done={{ 'sql-1-1': 300, 'excel-9-1': 200 }} />), 'home-course').textContent).toContain('SQL, step by step');
  });
  it('Daily practice and the MS Office MCQs link a live Excel lesson only', () => {
    expect($(draw(<TodayLesson lesson={{ id: 'excel-9-4', done: false }} />), 'dp-lesson-go').getAttribute('href')).toBe('/me/courses/excel/excel-9-4');
    const host = draw(<ReviewLesson lesson={mcqLesson('apt-ms-office-h13')} testid="ap-review-link" />);
    expect($(host, 'ap-review-link').getAttribute('href')).toBe('/me/courses/excel/excel-9-4');
    expect($(host, 'ap-review-link').textContent).toBe('Review: Percent of total');
    expect(mcqLesson('apt-ms-office-e1')).toBeNull(); // a Word question has no Excel lesson
    setOverrides({ hidden: ['excel-9-4'] });
    expect(mcqLesson('apt-ms-office-h13')).toBeNull();
  });
});

describe('Watch links (mock report, SQL Challenge)', () => {
  it('links the live lessons a reference query uses', () => {
    const lessons = lessonsForSql('SELECT c.name FROM customers c LEFT JOIN orders o ON o.cid = c.id WHERE o.id IS NULL');
    const host = draw(<LessonChips lessons={lessons} testid="cq-lessons" />);
    expect($(host, 'cq-lessons-sql-3-3').textContent).toBe('Watch: LEFT JOIN');
    expect(draw(<LessonChips lessons={[]} testid="x" />).innerHTML).toBe('');
  });
});

describe('DSA, visually: the same links on Coding practice, contests, Daily practice, Home and Learning paths', () => {
  it('a Coding practice topic shows See how it works with its live DSA lessons', () => {
    const host = draw(<TopicLessons topic="graphs-bfs-dfs" course="dsa" />);
    expect($(host, 'cx-topic-lesson-dsa-13-2').getAttribute('href')).toBe('/me/courses/dsa/dsa-13-2');
    expect($(host, 'cx-topic-lesson-dsa-13-2').querySelector('.cx-how-num').textContent).toBe('16.2'); // PLAN DSA-BEGINNER: BFS is 16.2
    expect($(host, 'cx-topic-lesson-dsa-13-2').querySelector('.cx-how-title').textContent).toBe('BFS');
    expect(draw(<TopicLessons topic="graphs-bfs-dfs" />).innerHTML).toBe(''); // not an SQL topic
  });
  it('a coding problem links Review: <lesson>, and suggests it after 2 wrong Submits (never on a solved one)', () => {
    const p = problemById('heaps-priority-queue-e8');
    const plain = draw(<Question p={p} tab="desc" setTab={() => {}} lang="python" saved={{ submissions: [], solved: false }} />);
    expect($(plain, 'sq-review-link').textContent).toBe('Review: Heap as an array');
    expect($(plain, 'sq-review-link').getAttribute('href')).toBe('/me/courses/dsa/dsa-12-1');
    expect($(plain, 'sq-review-nudge')).toBeNull();
    const wrong = [{ verdict: 'wrong' }, { verdict: 'error' }];
    const stuck = draw(<Question p={p} tab="desc" setTab={() => {}} lang="python" saved={{ submissions: wrong, solved: false }} />);
    expect($(stuck, 'sq-review-nudge').textContent).toContain('Stuck?');
    const solved = draw(<Question p={p} tab="desc" setTab={() => {}} lang="python" saved={{ submissions: wrong, solved: true }} />);
    expect($(solved, 'sq-review-nudge')).toBeNull();
    setOverrides({ hidden: ['dsa-12-1', 'dsa-12-2', 'dsa-12-3'] });
    expect($(draw(<Question p={p} tab="desc" setTab={() => {}} lang="python" saved={{ submissions: [] }} />), 'sq-review-link')).toBeNull();
  });
  it('a contest solution links the lessons its explanation points to', () => {
    const host = draw(<Solutions solution={{ explanation: 'Run Dijkstra with a min-heap from the source.', solutions: { python: 'print(1)' } }} />);
    expect($(host, 'ct-lessons-dsa-13-6').getAttribute('href')).toBe('/me/courses/dsa/dsa-13-6');
    expect($(host, 'ct-lessons-dsa-12-1').textContent).toBe('Watch: Heap as an array');
    expect($(draw(<Solutions solution={{ explanation: 'Print the sum.', solutions: { python: 'print(1)' } }} />), 'ct-lessons')).toBeNull();
  });
  it("Today's lesson, Continue your course and a DSA step's course tasks", () => {
    const today = draw(<TodayLesson lesson={{ course: 'dsa', id: 'dsa-15-4', done: false }} />);
    expect($(today, 'dp-lesson-go').getAttribute('href')).toBe('/me/courses/dsa/dsa-15-4');
    const home = draw(<ContinueCourseView done={{ 'dsa-1-1': 1 }} />);
    expect($(home, 'home-course').textContent).toContain('DSA, visually: 1 of 109 lessons done.');
    expect($(home, 'home-course-go').getAttribute('href')).toBe('/me/courses/dsa/dsa-b1-1'); // the course starts at 1.1 print
    const dsaOnly = draw(<HomeCourseView done={{ 'dsa-1-1': 1 }} />); // Home: a DSA student gets Continue, not Start SQL
    expect($(dsaOnly, 'home-course-start')).toBeNull();
    expect($(dsaOnly, 'home-course-go').getAttribute('href')).toBe('/me/courses/dsa/dsa-b1-1');
    const tasks = draw(<CourseTasks step={{ id: 's9', title: 'Data structures and algorithms' }} />);
    expect($(tasks, 'lp-course-task-dsa-ch14-20').textContent).toContain('Finish DSA course chapters 14 to 20');
    for (const a of tasks.querySelectorAll('a')) expect(a.getAttribute('href').startsWith('/me/courses/dsa')).toBe(true);
  });
});

describe('See how it works: a proper card (PR F item 10)', () => {
  const liveOf = (course, n = 99) => liveLessons((courseById(course)?.lessons || []).filter((l) => l.live).slice(0, n).map((l) => l.id));
  it('is a card, never the lesson pages\' absolute overlay class, with rows grouped by chapter', () => {
    const lessons = liveOf('sql', 4);
    const host = draw(<HowItWorks lessons={lessons} course="sql" />);
    const card = $(host, 'cx-topic-lessons');
    expect(card.className).toContain('px-card');
    expect(card.className).not.toContain('cx-links'); // courses.css: .cx-links is position: absolute; inset: 0
    const h = card.querySelector('h3');
    expect(h.textContent).toBe('See how it works');
    expect(card.getAttribute('aria-labelledby')).toBe(h.id);
    const groups = card.querySelectorAll('.cx-how-group');
    expect(groups.length).toBe(byChapter(lessons, 'sql').length);
    expect(groups[0].querySelector('.cx-how-ch').textContent).toBe(`Chapter ${lessons[0].chapter}: ${courseById('sql').chapters.find((c) => c.n === lessons[0].chapter).title}`);
    expect(card.querySelectorAll('.cx-how-row').length).toBe(4);
    expect($(host, 'cx-topic-all')).toBeNull();
  });
  it('shows a Done tick on finished lessons', async () => {
    const { act } = await import('react');
    const { createRoot } = await import('react-dom/client');
    const { finishLesson } = await import('../../../lib/lessons/store');
    globalThis.IS_REACT_ACT_ENVIRONMENT = true;
    const lessons = liveOf('sql', 2);
    await finishLesson(lessons[0].id); // the preview build keeps progress in this browser
    const host = document.createElement('div');
    const root = createRoot(host);
    await act(async () => root.render(<MemoryRouter><HowItWorks lessons={lessons} course="sql" /></MemoryRouter>));
    expect($(host, `cx-topic-lesson-${lessons[0].id}`).querySelector('.cx-how-done').textContent).toBe('Done');
    expect($(host, `cx-topic-lesson-${lessons[1].id}`).querySelector('.cx-how-done')).toBeNull();
    act(() => root.unmount());
  });
  it('lists at most 5, then Show all opens the rest and Show fewer closes them', async () => {
    const { act } = await import('react');
    const { createRoot } = await import('react-dom/client');
    globalThis.IS_REACT_ACT_ENVIRONMENT = true;
    const lessons = liveOf('sql', 8);
    expect(lessons.length).toBeGreaterThan(HOW_MAX);
    const host = document.createElement('div');
    document.body.appendChild(host);
    const root = createRoot(host);
    await act(async () => root.render(<MemoryRouter><HowItWorks lessons={lessons} course="sql" /></MemoryRouter>));
    expect(host.querySelectorAll('.cx-how-row').length).toBe(HOW_MAX);
    const more = $(host, 'cx-topic-all');
    expect(more.textContent).toBe(`Show all ${lessons.length} lessons`);
    expect(more.getAttribute('aria-expanded')).toBe('false');
    act(() => more.click());
    expect(host.querySelectorAll('.cx-how-row').length).toBe(lessons.length);
    expect($(host, 'cx-topic-all').textContent).toBe('Show fewer');
    act(() => $(host, 'cx-topic-all').click());
    expect(host.querySelectorAll('.cx-how-row').length).toBe(HOW_MAX);
    act(() => root.unmount());
    host.remove();
  });
  it('works for SQL, DSA, Excel, Web and Aptitude lessons; a course with no lessons on the topic shows nothing', () => {
    for (const course of ['sql', 'dsa', 'excel', 'web', 'aptitude']) {
      const lessons = liveOf(course, 3);
      if (!lessons.length) continue; // a course with nothing live yet shows nothing
      const host = draw(<HowItWorks lessons={lessons} course={course} />);
      const first = $(host, `cx-topic-lesson-${lessons[0].id}`);
      expect(first.getAttribute('href')).toBe(`/me/courses/${course}/${lessons[0].id}`);
      expect(first.querySelector('.cx-how-title').textContent).toBe(lessons[0].title);
      expect(first.querySelector('.cx-how-min').textContent).toMatch(/^\d+ min$/);
    }
    for (const course of ['ai', 'excel', 'web']) expect(draw(<TopicLessons topic="percentages" course={course} />).innerHTML).toBe('');
    expect(draw(<TopicLessons topic="percentages" course="aptitude" />).querySelector('[data-testid="cx-topic-lessons"]')).not.toBeNull(); // Placement aptitude's topic
  });
  it('keeps its heading clear of the fixed top bar (scroll-margin in practice.css)', async () => {
    const { readFileSync } = await import('node:fs');
    const css = readFileSync(`${process.cwd()}/src/styles/practice.css`, 'utf8'); // vitest runs in frontend/
    expect(css).toMatch(/\.cx-how \{[^}]*scroll-margin-top: calc\(var\(--app-top/);
    expect(css).toMatch(/\.cx-how-head h3 \{[^}]*scroll-margin-top/);
  });
});

describe('Home course card: a skeleton until progress arrives', () => {
  const live = () => courseById('sql').lessons.filter((l) => l.live);
  const noCard = (host) => { expect($(host, 'home-course')).toBeNull(); expect($(host, 'home-course-start')).toBeNull(); };
  it('while loading: the skeleton only, with no numbers and no Start or Continue (whatever done holds)', () => {
    const host = draw(<HomeCourse loading done={{ 'sql-1-1': 1 }} />);
    const sk = $(host, 'home-course-loading');
    expect(sk).toBeTruthy();
    expect(sk.getAttribute('aria-busy')).toBe('true');
    noCard(host);
    expect(host.querySelector('a')).toBeNull();
    expect(host.textContent).not.toMatch(/\d/);
    expect(host.textContent).not.toMatch(/Start|Continue/);
  });
  it('then 0 done: Start the SQL course, no skeleton', () => {
    const host = draw(<HomeCourse loading={false} done={{}} />);
    expect($(host, 'home-course-loading')).toBeNull();
    expect($(host, 'home-course-start').textContent).toContain('Start the SQL course');
    expect($(host, 'home-course')).toBeNull();
  });
  it('then some done: Continue your course with the real count, no skeleton', () => {
    const host = draw(<HomeCourse loading={false} done={{ 'sql-1-1': 1, 'sql-1-2': 1 }} />);
    expect($(host, 'home-course-loading')).toBeNull();
    expect($(host, 'home-course').textContent).toContain('2 of 64 lessons done');
    expect($(host, 'home-course-start')).toBeNull();
  });
  it('then all live lessons done: nothing at all', () => {
    const done = Object.fromEntries(live().map((l) => [l.id, 1]));
    expect(draw(<HomeCourse loading={false} done={done} />).innerHTML).toBe('');
  });
  it('progress failed to load: nothing, never Start / 0 done', () => {
    expect(draw(<HomeCourse loading={false} error="Network error" done={{}} />).innerHTML).toBe('');
  });
});
