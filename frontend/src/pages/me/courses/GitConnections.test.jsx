// @vitest-environment happy-dom
// nm7 Courses G3: Git and GitHub basics, linked from the rest of nm7. The Job Profile's GitHub link nudges to Show your
// work, the Projects page to putting a project live, Home's Continue card follows a Git lesson, Daily practice shows a
// Git lesson the server picked, the Full Stack path's Git step lists the course in blocks, Admin Courses previews a
// Git Try it's commands, and the course has 10 quizzes and a certificate. A hidden lesson is never linked. Fake data.
import { afterEach, describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import GIT from '../../../content/courses/git/course.json';
import ROADMAP from '../../../content/roadmaps/full-stack-developer.json';
import GitPlaceLesson from './GitLinks';
import { HomeCourseView, TodayLesson } from './LessonLinks';
import { CourseCertView } from '../CourseCertCard';
import { setOverrides } from '../../../lib/lessons';
import { GIT_STEPS, courseTasks, isCourseStep, isGitStep } from '../../../lib/lessons/links';
import { hasQuiz, quizProgress } from '../../../lib/lessons/quiz';
import { solutionText } from '../../admin/live/LessonsAdmin';

afterEach(() => setOverrides(null));
const draw = (el) => { const host = document.createElement('div'); host.innerHTML = renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>); return host; };
const $ = (host, id) => host.querySelector(`[data-testid="${id}"]`);

describe('Job Profile and Projects page nudges', () => {
  it('the GitHub link field suggests Show your work, the Projects page Put your project live', () => {
    const p = draw(<GitPlaceLesson place="profile" />);
    expect($(p, 'git-place-go-profile').getAttribute('href')).toBe('/me/courses/git/git-9-1');
    expect($(p, 'git-place-profile').textContent).toContain('A GitHub profile recruiters notice, 5 min');
    const j = draw(<GitPlaceLesson place="projects" />);
    expect($(j, 'git-place-go-projects').getAttribute('href')).toBe('/me/courses/git/git-9-3');
    setOverrides({ hidden: ['git-9-1'] });
    expect(draw(<GitPlaceLesson place="profile" />).innerHTML).toBe('');
    expect(draw(<GitPlaceLesson place="nowhere" />).innerHTML).toBe('');
  });
});

describe('Home, Daily practice and Learning paths', () => {
  it('Continue follows a Git lesson; Daily practice shows the one the server picked', () => {
    const cont = draw(<HomeCourseView done={{ 'git-8-1': 1 }} />);
    expect($(cont, 'home-course').textContent).toContain('Git and GitHub basics: 1 of 32 lessons done.');
    expect($(cont, 'home-course-go').getAttribute('href')).toMatch(/^\/me\/courses\/git\/git-/);
    const today = draw(<TodayLesson lesson={{ course: 'git', id: 'git-10-2', done: false }} />);
    expect(today.textContent).toContain('Branching and merging questions');
    expect($(today, 'dp-lesson-go').getAttribute('href')).toBe('/me/courses/git/git-10-2');
  });

  it("the Full Stack path's Git step asks for the course in blocks, each linking its first live lesson not done", () => {
    const step = ROADMAP.steps.find((s) => s.title === 'Git, GitHub and the terminal');
    expect(step).toBeTruthy();
    expect(isGitStep(step) && isCourseStep(step)).toBe(true);
    const last = courseTasks(step, { 'git-8-1': 1 }).find((t) => t.id === 'git-ch8-10');
    expect(last).toEqual({ id: 'git-ch8-10', text: 'Finish Git and GitHub course chapters 8 to 10', done: 1, total: 9, finished: false, to: '/me/courses/git/git-8-2' });
    expect(isGitStep({ title: 'CI/CD with GitHub Actions' })).toBe(false);
    for (const title of Object.keys(GIT_STEPS)) expect(isGitStep({ title })).toBe(true);
  });
});

describe('Admin Courses, quizzes and the certificate', () => {
  it('Admin previews a Git Try it as its commands, with Practice GitHub steps named', () => {
    expect(solutionText(['git stash', { hub: { do: 'fork' } }, { write: 'README.md', text: 'x' }])).toBe('git stash\n(on Practice GitHub: fork)\n(edit README.md)');
  });

  it('every chapter has its quiz and the certificate names the course', () => {
    expect(GIT.chapters.map((c) => c.quiz)).toEqual(GIT.chapters.map((c, k) => `git-q${k + 1}`));
    for (const ch of GIT.chapters) expect(hasQuiz('git', ch.quiz), ch.id).toBe(true);
    expect(quizProgress(GIT, { 'git-q1': { passed: true }, 'git-q10': { passed: false } })).toEqual({ done: 1, total: 10 });
    expect(GIT.certificate.title).toBe('Git and GitHub basics');
    const card = draw(<CourseCertView certs={{ git: { earned: true, at: Date.UTC(2026, 11, 10), lessons: 32, quizzes: 10 } }} />);
    expect(card.textContent).toContain('Git and GitHub basics certificate');
    expect(card.textContent).toContain('Finished all 32 lessons and 10 chapter quizzes');
    expect(draw(<CourseCertView certs={{ git: { earned: false } }} />).innerHTML).toBe('');
  });
});
