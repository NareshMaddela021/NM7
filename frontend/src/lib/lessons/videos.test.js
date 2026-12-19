// Plan AV: Admin's uploaded lesson videos reach the lessons. loadVideoMap reads GET /api/public/course-videos/<course>
// once per course (a failure is never kept and never breaks a lesson: {}), and withVideo lays the uploaded URL over the
// lesson as lesson.video.src (the course mode player and the Watch step read it). Fake URLs only.
import { beforeEach, describe, expect, it, vi } from 'vitest';

const replies = [];
vi.mock('../../services/http', () => ({
  LIVE: true,
  http: vi.fn(async () => { const r = replies.shift(); if (r instanceof Error) throw r; return r ?? {}; }),
}));
const { http } = await import('../../services/http');
const { loadVideoMap, resetVideoMaps, videoOf, withVideo } = await import('./videos');
const URL1 = 'https://pub-fake.r2.dev/courses/sql/sql-3-2/1797584017000.mp4';

beforeEach(() => { replies.length = 0; http.mockClear(); resetVideoMaps(); });

describe('lesson videos from Admin', () => {
  it('reads the course map once and shares it', async () => {
    replies.push({ 'sql-3-2': URL1 });
    const [a, b] = await Promise.all([loadVideoMap('sql'), loadVideoMap('sql')]);
    expect(a).toEqual({ 'sql-3-2': URL1 });
    expect(b).toBe(a);
    expect(await loadVideoMap('sql')).toBe(a);
    expect(http).toHaveBeenCalledTimes(1);
    expect(http).toHaveBeenCalledWith('/api/public/course-videos/sql?detail=1'); // B5: with each video's length
  });

  it('an error gives {} and is not kept: the next lesson asks again', async () => {
    replies.push(new Error('offline'), { 'sql-1-1': URL1 });
    expect(await loadVideoMap('sql')).toEqual({});
    expect(await loadVideoMap('sql')).toEqual({ 'sql-1-1': URL1 });
    expect(http).toHaveBeenCalledTimes(2);
    expect(await loadVideoMap('')).toEqual({});
  });

  it('withVideo sets lesson.video.src only for a lesson with an uploaded video', () => {
    const lesson = { id: 'sql-3-2', title: 'INNER JOIN', video: { poster: 'p.png' } };
    expect(withVideo(lesson, { 'sql-3-2': URL1 })).toEqual({ ...lesson, video: { poster: 'p.png', src: URL1, durationS: null } });
    expect(withVideo(lesson, { 'sql-3-3': URL1 })).toBe(lesson);
    expect(withVideo(lesson, {})).toBe(lesson);
    expect(withVideo(null, { 'sql-3-2': URL1 })).toBeNull();
    expect(withVideo({ id: 'sql-1-1' }, { 'sql-1-1': URL1 }).video).toEqual({ src: URL1, durationS: null });
  });

  it('B5: the detail map carries the real length; a bad entry is no video', () => {
    const map = { 'sql-3-2': { url: URL1, durationS: 312.4 }, 'sql-1-1': { url: URL1, durationS: null }, 'start-video': { url: URL1, durationS: 241 }, bad: { url: '' }, odd: { durationS: 4 } };
    expect(withVideo({ id: 'sql-3-2' }, map).video).toEqual({ src: URL1, durationS: 312.4 });
    expect(videoOf(map, 'sql-1-1')).toEqual({ url: URL1, durationS: null });
    expect(videoOf(map, 'start-video').durationS).toBe(241);
    expect(videoOf(map, 'bad')).toBeNull();
    expect(videoOf(map, 'odd')).toBeNull();
    expect(videoOf(map, 'none')).toBeNull();
    expect(videoOf({ x: { url: URL1, durationS: -3 } }, 'x').durationS).toBeNull();
  });
});
