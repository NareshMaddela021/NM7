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
      if (url === '/api/admin/course-videos/sql') return { configured: api.configured, maxBytes: 500 * 1024 * 1024, types: ['video/mp4', 'video/webm'], videos: api.videos };
      if (url.endsWith('/upload-url')) return { uploadUrl: 'https://fakeaccount.r2.cloudflarestorage.com/nm7-course-videos/x?X-Amz-Signature=abc', key: KEY, headers: { 'Content-Type': opts.body.contentType }, expiresIn: 900 };
      if (url === '/api/admin/lessons') return { courses: [{ id: 'sql', planned: 64, students: 0, lessons: [] }], overrides: {} };
      return {};
    }),
  };
});

const { LiveLessonVideos, fileProblem, sizeText } = await import('./LessonVideosAdmin');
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
