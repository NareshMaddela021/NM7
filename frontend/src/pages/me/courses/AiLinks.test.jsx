// @vitest-environment happy-dom
// nm7 Courses I2: AI basics for everyone, linked from the rest of nm7. An AI literacy question links its lessons, the
// resume and interview prep pages suggest a chapter 5 lesson, Home's Start card offers the AI course too and its
// Continue card follows an AI lesson, Daily practice shows an AI lesson the server picked. A hidden lesson is never
// linked. Fake data only.
import { afterEach, describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import AiPlaceLesson, { AiQuestionLessons } from './AiLinks';
import { HomeCourseView, TodayLesson } from './LessonLinks';
import { lessonInfo, setOverrides } from '../../../lib/lessons';

afterEach(() => setOverrides(null));
const draw = (el) => { const host = document.createElement('div'); host.innerHTML = renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>); return host; };
const $ = (host, id) => host.querySelector(`[data-testid="${id}"]`);

describe('AI literacy questions link their lessons', () => {
  it('shows Learn it with the live lessons, and nothing once they are hidden', () => {
    const two = draw(<AiQuestionLessons qid="apt-ai-literacy-e13" />);
    expect([...two.querySelectorAll('a')].map((a) => a.getAttribute('href'))).toEqual(['/me/courses/ai/ai-1-2', '/me/courses/ai/ai-7-1']);
    const host = draw(<AiQuestionLessons qid="apt-ai-literacy-h2" />);
    const a = $(host, 'ap-ai-lesson-ai-7-3');
    expect(a.getAttribute('href')).toBe('/me/courses/ai/ai-7-3');
    expect(a.textContent).toBe(`Learn it: ${lessonInfo('ai', 'ai-7-3').title}`);
    setOverrides({ hidden: ['ai-7-3'] });
    expect(draw(<AiQuestionLessons qid="apt-ai-literacy-h2" />).innerHTML).toBe('');
    expect(draw(<AiQuestionLessons qid="apt-percentages-e1" />).innerHTML).toBe('');
  });
});

describe('resume and interview prep pages', () => {
  it('suggest Resumes and job applications and Interview practice', () => {
    const r = draw(<AiPlaceLesson place="resumes" />);
    expect($(r, 'ai-place-go-resumes').getAttribute('href')).toBe('/me/courses/ai/ai-5-4');
    expect($(r, 'ai-place-resumes').textContent).toContain('Resumes and job applications, 5 min');
    const i = draw(<AiPlaceLesson place="interview" />);
    expect($(i, 'ai-place-go-interview').getAttribute('href')).toBe('/me/courses/ai/ai-5-5');
    setOverrides({ hidden: ['ai-5-5'] });
    expect(draw(<AiPlaceLesson place="interview" />).innerHTML).toBe('');
  });
});

describe('Home and Daily practice', () => {
  it('Start offers AI basics for everyone next to the SQL course, Continue follows an AI lesson', () => {
    const start = draw(<HomeCourseView done={{}} />);
    expect($(start, 'home-course-start')).toBeTruthy();
    const ai = $(start, 'home-course-start-ai');
    expect(ai.getAttribute('href')).toBe('/me/courses/ai/ai-1-1');
    expect(ai.textContent).toBe('New to AI? Start AI basics for everyone');
    const cont = draw(<HomeCourseView done={{ 'ai-1-1': 1, 'ai-1-2': 2 }} />);
    expect($(cont, 'home-course').textContent).toContain('AI basics for everyone: 2 of 34 lessons done. Next: What AI can and can\'t do.');
    expect($(cont, 'home-course-go').getAttribute('href')).toBe('/me/courses/ai/ai-1-3');
  });

  it('Daily practice shows an AI lesson the server picked', () => {
    const host = draw(<TodayLesson lesson={{ course: 'ai', id: 'ai-6-1', done: false }} />);
    expect(host.textContent).toContain('Privacy: what not to paste');
    expect($(host, 'dp-lesson-go').getAttribute('href')).toBe('/me/courses/ai/ai-6-1');
  });
});
