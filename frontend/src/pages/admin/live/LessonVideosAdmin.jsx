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
// Upload many (top of the page): pick or drop many files, or a whole folder (sub-folders too). Each file goes to the
// lesson whose number starts its name ("12.5 Middle node.mp4" -> 12.5; "0.1 ..." and "0.2 ..." -> the first and second
// Start here video). The list shows each match, files that match no lesson, and lessons whose video is replaced; a file
// the same size as the lesson's current video is skipped. Then the files go one after another (the same steps as
// above), each retried once before it counts as failed, and the failed ones can be tried again at the end.
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { Loading, day, http, useApi } from './common';
import { courseById } from '../../../lib/lessons';
import { START_HERE as DSA_START_HERE, lessonsInOrder as dsaLessons } from '../../../lib/dsacourse/order';
import PY_ORDER from '../../../content/pycourse/order.json';
import JS_ORDER from '../../../content/jscourse/order.json';
import PE_ORDER from '../../../content/pecourse/order.json';
import GE_ORDER from '../../../content/gecourse/order.json';
import AG_ORDER from '../../../content/agcourse/order.json';
import PM_ORDER from '../../../content/pmcourse/order.json';
import DA_ORDER from '../../../content/dacourse/order.json';
import ST_ORDER from '../../../content/stcourse/order.json';
import PB_ORDER from '../../../content/pbcourse/order.json';
import EXCEL_ORDER from '../../../content/excelcourse/order.json';
import APT_ORDER from '../../../content/aptitudecourse/order.json';
import ML_ORDER from '../../../content/mlcourse/order.json';
import DL_ORDER from '../../../content/dlcourse/order.json';
import NL_ORDER from '../../../content/nlcourse/order.json';
import MLOPS_ORDER from '../../../content/mlopscourse/order.json';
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
const orderRows = (order) => [
  ...order.startHere.filter((s) => s.kind !== 'quiz').map((s) => ({ id: s.id, title: s.title, start: true })),
  ...order.chapters.flatMap((c) => c.lessons.map((l) => ({ id: l.id, title: l.title, display: l.display }))),
];
/** PLAN PY: the Python course's rows the same way: Start here 0.1 and 0.2, then all 76 lessons (Chapter 0 is 0.3 to
 *  0.7, so the numbers never clash): 78 video slots for Upload many. */
export const pyRows = () => orderRows(PY_ORDER);
/** The JavaScript course's rows, the same way: Start here 0.1 and 0.2, then all 75 lessons: 77 video slots. */
export const jsRows = () => orderRows(JS_ORDER);
/** The Prompt engineering course's rows: Start here 0.1 and 0.2 (no quick check), then all 39 lessons: 41 video slots. */
export const peRows = () => orderRows(PE_ORDER);
/** The GenAI engineering course's rows: Start here 0.1 and 0.2 (no quick check), then all 39 lessons: 41 video slots. */
export const geRows = () => orderRows(GE_ORDER);
/** The Agentic AI course's rows: Start here 0.1 and 0.2 (no quick check), then all 27 lessons: 29 video slots. */
export const agRows = () => orderRows(AG_ORDER);
/** The AI product management course's rows: Start here 0.1 and 0.2 (no quick check), then all 28 lessons: 30 video slots. */
export const pmRows = () => orderRows(PM_ORDER);
/** The Data analysis course's rows: Start here 0.1 and 0.2 (no quick check), then all 21 lessons: 23 video slots. */
export const daRows = () => orderRows(DA_ORDER);
/** The Statistics course's rows: Start here 0.1 and 0.2 (no quick check), then all 23 lessons: 25 video slots. */
export const stRows = () => orderRows(ST_ORDER);
/** The Power BI course's rows: Start here 0.1 and 0.2 (no quick check), then all 18 lessons: 20 video slots. */
export const pbRows = () => orderRows(PB_ORDER);
/** The Excel course's rows (PR EXCEL-L): Start here 0.1 and 0.2, then all 71 lessons (the 49 of the first Excel course
 *  keep their ids, so a video uploaded before stays with its lesson): 73 video slots. */
export const excelRows = () => orderRows(EXCEL_ORDER);
// PR APT-L: the Aptitude course, 120 lessons in 22 chapters, one video each (no Start here)
export const aptitudeRows = () => orderRows(APT_ORDER);
/** The Machine learning course's rows: Start here 0.1 to 0.4 (four videos, no quick check), then all 92 lessons of
 *  Chapters 1 to 20: 96 video slots. Files are named "<number> <title>.mp4", like "3.3 Gradient descent.mp4". */
