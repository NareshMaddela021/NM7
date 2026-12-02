import { afterEach, describe, expect, it, vi } from 'vitest';
import { runWorker } from './run';

class FakeWorker {
  constructor(script) { this.script = script; this.terminated = false; FakeWorker.last = this; }
  postMessage(m) { this.got = m; queueMicrotask(() => this.script?.(this, m)); }
  terminate() { this.terminated = true; }
  emit(data) { if (!this.terminated) this.onmessage?.({ data }); }
}

afterEach(() => vi.useRealTimers());

describe('runWorker', () => {
  it('passes output on and ends with ok', async () => {
    const lines = [];
    const r = runWorker(() => new FakeWorker((w, m) => { w.emit({ type: 'out', stream: 'stdout', text: `hi ${m.stdin}` }); w.emit({ type: 'done' }); }),
      { code: '', stdin: 'Ravi' }, { onOut: (l) => lines.push(l) });
    const res = await r.done;
    expect(res.status).toBe('ok');
    expect(lines).toEqual([{ stream: 'stdout', text: 'hi Ravi' }]);
    expect(FakeWorker.last.terminated).toBe(true);
  });
  it('an endless loop: the worker is terminated at the time limit', async () => {
    vi.useFakeTimers();
    const r = runWorker(() => new FakeWorker(() => {}), { code: 'while(true){}' }, { timeoutMs: 10_000 });
    vi.advanceTimersByTime(10_000);
    const res = await r.done;
    expect(res.status).toBe('timeout');
    expect(FakeWorker.last.terminated).toBe(true);
  });
  it('errors and Stop end it too, and nothing arrives afterwards', async () => {
    const e = await runWorker(() => new FakeWorker((w) => w.emit({ type: 'error', text: 'ReferenceError: x is not defined' })), {}).done;
    expect(e).toMatchObject({ status: 'error', error: 'ReferenceError: x is not defined' });
    const lines = [];
    const r = runWorker(() => new FakeWorker(() => {}), {}, { onOut: (l) => lines.push(l) });
    r.stop();
    expect((await r.done).status).toBe('stopped');
    FakeWorker.last.emit({ type: 'out', text: 'late' });
    expect(lines).toEqual([]);
  });
  it('a worker that cannot start is an error, not a crash', async () => {
    const res = await runWorker(() => { throw new Error('no workers'); }, {}).done;
    expect(res).toMatchObject({ status: 'error', error: 'no workers' });
  });
});

describe('runWorker: engines that load a runtime first', () => {
  it('loading has its own limit; the code gets its limit after "ready"; tables and PNG pictures pass, other pictures do not', async () => {
    vi.useFakeTimers();
    const got = [];
    let ready = 0;
    let w;
    const r = runWorker(() => (w = new FakeWorker(() => {})), {}, { timeoutMs: 1000, loadTimeoutMs: 60_000, onOut: (m) => got.push(m), onReady: () => { ready += 1; } });
    vi.advanceTimersByTime(30_000); // still loading: not stopped
    w.emit({ type: 'ready' });
    w.emit({ type: 'table', columns: ['a', 'b'], rows: [[1, { x: 1 }], [null, 'y']], total: 2 });
    w.emit({ type: 'image', src: 'data:image/png;base64,iVBORw0KGgo=' });
    w.emit({ type: 'image', src: 'https://evil.example/x.png' });
    w.emit({ type: 'image', src: 'data:text/html;base64,PHNjcmlwdD4=' });
    vi.advanceTimersByTime(1000);
    const res = await r.done;
    expect(res.status).toBe('timeout');
    expect(ready).toBe(1);
    expect(got).toEqual([
      { kind: 'table', columns: ['a', 'b'], rows: [[1, '{"x":1}'], [null, 'y']], total: 2 },
      { kind: 'image', src: 'data:image/png;base64,iVBORw0KGgo=' },
    ]);
  });
  it('Python says which packages it is loading; anything malformed is ignored', async () => {
    const got = [];
    const r = runWorker(() => new FakeWorker((w) => {
      w.emit({ type: 'loading', packages: ['NumPy', 'scikit-learn'] });
      w.emit({ type: 'loading', packages: 'NumPy' });
      w.emit({ type: 'ready' });
      w.emit({ type: 'done' });
    }), {}, { loadTimeoutMs: 5000, onLoading: (p) => got.push(p) });
    expect((await r.done).status).toBe('ok');
    expect(got).toEqual([['NumPy', 'scikit-learn']]);
  });
  it('a runtime that never loads ends as "loadfail"', async () => {
    vi.useFakeTimers();
    const r = runWorker(() => new FakeWorker(() => {}), {}, { timeoutMs: 1000, loadTimeoutMs: 5000 });
    vi.advanceTimersByTime(5000);
    expect((await r.done).status).toBe('loadfail');
  });
});
