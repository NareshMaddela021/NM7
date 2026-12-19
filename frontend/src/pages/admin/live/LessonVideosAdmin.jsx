// Admin -> Courses -> SQL -> Lesson videos (Plan AV; backend app/courses/videos.py, "jobs" access, every change audit
// logged). The Start here video "What is SQL, where it is used and why" first (start-video, Plan SQL-COURSE-FIX B7),
// then all 64 SQL lessons in course order (3.2 and the title), each with its video status: No video, or Uploaded
// with its size and date and a small preview player. Upload (file picker, or drag and drop a file onto the row) goes
// straight from this browser to the Cloudflare R2 bucket:
//   1 the file is checked here (MP4 or WebM, up to 500 MB) and its length read from a hidden video element
//   2 POST .../upload-url gives a PUT address signed for exactly that type and size (15 minutes)
//   3 the file is PUT to R2 with XMLHttpRequest, so the progress bar can follow upload.onprogress
//   4 PUT .../{lesson} saves it: the server checks the object in R2 and builds the public URL itself
// Replace uploads a new one the same way (the old file is deleted after the new one is saved); Remove asks first. Without
// the five R2 settings the page says "Video storage not set up" and shows no upload controls. Course mode and the
// lesson page then play the video instead of "Video coming soon" (lib/lessons/store.js loadVideoMap).
import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { Loading, day, http, useApi } from './common';
import { courseById } from '../../../lib/lessons';
import { START_HERE as DSA_START_HERE, lessonsInOrder as dsaLessons } from '../../../lib/dsacourse/order';
import '../../../styles/me-kit.css';
import '../../../styles/admin-jobs.css';

export const TYPES = ['video/mp4', 'video/webm'];
/** B7: the SQL course's Start here video (its id in content/sqlcourse/order.json; backend videos.START). */
export const START_ROW = { id: 'start-video', title: 'What is SQL, where it is used and why', start: true };
const label = (l) => (l.start ? 'Start here' : l.display || `${l.chapter}.${l.n}`);
/** PLAN DSA-BEGINNER: the DSA course's rows: its two Start here items with a video slot (the quick check has none)
 *  and every planned lesson in course order (written or not: a video can be uploaded before the lesson's content). */
export function dsaRows() {
  return [
    ...DSA_START_HERE.filter((s) => s.kind !== 'quiz').map((s) => ({ id: s.id, title: s.title, start: true })),
    ...dsaLessons().map((l) => ({ id: l.id, title: l.title, display: l.display })),
  ];
}
export const MAX_BYTES = 500 * 1024 * 1024;
const CORS_HINT = 'The upload was blocked before it reached storage. The bucket’s CORS rule must allow PUT from https://nm7.si (and https://www.nm7.si).';

/** "12.4 MB" */
export const sizeText = (n) => (n >= 1024 * 1024 * 1024 ? `${(n / 1024 ** 3).toFixed(2)} GB` : `${(n / 1024 / 1024).toFixed(1)} MB`);
/** "5:12" */
export const lengthText = (s) => { const n = Math.round(s || 0); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };

/** Why a file cannot be uploaded ('' when it can). */
export function fileProblem(file, max = MAX_BYTES) {
  if (!file) return 'Choose a video file.';
  if (!TYPES.includes(file.type)) return 'Only MP4 or WebM videos can be uploaded.';
  if (!file.size) return 'This file is empty.';
  if (file.size > max) return `This video is ${sizeText(file.size)}. The limit is 500 MB.`;
  return '';
}

/** The video's length in seconds, read in this browser (null when the browser cannot read it within 15 s). */
export function readDuration(file) {
  return new Promise((done) => {
    let url = '';
    try { url = URL.createObjectURL(file); } catch { done(null); return; }
    const el = document.createElement('video');
    let over = false;
    const finish = (v) => { if (over) return; over = true; clearTimeout(timer); URL.revokeObjectURL?.(url); el.removeAttribute('src'); done(Number.isFinite(v) && v > 0 ? v : null); };
    const timer = setTimeout(() => finish(null), 15000);
    el.preload = 'metadata';
    el.muted = true;
    el.onloadedmetadata = () => finish(el.duration);
    el.onerror = () => finish(null);
    el.src = url;
  });
}

