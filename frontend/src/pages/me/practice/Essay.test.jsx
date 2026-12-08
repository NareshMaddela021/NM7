// @vitest-environment happy-dom
// Written English, the pages against a fake server (fake people and essays): the editor (20-minute timer, live word
// count, the paragraphs hint), paste turned off in the mock test's essay box but allowed in practice, "N of 3 left
// today", the feedback shown after sending, Check tomorrow when today's checks are used, the fallback message when the
// AI is unavailable, and the mock report showing the essay's feedback.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { renderToStaticMarkup } from 'react-dom/server';
import { _setApiForTests } from '../../../lib/essay/api';
import { FALLBACK, PASTE_OFF, editorHints, leftLine, paragraphCount, topicsByTheme, wordCount, wordsLine } from '../../../lib/essay';
import { sectionSize, sectionSkipped } from '../../../lib/mock';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: EssayHome } = await import('./EssayHome');
const { default: EssayWrite } = await import('./EssayWrite');
const { default: EssayView } = await import('./EssayView');
const { default: EssayEditor } = await import('./essay/EssayEditor');
const { default: EssaySection } = await import('./mock/EssaySection');
const { Report } = await import('./MockReport');

const PARA = 'Remote work saves travel time and lets people spend more hours with family or on learning new skills.';
const ESSAY = [PARA, PARA, 'In the end, a mix of office and home days suits most teams.'].join('\n\n');
const TOPICS = [
  { id: 'essay-001', theme: 'work', title: 'Remote work: the future of offices?', prompt: 'Discuss the advantages and disadvantages of remote work.' },
  { id: 'essay-002', theme: 'net', title: 'The internet: boon or bane?', prompt: 'Discuss whether the internet is more a boon or a bane.' },
];
const THEMES = [{ id: 'work', name: 'Work and careers' }, { id: 'net', name: 'Internet and social media' }];
const FEEDBACK = {
  scores: { structure: 7, grammar: 6, vocabulary: 6, relevance: 8, overall: 7 },
  mistakes: [{ text: 'saves travel time', correction: 'saves a lot of travel time' }],
  tips: ['Open with a clear view.', 'Add one real example.', 'End with a short summary.'],
  sample: 'Remote work saves hours of travel and lets companies hire across India.',
};
const BASIC = { words: 45, paragraphs: 3, bullets: 0, longSentences: [], score: 6, notes: ['Aim for 200 to 300 words; this essay has 45.'] };

function fakeServer({ left = 3, aiOn = true } = {}) {
  const calls = [];
  const essays = {};
  const st = { left, aiOn };
  const view = (e) => ({ ...e, left: st.left, perDay: 3, aiOn: st.aiOn, topic: TOPICS.find((t) => t.id === e.topicId) });
  const api = async (path, { method = 'GET', body } = {}) => {
    const p = path.replace('/api/me/essays', '');
    calls.push([method, p, body]);
    if (p === '' && method === 'GET') return { themes: THEMES, topics: TOPICS, essays: Object.values(essays).map((e) => ({ id: e.id, title: 'Remote work', words: 45, state: e.state, overall: e.feedback?.scores.overall, at: 1 })), left: st.left, perDay: 3, aiOn: st.aiOn, minutes: 20, target: [200, 300] };
    if (p === '' && method === 'POST') {
      const id = `e${Object.keys(essays).length + 1}`;
      let e;
      if (!st.aiOn) e = { id, topicId: body.topicId, text: body.text, state: 'queued', basic: BASIC, feedback: null, note: FALLBACK };
      else if (st.left > 0) { st.left -= 1; e = { id, topicId: body.topicId, text: body.text, state: 'checked', basic: BASIC, feedback: FEEDBACK, note: '' }; }
      else e = { id, topicId: body.topicId, text: body.text, state: 'saved', basic: BASIC, feedback: null, note: "You've used today's 3 AI checks. Your essay is saved: check it tomorrow." };
      essays[id] = e;
      return view(e);
    }
    const m = /^\/(e\d+)(\/check|\/queue)?$/.exec(p);
    if (!m || !essays[m[1]]) throw Object.assign(new Error('This essay isn\'t here.'), { status: 404 });
    const e = essays[m[1]];
    if (m[2] === '/queue') Object.assign(e, { state: 'queued', note: 'Saved. AI feedback is added when you open this essay on a day with a check left.' });
    return view(e);
  };
  return { api, calls, st };
}

