// @vitest-environment happy-dom
// Plan AV: course mode's Video screen plays the video an admin uploaded (lesson.video.src laid over the lesson by
// loadLessonData from GET /api/public/course-videos/sql) and keeps "Video coming soon" for a lesson without one.
// Fake URLs only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const vids = { map: {} };
vi.mock('../../../../lib/lessons/videos', async (real) => ({ ...(await real()), loadVideoMap: vi.fn(async () => vids.map) }));
vi.mock('./ModePlayground', () => ({ default: () => <div data-testid="pg-stub" /> }));
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => ({ done: {} }), finishLesson: vi.fn(), loadOverrides: async () => null }));

const { default: VideoScreen } = await import('./VideoScreen');
const { loadLessonData, _resetLessonData } = await import('./progress');
const URL1 = 'https://pub-fake.r2.dev/courses/sql/sql-3-2/1797584017000.mp4';

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const show = async (lessonId) => {
  const data = await loadLessonData(lessonId);
  const item = { kind: 'video', key: `${lessonId}:video`, title: data.lesson.title, minutes: 6 };
  await act(async () => { root.render(<VideoScreen item={item} lr={{ data, state: {} }} phone={false} />); });
  return data;
};

beforeEach(() => {
  _resetLessonData(); vids.map = {};
  try { localStorage.clear(); } catch { /* none */ }
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('course mode Video screen with an uploaded video', () => {
  it('plays the uploaded file instead of Video coming soon', async () => {
    vids.map = { 'sql-3-2': URL1 };
    const data = await show('sql-3-2');
    expect(data.lesson.video.src).toBe(URL1);
    expect(q('cm-video-soon')).toBeNull();
    expect(q('cm-video-el').getAttribute('src')).toBe(URL1);
    expect(q('cm-play').disabled).toBe(false);
  });

  it('a lesson without one keeps the placeholder', async () => {
    vids.map = { 'sql-3-3': URL1 };
    await show('sql-3-2');
    expect(q('cm-video-soon')).not.toBeNull();
    expect(q('cm-video-el')).toBeNull();
    expect(q('cm-play').disabled).toBe(true);
  });
});