/** PUTs the file to the signed address; onProgress(0..100). Resolves when stored, rejects with a clear message. */
export function putFile(url, file, headers, onProgress) {
  return new Promise((resolve, reject) => {
    const x = new XMLHttpRequest();
    x.open('PUT', url);
    Object.entries(headers || {}).forEach(([k, v]) => x.setRequestHeader(k, v));
    x.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100)); };
    x.onload = () => {
      if (x.status >= 200 && x.status < 300) { onProgress(100); resolve(); return; }
      reject(new Error(x.status === 403 ? 'Storage refused the upload (403). The upload address may have expired: try again.' : `Storage refused the upload (${x.status}). Please try again.`));
    };
    x.onerror = () => reject(new Error(typeof navigator !== 'undefined' && navigator.onLine === false ? 'No internet connection. Check the network and try again.' : `Network error or ${CORS_HINT}`));
    x.ontimeout = () => reject(new Error('The upload took too long. Check the network and try again.'));
    x.send(file);
  });
}

function Row({ course = 'sql', l, v, canUpload, busy, setBusy, onChanged }) {
  const toast = useToast();
  const pick = useRef(null);
  const [pct, setPct] = useState(null);
  const [err, setErr] = useState('');
  const [over, setOver] = useState(false);
  const mine = busy === l.id;
  const upload = async (file) => {
    const problem = fileProblem(file);
    if (problem) { setErr(problem); return; }
    if (busy) { setErr('Another upload is running. Wait for it to finish.'); return; }
    setErr(''); setBusy(l.id); setPct(0);
    try {
      const durationS = await readDuration(file);
      const base = `/api/admin/course-videos/${course}/${encodeURIComponent(l.id)}`;
      const up = await http(`${base}/upload-url`, { method: 'POST', body: { contentType: file.type, sizeBytes: file.size } });
      await putFile(up.uploadUrl, file, up.headers, setPct);
      await http(base, { method: 'PUT', body: { key: up.key, sizeBytes: file.size, durationS } });
      toast(v ? 'Video replaced' : 'Video uploaded');
      onChanged();
    } catch (e) {
      setErr(e.message || 'The upload did not work. Please try again.');
    } finally {
      setBusy(null); setPct(null);
      if (pick.current) pick.current.value = '';
    }
  };
  const remove = async () => {
    if (!window.confirm(`Remove the video of ${label(l)} ${l.title}? ${l.start ? 'Students will not see a video there until a new one is uploaded.' : 'Students will see "Video coming soon" again.'}`)) return;
    setErr(''); setBusy(l.id);
    try {
      await http(`/api/admin/course-videos/${course}/${encodeURIComponent(l.id)}`, { method: 'DELETE' });
      toast('Video removed');
      onChanged();
    } catch (e) { setErr(e.message || 'Could not remove it. Please try again.'); } finally { setBusy(null); }
  };
  const drop = canUpload ? {
    onDragOver: (e) => { e.preventDefault(); setOver(true); },
    onDragLeave: () => setOver(false),
    onDrop: (e) => { e.preventDefault(); setOver(false); const f = e.dataTransfer?.files?.[0]; if (f) upload(f); },
  } : {};
  return (
    <li className="card stack g8" style={{ padding: 12, outline: over ? '2px dashed #5b4bdb' : undefined, minWidth: 0 }} data-testid={`av-row-${l.id}`} {...drop}>
      <div className="row g8 wrap" style={{ alignItems: 'center', minWidth: 0 }}>
        <strong style={{ minWidth: 34 }}>{label(l)}</strong>
        <span style={{ flex: '1 1 180px', minWidth: 0, overflowWrap: 'anywhere' }}>{l.title}</span>
        <span className={`mchip ${v ? 'mchip-ok' : 'mchip-neutral'}`} data-testid={`av-status-${l.id}`}>
          {v ? `Uploaded · ${sizeText(v.sizeBytes)}${v.durationS ? ` · ${lengthText(v.durationS)}` : ''} · ${day(v.uploadedAt)}` : 'No video'}
        </span>
      </div>
      {v && <video className="av-preview" src={v.url} controls preload="none" style={{ width: 240, maxWidth: '100%', borderRadius: 8, background: '#000' }} data-testid={`av-preview-${l.id}`} />}
      {canUpload && (
        <div className="row g8 wrap" style={{ alignItems: 'center' }}>
          <input ref={pick} type="file" accept="video/mp4,video/webm" hidden onChange={(e) => upload(e.target.files?.[0])} data-testid={`av-file-${l.id}`} />
          <button type="button" className="btn btn-outline btn-sm" disabled={!!busy} onClick={() => pick.current?.click()} data-testid={`av-upload-${l.id}`}>{v ? 'Replace' : 'Upload'}</button>
          {v && <button type="button" className="btn btn-ghost btn-sm" disabled={!!busy} onClick={remove} data-testid={`av-remove-${l.id}`}>Remove</button>}
          {!mine && <span className="xs muted">or drop an MP4 or WebM file here</span>}
          {mine && pct !== null && (
            <span className="row g8" style={{ alignItems: 'center', flex: '1 1 160px' }}>
              <progress max={100} value={pct} style={{ flex: 1, minWidth: 80 }} aria-label={`Uploading ${l.title}`} data-testid={`av-progress-${l.id}`} />
              <span className="xs">{pct}%</span>
            </span>
          )}
        </div>
      )}
      {err && <span className="small" role="alert" style={{ color: '#b42318' }} data-testid={`av-error-${l.id}`}>{err}</span>}
    </li>
  );
}