let host; let root; let server;
const q = (sel) => host.querySelector(sel);
const settle = async () => { for (let i = 0; i < 8; i += 1) await act(async () => { await Promise.resolve(); }); };
const show = async (path) => {
  act(() => root.unmount()); root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/practice/aptitude/essay" element={<EssayHome />} />
          <Route path="/me/practice/aptitude/essay/topic/:topicId" element={<EssayWrite />} />
          <Route path="/me/practice/aptitude/essay/:id" element={<EssayView />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await settle();
};
const render = async (el) => { act(() => root.unmount()); root = createRoot(host); await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); }); await settle(); };
const click = async (sel) => { const el = q(sel); expect(el, sel).toBeTruthy(); await act(async () => { el.click(); }); await settle(); };
const type = async (sel, text) => {
  const el = q(sel);
  const set = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  await act(async () => { set.call(el, text); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await settle();
};
const paste = async (sel) => {
  const ev = new Event('paste', { bubbles: true, cancelable: true });
  await act(async () => { q(sel).dispatchEvent(ev); });
  await settle();
  return ev;
};

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'setTimeout', 'clearTimeout', 'Date'] });
  vi.setSystemTime(new Date('2026-12-08T05:00:00Z'));
  server = fakeServer();
  _setApiForTests(server.api);
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); _setApiForTests(null); });

describe('the essay rules in the browser', () => {
  it('counts words and paragraphs like the server and gives the hints', () => {
    expect(wordCount("It's a well-known fact: e-mail is 2.5 times faster.")).toBe(9);
    expect(paragraphCount('One.\n\nTwo.\nThree.\n\n\n')).toBe(3);
    expect(wordsLine(150).text).toBe('150 words. Aim for 200 to 300.');
    expect(wordsLine(250)).toEqual({ text: '250 words. Good length.', ok: true });
    expect(wordsLine(320).text).toBe('320 words. Over 300: cut what repeats.');
    expect(editorHints('One paragraph only.')[0]).toContain('1 paragraph. Write at least 3');
    expect(editorHints('- a point\n- another\nAnd a line.').join(' ')).toContain('not bullet points');
    expect(editorHints('')).toEqual([]);
    expect(leftLine({ left: 2, perDay: 3, aiOn: true })).toBe('2 of 3 left today');
    expect(leftLine({ left: 0, perDay: 3, aiOn: false })).toBe(FALLBACK);
    expect(topicsByTheme(THEMES, TOPICS, 'internet').map((g) => g.id)).toEqual(['net']);
    expect(sectionSize({ kind: 'essay', count: 1 })).toBe('1 essay');
    expect(sectionSkipped({ kind: 'essay', essay: { text: ' ' } })).toBe(1);
  });
});

describe('Written English practice', () => {
  it('lists the topics with "N of 3 left today"', async () => {
    server.st.left = 2;
    await show('/me/practice/aptitude/essay');
    expect(q('[data-testid="es-left"]').textContent).toBe('AI checks: 2 of 3 left today');
    expect(q('[data-testid="es-topic-essay-001"]').getAttribute('href')).toBe('/me/practice/aptitude/essay/topic/essay-001');
    expect(q('[data-testid="es-mine-empty"]')).toBeTruthy();
  });

  it('the editor: a 20-minute timer, the live word count and the paragraphs hint; paste is allowed', async () => {
    await show('/me/practice/aptitude/essay/topic/essay-001');
    expect(q('h1').textContent).toContain('Remote work');
    expect(q('[data-testid="es-left-time"]').textContent).toContain('20:00');
    await act(async () => { vi.advanceTimersByTime(61_000); });
    expect(q('[data-testid="es-left-time"]').textContent).toContain('18:59');
    expect(q('[data-testid="es-send"]').disabled).toBe(true);
    await type('[data-testid="es-box"]', PARA);
    expect(q('[data-testid="es-box-count"]').textContent).toBe(`${wordCount(PARA)} words. Aim for 200 to 300.`);
    expect(q('[data-testid="es-box-hints"]').textContent).toContain('1 paragraph. Write at least 3');
    const ev = await paste('[data-testid="es-box"]');
    expect(ev.defaultPrevented).toBe(false);
    expect(q('[data-testid="es-box-paste"]')).toBeNull();
    await act(async () => { vi.advanceTimersByTime(20 * 60_000); });
    expect(q('[data-testid="es-time-up"]').textContent).toContain('You can still send it');
  });

  it('sends the essay and shows the AI feedback and how many checks are left', async () => {
    await show('/me/practice/aptitude/essay/topic/essay-001');
    await type('[data-testid="es-box"]', ESSAY);
    await click('[data-testid="es-send"]');
    const [, , body] = server.calls.find(([m]) => m === 'POST');
    expect(body.topicId).toBe('essay-001');
    expect(body.text).toBe(ESSAY);
    expect(q('[data-testid="es-score-overall"]').textContent).toBe('7/10');
    expect(q('[data-testid="es-mistakes"]').textContent).toContain('saves a lot of travel time');
    expect(q('[data-testid="es-tips"]').children.length).toBe(3);
    expect(q('[data-testid="es-sample"]').textContent).toContain('hire across India');
    expect(q('[data-testid="es-basic-words"]').textContent).toBe('45');
    expect(q('[data-testid="es-left"]').textContent).toBe('AI checks: 2 of 3 left today');
  });

  it('over the limit: saved with basic checks and a Check tomorrow button', async () => {
    server.st.left = 0;
    await show('/me/practice/aptitude/essay/topic/essay-001');
    await type('[data-testid="es-box"]', ESSAY);
    await click('[data-testid="es-send"]');
    expect(q('[data-testid="es-note"]').textContent).toContain('check it tomorrow');
    expect(q('[data-testid="es-scores"]')).toBeNull();
    expect(q('[data-testid="es-check-now"]')).toBeNull();
    await click('[data-testid="es-check-tomorrow"]');
    expect(server.calls.at(-1).slice(0, 2)).toEqual(['POST', '/e1/queue']);
    expect(q('[data-testid="es-note"]').textContent).toContain('on a day with a check left');
    expect(q('[data-testid="es-check-tomorrow"]')).toBeNull();
  });

  it('AI unavailable: the basic checks and "AI feedback will be added when available"', async () => {
    server.st.aiOn = false;
    await show('/me/practice/aptitude/essay');
    expect(q('[data-testid="es-left"]').textContent).toBe(FALLBACK);
    await show('/me/practice/aptitude/essay/topic/essay-002');
    await type('[data-testid="es-box"]', ESSAY);
    await click('[data-testid="es-send"]');
    expect(q('[data-testid="es-note"]').textContent).toContain(FALLBACK);
    expect(q('[data-testid="es-basic-score"]').textContent).toBe('6/10');
    await show('/me/practice/aptitude/essay/e1');
    expect(q('[data-testid="es-text"]').textContent).toBe(ESSAY);
    expect(q('[data-testid="es-note"]').textContent).toContain(FALLBACK);
  });

  it('without a server it says so', async () => {
    _setApiForTests(null);
    await show('/me/practice/aptitude/essay');
    expect(q('[data-testid="es-unavailable"]')).toBeTruthy();
  });
});

