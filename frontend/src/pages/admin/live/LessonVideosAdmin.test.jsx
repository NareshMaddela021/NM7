// @vitest-environment happy-dom
// Admin -> Courses -> SQL -> Lesson videos (Plan AV): the link from the SQL course card, all 64 lessons in course order
// with their status (No video / Uploaded with size, length and date), an upload from the file picker (the signed address,
// the PUT to R2 with its progress bar, then the save with the size and the length read in the browser), drag and drop,
// the clear errors (wrong type, too big, CORS or network), Replace, Remove asking first, and "Video storage not set
// up" with no upload controls. R2 and the browser's video element are stand-ins; fake URLs only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
const api = { configured: true, videos: {} };
const KEY = 'courses/sql/sql-1-2/1797584017000.mp4';
vi.mock('../../../components/ui', async (real) => ({ ...(await real()), useToast: () => () => {} }));
vi.mock('../../../services/http', async (real) => {
  const mod = await real();
  return {
    ...mod,
    http: vi.fn(async (url, opts = {}) => {
      calls.push({ url, method: opts.method || 'GET', body: opts.body });
      if (url === '/api/admin/course-videos/sql' || url === '/api/admin/course-videos/dsa') return { configured: api.configured, maxBytes: 500 * 1024 * 1024, types: ['video/mp4', 'video/webm'], videos: api.videos };
      if (url.endsWith('/upload-url')) return { uploadUrl: 'https://fakeaccount.r2.cloudflarestorage.com/nm7-course-videos/x?X-Amz-Signature=abc', key: KEY, headers: { 'Content-Type': opts.body.contentType }, expiresIn: 900 };
      if (url === '/api/admin/lessons') return { courses: [{ id: 'sql', planned: 64, students: 0, lessons: [] }], overrides: {} };
      return {};
    }),
  };
});

const { LiveLessonVideos, fileProblem, sizeText, lessonNumber, rowNumbers, planBulk, runQueue, filesFromDrop, dsaRows, pyRows, jsRows, peRows, geRows, agRows, pmRows, daRows, stRows, mlRows, dlRows, nlRows, mlopsRows, pbRows, excelRows, aptitudeRows, START_ROW } = await import('./LessonVideosAdmin');
const APT_VIDEOS = (await import('../../../content/aptitudecourse/videos.txt?raw')).default.split('\n').filter(Boolean);
const ML_VIDEOS = (await import('../../../content/mlcourse/videos.txt?raw')).default.split('\n').filter(Boolean);
const DL_VIDEOS = (await import('../../../content/dlcourse/videos.txt?raw')).default.split('\n').filter(Boolean);
const NL_VIDEOS = (await import('../../../content/nlcourse/videos.txt?raw')).default.split('\n').filter(Boolean);
const MLOPS_VIDEOS = (await import('../../../content/mlopscourse/videos.txt?raw')).default.split('\n').filter(Boolean);
const { LiveLessons } = await import('./LessonsAdmin');
const { courseById } = await import('../../../lib/lessons');

/** XMLHttpRequest stand-in: the test drives progress, success and failure. */
class FakeXHR {
  static last = null;
  constructor() { this.upload = {}; this.headers = {}; this.status = 0; FakeXHR.last = this; }
  open(method, url) { this.method = method; this.url = url; }
  setRequestHeader(k, v) { this.headers[k] = v; }
  send(body) { this.body = body; }
}

let host; let root; let realCreate;
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const flush = async () => { for (let i = 0; i < 6; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
const show = async (el = <LiveLessonVideos />) => { await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); }); await flush(); };
const MB = 1024 * 1024;
const fakeFile = (type = 'video/mp4', size = 12 * MB, name = 'lesson.mp4') => ({ name, type, size });
const drop = async (id, file) => {
  await act(async () => {
    const e = new Event('drop', { bubbles: true, cancelable: true });
    Object.defineProperty(e, 'dataTransfer', { value: { files: [file] } });
    $(id).dispatchEvent(e);
  });
  await flush();
};
const pick = async (lesson, file) => {
  const input = $(`av-file-${lesson}`);
  Object.defineProperty(input, 'files', { value: [file], configurable: true });
  await act(async () => { input.dispatchEvent(new Event('change', { bubbles: true })); });
  await flush();
};