/** /admin/practice-courses/sql/videos and (PLAN DSA-BEGINNER) /admin/practice-courses/dsa/videos */
export function LiveLessonVideos({ course = 'sql' }) {
  const st = useApi(`/api/admin/course-videos/${course}`);
  const [busy, setBusy] = useState(null);
  const lessons = course === 'dsa' ? dsaRows() : [START_ROW, ...(courseById('sql')?.lessons || [])];
  const starts = lessons.filter((l) => l.start).length;
  return (
    <div className="adx stack g16" style={{ minWidth: 0 }}>
      <Link className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} to="/admin/practice-courses">All courses</Link>
      <PageHead title={`${course === 'dsa' ? 'DSA' : 'SQL'} lesson videos`} sub="Upload each lesson’s video (MP4 or WebM, up to 500 MB). Students see it in place of “Video coming soon”." />
      <Loading st={st}>{(d) => {
        const n = Object.keys(d.videos || {}).length;
        return (
          <div className="stack g12">
            {!d.configured && (
              <div className="card stack g4" role="status" data-testid="av-not-configured">
                <strong>Video storage not set up</strong>
                <span className="small muted">Add R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET and R2_PUBLIC_BASE_URL in Render, then reload this page.</span>
              </div>
            )}
            <span className="small muted" data-testid="av-count">{n} of {lessons.length} videos uploaded ({starts === 1 ? 'the Start here video' : `${starts} Start here videos`} and {lessons.length - starts} lessons).</span>
            <ol className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }} data-testid="av-list">
              {lessons.map((l) => <Row key={l.id} course={course} l={l} v={d.videos?.[l.id] || null} canUpload={!!d.configured} busy={busy} setBusy={setBusy} onChanged={st.reload} />)}
            </ol>
          </div>
        );
      }}</Loading>
    </div>
  );
}
