// @vitest-environment happy-dom
// Start here videos in every course: each Start here unit that Admin -> Lesson videos can take a video for is a video
// unit in its course order, so an uploaded video always shows (DSA How to learn was a reading page, so its uploaded
// video never showed). How to learn shows its video at the top with its text under it, the video's length and the
// video icon in the course menu; until a video is uploaded, its text alone. A fake video URL only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import DSA_ORDER from '../../../../../content/dsacourse/order.json';
import SQL_ORDER from '../../../../../content/sqlcourse/order.json';
import HOW from '../../../../../content/dsacourse/start/dsa-start-how.json';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
vi.mock('../../../../../lib/lessons/store', () => ({ useLessons: () => ({ done: {} }), finishLesson: vi.fn(), loadOverrides: async () => null }));

const { START_ROW, dsaRows } = await import('../../../../admin/live/LessonVideosAdmin');
const { buildItems } = await import('../items');
const { courseById } = await import('../../../../../lib/lessons');
const { default: DsaVideoScreen } = await import('./DsaVideoScreen');
const URL = 'https://pub-fake.r2.dev/courses/dsa/dsa-start-how/1.mp4';

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const flush = async () => { for (let i = 0; i < 5; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };

describe('Start here videos', () => {
  it('every Start here unit that can take a video is a video unit in its course order', () => {
    const uploadable = [['sql', START_ROW.id], ...dsaRows().filter((r) => r.start).map((r) => ['dsa', r.id])];
    expect(uploadable.map(([, id]) => id)).toEqual(['start-video', 'dsa-start-what', 'dsa-start-how']);
    const ORDERS = { sql: SQL_ORDER, dsa: DSA_ORDER };
    for (const [course, id] of uploadable) expect(ORDERS[course].startHere.find((s) => s.id === id)?.kind, `${course} ${id}`).toBe('video');
  });

  it('How to learn in the course menu: the video icon and, once uploaded, the video length', () => {
    const before = buildItems(DSA_ORDER, courseById('dsa'), {}, { base: '/me/courses/dsa', topics: false, id: 'dsa' }).find((i) => i.startId === 'dsa-start-how');
    expect(before).toMatchObject({ icon: 'video', screen: 'video', video: false });
    const after = buildItems(DSA_ORDER, courseById('dsa'), { 'dsa-start-how': { url: URL, durationS: 312 } }, { base: '/me/courses/dsa', topics: false, id: 'dsa' }).find((i) => i.startId === 'dsa-start-how');
    expect(after).toMatchObject({ icon: 'video', screen: 'video', video: true, durationS: 312, minutes: 5 });
  });

  const item = { key: 'start:dsa-start-how', kind: 'start', part: 'video', screen: 'video', startId: 'dsa-start-how', title: HOW.title };
  it('How to learn with an uploaded video: the video at the top, the text under it, no side panel', async () => {
    const lr = { setWatchLive: vi.fn() };
    await act(async () => { root.render(<DsaVideoScreen item={item} lr={lr} vids={{ 'dsa-start-how': { url: URL, durationS: 312 } }} order={DSA_ORDER} />); });
    await flush();
    const video = q('cm-video-el');
    expect(video.getAttribute('src')).toBe(URL);
    const below = q('cm-vbelow');
    expect(below).not.toBeNull();
    expect(video.compareDocumentPosition(below) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    for (const s of HOW.sections) expect(below.textContent).toContain(s.heading);
    expect(q('cm-lay-split')).toBeNull();
    expect(q('cm-vlen').textContent).toContain('5:12');
  });

  it('How to learn before a video is uploaded: its text, as before', async () => {
    await act(async () => { root.render(<DsaVideoScreen item={item} lr={{ setWatchLive: vi.fn() }} vids={{}} order={DSA_ORDER} />); });
    await flush();
    expect(q('cm-video-el')).toBeNull();
    expect(q('cm-start-reading').textContent).toContain(HOW.sections[0].heading);
  });
});