export const mlRows = () => orderRows(ML_ORDER);
/** The Deep learning course's rows: Start here 0.1 to 0.4 (four videos, no quick check), then all 67 lessons of
 *  Chapters 1 to 17: 71 video slots. Files are named "<number> <title>.mp4", like "13.2 Self-attention step by step.mp4". */
export const dlRows = () => orderRows(DL_ORDER);
export const nlRows = () => orderRows(NL_ORDER);
/** The MLOps course's rows: Start here 0.1 to 0.3, then all 37 lessons: 40 video slots (a file name may drop a comma:
 *  Upload many matches the number). */
export const mlopsRows = () => orderRows(MLOPS_ORDER);
const COURSE_ROWS = { dsa: dsaRows, py: pyRows, js: jsRows, pe: peRows, ge: geRows, ag: agRows, pm: pmRows, da: daRows, st: stRows, pb: pbRows, excel: excelRows, aptitude: aptitudeRows, ml: mlRows, dl: dlRows, nl: nlRows, mlops: mlopsRows };
const COURSE_NAME = { sql: 'SQL', dsa: 'DSA', py: 'Python', js: 'JavaScript', pe: 'Prompt engineering', ge: 'GenAI engineering', ag: 'Agentic AI', pm: 'AI product management', da: 'Data analysis', st: 'Statistics', pb: 'Power BI', excel: 'Excel', aptitude: 'Aptitude', ml: 'Machine learning', dl: 'Deep learning', nl: 'NLP', mlops: 'MLOps' };
export const MAX_BYTES = 500 * 1024 * 1024;
const CORS_HINT = 'The upload was blocked before it reached storage. The bucket’s CORS rule must allow PUT from https://nm7.si (and https://www.nm7.si).';

/** "12.4 MB" */
export const sizeText = (n) => (n >= 1024 * 1024 * 1024 ? `${(n / 1024 ** 3).toFixed(2)} GB` : `${(n / 1024 / 1024).toFixed(1)} MB`);
/** "5:12" */
export const lengthText = (s) => { const n = Math.round(s || 0); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };

/** Why a file cannot be uploaded ('' when it can). */
export function fileProblem(file, max = MAX_BYTES, type = file?.type) {
  if (!file) return 'Choose a video file.';
  if (!TYPES.includes(type)) return 'Only MP4 or WebM videos can be uploaded.';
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

const EXT_TYPES = { mp4: 'video/mp4', m4v: 'video/mp4', webm: 'video/webm' };
const VIDEO_EXT = /\.(mp4|m4v|webm|mov|mkv|avi|wmv|flv|mpe?g|3gp|ogv)$/i;
const extOf = (name = '') => (name.match(/\.([a-z0-9]+)$/i)?.[1] || '').toLowerCase();
/** The file's video type: its own, or from its name when the browser gave none (some folder drops). */
export const videoType = (file) => file?.type || EXT_TYPES[extOf(file?.name)] || '';
/** A video file (by type or name); other files in a dropped folder are ignored. */
export const isVideoFile = (file) => /^video\//.test(file?.type || '') || VIDEO_EXT.test(file?.name || '');
/** The lesson number at the start of a file name, as "12.5" ("01.10 x.mp4" -> "1.10"), or ''. */
export function lessonNumber(name) {
  const m = String(name || '').match(/^\s*(\d+)\s*\.\s*(\d+)(?!\d)/);
  return m ? `${Number(m[1])}.${Number(m[2])}` : '';
}
/** Each row's number: the Start here rows are 0.1, 0.2, ... in order, lessons their shown number. */
export function rowNumbers(rows) {
  const map = new Map();
  let start = 0;
  rows.forEach((l) => {
    const key = l.start ? `0.${(start += 1)}` : lessonNumber(l.display || `${l.chapter}.${l.n}`);
    if (key && !map.has(key)) map.set(key, l);
  });
  return map;
}

/** What Upload many will do with these files:
 *  uploads [{ file, type, lesson, key, replaces }] in course order, same [{ file, lesson, key }] (already uploaded with
 *  exactly this size: skipped), unmatched [file], problems [{ file, reason }] (wrong type, too big, or two files with one number: neither is
 *  uploaded), ignored (files that are not videos). */
export function planBulk(files, rows, videos = {}, max = MAX_BYTES) {
  const byNumber = rowNumbers(rows);
  const order = new Map(rows.map((l, i) => [l.id, i]));
  const plan = { uploads: [], same: [], unmatched: [], problems: [], ignored: 0 };
  const count = new Map();
  files.forEach((f) => { const k = isVideoFile(f) && lessonNumber(f.name); if (k && byNumber.has(k)) count.set(k, (count.get(k) || 0) + 1); });
  [...files].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true })).forEach((file) => {
    if (!isVideoFile(file)) { plan.ignored += 1; return; }
    const key = lessonNumber(file.name);
    const lesson = key && byNumber.get(key);
    if (!lesson) { plan.unmatched.push(file); return; }
    if (count.get(key) > 1) { plan.problems.push({ file, reason: `${count.get(key)} files are numbered ${key}: keep only one of them and add it again.` }); return; }
    const type = videoType(file);
    const problem = fileProblem(file, max, type);
    if (problem) { plan.problems.push({ file, reason: problem }); return; }
    const v = videos[lesson.id];
    if (v && v.sizeBytes === file.size) { plan.same.push({ file, lesson, key }); return; }
    plan.uploads.push({ file, type, lesson, key, replaces: !!v });
  });
  plan.uploads.sort((a, b) => order.get(a.lesson.id) - order.get(b.lesson.id));
  return plan;
}

