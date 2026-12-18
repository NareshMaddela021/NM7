// nm7 Courses (Plan AV): lesson videos an admin uploaded from Admin -> Courses -> SQL -> Lesson videos (backend
// app/courses/videos.py, kept in a Cloudflare R2 bucket). Course mode (mode/progress.js) and the lesson page lay the
// uploaded URL over the lesson as lesson.video.src, so "Video coming soon" and "No video" give way to the video.
import { LIVE, http } from '../../services/http';

const videoMaps = new Map();
/** Admin's uploaded lesson videos (Admin -> Courses -> SQL -> Lesson videos, stored in Cloudflare R2): { lessonId: url }
 *  from GET /api/public/course-videos/<course>, read once per course per page load. Never fails and never waits long:
 *  without it (no API, an error, over 4 s) the lessons keep "Video coming soon". */
export function loadVideoMap(courseId) {
  if (!LIVE || !courseId) return Promise.resolve({});
  if (!videoMaps.has(courseId)) {
    const slow = new Promise((ok) => { setTimeout(() => ok(null), 4000); });
    videoMaps.set(courseId, Promise.race([http(`/api/public/course-videos/${encodeURIComponent(courseId)}`), slow])
      .then((m) => { if (!m) videoMaps.delete(courseId); return m && typeof m === 'object' ? m : {}; }, () => { videoMaps.delete(courseId); return {}; }));
  }
  return videoMaps.get(courseId);
}
/** For tests: forget the video maps read. */
export const resetVideoMaps = () => videoMaps.clear();
/** The lesson with its uploaded video as lesson.video.src (the course mode player and the Watch step use it). */
export const withVideo = (lesson, map) => (lesson && typeof map?.[lesson.id] === 'string' && map[lesson.id]
  ? { ...lesson, video: { ...(lesson.video || {}), src: map[lesson.id] } } : lesson);
