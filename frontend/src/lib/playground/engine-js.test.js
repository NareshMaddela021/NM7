// The JS engine's own behaviour (console, prompt, timers, errors) with a stand-in worker scope. That the visitor's
// code really can't reach the network or nm7.si's data is checked in a real browser (e2e-live/zz-csp-playground).
import { describe, expect, it, vi } from 'vitest';

async function runInEngine(code, stdin = '') {
  vi.resetModules();
  const sent = [];
  let finished;
  const done = new Promise((r) => { finished = r; });
  globalThis.self = {
    postMessage: (m) => { sent.push(m); if (m.type === 'done' || m.type === 'error') finished(); },
    addEventListener() {}, setTimeout, clearTimeout, setInterval, clearInterval, navigator: {},
  };
  await import('./engine-js.js');
  globalThis.self.onmessage({ data: { code, stdin } });
  await done;
  delete globalThis.self;
  return sent;
}

describe('the JavaScript engine', () => {
  it('prints, reads the input box line by line and waits for timers', async () => {
    const sent = await runInEngine("console.log('hi', prompt()); console.log(readLine()); console.warn({ a: 1 }); setTimeout(() => console.log('later'), 5);", 'Ravi\nAsha');
    expect(sent).toEqual([
      { type: 'out', stream: 'stdout', text: 'hi Ravi' },
      { type: 'out', stream: 'stdout', text: 'Asha' },
      { type: 'out', stream: 'stderr', text: '{ a: 1 }' },
      { type: 'out', stream: 'stdout', text: 'later' },
      { type: 'done' },
    ]);
  });
  it('top-level await works and errors come back as text', async () => {
    expect((await runInEngine('await null; console.log(1)')).at(-1)).toEqual({ type: 'done' });
    expect((await runInEngine('nope()')).at(-1)).toEqual({ type: 'error', text: 'ReferenceError: nope is not defined' });
  });
});