/** Runs work(item) for each item, one after another; a failed item is tried once more before it counts as failed.
 *  hooks.onStart(item, index), hooks.onDone(item, index, error|null). Resolves to [{ item, error }] of the failed ones. */
export async function runQueue(items, work, hooks = {}) {
  const failed = [];
  for (let i = 0; i < items.length; i += 1) {
    const item = items[i];
    hooks.onStart?.(item, i);
    let error = null;
    try { await work(item, 1); } catch {
      try { await work(item, 2); } catch (e2) { error = e2 || new Error('The upload did not work.'); }
    }
    if (error) failed.push({ item, error });
    hooks.onDone?.(item, i, error);
  }
  return failed;
}

/** The files of a drop, walking dropped folders and their sub-folders (webkitGetAsEntry where the browser has it). */
export async function filesFromDrop(dt) {
  const items = [...(dt?.items || [])];
  const entries = items.map((it) => (it.kind === 'file' && it.webkitGetAsEntry ? it.webkitGetAsEntry() : null));
  if (!entries.length || entries.some((e) => !e)) return [...(dt?.files || [])];
  const out = [];
  const walk = async (entry) => {
    if (entry.isFile) {
      try { out.push(await new Promise((ok, no) => entry.file(ok, no))); } catch { /* unreadable file: left out */ }
      return;
    }
    if (!entry.isDirectory) return;
    const reader = entry.createReader();
    for (;;) {
      // readEntries returns the folder in batches (100 in Chrome) until an empty one
      const batch = await new Promise((ok, no) => reader.readEntries(ok, no)).catch(() => []);
      if (!batch.length) break;
      for (const e of batch) await walk(e);
    }
  };
  for (const e of entries) await walk(e);
  return out;
}

