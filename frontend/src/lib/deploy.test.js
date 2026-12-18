// vercel.json: security headers are set, every app route is served, unknown paths get a real 404.
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const vercel = JSON.parse(readFileSync(new URL('../../vercel.json', import.meta.url), 'utf8'));
const app = readFileSync(new URL('../App.jsx', import.meta.url), 'utf8');
// ":name" is one path part; ":name(pattern)" its own pattern (the landing pages); "(?:" is a regex group
const toRe = (src) => new RegExp(`^${src.replace(/:path\*/g, '.*').replace(/:[a-z]+\(/g, '(').replace(/(?<!\?):[a-z]+/g, '[^/]+')}$`);
const served = (path) => [...vercel.rewrites, ...(vercel.redirects || [])].some((r) => toRe(r.source).test(path)); // a redirect serves its path too
const header = (k) => vercel.headers[0].headers.find((h) => h.key === k)?.value;

describe('vercel.json', () => {
  it('sends the security headers', () => {
    const csp = header('Content-Security-Policy');
    for (const part of ["default-src 'self'", 'https://fonts.googleapis.com', 'https://fonts.gstatic.com', 'https://checkout.razorpay.com', 'https://nm7-api.onrender.com', "frame-ancestors 'none'", "object-src 'none'"]) expect(csp).toContain(part);
    expect(csp).not.toContain('unsafe-eval');
    expect(header('X-Frame-Options')).toBe('DENY');
    expect(header('X-Content-Type-Options')).toBe('nosniff');
    expect(header('Referrer-Policy')).toBe('strict-origin-when-cross-origin');
    expect(header('Permissions-Policy')).toContain('camera=()');
  });

  it('payments: only Razorpay’s own domains (checkout script + frame, api, lumberjack, images)', () => {
    const dir = (name) => header('Content-Security-Policy').split(';').map((d) => d.trim()).find((d) => d.startsWith(`${name} `)) || '';
    expect(dir('script-src')).toContain('https://checkout.razorpay.com');
    expect(dir('frame-src').split(' ').slice(1).filter((h) => !h.startsWith('https://accounts.google.com/gsi/')).sort()).toEqual(['https://api.razorpay.com', 'https://checkout.razorpay.com']);
    expect(dir('connect-src')).toContain('https://api.razorpay.com');
    expect(dir('connect-src')).toContain('https://lumberjack.razorpay.com');
    expect(dir('img-src')).toContain('https://*.razorpay.com');
    const paymentHosts = header('Content-Security-Policy').match(/https:\/\/[^\s;]*(pay|upi|stripe|paytm|cashfree)[^\s;]*/gi) || [];
    expect(paymentHosts.every((h) => /razorpay\.com$/.test(h))).toBe(true);
  });

  it('Sign in with Google: only the Google Identity Services paths Google documents, nothing broader', () => {
    const csp = header('Content-Security-Policy');
    const dir = (name) => csp.split(';').map((d) => d.trim()).find((d) => d.startsWith(`${name} `)) || '';
    const google = (name) => dir(name).split(' ').filter((h) => h.includes('google.com'));
    expect(google('script-src')).toEqual(['https://accounts.google.com/gsi/client']);
    expect(google('style-src')).toEqual(['https://accounts.google.com/gsi/style']);
    expect(google('frame-src')).toEqual(['https://accounts.google.com/gsi/']);
    expect(google('connect-src')).toEqual(['https://accounts.google.com/gsi/']);
    expect(csp.match(/[^\s;]*google\.com[^\s;]*/g).every((h) => h.startsWith('https://accounts.google.com/gsi/'))).toBe(true);
    expect(csp).not.toMatch(/\*\.google\.com|googleapis\.com\/[^\s;]*gsi/);
  });

  it('lesson videos (Plan AV): admins PUT to Cloudflare R2 and every page plays from the public r2.dev bucket', () => {
    const pages = vercel.headers.filter((h) => !h.source.startsWith('/engines/') && !h.source.startsWith('/assets/'))
      .map((h) => h.headers.find((x) => x.key === 'Content-Security-Policy')?.value).filter(Boolean);
    expect(pages.length).toBe(4);
    for (const csp of pages) {
      const dir = (name) => csp.split(';').map((d) => d.trim()).find((d) => d.startsWith(`${name} `)) || '';
      expect(dir('connect-src').split(' ')).toContain('https://*.r2.cloudflarestorage.com');
      expect(dir('media-src').split(' ').slice(1)).toEqual(["'self'", 'blob:', 'https://*.r2.dev']);
      expect(csp.match(/[^\s;]*r2\.[^\s;]*/g).sort()).toEqual(['https://*.r2.cloudflarestorage.com', 'https://*.r2.dev']);
    }
  });

  it('recruiter links and kiosks are never cached or indexed', () => {
    const rule = vercel.headers.find((h) => new RegExp(`^${h.source}$`).test('/r/abc') && h.source !== '/(.*)');
    expect(rule.headers).toEqual(expect.arrayContaining([{ key: 'Cache-Control', value: 'no-store' }, { key: 'X-Robots-Tag', value: 'noindex, nofollow' }]));
    expect(new RegExp(`^${rule.source}$`).test('/kiosk/tok')).toBe(true);
  });

  it('serves every route of the app and nothing else', () => {
    const routes = [...app.matchAll(/<Route path="([^"]+)"/g)].map((m) => m[1]).filter((p) => p.startsWith('/'));
    expect(routes.length).toBeGreaterThan(20);
    for (const r of routes) expect(served(r.replace(/:[a-z]+/g, 'x')), r).toBe(true);
    for (const p of ['/me/orders/RS-1001', '/admin/team', '/expert/orders/RS-1', '/orders/RS-1/refund', '/r/asha']) expect(served(p), p).toBe(true);
    for (const p of ['/nope', '/wp-admin', '/me-too', '/assets/x.js']) expect(served(p), p).toBe(false);
  });
});

