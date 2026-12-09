// The web lesson player: frames laid over the picture, what carries on and what lasts one frame, step states, the
// On the wire parts and the timing bar.
import { describe, expect, it } from 'vitest';
import { WEB_PLAYER, apply, firstView, timingParts, webStates, wireLines } from './play';

const lesson = {
  nodes: ['browser', 'dns', 'server'],
  steps: [
    { frames: [{ address: { text: 'nm7.si', lock: true }, typing: true }, { msg: { from: 'browser', to: 'dns', label: 'nm7.si ?', kind: 'ask' } }, { notes: { dns: '76.76.21.21' } }] },
    { frames: [{ msg: { from: 'browser', to: 'server', label: 'GET /', kind: 'ask' } }], revealFrames: [{ msg: { from: 'server', to: 'browser', label: '200 OK', kind: 'ok' } }, { notes: { dns: null } }] },
  ],
};

describe('the web player', () => {
  it('carries the address, notes and page on; a message and typing last one frame', () => {
    let v = apply(firstView(lesson), lesson.steps[0].frames[0]);
    expect(v).toMatchObject({ address: { text: 'nm7.si', lock: true }, typing: true, msg: null });
    v = apply(v, lesson.steps[0].frames[1]);
    expect(v.typing).toBe(false);
    expect(v.msg.label).toBe('nm7.si ?');
    expect(v.log).toHaveLength(1);
    v = apply(v, lesson.steps[0].frames[2]);
    expect(v).toMatchObject({ msg: null, notes: { dns: '76.76.21.21' }, address: { text: 'nm7.si' } });
  });
  it('gives each step a calm before, pre and end, and starts each step with an empty message list', () => {
    const [a, b] = webStates(lesson);
    expect(a.before.address).toBeNull();
    expect(a.pre.log.map((m) => m.label)).toEqual(['nm7.si ?']);
    expect(b.before).toBe(a.end);
    expect(b.pre.log.map((m) => m.label)).toEqual(['GET /']);
    expect(b.end.log.map((m) => m.label)).toEqual(['GET /', '200 OK']);
    expect(b.end.notes).toEqual({});
    expect([a.pre, a.end, b.pre, b.end].every((s) => s.msg === null && !s.typing)).toBe(true);
  });
  it('plays a step and its reveal as frames, each message flying again', () => {
    const st = webStates(lesson)[1];
    const frames = WEB_PLAYER.frames(st.before, lesson.steps[1], true);
    expect(frames.map((f) => f.s.msg?.label || null)).toEqual(['GET /', '200 OK', null]);
    expect(frames[0].fx.fly).not.toBe(frames[1].fx.fly);
    expect(WEB_PLAYER.reveal(st.pre, lesson.steps[1]).map((f) => f.s.msg?.label || null)).toEqual(['200 OK', null]);
  });
  it('splits HTTP text into its parts', () => {
    expect(wireLines('GET /jobs HTTP/1.1\nHost: nm7.si\n\n{"a": 1}')).toEqual([
      { kind: 'start', method: 'GET', path: '/jobs', version: 'HTTP/1.1' }, { kind: 'header', name: 'Host', value: 'nm7.si' }, { kind: 'blank' }, { kind: 'body', text: '{"a": 1}' }]);
    expect(wireLines('HTTP/1.1 404 Not Found')[0]).toEqual({ kind: 'start', version: 'HTTP/1.1', status: '404', reason: 'Not Found' });
  });
  it('adds up the timing parts shown so far', () => {
    const t = { dns: 20, connect: 40, request: 10, server: 80, download: 30 };
    expect(timingParts({ ...t, upto: 'connect' }).total).toBe(60);
    expect(timingParts(t).total).toBe(180);
    expect(timingParts(null)).toEqual({ parts: [], total: 0 });
  });
});
