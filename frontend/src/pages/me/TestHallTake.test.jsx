// @vitest-environment happy-dom
// Taking a college test (PR T): the start screen says what the college will see and needs the student's agreement;
// the running test saves each answer on the server, reports leaving the tab (a warning, and the server's own submit at
// the college's limit), blocks copy and paste when the college chose that, and ends when the server says time is
// over; the done screen and the Home card. Fake data only.
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../../services/http', async () => {
  const real = await vi.importActual('../../services/http');
  return { ...real, API_BASE: '', http: () => Promise.resolve({ tests: [] }) };
});

const { StartScreen, DoneScreen, Running } = await import('./TestHallTake');
const { TestHallList } = await import('./TestHallCard');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const PRIVACY = 'Your college\'s placement staff will see your score, section scores, time used and tab switches.';
const test = (over = {}) => ({
  name: 'Mid-term aptitude', college: 'Demo College', when: '11 Dec, 10:00 to 13:00', minutes: 60, phase: 'open',
  rules: { tabLimit: 3, blockCopy: true, shuffle: true, showScore: false }, sections: [{ name: 'Quantitative aptitude', count: 2 }], ...over,
});
const PAPER = [{ key: 'quant', kind: 'mcq', name: 'Quantitative aptitude', items: [
  { text: 'What is 2 + 3?', options: ['4', '5', '6', '7'], choice: null },
  { text: 'What is 10% of 50?', options: ['5', '10', '15', '20'], choice: null },
] }];
const running = () => ({ test: test(), privacy: PRIVACY, paper: PAPER, deadline: 3600000, now: 0 });

let root; let host;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await Promise.resolve(); }); };
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
const show = async (el) => { await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); }); await flush(); };

describe('the start screen', () => {
  it('says what the college will see and starts only after agreeing', async () => {
    const onStart = vi.fn();
    await show(<StartScreen v={{ test: test(), privacy: PRIVACY }} onStart={onStart} />);
    expect($('th-privacy').textContent).toContain('placement staff will see your score');
    expect(host.textContent).toContain('3');
    expect($('th-begin').disabled).toBe(true);
    await click($('th-agree'));
    expect($('th-begin').disabled).toBe(false);
    await click($('th-begin'));
    expect(onStart).toHaveBeenCalledTimes(1);
  });

  it('cannot start before it opens or after it closes', async () => {
    await show(<StartScreen v={{ test: test({ phase: 'scheduled' }), privacy: PRIVACY }} onStart={() => {}} />);
    expect($('th-not-open')).toBeTruthy();
    expect($('th-begin')).toBeNull();
    await show(<StartScreen v={{ test: test({ phase: 'closed' }), privacy: PRIVACY }} onStart={() => {}} />);
    expect($('th-closed')).toBeTruthy();
    expect($('th-begin')).toBeNull();
  });
});

