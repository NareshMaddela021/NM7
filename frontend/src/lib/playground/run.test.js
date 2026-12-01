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
