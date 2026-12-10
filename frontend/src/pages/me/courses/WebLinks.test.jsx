// @vitest-environment happy-dom
// How the web works and APIs (W3): the links other pages show. A Networking and security question's explanation links
// the lesson that covers it (Review: <lesson>); SQL lesson 1's side column links What happens when you type a URL;
// Daily practice's Today's lesson, Home's Continue your course and the Full Stack path's course tasks work for the web
// course; the Job Profile card names it. Fake data only.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import MCQS from '../../../content/aptitude/questions/networking-security.json';
import { Explain } from '../practice/aptitude/parts';
import LessonSide from './LessonSide';
import { ContinueCourseView, CourseTasks, TodayLesson } from './LessonLinks';
import { CourseCertView } from '../CourseCertCard';
import { courseById } from '../../../lib/lessons';
import { ct } from '../../../lib/lessons/strings';

const draw = (el) => { const host = document.createElement('div'); host.innerHTML = renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>); return host; };
const $ = (host, id) => host.querySelector(`[data-testid="${id}"]`);
const q = (id) => MCQS.find((x) => x.id === id);

describe('Networking and security questions review a web lesson', () => {
  it('shows Review: <lesson> under the explanation, only for a question a live lesson covers', () => {
    const host = draw(<Explain q={q('apt-networking-security-m36')} chosen={0} />);
    const a = $(host, 'ap-review-lesson');
    expect(a.getAttribute('href')).toBe('/me/courses/web/web-8-5');
    expect(a.textContent).toBe('Review: Rate limits');
    expect($(draw(<Explain q={q('apt-networking-security-e1')} chosen={0} />), 'ap-review-lesson')).toBeNull();
    expect($(draw(<Explain q={{ ...q('apt-networking-security-m36'), topic: 'quant' }} chosen={0} />), 'ap-review-lesson')).toBeNull();
  });
});

describe('SQL lesson 1 links the web course', () => {
  it("lists What happens when you type a URL in the lesson's side column; other lessons list nothing", () => {
    const sql = courseById('sql');
    const lesson = { id: 'sql-1-1', chapter: 1, keyPoints: [] };
    const host = draw(<LessonSide course={sql} lesson={lesson} done={{}} stepsDone={0} stepsTotal={3} quizzes={{}} t={ct('en')} />);
    expect($(host, 'cx-related').textContent).toContain('See how it works on the web');
    expect($(host, 'cx-related-web-3-1').getAttribute('href')).toBe('/me/courses/web/web-3-1');
    const other = draw(<LessonSide course={sql} lesson={{ ...lesson, id: 'sql-1-2' }} done={{}} stepsDone={0} stepsTotal={3} quizzes={{}} t={ct('en')} />);
    expect($(other, 'cx-related')).toBeNull();
  });
});

describe('the web course on Daily practice, Home, Learning paths and the Job Profile', () => {
  it("Today's lesson, Continue your course and the Full Stack step's tasks", () => {
    const today = draw(<TodayLesson lesson={{ course: 'web', id: 'web-8-2', done: false }} />);
    expect($(today, 'dp-lesson').textContent).toContain('CORS');
    expect($(today, 'dp-lesson-go').getAttribute('href')).toBe('/me/courses/web/web-8-2');
    const home = draw(<ContinueCourseView done={{ 'web-7-1': 5 }} />);
    expect($(home, 'home-course').textContent).toContain('How the web works and APIs: 1 of 44 lessons done.');
    const tasks = draw(<CourseTasks step={{ id: 's7', title: 'APIs, authentication and security' }} />);
    expect($(tasks, 'lp-course-task-web-ch7-9').textContent).toContain('Finish How the web works course chapters 7 to 9');
  });
  it('the certificate card names the course', () => {
    const host = draw(<CourseCertView certs={{ web: { earned: true, at: null, lessons: 44, quizzes: 10 } }} />);
    expect(host.textContent).toContain('How the web works and APIs certificate');
    expect(host.textContent).toContain('all 44 lessons and 10 chapter quizzes');
  });
});