/** The upload of one lesson's video: signed address, PUT to R2 with progress, then the save. */
export async function uploadVideo(course, lessonId, file, type, onProgress) {
  const durationS = await readDuration(file);
  const base = `/api/admin/course-videos/${course}/${encodeURIComponent(lessonId)}`;
  const up = await http(`${base}/upload-url`, { method: 'POST', body: { contentType: type, sizeBytes: file.size } });
  await putFile(up.uploadUrl, file, up.headers, onProgress);
  await http(base, { method: 'PUT', body: { key: up.key, sizeBytes: file.size, durationS } });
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
      await uploadVideo(course, l.id, file, file.type, setPct);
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

const rowName = (l) => `${label(l)} ${l.title}`;
const listBox = { margin: 0, paddingLeft: 18, maxHeight: 220, overflowY: 'auto' };

/** Upload many: pick or drop many files (or a folder), check the matches, then upload them one after another. */
function BulkUpload({ course, rows, videos, busy, setBusy, onFinished }) {
  const pick = useRef(null);
  const [over, setOver] = useState(false);
  const [plan, setPlan] = useState(null);
  const [run, setRun] = useState(null); // { total, index, name, pct }
  const [result, setResult] = useState(null); // { done, failed: [{ item, error }] }
  const [err, setErr] = useState('');
  const running = !!run;
  useEffect(() => {
    if (!running) return undefined;
    const warn = (e) => { e.preventDefault(); e.returnValue = ''; return ''; };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [running]);

  const choose = (files) => {
    if (busy) { setErr('Another upload is running. Wait for it to finish.'); return; }
    const list = [...(files || [])];
    if (!list.length) return;
    setErr(''); setResult(null);
    setPlan(planBulk(list, rows, videos));
  };
  const start = async (items) => {
    if (!items.length || busy) return;
    setBusy('bulk'); setPlan(null); setResult(null); setErr('');
    setRun({ total: items.length, index: 0, name: items[0].file.name, pct: 0 });
    let done = 0;
    const failed = await runQueue(items, (it) => uploadVideo(course, it.lesson.id, it.file, it.type, (pct) => setRun((r) => (r ? { ...r, pct } : r))), {
      onStart: (it, i) => setRun({ total: items.length, index: i, name: it.file.name, pct: 0 }),
      onDone: (it, i, e) => { if (!e) done += 1; },
    });
    setRun(null); setBusy(null);
    setResult({ done, total: items.length, failed });
    onFinished();
  };

  const dropProps = {
    onDragOver: (e) => { e.preventDefault(); if (!busy) setOver(true); },
    onDragLeave: () => setOver(false),
    onDrop: async (e) => { e.preventDefault(); setOver(false); if (busy) { setErr('Another upload is running. Wait for it to finish.'); return; } choose(await filesFromDrop(e.dataTransfer)); },
  };
  return (
    <section className="card stack g8" style={{ padding: 12, minWidth: 0 }} data-testid="av-bulk">
      <strong>Upload many</strong>
      <div
        className="stack g8"
        style={{ padding: 16, border: `2px dashed ${over ? '#5b4bdb' : '#c8c8d0'}`, borderRadius: 8, alignItems: 'flex-start' }}
        data-testid="av-bulk-drop"
        {...dropProps}
      >
        <span className="small muted">Drop many video files or a whole folder here, or choose files. Each file goes to the lesson whose number starts its name: “1.1 print.mp4” goes to 1.1, “0.1 …” and “0.2 …” to the Start here videos.</span>
        <input ref={pick} type="file" accept="video/mp4,video/webm" multiple hidden onChange={(e) => { choose(e.target.files); e.target.value = ''; }} data-testid="av-bulk-file" />
        <button type="button" className="btn btn-outline btn-sm" disabled={!!busy} onClick={() => pick.current?.click()} data-testid="av-bulk-pick">Choose files</button>
      </div>
      {err && <span className="small" role="alert" style={{ color: '#b42318' }} data-testid="av-bulk-error">{err}</span>}

      {plan && (
        <div className="stack g8" data-testid="av-bulk-plan">
          <span className="small" data-testid="av-bulk-summary">
            {plan.uploads.length} to upload
            {plan.uploads.some((u) => u.replaces) ? ` (${plan.uploads.filter((u) => u.replaces).length} replace a video)` : ''}
            {plan.same.length ? `, ${plan.same.length} already uploaded with the same size (skipped)` : ''}
            {plan.unmatched.length ? `, ${plan.unmatched.length} match no lesson` : ''}
            {plan.problems.length ? `, ${plan.problems.length} cannot be uploaded` : ''}
            {plan.ignored ? `, ${plan.ignored} not video files (ignored)` : ''}.
          </span>
          {plan.uploads.length > 0 && (
            <ul className="small" style={listBox} data-testid="av-bulk-matches">
              {plan.uploads.map((u) => (
                <li key={u.lesson.id} data-testid={`av-bulk-match-${u.lesson.id}`}>{u.file.name} -&gt; {rowName(u.lesson)}{u.replaces ? ' (replaces the current video)' : ''}</li>
              ))}
            </ul>
          )}
          {plan.unmatched.length > 0 && (
            <div className="stack g4" data-testid="av-bulk-unmatched">
              <strong className="small">Match no lesson (not uploaded)</strong>
              <ul className="small" style={listBox}>{plan.unmatched.map((f) => <li key={f.name}>{f.name}</li>)}</ul>
            </div>
          )}
          {plan.problems.length > 0 && (
            <div className="stack g4" data-testid="av-bulk-problems">
              <strong className="small">Cannot be uploaded</strong>
              <ul className="small" style={listBox}>{plan.problems.map((p) => <li key={p.file.name}>{p.file.name}: {p.reason}</li>)}</ul>
            </div>
          )}
          {plan.same.length > 0 && (
            <div className="stack g4" data-testid="av-bulk-same">
              <strong className="small">Already uploaded with the same size (skipped)</strong>
              <ul className="small" style={listBox}>{plan.same.map((x) => <li key={x.lesson.id}>{x.file.name} -&gt; {rowName(x.lesson)}</li>)}</ul>
            </div>
          )}
          <div className="row g8 wrap">
            <button type="button" className="btn btn-primary btn-sm" disabled={!plan.uploads.length || !!busy} onClick={() => start(plan.uploads)} data-testid="av-bulk-start">
              Upload {plan.uploads.length} {plan.uploads.length === 1 ? 'video' : 'videos'}
            </button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setPlan(null)} data-testid="av-bulk-cancel">Cancel</button>
          </div>
        </div>
      )}

      {run && (
        <div className="stack g4" role="status" data-testid="av-bulk-running">
          <span className="small" data-testid="av-bulk-overall">Uploading {run.index + 1} of {run.total}. Keep this page open until it finishes.</span>
          <progress max={run.total} value={run.index} aria-label="Videos uploaded" style={{ width: '100%' }} />
          <span className="row g8" style={{ alignItems: 'center' }}>
            <span className="xs" style={{ flex: '1 1 auto', minWidth: 0, overflowWrap: 'anywhere' }}>{run.name}</span>
            <progress max={100} value={run.pct} style={{ flex: '0 1 160px', minWidth: 80 }} aria-label={`Uploading ${run.name}`} data-testid="av-bulk-progress" />
            <span className="xs" data-testid="av-bulk-pct">{run.pct}%</span>
          </span>
        </div>
      )}

      {result && (
        <div className="stack g4" role="status" data-testid="av-bulk-result">
          <span className="small">{result.done} of {result.total} uploaded.{result.failed.length ? ` ${result.failed.length} failed (each was tried twice):` : ''}</span>
          {result.failed.length > 0 && (
            <>
              <ul className="small" style={listBox} data-testid="av-bulk-failed">
                {result.failed.map(({ item, error }) => <li key={item.lesson.id}>{item.file.name} -&gt; {rowName(item.lesson)}: {error?.message || 'The upload did not work.'}</li>)}
              </ul>
              <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} disabled={!!busy} onClick={() => start(result.failed.map((f) => f.item))} data-testid="av-bulk-retry">Retry failed</button>
            </>
          )}
        </div>
      )}
    </section>
  );
}

