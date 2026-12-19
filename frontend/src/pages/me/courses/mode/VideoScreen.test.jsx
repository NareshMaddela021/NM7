// @vitest-environment happy-dom
// Plan AV: course mode's Video screen plays the video an admin uploaded (lesson.video.src laid over the lesson by
// loadLessonData from GET /api/public/course-videos/sql) and keeps "Video coming soon" for a lesson without one.
// Plan SQL-COURSE-FIX: A2 the seconds really watched (seeks and jumps never count), saved and read back, Mark as
// complete at 90 per cent and the end completing it; B3 the player itself in full screen (Esc and the buttons leave,
// landscape on a phone, the page's own full screen without the API); B4 the player sized by the height there is; B5
// the real length and never 0:00 / 6:00 before it is known; B6 the title card; B7 the Start here video only once
// uploaded; the course menu's video lengths. A tiny fake video only (no real storage): fake URLs.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const vids = { map: {} };
vi.mock('../../../../lib/lessons/videos', async (real) => ({ ...(await real()), loadVideoMap: vi.fn(async () => vids.map) }));
vi.mock('./ModePlayground', () => ({ default: () => <div data-testid="pg-stub" /> }));
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => ({ done: {} }), finishLesson: vi.fn(), loadOverrides: async () => null }));
const quiet = [];
vi.mock('../../../../lib/lessons/stepStore', async (real) => ({ ...(await real()), saveStep: vi.fn(async (...a) => { quiet.push(a); return {}; }) }));

const { default: VideoScreen, fitPoster, watchStep, watchPct, WATCH_DONE } = await import('./VideoScreen');
const { loadLessonData, _resetLessonData } = await import('./progress');
const { buildItems, itemTime, timeText } = await import('./items');
const { orderFromCatalog } = await import('./sources');
const URL1 = 'https://pub-fake.r2.dev/courses/sql/sql-3-2/1797584017000.mp4';
const START_URL = 'https://pub-fake.r2.dev/courses/sql/start-video/1797584017001.mp4';

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const fakeLr = (data, over = {}) => ({ data, state: { watch: null }, record: vi.fn(async (step, body) => ({ steps: body.complete && body.watchedS >= 270 ? ['watch'] : [], watch: null })), setWatchLive: vi.fn(), ...over });
let lastLr;
const show = async (lessonId, { phone = false, onMark = null, lr = {}, item = {} } = {}) => {
  const data = await loadLessonData(lessonId);
  lastLr = fakeLr(data, lr);
  const it = { kind: 'lesson', part: 'watch', key: `${lessonId}:watch`, title: `3.2 ${data.lesson.title}`, lessonTitle: data.lesson.title, display: '3.2', ...item };
  await act(async () => { root.render(<VideoScreen item={it} lr={lastLr} phone={phone} onMark={onMark} vids={vids.map} />); });
  return data;
};
const live = () => lastLr.setWatchLive.mock.calls.map((c) => c[0]).filter(Boolean).at(-1);
// the tiny fake video: happy-dom plays nothing, so the test moves its clock and sends the media events
const media = () => {
  const el = q('cm-video-el');
  const st = { paused: true, t: 0, seeking: false };
  Object.defineProperty(el, 'paused', { get: () => st.paused, configurable: true });
  Object.defineProperty(el, 'seeking', { get: () => st.seeking, configurable: true });
  Object.defineProperty(el, 'currentTime', { get: () => st.t, set: (v) => { st.t = v; }, configurable: true });
  Object.defineProperty(el, 'duration', { get: () => 300, configurable: true });
  const fire = async (type) => { await act(async () => { el.dispatchEvent(new Event(type)); }); };
  return {
    el, st, fire,
    play: async () => { st.paused = false; await fire('play'); },
    pause: async () => { st.paused = true; await fire('pause'); },
    /** plays `seconds` at normal speed, a timeupdate every 0.25 s */
    run: async (seconds) => { for (let i = 0; i < seconds * 4; i += 1) { st.t += 0.25; el.dispatchEvent(new Event('timeupdate')); } await fire('timeupdate'); },
    jump: async (to) => { st.seeking = true; await fire('seeking'); st.t = to; st.seeking = false; await fire('seeked'); await fire('timeupdate'); },
  };
};