describe('fix round item 26', () => {
  // round P: /pricing is its own page now (the new home page has no pricing section)
  it('/pricing is its own pre-rendered page', () => {
    expect((vercel.redirects || []).some((r) => r.source === '/pricing')).toBe(false);
    expect(vercel.rewrites).toContainEqual({ source: '/pricing', destination: '/pricing/index.html' });
  });
});

describe('bot-ready pages: the first HTML of job, company and salary pages comes from api/page.js', () => {
  it('every visitor (no user-agent check) is sent to the function, which exists as an Edge Function', () => {
    const want = { '/jobs/:slug': '/api/page?kind=job&slug=:slug', '/companies/:slug': '/api/page?kind=company&slug=:slug', '/salaries': '/api/page?kind=salaries', '/salaries/:role': '/api/page?kind=salaries&slug=:role' };
    for (const [source, destination] of Object.entries(want)) {
      const plain = vercel.rewrites.filter((r) => r.source === source && !r.has);
      expect(plain, source).toEqual([{ source, destination }]);
    }
    const fn = readFileSync(new URL('../../api/page.js', import.meta.url), 'utf8');
    expect(fn).toContain("runtime: 'edge'");
    expect(vercel.headers.find((h) => h.source === '/app-shell.html')?.headers).toContainEqual({ key: 'X-Robots-Tag', value: 'noindex, nofollow' });
  });
});

describe('shared job links show a preview card', () => {
  const rules = vercel.rewrites.filter((r) => r.source === '/jobs/:slug');
  const robots = new RegExp(`^${rules[0].has?.[0]?.value}$`);
  it('link-preview robots get the API\'s preview page, everyone else the app', () => {
    expect(rules).toHaveLength(2);
    expect(rules[0].destination).toBe('https://nm7-api.onrender.com/api/jobs/:slug/preview');
    expect(rules[0].has[0]).toMatchObject({ type: 'header', key: 'user-agent' });
    expect(rules[1]).toEqual({ source: '/jobs/:slug', destination: '/api/page?kind=job&slug=:slug' });
    for (const ua of ['WhatsApp/2.23.20.0', 'facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)', 'LinkedInBot/1.0 (compatible; Mozilla/5.0)', 'Twitterbot/1.0', 'TelegramBot (like TwitterBot)', 'Mozilla/5.0 (compatible; Discordbot/2.0)']) expect(robots.test(ua), ua).toBe(true);
    for (const ua of ['Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36', 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)', 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Safari/604.1']) expect(robots.test(ua), ua).toBe(false);
  });
});