/** /admin/practice-courses/sql/videos, (PLAN DSA-BEGINNER) /admin/practice-courses/dsa/videos, (PLAN PY)
 *  /admin/practice-courses/py/videos, /admin/practice-courses/js/videos, /admin/practice-courses/pe/videos and
 *  /admin/practice-courses/ge/videos, /admin/practice-courses/ag/videos, /admin/practice-courses/pm/videos and /admin/practice-courses/pb/videos */
export function LiveLessonVideos({ course = 'sql' }) {
  const st = useApi(`/api/admin/course-videos/${course}`);
  const [busy, setBusy] = useState(null);
  const lessons = COURSE_ROWS[course] ? COURSE_ROWS[course]() : [START_ROW, ...(courseById('sql')?.lessons || [])];
  const starts = lessons.filter((l) => l.start).length;
  // the last data seen: Upload many stays on the page (with its results) while the list reloads
  const last = useRef(null);
  if (st.data) last.current = st.data;
  return (
    <div className="adx stack g16" style={{ minWidth: 0 }}>
      <Link className="btn btn-ghost btn-sm" style={{ alignSelf: 'flex-start' }} to="/admin/practice-courses">All courses</Link>
      <PageHead title={`${COURSE_NAME[course] || 'SQL'} lesson videos`} sub="Upload each lesson’s video (MP4 or WebM, up to 500 MB). Students see it in place of “Video coming soon”." />
      {last.current?.configured && <BulkUpload course={course} rows={lessons} videos={last.current.videos || {}} busy={busy} setBusy={setBusy} onFinished={st.reload} />}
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