beforeEach(() => {
  _resetLessonData(); vids.map = {}; quiet.length = 0;
  try { localStorage.clear(); } catch { /* none */ }
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.restoreAllMocks(); });

describe('course mode Video screen with an uploaded video', () => {
  it('plays the uploaded file instead of Video coming soon', async () => {
    vids.map = { 'sql-3-2': URL1 };
    const data = await show('sql-3-2');
    expect(data.lesson.video.src).toBe(URL1);
    expect(q('cm-video-soon')).toBeNull();
    expect(q('cm-video-el').getAttribute('src')).toBe(URL1);
    expect(q('cm-play').disabled).toBe(false);
  });

  it('a lesson without one keeps the placeholder, with no made-up length', async () => {
    vids.map = { 'sql-3-3': URL1 };
    await show('sql-3-2');
    expect(q('cm-video-soon').textContent).toContain('Video coming soon');
    expect(q('cm-video-el')).toBeNull();
    expect(q('cm-play')).toBeNull();
    expect(q('cm-video-screen').textContent).not.toMatch(/\d:\d\d|\d+ mins?/);
    expect(live()).toMatchObject({ key: 'sql-3-2:watch', has: false, pct: 100 }); // Mark as complete is not held back
  });

  it('B5 / B6: the real length from the upload, a title card until it plays; never 0:00 / 6:00 before', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 312.4 } };
    const data = await show('sql-3-2');
    expect(q('cm-poster').textContent).toContain('Lesson 3.2');
    expect(q('cm-poster').textContent).toContain(data.lesson.title);
    expect(q('cm-vlen').textContent).toContain('5:12');
    expect(q('cm-time').textContent).toBe('0:00 / 5:12');
    expect(q('cm-video-screen').textContent).not.toMatch(/6:00|6 mins/);
    const m = media();
    await m.play();
    expect(q('cm-poster')).toBeNull(); // the card goes once it plays
  });

  it('B5: with no length stored the time stays empty until the file says it', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: null } };
    await show('sql-3-2');
    expect(q('cm-time').textContent).toBe('');
    expect(q('cm-vlen')).toBeNull();
    const m = media();
    await m.fire('loadedmetadata');
    expect(q('cm-time').textContent).toBe('0:00 / 5:00');
  });

  it('A2: only normal play counts; seeks and jumps do not; saved on pause; Mark as complete waits for 90%', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
    const onMark = vi.fn();
    await show('sql-3-2', { onMark });
    expect(live()).toMatchObject({ has: true, pct: 0 });
    const m = media();
    await m.play();
    await m.run(30);
    expect(live().pct).toBe(10);
    await m.jump(280); // a jump to the end never counts
    await m.run(5);
    expect(live().pct).toBe(11);
    await m.pause();
    expect(lastLr.record).toHaveBeenLastCalledWith('watch', { watchedS: 35, durationS: 300, complete: false });
    // the time moving while paused does not count
    m.st.t += 10; await m.fire('timeupdate');
    expect(live().pct).toBe(11);
    // the end, with only 11 per cent watched: not complete
    await m.play(); await m.fire('ended');
    expect(onMark).not.toHaveBeenCalled();
    expect(q('cm-vlen').textContent).toContain('11% watched');
  });

  it('A2: a reload continues the count; the end after 90% completes it by itself', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
    const onMark = vi.fn();
    await show('sql-3-2', { onMark, lr: { state: { watch: { watchedS: 262, durationS: 300, pct: 87, done: false } } } });
    expect(live().pct).toBe(87);
    const m = media();
    m.st.t = 262;
    await m.play();
    await m.run(8);
    expect(live().pct).toBe(WATCH_DONE);
    await act(async () => { await live().complete(); });
    expect(lastLr.record).toHaveBeenLastCalledWith('watch', { watchedS: 270, durationS: 300, complete: true });
    // CourseMode hands the latest pct back through lr.watchLive: the end marks it complete
    lastLr.watchLive = live();
    await act(async () => { root.render(<VideoScreen item={{ kind: 'lesson', part: 'watch', key: 'sql-3-2:watch', title: 'x', display: '3.2' }} lr={lastLr} phone={false} onMark={onMark} vids={vids.map} />); });
    await m.fire('ended');
    expect(onMark).toHaveBeenCalledTimes(1);
  });

  it('A2: saved about every 15 s while playing, and once more on leaving (straight to the store)', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] });
    try {
      vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
      await show('sql-3-2');
      const m = media();
      await m.play();
      await m.run(16);
      await act(async () => { vi.advanceTimersByTime(15000); });
      expect(lastLr.record).toHaveBeenCalledWith('watch', { watchedS: 16, durationS: 300, complete: false });
      await m.run(4);
      act(() => root.unmount());
      root = createRoot(host);
      expect(quiet.at(-1)).toEqual(['sql-3-2', 'watch', { watchedS: 20, durationS: 300, complete: false }]);
    } finally { vi.useRealTimers(); }
  });

  it('B3: Full screen puts the player itself in full screen; the buttons follow fullscreenchange; landscape on a phone', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
    let fsEl = null;
    Object.defineProperty(document, 'fullscreenElement', { get: () => fsEl, configurable: true });
    const req = vi.fn(function req() { fsEl = this; document.dispatchEvent(new Event('fullscreenchange')); return Promise.resolve(); });
    const exit = vi.fn(() => { fsEl = null; document.dispatchEvent(new Event('fullscreenchange')); return Promise.resolve(); });
    HTMLElement.prototype.requestFullscreen = req;
    document.exitFullscreen = exit;
    const lock = vi.fn(() => Promise.resolve());
    const unlock = vi.fn();
    Object.defineProperty(window.screen, 'orientation', { value: { lock, unlock }, configurable: true });
    try {
      await show('sql-3-2', { phone: true });
      await act(async () => { q('cm-lay-full').click(); });
      expect(req).toHaveBeenCalledTimes(1);
      expect(req.mock.contexts[0]).toBe(q('cm-player')); // the player, not the lesson panel
      expect(q('cm-player').getAttribute('data-full')).toBe('true');
      expect(q('cm-video-full').getAttribute('aria-label')).toBe('Exit full screen');
      expect(q('cm-lay-full').textContent).toBe('Exit full screen');
      expect(lock).toHaveBeenCalledWith('landscape');
      // Esc (the browser leaves full screen and says so)
      fsEl = null;
      await act(async () => { document.dispatchEvent(new Event('fullscreenchange')); });
      expect(q('cm-player').getAttribute('data-full')).toBeNull();
      expect(q('cm-video-full').getAttribute('aria-label')).toBe('Full screen');
      expect(unlock).toHaveBeenCalled();
      // the player's own button: in and out
      await act(async () => { q('cm-video-full').click(); });
      expect(q('cm-player').getAttribute('data-full')).toBe('true');
      await act(async () => { q('cm-video-full').click(); });
      expect(exit).toHaveBeenCalledTimes(1);
      expect(q('cm-player').getAttribute('data-full')).toBeNull();
    } finally {
      delete HTMLElement.prototype.requestFullscreen;
      delete document.exitFullscreen;
      delete document.fullscreenElement;
      delete window.screen.orientation;
    }
  });

  it('B3: with no Fullscreen API the player fills the window; Esc leaves', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
    await show('sql-3-2');
    await act(async () => { q('cm-video-full').click(); });
    expect(q('cm-player').getAttribute('data-pfull')).toBe('true');
    expect(q('cm-player').getAttribute('data-full')).toBe('true');
    await act(async () => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); });
    expect(q('cm-player').getAttribute('data-pfull')).toBeNull();
  });

  it('B3: on iPhone Safari (no element full screen) the video\'s own full screen', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
    await show('sql-3-2');
    const enter = vi.fn();
    q('cm-video-el').webkitEnterFullscreen = enter;
    await act(async () => { q('cm-video-full').click(); });
    expect(enter).toHaveBeenCalledTimes(1);
    expect(q('cm-player').getAttribute('data-pfull')).toBeNull();
    await act(async () => { q('cm-video-el').dispatchEvent(new Event('webkitendfullscreen')); });
    expect(q('cm-player').getAttribute('data-full')).toBeNull();
  });

  it('B4: the player is no wider than the height there is allows at 16:9', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
    const real = HTMLElement.prototype.getBoundingClientRect;
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', { get() { return this.classList?.contains('cm-vleft') ? 470 : 0; }, configurable: true });
    HTMLElement.prototype.getBoundingClientRect = function rect() { return { top: this.classList?.contains('cm-player') ? 110 : 20, height: 0, width: 0, left: 0, right: 0, bottom: 0 }; };
    try {
      await show('sql-3-2');
      // 470 high, the player 90 px down the panel: 380 px, so at most 675 px wide
      expect(q('cm-player').style.maxWidth).toBe('675px');
    } finally {
      HTMLElement.prototype.getBoundingClientRect = real;
      delete HTMLElement.prototype.clientHeight;
    }
  });

  it('SCF-2: Video + playground stacks below 1100 px of screen; side by side with the drag bar from 1100 px', async () => {
    vids.map = { 'sql-3-2': { url: URL1, durationS: 300 } };
    const real = HTMLElement.prototype.getBoundingClientRect;
    let width = 944;
    HTMLElement.prototype.getBoundingClientRect = function rect() { return { top: 0, height: 0, width: this.classList?.contains('cm-vscreen') ? width : 0, left: 0, right: 0, bottom: 0 }; };
    try {
      await show('sql-3-2');
      expect(q('cm-video-screen').getAttribute('data-stack')).toBe('true');
      expect(q('cm-vdivider')).toBeNull();
      expect(host.querySelector('.cm-vrow').style.getPropertyValue('--cm-vsplit')).toBe('');
      // the playground straight under the video, In this video after it
      expect(q('cm-player').compareDocumentPosition(q('pg-stub')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(q('pg-stub').compareDocumentPosition(q('cm-inthis')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(q('cm-inthis').closest('.cm-vafter')).toBeTruthy();
      act(() => root.unmount()); root = createRoot(host);
      width = 1100;
      await show('sql-3-2');
      expect(q('cm-video-screen').hasAttribute('data-stack')).toBe(false);
      expect(q('cm-vdivider')).toBeTruthy();
      expect(host.querySelector('.cm-vrow').style.getPropertyValue('--cm-vsplit')).toBe('60%');
      expect(q('cm-inthis').closest('.cm-vleft')).toBeTruthy();
      act(() => root.unmount()); root = createRoot(host);
      // Video only never stacks; a phone always does
      localStorage.setItem('nm7-sqlcourse-video', JSON.stringify({ layout: 'video' }));
      width = 700;
      await show('sql-3-2');
      expect(q('cm-video-screen').hasAttribute('data-stack')).toBe(false);
      expect(q('pg-stub')).toBeNull();
    } finally {
      HTMLElement.prototype.getBoundingClientRect = real;
    }
    const { readFileSync } = await import('node:fs');
    const css = readFileSync(`${import.meta.dirname}/mode.css`, 'utf8');
    expect(css).toMatch(/\.cm-vscreen\[data-stack\] \.cm-vrow \{ grid-template-columns: minmax\(0, 1fr\); \}/);
  });

  it('SCF-2: the poster title is sized to the player: largest that fits on 3 lines, never cut; a tiny player gets the tight poster', () => {
    // a fake layout: 37 characters, each 0.55 of the font size wide; the poster's padding, kicker and play button
    const make = (w, h) => {
      const box = document.createElement('div');
      const el = document.createElement('strong');
      box.appendChild(el);
      const px = () => parseFloat(el.style.fontSize) || 22;
      const tight = () => box.dataset.tight === 'true';
      const titleW = () => Math.min(w - (tight() ? 24 : 48), 30 * 0.55 * px());
      const lines = () => Math.ceil((37 * 0.55 * px()) / titleW());
      const titleH = () => lines() * 1.25 * px();
      const content = () => (tight() ? 10 + 38 + 14 + 2 + 2 + 38 : 36 + 52 + 20 + 6 + 6 + 68) + titleH();
      Object.defineProperty(box, 'clientWidth', { get: () => w });
      Object.defineProperty(box, 'clientHeight', { get: () => h });
      Object.defineProperty(box, 'scrollHeight', { get: () => Math.max(h, Math.ceil(content())) });
      Object.defineProperty(el, 'clientWidth', { get: () => Math.floor(titleW()) });
      Object.defineProperty(el, 'scrollWidth', { get: () => Math.floor(titleW()) });
      el.getBoundingClientRect = () => ({ height: titleH(), width: titleW(), top: 0, left: 0, right: 0, bottom: 0 });
      return { box, el, lines, content };
    };
    const big = make(1065, 599);
    expect(fitPoster(big.box, big.el)).toBe(40);
    expect(big.box.dataset.tight).toBeUndefined();
    const mid = make(589, 331);
    expect(fitPoster(mid.box, mid.el)).toBeGreaterThanOrEqual(24);
    expect(mid.lines()).toBeLessThanOrEqual(3);
    expect(mid.content()).toBeLessThanOrEqual(331);
    // the 1211 px window of the report before this fix: a 341 x 192 player; 28 px of title did not fit there
    const small = make(341, 192);
    const size = fitPoster(small.box, small.el);
    expect(small.box.dataset.tight).toBe('true');
    expect(small.lines()).toBeLessThanOrEqual(3);
    expect(small.content()).toBeLessThanOrEqual(192);
    expect(size).toBeGreaterThanOrEqual(13);
    expect(fitPoster(make(0, 0).box, document.createElement('b'))).toBe(null); // not laid out yet: left alone
  });

  it('B7: the Start here video shows only once uploaded', async () => {
    const item = { kind: 'start', part: 'video', key: 'start:start-video', startId: 'start-video', title: 'What is SQL, where it is used and why' };
    const render = async () => { lastLr = fakeLr(undefined); await act(async () => { root.render(<VideoScreen item={item} lr={lastLr} phone={false} onMark={null} vids={vids.map} />); }); };
    await render();
    expect(q('cm-player')).toBeNull();
    expect(q('cm-video-screen').textContent).not.toMatch(/coming soon|4:00|\d+ mins?/);
    vids.map = { 'start-video': { url: START_URL, durationS: 241 } };
    await render();
    expect(q('cm-video-el').getAttribute('src')).toBe(START_URL);
    expect(q('cm-poster').textContent).toContain('Start here');
    expect(q('cm-vlen').textContent).toBe('4:01');
  });
});

describe('the watching rules and the course menu lengths', () => {
  it('watchStep counts only small steps forward while playing', () => {
    expect(watchStep(10, 5, 5.25)).toBe(10.25);
    expect(watchStep(10, 5, 5.25, { playing: false })).toBe(10);
    expect(watchStep(10, 5, 5.25, { seeking: true })).toBe(10);
    expect(watchStep(10, null, 5.25)).toBe(10);
    expect(watchStep(10, 5, 4)).toBe(10); // backwards
    expect(watchStep(10, 5, 60)).toBe(10); // a jump
    expect(watchStep(10, 5, 8, { rate: 2 })).toBe(13); // 2x: a bigger step is still play
    expect(watchPct(270, 300)).toBe(90);
    expect(watchPct(400, 300)).toBe(100);
    expect(watchPct(5, 0)).toBe(0);
  });

  it('B5: the menu shows each video\'s real length, nothing without one; the totals follow', () => {
    const order = { ...orderFromCatalog(), startHere: [{ id: 'start-video', kind: 'video', title: 'What is SQL', minutes: 4 }, { id: 'start-reading', kind: 'reading', title: 'SQL in real life', minutes: 5 }] };
    const items = buildItems(order, undefined, { 'sql-3-2': { url: URL1, durationS: 312.4 }, 'start-video': { url: START_URL, durationS: 241 }, 'sql-1-1': URL1 });
    const by = (k) => items.find((i) => i.key === k);
    expect(itemTime(by('sql-3-2:watch'))).toBe('5:12');
    expect(by('sql-3-2:watch').minutes).toBe(5); // the totals count it rounded to the minute (lib/sqlcourse/minutes.js)
    expect(itemTime(by('start:start-video'))).toBe('4:01');
    expect(itemTime(by('sql-3-3:watch'))).toBe(''); // no video: no time
    expect(by('sql-3-3:watch').minutes).toBe(0);
    expect(itemTime(by('sql-1-1:watch'))).toBe(''); // uploaded, length not known: no guess shown
    expect(itemTime(by('sql-3-2:cheatsheet'))).toBe(timeText(by('sql-3-2:cheatsheet').minutes));
    expect(itemTime(by('start:start-reading'))).toBe('5 mins');
  });
});
