// @vitest-environment happy-dom
// The request tester in the preview build (no API): it still shows the method picker, URL, headers and body, but
// Send stays off and says the practice API answers on the live site.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../../services/http', () => ({ LIVE: false, http: vi.fn() }));
const { default: RequestTester } = await import('./RequestTester');
const { ct } = await import('../../../lib/lessons/strings');

let host; let root;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the request tester without the API', () => {
  it('shows the fields and says the practice API is on the live site', async () => {
    await act(async () => { root.render(<RequestTester start={{ method: 'PUT', url: 'https://practice.nm7.si/api/jobs/4', headers: [{ name: 'Content-Type', value: 'application/json' }], body: '{}' }} t={ct('en')} />); });
    const q = (id) => host.querySelector(`[data-testid="${id}"]`);
    expect([...q('wx-method').options].map((o) => o.value)).toEqual(['GET', 'POST', 'PUT', 'DELETE']);
    expect(q('wx-method').value).toBe('PUT');
    expect(q('wx-url').value).toBe('https://practice.nm7.si/api/jobs/4');
    expect(q('wx-h-value-0').value).toBe('application/json');
    expect(q('wx-send').disabled).toBe(true);
    expect(q('wx-need-live').textContent).toContain('live nm7 site');
  });
});