describe('the mock test essay box', () => {
  it('blocks paste with a short note and autosaves what is typed', async () => {
    const saves = [];
    const flushers = { current: new Set() };
    const section = { index: 1, name: 'Essay', kind: 'essay', essay: { topic: TOPICS[0], text: '', target: [200, 300] } };
    await render(<EssaySection section={section} onSave={(b) => saves.push(b)} onSubmit={() => {}} last={false} busy={false} flushers={flushers} />);
    expect(q('[data-testid="mk-essay-topic"]').textContent).toBe(TOPICS[0].title);
    const ev = await paste('[data-testid="mk-essay-box"]');
    expect(ev.defaultPrevented).toBe(true);
    expect(q('[data-testid="mk-essay-box-paste"]').textContent).toContain(PASTE_OFF);
    await type('[data-testid="mk-essay-box"]', PARA);
    expect(saves).toEqual([]);
    await act(async () => { vi.advanceTimersByTime(1600); });
    expect(saves).toEqual([{ text: PARA }]);
    await type('[data-testid="mk-essay-box"]', ESSAY);
    flushers.current.forEach((f) => f()); // Submit or the time running out saves at once
    expect(saves.at(-1)).toEqual({ text: ESSAY });
  });

  it('practice paste stays allowed in the shared editor', async () => {
    await render(<EssayEditor value="" onChange={() => {}} />);
    expect((await paste('[data-testid="es-box"]')).defaultPrevented).toBe(false);
  });
});

describe('the mock report', () => {
  const report = (essay) => ({
    id: 'r1', name: 'Wipro-style test', startedAt: 1, summary: { score: 7, max: 10, pct: 70 }, honesty: {}, blocks: {}, topics: [],
    sections: [{ id: 'essay', name: 'Essay', kind: 'essay', seconds: 1200, score: 7, max: 10, accuracy: 70, usedSeconds: 900, avgSeconds: 900, count: 1, answered: 1, skipped: 0, essay }],
  });
  const essay = { topic: TOPICS[0], text: ESSAY, state: 'checked', basic: BASIC, feedback: FEEDBACK, note: '', score10: 7, scoredBy: 'ai', marks: 10 };

  it('shows the essay with its AI feedback and the score', () => {
    const out = renderToStaticMarkup(<MemoryRouter><Report report={report(essay)} /></MemoryRouter>);
    expect(out).toContain('data-testid="mk-essay-review"');
    expect(out).toContain('saves a lot of travel time');
    expect(out).toContain('Scored by AI feedback');
    expect(out).toMatch(/<strong>7<\/strong> of 10 marks \(7\/10\)/);
    expect(out).toContain('per essay');
  });

  it('queued: the basic checks with the note, scored by the basic checks', () => {
    const out = renderToStaticMarkup(<MemoryRouter><Report report={report({ ...essay, state: 'queued', feedback: null, scoredBy: 'basic', score10: 6, note: "You've used today's 3 AI checks. Your essay is saved: check it tomorrow." })} /></MemoryRouter>);
    expect(out).toContain('Scored by the basic checks');
    expect(out).toContain('check it tomorrow');
    expect(out).toContain('data-testid="es-basic"');
    expect(out).not.toContain('data-testid="es-scores"');
  });
});
