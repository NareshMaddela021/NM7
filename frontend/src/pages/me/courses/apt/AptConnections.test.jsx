// @vitest-environment happy-dom
// nm7 Courses, Aptitude visually (A3): the connections. A Placement aptitude topic page shows See how it works with
// its live lessons, and a question links Review: <lesson> (suggested in a note after a wrong answer); the lesson a
// question points to comes from its words, on its own topic. A mock company test report links a weak aptitude topic
// to its lessons; Daily practice shows an aptitude Today's lesson; Home's Start and Continue card knows the course;
// the coordinator's Practice page names aptitude lessons; Admin Courses previews an aptitude Try it; the Job Profile
// names the certificate. A lesson that isn't live is never linked. Fake data only.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import FIXTURE from '../../../../lib/aptitude/testFixture.json';
import { _setSourcesForTests } from '../../../../lib/aptitude';
import { setOverrides } from '../../../../lib/lessons';
import { APT_TOPIC, aptReviewLesson, aptTopicLessons, continueCourse, startCourse } from '../../../../lib/lessons/links';
import { HomeCourseView, TodayLesson, TopicLessons } from '../LessonLinks';
import { Report } from '../../practice/MockReport';
import { CourseProgress } from '../../../org/StudentPractice';
import { aptAnswerText } from '../../../admin/live/LessonsAdmin';
import { CourseCertView } from '../../CourseCertCard';
import COURSE from '../../../../content/courses/aptitude/course.json';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: AptitudeTopic } = await import('../../practice/AptitudeTopic');

const draw = (el) => { const h = document.createElement('div'); h.innerHTML = renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>); return h; };
const $ = (h, id) => h.querySelector(`[data-testid="${id}"]`);

describe('lesson topics and the Review lesson for a question', () => {
  it('maps all 46 planned lessons to a Placement aptitude topic', () => {
    // PR APT-L: the 46 first lessons of the long-format course (the new ones get their topics as they are written)
    const ids = COURSE.chapters.flatMap((c) => c.lessons.map((l) => l.id)).filter((id) => /^aptitude-\d+-\d+$/.test(id));
    expect(ids).toHaveLength(46);
    expect(Object.keys(APT_TOPIC).sort()).toEqual([...ids].sort());
    expect(aptTopicLessons('di-charts').map((l) => l.id)).toEqual(['aptitude-9-2', 'aptitude-9-3']);
  });
  it('picks the lesson the words point to, on the question\'s own topic, else the first live one of the topic', () => {
    expect(aptReviewLesson({ id: 'apt-di-charts-e9', topic: 'di-charts', text: 'What is the central angle of the Rent slice?' }).id).toBe('aptitude-9-3');
    expect(aptReviewLesson({ id: 'apt-di-charts-e1', topic: 'di-charts', text: 'In which month did sales fall?' }).id).toBe('aptitude-9-2');
    expect(aptReviewLesson({ id: 'apt-seating-e1', text: 'Five people sit in a row.' }).id).toBe('aptitude-8-5'); // topic read from the id
    expect(aptReviewLesson({ id: 'apt-vocabulary-e1', topic: 'vocabulary', text: 'Pick the word.' })).toBeNull();
    setOverrides({ hidden: ['aptitude-9-3'] });
    expect(aptReviewLesson({ topic: 'di-charts', text: 'What is the central angle?' }).id).toBe('aptitude-9-2'); // hidden: never linked
    setOverrides({ hidden: ['aptitude-9-2', 'aptitude-9-3'] });
    expect(aptReviewLesson({ topic: 'di-charts', text: 'What is the central angle?' })).toBeNull();
  });
});

describe('Placement aptitude topic page', () => {
  let host; let root;
  const settle = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
  const show = async (path) => {
    await act(async () => {
      root.render(<MemoryRouter initialEntries={[path]}><Routes><Route path="/me/practice/aptitude/:topic" element={<AptitudeTopic />} /></Routes></MemoryRouter>);
    });
    await settle();
  };
  const q = (id) => host.querySelector(`[data-testid="${id}"]`);
  beforeEach(() => {
    localStorage.clear();
    _setSourcesForTests({ questions: FIXTURE.questions, passages: FIXTURE.passages });
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  });
  afterEach(() => { act(() => root.unmount()); host.remove(); _setSourcesForTests(); setOverrides(null); });

  it('shows See how it works and Review: <lesson>, suggested after a wrong answer', async () => {
    await show('/me/practice/aptitude/seating');
    expect(q('cx-topic-lessons').textContent).toContain('See how it works');
    expect(q('cx-topic-lesson-aptitude-8-5').getAttribute('href')).toBe('/me/courses/aptitude/aptitude-8-5');
    expect(q('sq-review-link').textContent).toBe('Review: Linear seating'); // PR APT-L: its title as 16.1
    expect(q('sq-review-nudge')).toBeNull();
    const first = FIXTURE.questions.seating.find((x) => x.id === 'apt-seating-e1');
    const wrong = [0, 1, 2, 3].find((k) => k !== first.answer);
    await act(async () => { q(`ap-opt-${wrong}`).click(); });
    await settle();
    await act(async () => { q('ap-check').click(); });
    await settle();
    expect(q('sq-review-nudge').textContent).toContain('Stuck?');
    expect(q('sq-review-link').getAttribute('href')).toBe('/me/courses/aptitude/aptitude-8-5');
  });

  it('a topic with no live lesson shows neither', async () => {
    setOverrides({ hidden: ['aptitude-8-5'] });
    await show('/me/practice/aptitude/seating');
    await settle();
    expect(q('cx-topic-lessons')).toBeNull();
    expect(q('sq-review-link')).toBeNull();
  });
});