describe('code playground (/playground)', () => {
  const rules = (path) => vercel.headers.filter((h) => new RegExp(`^${h.source}$`).test(path));
  const final = (path, key) => rules(path).flatMap((r) => r.headers).filter((h) => h.key === key).at(-1)?.value;
  const dir = (csp, name) => csp.split(';').map((d) => d.trim()).find((d) => d.startsWith(`${name} `) || d === name) || '';
  it('the relaxed policy is only on /playground: WebAssembly and our own preview frame, never unsafe-eval', () => {
    for (const p of ['/playground', '/playground/s/abc']) {
      const csp = final(p, 'Content-Security-Policy');
      expect(dir(csp, 'script-src')).toContain("'wasm-unsafe-eval'");
      expect(csp).not.toContain("'unsafe-eval'");
      expect(dir(csp, 'frame-src')).toContain("'self'");
      expect(csp).toContain("frame-ancestors 'none'");
    }
    for (const p of ['/', '/me/simple', '/jobs', '/privacy']) {
      expect(final(p, 'Content-Security-Policy')).toBe(header('Content-Security-Policy'));
    }
  });
  it('the preview frame: no connections at all, framed only by nm7.si', () => {
    const csp = final('/engines/preview/frame.html', 'Content-Security-Policy');
    expect(csp).toContain("default-src 'none'");
    expect(csp).toContain("connect-src 'none'");
    expect(csp).toContain("frame-ancestors 'self'");
    expect(csp).toContain("form-action 'none'");
    expect(final('/engines/preview/frame.html', 'X-Frame-Options')).toBe('SAMEORIGIN');
    const frame = readFileSync(new URL('../../public/engines/preview/frame.html', import.meta.url), 'utf8');
    expect(frame).toContain("connect-src 'none'");
  });
  it('engine workers: may run code, may load only nm7.si files, may not start more workers', () => {
    const csp = final('/assets/engine-js-abc123.js', 'Content-Security-Policy');
    expect(csp).toContain("default-src 'none'");
    expect(dir(csp, 'connect-src')).toBe("connect-src 'self'");
    expect(csp).toContain("worker-src 'none'");
    expect(final('/assets/index-abc.js', 'Content-Security-Policy')).toBe(header('Content-Security-Policy')); // other files keep the site's
  });
  it('Pyodide files (versioned folder) are cached for a year and not indexed', () => {
    expect(final('/engines/pyodide/314.0.7/pyodide.asm.wasm', 'Cache-Control')).toContain('immutable');
    expect(final('/engines/pyodide/314.0.7/pyodide.asm.wasm', 'X-Robots-Tag')).toContain('noindex');
  });
});

describe('vercel.json ignoreCommand', () => {
  const run = (env) => {
    const r = spawnSync('sh', ['scripts/vercel-ignore.sh'], { cwd: new URL('../..', import.meta.url).pathname, env: { PATH: process.env.PATH, ...env } });
    return r.status;
  };
  it('runs the skip script', () => expect(vercel.ignoreCommand).toBe('sh scripts/vercel-ignore.sh'));
  it('always builds production', () => {
    expect(run({ VERCEL_ENV: 'production' })).toBe(1);
    expect(run({ VERCEL_ENV: 'production', VERCEL_GIT_COMMIT_MESSAGE: 'anything' })).toBe(1);
  });
  it('skips preview builds unless the commit asks for [preview]', () => {
    expect(run({ VERCEL_ENV: 'preview', VERCEL_GIT_COMMIT_MESSAGE: 'Draft work' })).toBe(0);
    expect(run({})).toBe(0);
    expect(run({ VERCEL_ENV: 'preview', VERCEL_GIT_COMMIT_MESSAGE: 'Check this [preview]' })).toBe(1);
  });
});
