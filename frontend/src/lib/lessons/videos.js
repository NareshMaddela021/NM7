// nm7 Courses (Plan AV): lesson videos an admin uploaded from Admin -> Courses -> SQL -> Lesson videos (backend
// app/courses/videos.py, kept in a Cloudflare R2 bucket). Course mode (mode/progress.js) and the lesson page lay the
// uploaded URL over the lesson as lesson.video.src, so "Video coming soon" and "No video" give way to the video.
// Plan SQL-COURSE-FIX B5: the map also carries each video's real length (the uploaded file's, read at upload), so the
// course menu, the lesson header and the player show it instead of a guessed "6 mins".
import { LIVE, http } from '../../services/http';

const videoMaps = new Map();
/** Admin's uploaded videos (Admin -> Courses -> SQL -> Lesson videos, stored in Cloudflare R2): { id: { url, durationS } }
 *  for the course's lessons and its Start here video, from GET /api/public/course-videos/<course>?detail=1, read once
 *  per course per page load (an older API's { id: url } is read too). Never fails and never waits long: without it (no
 *  API, an error, over 4 s) the lessons keep "Video coming soon". */
export function loadVideoMap(courseId) {
  if (!LIVE || !courseId) return Promise.resolve({});
  if (!videoMaps.has(courseId)) {
    const slow = new Promise((ok) => { setTimeout(() => ok(null), 4000); });
    videoMaps.set(courseId, Promise.race([http(`/api/public/course-videos/${encodeURIComponent(courseId)}?detail=1`), slow])
      .then((m) => { if (!m) videoMaps.delete(courseId); return m && typeof m === 'object' ? m : {}; }, () => { videoMaps.delete(courseId); return {}; }));
  }
  return videoMaps.get(courseId);
}
/** For tests: forget the video maps read. */
export const resetVideoMaps = () => videoMaps.clear();
/** One id's video from the map: { url, durationS } (durationS null when not known), or null. */
export function videoOf(map, id) {
  const v = typeof map?.[id] === 'string' ? { url: map[id] } : map?.[id];
  return v?.url && typeof v.url === 'string' ? { url: v.url, durationS: v.durationS > 0 ? +v.durationS : null } : null;
}
/** The lesson with its uploaded video as lesson.video.src (and its length as lesson.video.durationS when known; the
 *  course mode player and the Watch step use them). */
export const withVideo = (lesson, map) => {
  const v = videoOf(map, lesson?.id);
  return v ? { ...lesson, video: { ...lesson.video, src: v.url, durationS: v.durationS } } : lesson;
};
