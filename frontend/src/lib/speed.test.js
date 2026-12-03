// @vitest-environment happy-dom
// P2 speed: the main stylesheet switched on before the first render, work deferred to idle time, the job page's early
// request, the 3D waiting for the page's load event, and the build steps (self-hosted fonts, the non-blocking
// stylesheet, the English strings split by key group).
import { readFileSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { stylesReady } from './asyncCss';
import { whenIdle } from './idle';
import { primeJob, takeJob } from './jobPrefetch';
import { afterLoadIdle } from '../pages/newhome/ParticleStage';
import { GOOGLE_FONTS, minCss, withAsyncCss, withFonts, withoutHomePreload } from '../../vite.config.js';
import { englishGroups, groupsUsed } from '../../scripts/en-strings.mjs';

afterEach(() => { vi.useRealTimers(); document.head.innerHTML = ''; });

describe('stylesReady', () => {
  it('switches a loaded stylesheet on at once', async () => {
    const link = document.createElement('link');
    link.setAttribute('data-async-css', ''); link.media = 'print';
    Object.defineProperty(link, 'sheet', { value: {} });
    document.head.append(link);
    await stylesReady(document);
    expect(link.media).toBe('all');
  });
  it('waits for one still loading, and never longer than the limit (or past an error)', async () => {
    vi.useFakeTimers();
    const a = document.createElement('link'); a.setAttribute('data-async-css', ''); a.media = 'print';
    const b = document.createElement('link'); b.setAttribute('data-async-css', ''); b.media = 'print';
    document.head.append(a, b);
    let done = false;
    stylesReady(document, 3000).then(() => { done = true; });
    expect(a.media).toBe('all');
    a.dispatchEvent(new Event('load'));
    await Promise.resolve();
    expect(done).toBe(false); // b is still loading
    await vi.advanceTimersByTimeAsync(3000);
    expect(done).toBe(true);
    const c = document.createElement('link'); c.setAttribute('data-async-css', ''); document.head.replaceChildren(c);
    const p = stylesReady(document, 60_000);
    c.dispatchEvent(new Event('error'));
    await expect(p).resolves.toBeDefined();
  });
  it('does nothing without such links (the dev server, the preview build)', async () => {
    await expect(stylesReady(document)).resolves.toEqual([]);
  });
});

describe('whenIdle', () => {
  it('uses requestIdleCallback with a time limit, and can be cancelled', () => {
    const win = { requestIdleCallback: vi.fn(() => 7), cancelIdleCallback: vi.fn() };
    const fn = vi.fn();
    const cancel = whenIdle(fn, 900, win);
    expect(win.requestIdleCallback).toHaveBeenCalledWith(expect.any(Function), { timeout: 900 });
    win.requestIdleCallback.mock.calls[0][0]();
    expect(fn).toHaveBeenCalledOnce();
    cancel();
    expect(win.cancelIdleCallback).toHaveBeenCalledWith(7);
  });
  it('falls back to a short timer, and runs at once without a window', () => {
    vi.useFakeTimers();
    const fn = vi.fn();
    whenIdle(fn, 900, window.requestIdleCallback ? { setTimeout, clearTimeout } : window);
    expect(fn).not.toHaveBeenCalled();
    vi.advanceTimersByTime(200);
    expect(fn).toHaveBeenCalledOnce();
    const now = vi.fn();
    whenIdle(now, 900, null);
    expect(now).toHaveBeenCalledOnce();
  });
});

describe('primeJob / takeJob', () => {
  it('asks for a job page\'s job once, and hands the answer to the first matching getJob only', async () => {
    const ask = vi.fn(() => Promise.resolve({ id: 'j1' }));
    expect(primeJob('/jobs/python-developer-abc', ask)).toBe(true);
    expect(ask).toHaveBeenCalledWith('/api/jobs/python-developer-abc');
    expect(takeJob('other-job')).toBeNull();
    await expect(takeJob('python-developer-abc')).resolves.toEqual({ id: 'j1' });
    expect(takeJob('python-developer-abc')).toBeNull(); // used once: a later look asks the server again
  });
  it('ignores every other address, a bad slug, and keeps a failed request quiet', async () => {
    const ask = vi.fn(() => Promise.reject(new Error('down')));
    for (const p of ['/', '/jobs', '/jobs/', '/jobs/a/b', '/me/jobs/x', '/jobs/%E0%A4']) expect(primeJob(p, ask)).toBe(false);
    expect(ask).not.toHaveBeenCalled();
    expect(primeJob('/jobs/a%20b/', ask)).toBe(true);
    expect(ask).toHaveBeenCalledWith('/api/jobs/a%20b');
    await expect(takeJob('a b')).rejects.toThrow('down');
  });
  it('does nothing on the preview build (no API)', () => {
    expect(primeJob('/jobs/x')).toBe(false);
  });
});

describe('afterLoadIdle (the 3D dots)', () => {
  const fakeWin = (state) => {
    const on = {};
    return { document: { readyState: state }, addEventListener: vi.fn((n, f) => { on[n] = f; }), removeEventListener: vi.fn(), requestIdleCallback: vi.fn(() => 3), cancelIdleCallback: vi.fn(), fire: (n) => on[n]?.() };
  };
  it('waits for the load event, then for an idle moment', () => {
    const win = fakeWin('interactive');
    const fn = vi.fn();
    afterLoadIdle(fn, win);
    expect(win.requestIdleCallback).not.toHaveBeenCalled();
    win.fire('load');
    expect(win.requestIdleCallback).toHaveBeenCalledWith(fn, { timeout: 2000 });
  });
  it('an already loaded page only waits for idle; cancelling stops both', () => {
    const win = fakeWin('complete');
    const cancel = afterLoadIdle(vi.fn(), win);
    expect(win.requestIdleCallback).toHaveBeenCalledOnce();
    cancel();
    expect(win.cancelIdleCallback).toHaveBeenCalledWith(3);
    expect(win.removeEventListener).toHaveBeenCalledWith('load', expect.any(Function));
  });
});

describe('build: fonts and the stylesheet', () => {
  const html = readFileSync(resolve('index.html'), 'utf8');
  it('serves the site fonts from nm7.si: inline @font-face rules (swap), the two latin files preloaded', () => {
    const out = withFonts(html);
    expect(out).not.toContain('<!-- nm7:fonts -->');
    expect(out).not.toContain('fonts.googleapis.com');
    expect(out).toMatch(/<link rel="preload" href="\/fonts\/ebgaramond-v33-latin\.woff2" as="font" type="font\/woff2" crossorigin \/>/);
    expect(out).toMatch(/<link rel="preload" href="\/fonts\/manrope-v23-latin\.woff2" as="font" type="font\/woff2" crossorigin \/>/);
    const style = out.match(/<style>([^<]*)<\/style>/)[1];
    const faces = style.match(/@font-face\{[^}]*\}/g);
    expect(faces.length).toBeGreaterThanOrEqual(40);
    for (const f of faces) expect(f).toContain('font-display:swap');
    // every file a rule names is in public/fonts, and every file there is used
    const files = new Set(readdirSync(resolve('public/fonts')).filter((f) => /^(ebgaramond|manrope)-/.test(f)));
    const named = new Set([...style.matchAll(/url\(\/fonts\/([\w.-]+)\)/g)].map((m) => m[1]));
    expect([...named].sort()).toEqual([...files].sort());
    expect(named.has('ebgaramond-v33-latin.woff2') && named.has('manrope-v23-latin.woff2')).toBe(true);
  });
  it('the one-file preview build (no server) links Google Fonts instead and preloads nothing', () => {
    const out = withFonts(html, { single: true });
    expect(out).toContain(`<link href="${GOOGLE_FONTS}" rel="stylesheet" />`);
    expect(out).not.toContain('as="font"');
  });
  it('minCss keeps the rules intact', () => {
    expect(minCss("/* x */\n@font-face {\n  font-family: 'A B';\n  src: url(/f.woff2) format('woff2');\n  unicode-range: U+0000-00FF, U+0131;\n}\n"))
      .toBe("@font-face{font-family:'A B';src:url(/f.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131}");
  });
  it('the app shell loads its main stylesheet without blocking the first paint (preloaded, with a no-script fallback)', () => {
    const shell = '<head>\n    <link rel="stylesheet" crossorigin href="/assets/index-AbC_1.css">\n  </head>';
    const out = withAsyncCss(shell);
    expect(out).toContain('<link rel="preload" as="style" crossorigin href="/assets/index-AbC_1.css">');
    expect(out).toContain('<link rel="stylesheet" crossorigin href="/assets/index-AbC_1.css" media="print" data-async-css>');
    expect(out).toContain('<noscript><link rel="stylesheet" crossorigin href="/assets/index-AbC_1.css"></noscript>');
    expect(withAsyncCss('<link rel="stylesheet" href="/x.css">')).toBe('<link rel="stylesheet" href="/x.css">'); // other sheets untouched
    expect(withoutHomePreload(out)).toContain('data-async-css'); // not a home-only line
  });
});