describe('mock report, Daily practice, Home, coordinator, Admin and the Job Profile', () => {
  afterEach(() => setOverrides(null));
  it('a weak aptitude topic in a mock report links its live lessons', () => {
    const topic = { kind: 'aptitude', topic: 'blood-relations', right: 1, answered: 4, skipped: 0, total: 4, pct: 25, level: 'easy', weak: true };
    const r = { id: 'r1', name: 'General campus test', startedAt: 1, summary: { score: 1, max: 4, pct: 25 }, honesty: {}, blocks: {}, sections: [{ id: 's1', kind: 'aptitude', name: 'Aptitude', score: 1, max: 4, accuracy: 25, items: [{ choice: 0 }, { choice: 1 }, { choice: 2 }, { choice: 3 }] }], topics: [topic] };
    const h = draw(<Report report={r} />);
    expect($(h, 'mk-weak-lessons-blood-relations-aptitude-8-3').getAttribute('href')).toBe('/me/courses/aptitude/aptitude-8-3');
    expect($(h, 'mk-weak-lessons-blood-relations-aptitude-8-3').textContent).toBe('Watch: Blood relations');
  });
  it("Today's lesson for a student in the aptitude course", () => {
    const h = draw(<TodayLesson lesson={{ course: 'aptitude', id: 'aptitude-9-1', done: false }} />);
    expect($(h, 'dp-lesson-go').getAttribute('href')).toBe('/me/courses/aptitude/aptitude-9-1');
    expect($(h, 'dp-lesson').textContent).toContain('Tables');
  });
  it('Home: Continue with aptitude once an aptitude lesson is done, and no SQL Start card then', () => {
    const done = { 'aptitude-8-1': 5 };
    expect(startCourse(done)).toBeNull();
    const c = continueCourse(done);
    expect(c.course.id).toBe('aptitude');
    expect(c.lesson.id).not.toBe('aptitude-8-1');
    const h = draw(<HomeCourseView done={done} />);
    expect($(h, 'home-course').textContent).toContain('Aptitude, visually');
    expect($(h, 'home-course-go').getAttribute('href')).toBe(c.lesson.to);
    expect($(h, 'home-course-start')).toBeNull();
    // the latest lesson decides which course Home continues
    expect(continueCourse({ 'sql-1-1': 1, 'aptitude-8-1': 9 }).course.id).toBe('aptitude');
    expect(continueCourse({ 'sql-1-1': 9, 'aptitude-8-1': 1 }).course.id).toBe('sql');
  });
  it('the coordinator Practice page names aptitude lessons', () => {
    const h = draw(<CourseProgress c={{ students: 3, avgLessons: 2, hardest: [{ lesson: 'aptitude-8-6', students: 3, avgTries: 2.5 }] }} />);
    expect($(h, 'sp-hardest').textContent).toContain('Aptitude 17.1 Syllogisms'); // PR APT-L: aptitude-8-6 is 17.1
    expect($(h, 'sp-courses').textContent).toContain('Aptitude, visually');
  });
  it('Admin Courses previews an aptitude Try it answer, and the Job Profile names the certificate', () => {
    expect(aptAnswerText({ answer: 10, unit: 'km' })).toBe('10 km');
    expect(aptAnswerText({ options: ['Niece', 'Daughter'], answer: 0 })).toBe('Niece');
    const h = draw(<CourseCertView certs={{ aptitude: { earned: true, at: null, lessons: 46, quizzes: 11 }, sql: { earned: false } }} />);
    expect(h.textContent).toContain('Aptitude, visually certificate');
    expect(h.textContent).toContain('Finished all 46 lessons and 11 chapter quizzes');
    expect(h.textContent).not.toContain('SQL');
  });
  it('See how it works on a topic page component', () => {
    const h = draw(<TopicLessons topic="syllogisms" course="aptitude" />);
    const row = $(h, 'cx-topic-lesson-aptitude-8-6');
    expect(row.querySelector('.cx-how-num').textContent).toBe('17.1');
    expect(row.querySelector('.cx-how-title').textContent).toBe('Syllogisms');
    expect(draw(<TopicLessons topic="syllogisms" />).innerHTML).toBe(''); // not an SQL topic
  });
});