describe('the running test', () => {
  it('saves each answer on the server; leaving the tab warns, and the server submits at the limit', async () => {
    const sent = [];
    let tabs = 0;
    const send = vi.fn((path, opts = {}) => {
      sent.push([path, opts.method || 'GET', opts.body]);
      if (path.endsWith('/event')) { tabs += 1; return Promise.resolve({ honesty: { tab: tabs }, tabLimit: 3, submitted: tabs >= 3 }); }
      if (path.endsWith('/answers')) return Promise.resolve({ ok: true });
      return Promise.resolve({ test: test(), status: 'submitted', submittedBy: 'tabs' });
    });
    const onDone = vi.fn();
    await show(<Running v={running()} id="t1" onDone={onDone} send={send} full />);
    await click($('th-opt-1'));
    expect(sent[0]).toEqual(['/api/me/college-tests/t1/answers', 'PUT', { section: 0, index: 0, choice: 1 }]);
    const hide = async () => {
      Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
      await act(async () => { document.dispatchEvent(new Event('visibilitychange')); });
      await flush();
    };
    await hide();
    expect($('th-warn').textContent).toContain('1 of 3');
    expect(onDone).not.toHaveBeenCalled();
    await hide();
    await hide();
    expect(onDone).toHaveBeenCalledTimes(1);
    expect(onDone.mock.calls[0][0].submittedBy).toBe('tabs');
    Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
  });

  it('blocks copy and paste when the college chose that, and reports it', async () => {
    const send = vi.fn(() => Promise.resolve({ honesty: { tab: 0 }, tabLimit: 3, submitted: false }));
    await show(<Running v={running()} id="t1" onDone={() => {}} send={send} full />);
    const e = new Event('copy', { bubbles: true, cancelable: true });
    await act(async () => { document.dispatchEvent(e); });
    await flush();
    expect(e.defaultPrevented).toBe(true);
    expect($('th-warn').textContent).toContain('Copy and paste are turned off');
    expect(send).toHaveBeenCalledWith('/api/me/college-tests/t1/event', { method: 'POST', body: { kind: 'copy' } });
  });

  it('a late answer the server rejects ends the test as time over', async () => {
    const send = vi.fn((path) => (path.endsWith('/answers')
      ? Promise.reject(Object.assign(new Error('Time is over'), { status: 409, code: 'time_over' }))
      : Promise.resolve({ test: test(), status: 'submitted', submittedBy: 'time' })));
    const onDone = vi.fn();
    await show(<Running v={running()} id="t1" onDone={onDone} send={send} full />);
    await click($('th-opt-0'));
    expect(onDone).toHaveBeenCalledWith(expect.objectContaining({ submittedBy: 'time' }), 'time');
  });

  it('asks before submitting, and leaving full screen covers the paper', async () => {
    const send = vi.fn(() => Promise.resolve({ test: test(), status: 'submitted', submittedBy: 'student' }));
    const onDone = vi.fn();
    const had = document.documentElement.requestFullscreen;
    document.documentElement.requestFullscreen = () => Promise.resolve();
    await show(<Running v={running()} id="t1" onDone={onDone} send={send} full={false} />);
    expect($('th-full-cover')).toBeTruthy();
    expect($('th-opt-0')).toBeNull();
    await click($('th-submit'));
    await click($('th-yes'));
    expect(send).toHaveBeenCalledWith('/api/me/college-tests/t1/submit', { method: 'POST' });
    expect(onDone).toHaveBeenCalledWith(expect.objectContaining({ submittedBy: 'student' }), 'student');
    document.documentElement.requestFullscreen = had;
  });
});

describe('after the test, and on Home', () => {
  it('shows my own score when the college shows it, else a note', async () => {
    const result = { score: 7, max: 10, pct: 70, sections: [{ name: 'Quantitative aptitude', score: 7, max: 10 }] };
    await show(<DoneScreen v={{ test: test(), submittedBy: 'tabs', result }} />);
    expect($('th-my-result').textContent).toContain('7 of 10');
    expect(host.textContent).toContain('tab switch limit');
    await show(<DoneScreen v={{ test: test(), submittedBy: 'student', result: null }} />);
    expect($('th-later')).toBeTruthy();
  });

  it('the Home card lists the tests with a Take link until submitted', async () => {
    await show(<TestHallList tests={[
      { id: 't1', name: 'Mid-term aptitude', college: 'Demo College', phase: 'open', when: 'today', status: 'invited' },
      { id: 't2', name: 'Coding round', college: 'Demo College', phase: 'closed', when: 'yesterday', status: 'submitted', result: { score: 18, max: 20, pct: 90 } },
    ]} />);
    expect(host.querySelectorAll('[data-testid="th-home-row"]')).toHaveLength(2);
    expect($('th-home-open').getAttribute('href')).toBe('/me/test-hall/t1');
    expect($('th-home-score').textContent).toContain('18 of 20');
    await show(<TestHallList tests={[]} />);
    expect($('th-home')).toBeNull();
  });
});
