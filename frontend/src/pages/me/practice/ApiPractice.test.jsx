// @vitest-environment happy-dom
// nm7 Practice, API practice: the list by level with my solves, and a task page whose request tester sends the task id
// so the server checks it (stubbed here with fake answers): headers can be added and removed, the body edited, Reset
// puts the sandbox back, a wrong try shows the task's hint, a right one shows Solved. Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../MeLayout', () => ({ MeHead: ({ title, sub }) => <header><h1>{title}</h1><p>{sub}</p></header> }));
const api = { solved: [], sent: [], resets: 0 };
vi.mock('../../../services/http', () => ({
  LIVE: true,
  http: vi.fn(async (path, { body } = {}) => {
    if (path === '/api/practice-api/progress') return { solved: api.solved };
    if (path === '/api/practice-api/reset') { api.resets += 1; return { ok: true }; }
    api.sent.push(body);
    const ctype = body.headers.find((h) => h.name.toLowerCase() === 'content-type');
    const status = ctype ? 201 : 415;
    const solved = status === 201;
    if (solved) api.solved = [...api.solved, body.task];
    return {
      ok: true,
      request: { method: body.method, path: '/api/students', query: {}, headers: {}, raw: `${body.method} /api/students HTTP/1.1\nHost: practice.nm7.si` },
      response: { status, reason: solved ? 'Created' : 'Unsupported Media Type', headers: { Location: '/api/students/5' }, body: solved ? '{\n  "id": 5\n}' : '', json: solved ? { id: 5 } : null, raw: `HTTP/1.1 ${status}` },
      verdict: { passed: solved, failed: solved ? null : 'status' },
      solved,
    };
  }),
}));

const { default: ApiPractice, ApiTask } = await import('./ApiPractice');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
const ready = async (sel) => {
  for (let i = 0; i < 2000 && !host.querySelector(sel); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  if (!host.querySelector(sel)) throw new Error(`the page never showed ${sel}`);
};
const show = async (path, sel) => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/practice/api" element={<ApiPractice />} />
          <Route path="/me/practice/api/:id" element={<ApiTask />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await ready(sel);
};
const type = async (el, value) => {
  await act(async () => {
    const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set;
    set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
};
const send = async () => { const n = api.sent.length; await click('wx-send'); for (let i = 0; i < 400 && api.sent.length === n; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 5)); }); await act(async () => { await new Promise((r) => setTimeout(r, 5)); }); };

beforeEach(() => {
  api.solved = []; api.sent = []; api.resets = 0;
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('API practice', () => {
  it('lists the Easy tasks with my solves', async () => {
    api.solved = ['api-e1', 'api-e2'];
    await show('/me/practice/api', '[data-testid="wx-level-easy"]');
    await ready('[data-testid="wx-level-easy"] .cx-problem[data-solved]');
    expect(q('wx-level-easy').textContent).toContain('2 of 34 solved');
    expect(q('wx-open-api-e3').getAttribute('href')).toBe('/me/practice/api/api-e3');
  });
  it('a task: the tester sends the task id, a wrong try gets the hint, a right one is solved', async () => {
    await show('/me/practice/api/api-e19?lesson=web-2-2', '[data-testid="wx-tester"]');
    expect(q('wx-task-back').getAttribute('href')).toBe('/me/courses/web/web-2-2');
    expect(q('wx-method').value).toBe('POST');
    expect(q('wx-h-name-0').value).toBe('Content-Type');
    // remove the header: the server says 415 and the task's hint for it shows
    await click('wx-h-remove-0');
    expect(q('wx-h-name-0')).toBeNull();
    await send();
    expect(api.sent.at(-1)).toMatchObject({ method: 'POST', task: 'api-e19', headers: [] });
    expect(q('wx-status').textContent).toContain('415');
    expect(q('wx-task-hint').textContent).toContain('Content-Type: application/json');
    // add it back, fill the body: solved
    await click('wx-add-header');
    await type(q('wx-h-name-0'), 'Content-Type');
    await type(q('wx-h-value-0'), 'application/json');
    await type(q('wx-body'), '{"name": "Kiran Das", "email": "kiran@example.test"}');
    await send();
    expect(api.sent.at(-1).headers).toEqual([{ name: 'Content-Type', value: 'application/json' }]);
    expect(api.sent.at(-1).body).toContain('Kiran Das');
    expect(q('wx-task-right')).not.toBeNull();
    expect(q('wx-res-body').textContent).toContain('"id": 5');
    await ready('[data-testid="wx-task-solved-chip"]');
  });
  it('Reset puts my practice data back', async () => {
    await show('/me/practice/api/api-e1', '[data-testid="wx-tester"]');
    await click('wx-reset');
    await ready('[data-testid="wx-reset-done"]');
    expect(api.resets).toBe(1);
  });
  it('an unknown task says so', async () => {
    await show('/me/practice/api/api-x9', '[role="alert"]');
    expect(host.textContent).toContain('This task is not here.');
  });
});
