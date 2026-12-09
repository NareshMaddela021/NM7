// @vitest-environment happy-dom
// nm7 Courses K3: the lesson links other pages show. SQL topic page: See how it works. SQL problem page: Review.
// Daily practice: Today's lesson. Home: Continue your course. Learning paths: course tasks. Mock report and SQL
// Challenge: Watch links. A lesson that isn't live is never linked. DSA, visually (D3): the Coding practice topic page,
// the coding problem page (Review, suggested after 2 wrong Submits), contest solutions, Today's lesson, Continue your
// course and a DSA step's course tasks. Fake data only.
import { afterEach, describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { ContinueCourseView, CourseTasks, HomeCourseView, LessonChips, ReviewLesson, TodayLesson, TopicLessons } from './LessonLinks';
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
    expect(a.textContent).toBe('3.3 LEFT JOIN');
    const all = topicLessons('joins');
    const links = host.querySelectorAll('a');
    expect(links.length).toBe(all.filter((l) => l.live).length);
    const soon = all.length - links.length;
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
    expect($(host, 'home-course').textContent).toContain('SQL, step by step: 1 of 60 lessons done.');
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
    expect($(host, 'cx-topic-lesson-dsa-13-2').textContent).toBe('13.2 BFS');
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
    expect($(home, 'home-course').textContent).toContain('DSA, visually: 1 of 83 lessons done.');
    expect($(home, 'home-course-go').getAttribute('href')).toBe('/me/courses/dsa/dsa-1-2');
    const dsaOnly = draw(<HomeCourseView done={{ 'dsa-1-1': 1 }} />); // Home: a DSA student gets Continue, not Start SQL
    expect($(dsaOnly, 'home-course-start')).toBeNull();
    expect($(dsaOnly, 'home-course-go').getAttribute('href')).toBe('/me/courses/dsa/dsa-1-2');
    const tasks = draw(<CourseTasks step={{ id: 's9', title: 'Data structures and algorithms' }} />);
    expect($(tasks, 'lp-course-task-dsa-ch12-16').textContent).toContain('Finish DSA course chapters 12 to 16');
    for (const a of tasks.querySelectorAll('a')) expect(a.getAttribute('href').startsWith('/me/courses/dsa')).toBe(true);
  });
});
