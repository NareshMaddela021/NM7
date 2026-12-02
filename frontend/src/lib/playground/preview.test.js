import { describe, expect, it } from 'vitest';
import { FRAME_SRC, SANDBOX, fromFrame, reactJob, webJob } from './preview';

const frame = {};
const msg = (over) => ({ source: frame, origin: 'null', data: { type: 'nm7-console', level: 'log', text: 'hi' }, ...over });

describe('preview frame messages', () => {
  it('the frame is sandboxed with scripts only (no same-origin, forms, pop-ups or top navigation)', () => {
    expect(SANDBOX).toBe('allow-scripts');
    expect(FRAME_SRC).toBe('/engines/preview/frame.html');
  });
  it('accepts only our frame, from the opaque sandbox origin, with our message types', () => {
    expect(fromFrame(msg(), frame)).toEqual({ type: 'nm7-console', level: 'log', text: 'hi' });
    expect(fromFrame(msg({ source: {} }), frame)).toBeNull(); // another window
    expect(fromFrame(msg({ origin: 'https://evil.example' }), frame)).toBeNull(); // another site
    expect(fromFrame(msg({ origin: 'https://nm7.si' }), frame)).toBeNull(); // a same-origin page is not the sandbox
    expect(fromFrame(msg({ data: { type: 'nm7-run' } }), frame)).toBeNull();
    expect(fromFrame(msg({ data: 'nm7-done' }), frame)).toBeNull();
    expect(fromFrame(msg(), null)).toBeNull();
    expect(fromFrame(msg({ data: { type: 'nm7-console', level: 'boom', text: 'x'.repeat(30_000) } }), frame).text).toHaveLength(20_000);
  });
  it('builds the run messages', () => {
    expect(webJob({ 'index.html': '<p>x</p>', 'style.css': 'p{}', 'script.js': 'go()' }, 'a')).toEqual({ type: 'nm7-run', id: 'a', html: '<p>x</p>', css: 'p{}', js: 'go()', libs: [] });
    const r = reactJob('render()', ['REACT', 'DOM'], 'b{}', 'b');
    expect(r.html).toBe('<div id="root"></div>');
    expect(r.libs.slice(0, 2)).toEqual(['REACT', 'DOM']);
    expect(r.libs[2]).toContain('function require');
  });
});