beforeEach(() => {
  calls.length = 0;
  api.configured = true;
  api.videos = { 'sql-3-2': { lessonId: 'sql-3-2', url: 'https://pub-fake.r2.dev/courses/sql/sql-3-2/1.mp4', key: 'courses/sql/sql-3-2/1.mp4', sizeBytes: 12 * MB, durationS: 312.4, uploadedAt: '2026-12-15T10:00:00Z' } };
  FakeXHR.last = null;
  vi.stubGlobal('XMLHttpRequest', FakeXHR);
  URL.createObjectURL = () => 'blob:fake';
  URL.revokeObjectURL = () => {};
  realCreate = document.createElement.bind(document);
  // the hidden video element that reads the length: loadedmetadata with 312.4 s
  vi.spyOn(document, 'createElement').mockImplementation((tag, ...rest) => {
    const el = realCreate(tag, ...rest);
    if (tag !== 'video') return el;
    // React sets a video's src as an attribute; only readDuration assigns the property
    Object.defineProperty(el, 'duration', { get: () => 312.4 });
    Object.defineProperty(el, 'src', { set() { setTimeout(() => el.onloadedmetadata?.(), 0); }, get: () => '' });
    return el;
  });
  host = realCreate('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

describe('Admin lesson videos', () => {
  it('the SQL course card links to Lesson videos', async () => {
    await show(<LiveLessons />);
    expect($('ad-ls-videos').getAttribute('href')).toBe('/admin/practice-courses/sql/videos');
  });

  it('lists the Start here video first, then all 64 SQL lessons in course order with their status', async () => {
    await show();
    const ids = [...$('av-list').querySelectorAll('[data-testid^="av-row-"]')].map((r) => r.dataset.testid.slice(7));
    const course = courseById('sql').lessons;
    expect(ids).toEqual(['start-video', ...course.map((l) => l.id)]);
    expect(ids.length).toBe(65);
    // Plan SQL-COURSE-FIX B7: the Start here video has its own upload slot
    expect($('av-row-start-video').textContent).toContain('Start here');
    expect($('av-row-start-video').textContent).toContain('What is SQL, where it is used and why');
    expect($('av-status-start-video').textContent).toBe('No video');
    expect($('av-upload-start-video').textContent).toBe('Upload');
    expect($('av-row-sql-1-1').textContent).toContain('1.1');
    const l32 = course.find((l) => l.id === 'sql-3-2');
    expect($('av-row-sql-3-2').textContent).toContain(`${l32.chapter}.${l32.n}${l32.title}`);
    expect($('av-status-sql-3-2').textContent).toBe('Uploaded · 12.0 MB · 5:12 · 15 Dec 2026');
    expect($('av-status-sql-1-1').textContent).toBe('No video');
    expect($('av-preview-sql-3-2').getAttribute('src')).toBe(api.videos['sql-3-2'].url);
    expect($('av-preview-sql-1-1')).toBeNull();
    expect($('av-upload-sql-3-2').textContent).toBe('Replace');
    expect($('av-upload-sql-1-1').textContent).toBe('Upload');
    expect($('av-count').textContent).toBe('1 of 65 videos uploaded (the Start here video and 64 lessons).');
    expect($('av-not-configured')).toBeNull();
  });

  it('uploads from the file picker: signed address, PUT with progress, then the save', async () => {
    await show();
    await pick('sql-1-2', fakeFile());
    expect(calls.at(-1)).toEqual({ url: '/api/admin/course-videos/sql/sql-1-2/upload-url', method: 'POST', body: { contentType: 'video/mp4', sizeBytes: 12 * MB } });
    const x = FakeXHR.last;
    expect(x.method).toBe('PUT');
    expect(x.url).toContain('r2.cloudflarestorage.com');
    expect(x.headers).toEqual({ 'Content-Type': 'video/mp4' });
    await act(async () => { x.upload.onprogress({ lengthComputable: true, loaded: 6 * MB, total: 12 * MB }); });
    expect($('av-progress-sql-1-2').value).toBe(50);
    expect($('av-upload-sql-3-2').disabled).toBe(true); // one upload at a time
    x.status = 200;
    await act(async () => { x.onload(); });
    await flush();
    const save = calls.find((c) => c.method === 'PUT');
    expect(save).toEqual({ url: '/api/admin/course-videos/sql/sql-1-2', method: 'PUT', body: { key: KEY, sizeBytes: 12 * MB, durationS: 312.4 } });
    expect(calls.at(-1)).toEqual({ url: '/api/admin/course-videos/sql', method: 'GET', body: undefined }); // reloaded
    expect($('av-progress-sql-1-2')).toBeNull();
    expect($('av-error-sql-1-2')).toBeNull();
  });

  it('drag and drop onto a row uploads that lesson', async () => {
    await show();
    await drop('av-row-sql-2-1', fakeFile('video/webm', 3 * MB, 'clip.webm'));
    expect(calls.at(-1).url).toBe('/api/admin/course-videos/sql/sql-2-1/upload-url');
    expect(calls.at(-1).body).toEqual({ contentType: 'video/webm', sizeBytes: 3 * MB });
  });

  it('B7: the Start here row uploads to start-video', async () => {
    await show();
    await pick('start-video', fakeFile());
    expect(calls.at(-1)).toEqual({ url: '/api/admin/course-videos/sql/start-video/upload-url', method: 'POST', body: { contentType: 'video/mp4', sizeBytes: 12 * MB } });
  });

  it('clear errors: wrong type, too big, CORS or network', async () => {
    await show();
    await drop('av-row-sql-1-3', fakeFile('video/quicktime'));
    expect($('av-error-sql-1-3').textContent).toBe('Only MP4 or WebM videos can be uploaded.');
    await drop('av-row-sql-1-3', fakeFile('video/mp4', 501 * MB));
    expect($('av-error-sql-1-3').textContent).toBe('This video is 501.0 MB. The limit is 500 MB.');
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([]); // nothing sent
    await drop('av-row-sql-1-3', fakeFile());
    await act(async () => { FakeXHR.last.onerror(); });
    await flush();
    expect($('av-error-sql-1-3').textContent).toContain('CORS rule must allow PUT from https://nm7.si');
    expect(calls.some((c) => c.method === 'PUT')).toBe(false); // never saved
    await drop('av-row-sql-1-3', fakeFile());
    FakeXHR.last.status = 403;
    await act(async () => { FakeXHR.last.onload(); });
    await flush();
    expect($('av-error-sql-1-3').textContent).toContain('Storage refused the upload (403)');
  });

  it('Remove asks first; Replace uploads over the old one', async () => {
    await show();
    const confirm = vi.fn(() => false);
    vi.stubGlobal('confirm', confirm); // window.confirm
    await act(async () => { $('av-remove-sql-3-2').click(); });
    await flush();
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(confirm.mock.calls[0][0]).toContain('Video coming soon');
    expect(calls.some((c) => c.method === 'DELETE')).toBe(false);
    confirm.mockImplementation(() => true);
    await act(async () => { $('av-remove-sql-3-2').click(); });
    await flush();
    expect(calls.find((c) => c.method === 'DELETE')).toEqual({ url: '/api/admin/course-videos/sql/sql-3-2', method: 'DELETE', body: undefined });
    await pick('sql-3-2', fakeFile('video/mp4', 20 * MB));
    expect(calls.at(-1).url).toBe('/api/admin/course-videos/sql/sql-3-2/upload-url');
  });

  it('storage not set up: the message and no upload controls', async () => {
    api.configured = false;
    await show();
    expect($('av-not-configured').textContent).toContain('Video storage not set up');
    expect($('av-not-configured').textContent).toContain('R2_PUBLIC_BASE_URL');
    expect(host.querySelector('[data-testid^="av-upload-"]')).toBeNull();
    expect(host.querySelector('[data-testid^="av-remove-"]')).toBeNull();
    expect(host.querySelector('input[type="file"]')).toBeNull();
    expect($('av-status-sql-3-2').textContent).toContain('Uploaded'); // the list still shows what is there
  });

  it('checks a file before sending it', () => {
    expect(fileProblem(fakeFile())).toBe('');
    expect(fileProblem(fakeFile('video/webm', 500 * MB))).toBe('');
    expect(fileProblem(fakeFile('video/mp4', 0))).toBe('This file is empty.');
    expect(fileProblem(null)).toBe('Choose a video file.');
    expect(sizeText(1536 * MB)).toBe('1.50 GB');
  });
});

// Upload many: the file name -> lesson matching, the plan shown before uploading, the queue (one after another, one
// retry, carry on), folder drops with sub-folders, and the whole flow on the DSA page.
describe('Upload many', () => {
  const dsa = () => dsaRows();
  const idOf = (display) => dsa().find((l) => l.display === display).id;

  it('reads the lesson number at the start of a file name', () => {
    expect(lessonNumber('1.1 print.mp4')).toBe('1.1');
    expect(lessonNumber('12.5 Middle node and cycle detection.mp4')).toBe('12.5');
    expect(lessonNumber('1.10 loops.mp4')).toBe('1.10');
    expect(lessonNumber('01.02 x.webm')).toBe('1.2');
    expect(lessonNumber('  0.1 What is DSA.mp4')).toBe('0.1');
    expect(lessonNumber('1.1.mp4')).toBe('1.1');
    expect(lessonNumber('intro 1.1.mp4')).toBe('');
    expect(lessonNumber('print.mp4')).toBe('');
    expect(lessonNumber('12 x.mp4')).toBe('');
  });

  it('numbers the rows: Start here 0.1, 0.2, then each lesson as shown (1.1 and 1.10 apart)', () => {
    const m = rowNumbers(dsa());
    expect(m.get('0.1').id).toBe('dsa-start-what');
    expect(m.get('0.2').id).toBe('dsa-start-how');
    expect(m.has('0.3')).toBe(false); // the quick check has no video
    expect(m.get('1.1').display).toBe('1.1');
    expect(m.get('1.10').display).toBe('1.10');
    expect(m.get('12.5').display).toBe('12.5');
    // SQL: one Start here video, lessons as chapter.n
    const sql = rowNumbers([START_ROW, ...courseById('sql').lessons]);
    expect(sql.get('0.1').id).toBe('start-video');
    expect(sql.get('1.1').id).toBe('sql-1-1');
  });

  it('Python: 78 video slots, Start here 0.1 and 0.2, Chapter 0 lessons 0.3 to 0.7 (PLAN PY)', () => {
    const rows = pyRows();
    expect(rows).toHaveLength(78);
    const m = rowNumbers(rows);
    expect(m.size).toBe(78);
    expect(m.get('0.1').id).toBe('py-start-what');
    expect(m.get('0.2').id).toBe('py-start-how');
    expect(m.get('0.3').id).toBe('py-0-3');
    expect(m.get('0.7').id).toBe('py-0-7');
    expect(m.get('4.2').id).toBe('py-4-2');
    expect(m.get('14.6').id).toBe('py-14-6');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.2 How to learn.mp4'), fakeFile('video/mp4', 50 * MB, '0.5 Flowcharts.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['py-start-how', 'py-0-5']);
  });

  it('JavaScript: 77 video slots, Start here 0.1 and 0.2, Chapter 0 lessons 0.3 to 0.7, every lesson for Upload many', () => {
    const rows = jsRows();
    expect(rows).toHaveLength(77);
    const m = rowNumbers(rows);
    expect(m.size).toBe(77);
    expect(m.get('0.1').id).toBe('js-start-what');
    expect(m.get('0.2').id).toBe('js-start-how');
    expect(m.get('0.3').id).toBe('js-0-3');
    expect(m.get('0.7').id).toBe('js-0-7');
    expect(m.get('2.6').id).toBe('js-2-6');
    expect(m.get('13.4').id).toBe('js-13-4');
    expect(m.get('14.6').id).toBe('js-14-6');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.1 What JavaScript is.mp4'), fakeFile('video/mp4', 50 * MB, '10.3 reduce.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['js-start-what', 'js-10-3']);
  });

  it('Prompt engineering: 41 video slots, Start here 0.1 and 0.2, then Chapters 1 to 10, every lesson for Upload many', () => {
    const rows = peRows();
    expect(rows).toHaveLength(41);
    const m = rowNumbers(rows);
    expect(m.size).toBe(41);
    expect(m.get('0.1').id).toBe('pe-start-what');
    expect(m.get('0.2').id).toBe('pe-start-how');
    expect(m.get('1.1').id).toBe('pe-1-1');
    expect(m.get('2.4').id).toBe('pe-2-4');
    expect(m.get('7.3').id).toBe('pe-7-3');
    expect(m.get('9.5').id).toBe('pe-9-5');
    expect(m.get('10.1').id).toBe('pe-10-1');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.1 What AI, LLMs and chatbots are.mp4'), fakeFile('video/mp4', 50 * MB, '6.4 Prompt injection.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['pe-start-what', 'pe-6-4']);
  });

  it('GenAI engineering: 41 video slots, Start here 0.1 and 0.2, then Chapters 1 to 11, every lesson for Upload many', () => {
    const rows = geRows();
    expect(rows).toHaveLength(41);
    const m = rowNumbers(rows);
    expect(m.size).toBe(41);
    expect(m.get('0.1').id).toBe('ge-start-what');
    expect(m.get('0.2').id).toBe('ge-start-how');
    expect(m.get('1.1').id).toBe('ge-1-1');
    expect(m.get('7.2').id).toBe('ge-7-2');
    expect(m.get('10.3').id).toBe('ge-10-3');
    expect(m.get('11.1').id).toBe('ge-11-1');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.2 Tools, keys and setup.mp4'), fakeFile('video/mp4', 50 * MB, '7.2 Chat with a PDF.mp4'), fakeFile('video/mp4', 50 * MB, '11.1 Capstone: doubt-solver bot.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['ge-start-how', 'ge-7-2', 'ge-11-1']);
  });

  it('Agentic AI: 29 video slots, Start here 0.1 and 0.2, then Chapters 1 to 9, every lesson for Upload many', () => {
    const rows = agRows();
    expect(rows).toHaveLength(29);
    const m = rowNumbers(rows);
    expect(m.size).toBe(29);
    expect(m.get('0.1').id).toBe('ag-start-what');
    expect(m.get('0.2').id).toBe('ag-start-kinds');
    expect(m.get('1.1').id).toBe('ag-1-1');
    expect(m.get('3.1').id).toBe('ag-3-1');
    expect(m.get('5.4').id).toBe('ag-5-4');
    expect(m.get('9.2').id).toBe('ag-9-2');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.2 Chatbot, workflow or agent.mp4'), fakeFile('video/mp4', 50 * MB, '3.1 The agent loop.mp4'), fakeFile('video/mp4', 50 * MB, '9.1 A job-search agent for nm7.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['ag-start-kinds', 'ag-3-1', 'ag-9-1']);
  });

  it('AI product management: 30 video slots, Start here 0.1 and 0.2, then Chapters 1 to 9, every lesson for Upload many', () => {
    const rows = pmRows();
    expect(rows).toHaveLength(30);
    const m = rowNumbers(rows);
    expect(m.size).toBe(30);
    expect(m.get('0.1').id).toBe('pm-start-what');
    expect(m.get('0.2').id).toBe('pm-start-how');
    expect(m.get('1.1').id).toBe('pm-1-1');
    expect(m.get('3.2').id).toBe('pm-3-2');
    expect(m.get('5.4').id).toBe('pm-5-4');
    expect(m.get('9.2').id).toBe('pm-9-2');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.2 AI PM and a normal PM.mp4'), fakeFile('video/mp4', 50 * MB, "7.2 Privacy and India's DPDP Act.mp4")], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['pm-start-how', 'pm-7-2']);
  });

  it('Data analysis: 23 video slots, Start here 0.1 and 0.2, then Chapters 1 to 7, every lesson for Upload many', () => {
    const rows = daRows();
    expect(rows).toHaveLength(23);
    const m = rowNumbers(rows);
    expect(m.size).toBe(23);
    expect(m.get('0.1').id).toBe('da-start-what');
    expect(m.get('0.2').id).toBe('da-start-setup');
    expect(m.get('1.1').id).toBe('da-1-1');
    expect(m.get('1.4').id).toBe('da-1-4');
    expect(m.get('3.1').id).toBe('da-3-1');
    expect(m.get('7.2').id).toBe('da-7-2');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.2 Notebooks and setup.mp4'), fakeFile('video/mp4', 50 * MB, '3.1 groupby.mp4'), fakeFile('video/mp4', 50 * MB, '7.2 Data analyst interview practice.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['da-start-setup', 'da-3-1', 'da-7-2']);
  });

  it('Statistics: 25 video slots, Start here 0.1 and 0.2, then Chapters 1 to 8, every lesson for Upload many', () => {
    const rows = stRows();
    expect(rows).toHaveLength(25);
    const m = rowNumbers(rows);
    expect(m.size).toBe(25);
    expect(m.get('0.1').id).toBe('st-start-why');
    expect(m.get('0.2').id).toBe('st-start-kinds');
    expect(m.get('1.1').id).toBe('st-1-1');
    expect(m.get('1.4').id).toBe('st-1-4');
    expect(m.get('6.3').id).toBe('st-6-3');
    expect(m.get('8.1').id).toBe('st-8-1');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.2 Numbers and categories.mp4'), fakeFile('video/mp4', 50 * MB, '1.1 Mean, median and mode.mp4'), fakeFile('video/mp4', 50 * MB, '8.1 Statistics interview practice.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['st-start-kinds', 'st-1-1', 'st-8-1']);
  });

  it('Machine learning: 96 video slots, Start here 0.1 to 0.4, then Chapters 1 to 20; every slot is "<number> <title>" of its video file', () => {
    const rows = mlRows();
    expect(rows).toHaveLength(96);
    const m = rowNumbers(rows);
    expect(m.size).toBe(96);
    expect(m.get('0.1').id).toBe('ml-start-what');
    expect(m.get('0.4').id).toBe('ml-start-tools');
    expect(m.get('3.3').id).toBe('ml-3-3');
    expect(m.get('20.5').id).toBe('ml-20-5');
    // the video files are named "<number> <title>.mp4": every slot's number and title is exactly one file's name
    expect([...m.entries()].map(([n, r]) => `${n} ${r.title}`)).toEqual(ML_VIDEOS);
    const files = ML_VIDEOS.map((n, k) => fakeFile('video/mp4', (50 + k) * MB, `${n}.mp4`));
    const p = planBulk(files, rows, {});
    expect(p.uploads).toHaveLength(96);
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(rows.map((r) => r.id));
    expect(p.uploads.find((u) => u.file.name === '3.3 Gradient descent.mp4').lesson.id).toBe('ml-3-3');
  });

  it('Deep learning: 71 video slots, Start here 0.1 to 0.4, then Chapters 1 to 17; every slot is "<number> <title>" of its video file, the syllabus titles', () => {
    const rows = dlRows();
    expect(rows).toHaveLength(71);
    const m = rowNumbers(rows);
    expect(m.size).toBe(71);
    expect(m.get('0.1').id).toBe('dl-start-what');
    expect(m.get('0.4').id).toBe('dl-start-tools');
    expect(m.get('13.2').id).toBe('dl-13-2');
    expect(m.get('17.4').id).toBe('dl-17-4');
    // the syllabus titles, as the video files are named
    expect(`${m.get('0.4').title}|${m.get('7.1').title}|${m.get('13.2').title}|${m.get('17.4').title}`).toBe('Your tools - Colab and PyTorch|Optimisers - SGD, momentum, Adam|Self-attention step by step|Deep learning interview questions');
    // the video files are named "<number> <title>.mp4": every slot's number and title is exactly one file's name
    expect([...m.entries()].map(([n, r]) => `${n} ${r.title}`)).toEqual(DL_VIDEOS);
    const files = DL_VIDEOS.map((n, k) => fakeFile('video/mp4', (50 + k) * MB, `${n}.mp4`));
    const p = planBulk(files, rows, {});
    expect(p.uploads).toHaveLength(71);
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(rows.map((r) => r.id));
    expect(p.uploads.find((u) => u.file.name === '13.2 Self-attention step by step.mp4').lesson.id).toBe('dl-13-2');
    expect(p.uploads.find((u) => u.file.name === '7.1 Optimisers - SGD, momentum, Adam.mp4').lesson.id).toBe('dl-7-1');
  });

  it('NLP: 30 video slots, Start here 0.1 to 0.3, then Chapters 1 to 9; every slot is "<number> <title>" of its video file, the syllabus titles', () => {
    const rows = nlRows();
    expect(rows).toHaveLength(30);
    const m = rowNumbers(rows);
    expect(m.size).toBe(30);
    expect(m.get('0.1').id).toBe('nl-start-what');
    expect(m.get('0.3').id).toBe('nl-start-tools');
    expect(m.get('2.2').id).toBe('nl-2-2');
    expect(m.get('9.4').id).toBe('nl-9-4');
    // the syllabus titles, as the video files are named
    expect(`${m.get('0.3').title}|${m.get('1.1').title}|${m.get('2.2').title}|${m.get('9.2').title}`).toBe('Your tools|Finding patterns with regular expressions|TF-IDF|Project - resume and job matcher');
    // the video files are named "<number> <title>.mp4": every slot's number and title is exactly one file's name
    expect([...m.entries()].map(([n, r]) => `${n} ${r.title}`)).toEqual(NL_VIDEOS);
    const files = NL_VIDEOS.map((n, k) => fakeFile('video/mp4', (50 + k) * MB, `${n}.mp4`));
    const p = planBulk(files, rows, {});
    expect(p.uploads).toHaveLength(30);
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(rows.map((r) => r.id));
    expect(p.uploads.find((u) => u.file.name === '2.2 TF-IDF.mp4').lesson.id).toBe('nl-2-2');
    expect(p.uploads.find((u) => u.file.name === '9.1 Project - complaint sorter.mp4').lesson.id).toBe('nl-9-1');
  });

  it('MLOps: 40 video slots, Start here 0.1 to 0.3, then Chapters 1 to 10; every slot is "<number> <title>" of its video file, the syllabus titles', () => {
    const rows = mlopsRows();
    expect(rows).toHaveLength(40);
    const m = rowNumbers(rows);
    expect(m.size).toBe(40);
    expect(m.get('0.1').id).toBe('mlops-start-what');
    expect(m.get('0.3').id).toBe('mlops-start-tools');
    expect(m.get('7.3').id).toBe('mlops-7-3');
    expect(m.get('10.3').id).toBe('mlops-10-3');
    expect(`${m.get('0.3').title}|${m.get('7.3').title}|${m.get('9.1').title}|${m.get('10.3').title}`).toBe('Your tools|Data drift|Kubernetes, the idea|MLOps interview questions');
    expect([...m.entries()].map(([n, r]) => `${n} ${r.title}`)).toEqual(MLOPS_VIDEOS);
    const files = MLOPS_VIDEOS.map((n, k) => fakeFile('video/mp4', (50 + k) * MB, `${n}.mp4`));
    const p = planBulk(files, rows, {});
    expect(p.uploads).toHaveLength(40);
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(rows.map((r) => r.id));
    expect(p.uploads.find((u) => u.file.name === '7.3 Data drift.mp4').lesson.id).toBe('mlops-7-3');
  });

  it('MLOps: Upload many matches every slot on its number, with or without the commas in the file name', () => {
    const rows = mlopsRows();
    // some uploads drop the commas: "9.1 Kubernetes the idea.mp4", "1.2 Folders scripts and settings.mp4"
    const bare = MLOPS_VIDEOS.map((n) => n.replace(/,/g, ''));
    expect(bare.filter((n, k) => n !== MLOPS_VIDEOS[k]).length).toBeGreaterThan(0);
    for (const names of [MLOPS_VIDEOS, bare]) {
      const files = names.map((n, k) => fakeFile('video/mp4', (50 + k) * MB, `${n}.mp4`));
      const p = planBulk(files, rows, {});
      expect(p.uploads).toHaveLength(40);
      expect(p.uploads.map((u) => u.lesson.id)).toEqual(rows.map((r) => r.id));
    }
    const files = bare.map((n, k) => fakeFile('video/mp4', (50 + k) * MB, `${n}.mp4`));
    const p = planBulk(files, rows, {});
    expect(p.uploads.find((u) => u.file.name === '9.1 Kubernetes the idea.mp4').lesson.id).toBe('mlops-9-1');
    expect(p.uploads.find((u) => u.file.name === '1.2 Folders scripts and settings.mp4').lesson.id).toBe('mlops-1-2');
    expect(p.uploads.find((u) => u.file.name === '10.1 Project - flat price service.mp4').lesson.id).toBe('mlops-10-1');
    expect(lessonNumber('9.1 Kubernetes the idea.mp4')).toBe('9.1');
    expect(lessonNumber('10.3 MLOps interview questions.mp4')).toBe('10.3');
  });

  it('Power BI: 20 video slots, Start here 0.1 and 0.2, then Chapters 1 to 6, every lesson for Upload many', () => {
    const rows = pbRows();
    expect(rows).toHaveLength(20);
    const m = rowNumbers(rows);
    expect(m.size).toBe(20);
    expect(m.get('0.1').id).toBe('pb-start-what');
    expect(m.get('0.2').id).toBe('pb-start-install');
    expect(m.get('1.1').id).toBe('pb-1-1');
    expect(m.get('3.3').id).toBe('pb-3-3');
    expect(m.get('6.2').id).toBe('pb-6-2');
    const p = planBulk([fakeFile('video/mp4', 50 * MB, '0.2 Install and first report.mp4'), fakeFile('video/mp4', 50 * MB, '3.3 CALCULATE and filters.mp4'), fakeFile('video/mp4', 50 * MB, '6.2 Power BI interview practice.mp4')], rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(['pb-start-install', 'pb-3-3', 'pb-6-2']);
  });

  it('Excel (PR EXCEL-L): 73 video slots, every file named "<number> <title>.mp4" matches its lesson', async () => {
    const rows = excelRows();
    expect(rows).toHaveLength(73);
    const m = rowNumbers(rows);
    expect(m.size).toBe(73);
    expect(m.get('0.1').id).toBe('excel-start-why');
    expect(m.get('0.2').id).toBe('excel-start-screen');
    expect(m.get('6.4').id).toBe('excel-6-4');
    expect(m.get('11.4').id).toBe('excel-11-4');
    expect(m.get('12.1').id).toBe('excel-12-1');
    expect(m.get('18.2').id).toBe('excel-18-2');
    const titles = (await import('../../../content/excelcourse/videos.txt?raw')).default.trim().split('\n'); // the 73 video files' names
    expect(titles).toHaveLength(73);
    const p = planBulk(titles.map((t) => fakeFile('video/mp4', 50 * MB, `${t}.mp4`)), rows, {});
    expect(p.uploads).toHaveLength(73);
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(rows.map((r) => r.id));
    expect([...m.entries()].map(([n, r]) => `${n} ${r.title}`)).toEqual(titles); // the titles, character for character
  });

  it('Aptitude (PR APT-L): 120 video slots, Chapters 1 to 22, no Start here; every name in videos.txt fills its own slot, in order', () => {
    const rows = aptitudeRows();
    expect(rows).toHaveLength(120);
    expect(rows.some((r) => r.start)).toBe(false);
    const m = rowNumbers(rows);
    expect(m.size).toBe(120);
    expect(m.get('1.1').id).toBe('aptitude-0-1'); // the first course's lessons keep their ids
    expect(m.get('3.2').id).toBe('aptitude-n3-2');
    expect(m.get('16.1').id).toBe('aptitude-8-5');
    expect(m.get('21.14').id).toBe('aptitude-n21-14');
    expect(m.get('22.2').id).toBe('aptitude-10-2');
    expect(APT_VIDEOS).toHaveLength(120);
    const files = APT_VIDEOS.map((n, k) => fakeFile('video/mp4', (50 + k) * MB, `${n}.mp4`));
    const p = planBulk(files, rows, {});
    expect(p.uploads.map((u) => u.lesson.id)).toEqual(rows.map((r) => r.id));
    expect(p.uploads.map((u) => u.file.name)).toEqual(APT_VIDEOS.map((n) => `${n}.mp4`));
  });

  it('plans the uploads: matches in course order, no match, not videos, same size skipped, replaced, problems, two files for one lesson', () => {
    const files = [
      fakeFile('video/mp4', 90 * MB, '12.5 Middle node and cycle detection.mp4'),
      fakeFile('video/mp4', 80 * MB, '1.1 print.mp4'),
      fakeFile('video/mp4', 100 * MB, '0.2 How to learn.mp4'),
      fakeFile('video/mp4', 110 * MB, '0.1 What is DSA.mp4'),
      fakeFile('', 120 * MB, '1.10 loops.mp4'), // no type from the browser: read from the name
      fakeFile('video/mp4', 70 * MB, '1.2 same size.mp4'),
      fakeFile('video/mp4', 60 * MB, '1.3 replaced.mp4'),
      fakeFile('video/mp4', 50 * MB, 'bonus clip.mp4'),
      fakeFile('video/mp4', 50 * MB, '99.9 nothing here.mp4'),
      fakeFile('text/plain', 1000, '1.4 notes.txt'),
      fakeFile('', 2000, '.DS_Store'),
      fakeFile('video/quicktime', 50 * MB, '1.5 camera.mov'),
      fakeFile('video/mp4', 501 * MB, '1.6 huge.mp4'),
      fakeFile('video/mp4', 40 * MB, '1.1 print (copy).mp4'),
    ];
    const videos = { [idOf('1.2')]: { sizeBytes: 70 * MB }, [idOf('1.3')]: { sizeBytes: 61 * MB } };
    const p = planBulk(files, dsa(), videos);
    expect(p.uploads.map((u) => [u.file.name, u.lesson.id, u.replaces])).toEqual([
      ['0.1 What is DSA.mp4', 'dsa-start-what', false],
      ['0.2 How to learn.mp4', 'dsa-start-how', false],
      ['1.3 replaced.mp4', idOf('1.3'), true],
      ['1.10 loops.mp4', idOf('1.10'), false],
      ['12.5 Middle node and cycle detection.mp4', idOf('12.5'), false],
    ]);
    expect(p.uploads.find((u) => u.key === '1.10').type).toBe('video/mp4');
    expect(p.same.map((x) => x.lesson.id)).toEqual([idOf('1.2')]);
    expect(p.unmatched.map((f) => f.name)).toEqual(['99.9 nothing here.mp4', 'bonus clip.mp4']);
    expect(p.ignored).toBe(2);
    expect(p.problems.map((x) => [x.file.name, x.reason])).toEqual([
      ['1.1 print (copy).mp4', '2 files are numbered 1.1: keep only one of them and add it again.'],
      ['1.1 print.mp4', '2 files are numbered 1.1: keep only one of them and add it again.'],
      ['1.5 camera.mov', 'Only MP4 or WebM videos can be uploaded.'],
      ['1.6 huge.mp4', 'This video is 501.0 MB. The limit is 500 MB.'],
    ]);
  });

  it('the queue goes one after another, retries a failure once, then marks it failed and carries on', async () => {
    const tries = {};
    let active = 0;
    const log = [];
    const work = async (x) => {
      active += 1; expect(active).toBe(1); // never two at once
      tries[x] = (tries[x] || 0) + 1;
      await new Promise((r) => setTimeout(r, 0));
      active -= 1;
      if (x === 'b' && tries.b === 1) throw new Error('blip'); // ok on the retry
      if (x === 'c') throw new Error(`down ${tries.c}`);
    };
    const failed = await runQueue(['a', 'b', 'c', 'd'], work, {
      onStart: (x, i) => log.push(`start ${x} ${i}`),
      onDone: (x, i, e) => log.push(`done ${x} ${e ? e.message : 'ok'}`),
    });
    expect(tries).toEqual({ a: 1, b: 2, c: 2, d: 1 });
    expect(failed).toEqual([{ item: 'c', error: new Error('down 2') }]);
    expect(log).toEqual(['start a 0', 'done a ok', 'start b 1', 'done b ok', 'start c 2', 'done c down 2', 'start d 3', 'done d ok']);
  });

  it('walks a dropped folder and its sub-folders (entries come in batches)', async () => {
    const file = (name) => ({ isFile: true, file: (ok) => ok(fakeFile('video/mp4', MB, name)) });
    const dir = (children, batch = 2) => ({
      isDirectory: true,
      createReader: () => { let at = 0; return { readEntries: (ok) => { const b = children.slice(at, at + batch); at += batch; setTimeout(() => ok(b), 0); } }; },
    });
    const root = dir([file('1.1 a.mp4'), dir([file('2.1 b.mp4'), dir([file('3.1 c.mp4')])]), file('1.2 d.mp4')]);
    const dt = { items: [{ kind: 'file', webkitGetAsEntry: () => root }, { kind: 'file', webkitGetAsEntry: () => file('0.1 e.mp4') }], files: [] };
    expect((await filesFromDrop(dt)).map((f) => f.name).sort()).toEqual(['0.1 e.mp4', '1.1 a.mp4', '1.2 d.mp4', '2.1 b.mp4', '3.1 c.mp4']);
    // no entries API: the plain file list
    expect(await filesFromDrop({ files: [fakeFile('video/mp4', MB, '1.1 x.mp4')] })).toHaveLength(1);
  });

  const pickMany = async (files) => {
    const input = $('av-bulk-file');
    Object.defineProperty(input, 'files', { value: files, configurable: true });
    await act(async () => { input.dispatchEvent(new Event('change', { bubbles: true })); });
    await flush();
  };
  const finishPut = async (status = 200) => {
    const x = FakeXHR.last;
    await act(async () => { x.upload.onprogress({ lengthComputable: true, loaded: 1, total: 4 }); });
    x.status = status;
    await act(async () => { if (status) x.onload(); else x.onerror(); });
    await flush();
  };

  it('on the DSA page: plan, upload one after another with progress, retry once, then Retry failed', async () => {
    api.videos = { [idOf('1.2')]: { lessonId: idOf('1.2'), url: 'https://pub-fake.r2.dev/a.mp4', sizeBytes: 9 * MB, durationS: 60, uploadedAt: '2026-12-15T10:00:00Z' } };
    await show(<LiveLessonVideos course="dsa" />);
    await pickMany([fakeFile('video/mp4', 8 * MB, '1.1 print.mp4'), fakeFile('video/mp4', 9 * MB, '1.2 same.mp4'), fakeFile('video/mp4', 7 * MB, '0.1 What is DSA.mp4'), fakeFile('video/mp4', 6 * MB, 'outro.mp4')]);
    expect($('av-bulk-summary').textContent).toBe('2 to upload, 1 already uploaded with the same size (skipped), 1 match no lesson.');
    expect($('av-bulk-match-dsa-start-what').textContent).toBe('0.1 What is DSA.mp4 -> Start here What is DSA, where it is used and why');
    expect($('av-bulk-unmatched').textContent).toContain('outro.mp4');
    expect($('av-bulk-start').textContent).toBe('Upload 2 videos');
    const add = vi.spyOn(window, 'addEventListener');
    await act(async () => { $('av-bulk-start').click(); });
    await flush();
    expect(add.mock.calls.some(([t]) => t === 'beforeunload')).toBe(true);
    expect($('av-bulk-overall').textContent).toContain('Uploading 1 of 2');
    expect(calls.at(-1).url).toBe('/api/admin/course-videos/dsa/dsa-start-what/upload-url');
    expect($(`av-upload-${idOf('1.1')}`).disabled).toBe(true); // the single buttons wait
    await act(async () => { FakeXHR.last.upload.onprogress({ lengthComputable: true, loaded: 3, total: 4 }); });
    expect($('av-bulk-pct').textContent).toBe('75%');
    await finishPut(200);
    expect(calls.some((c) => c.method === 'PUT' && c.url === '/api/admin/course-videos/dsa/dsa-start-what')).toBe(true);
    expect($('av-bulk-overall').textContent).toContain('Uploading 2 of 2');
    // 1.1 fails twice (network), then counts as failed
    await finishPut(0);
    expect(calls.filter((c) => c.url.endsWith(`${idOf('1.1')}/upload-url`))).toHaveLength(2); // the retry asks for a new address
    await finishPut(0);
    expect($('av-bulk-running')).toBeNull();
    expect($('av-bulk-result').textContent).toContain('1 of 2 uploaded. 1 failed');
    expect($('av-bulk-failed').textContent).toContain('1.1 print.mp4');
    expect(calls.at(-1)).toEqual({ url: '/api/admin/course-videos/dsa', method: 'GET', body: undefined }); // reloaded
    // Retry failed: only 1.1 again
    await act(async () => { $('av-bulk-retry').click(); });
    await flush();
    expect(calls.at(-1).url).toBe(`/api/admin/course-videos/dsa/${idOf('1.1')}/upload-url`);
    expect($('av-bulk-overall').textContent).toContain('Uploading 1 of 1');
    await finishPut(200);
    expect($('av-bulk-result').textContent).toContain('1 of 1 uploaded.');
    expect($('av-bulk-retry')).toBeNull();
  });

  it('no Upload many without video storage', async () => {
    api.configured = false;
    await show();
    expect($('av-bulk')).toBeNull();
  });
});