describe('build: English strings by key group', () => {
  it('groups keys by their first two parts', () => {
    expect(englishGroups([{ en: { 'co.pub.title': 'A', 'co.sub': 'B', 'nav.jobs': 'C' } }, { en: { 'co.pub.x': 'D' } }]))
      .toEqual({ 'co.pub': { 'co.pub.title': 'A', 'co.pub.x': 'D' }, 'co.sub': { 'co.sub': 'B' }, 'nav.jobs': { 'nav.jobs': 'C' } });
  });
  it('finds the groups a file names, written out or built at run time', () => {
    const g = ['co.pub', 'co.sub', 'jobs.exp', 'jobs.f', 'simple.q1', 'simple.q2', 'simple.x', 'nav.jobs'];
    expect(groupsUsed("t('co.pub.title'); x = 'https://a.co.in'; t(\"nav.jobs\")", g)).toEqual(['co.pub', 'nav.jobs']);
    expect(groupsUsed('t(`jobs.${k}`)', g)).toEqual(['jobs.exp', 'jobs.f']);
    expect(groupsUsed("t('jobs.' + k)", g)).toEqual(['jobs.exp', 'jobs.f']);
    expect(groupsUsed('t(`simple.q${i}`)', g)).toEqual(['simple.q1', 'simple.q2']);
    expect(groupsUsed("t('co.unknown.x'); const nothing = 'plain text'", g)).toEqual([]);
  });
  it('every English key of home.json and pages.json is in exactly one group', () => {
    const tables = ['home', 'pages'].map((f) => JSON.parse(readFileSync(resolve(`src/i18n/${f}.json`), 'utf8')));
    const groups = englishGroups(tables);
    const n = Object.values(groups).reduce((a, x) => a + Object.keys(x).length, 0);
    expect(n).toBe(Object.keys(tables[0].en).length + Object.keys(tables[1].en).length);
  });
});
