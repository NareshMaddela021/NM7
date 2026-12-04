// Serves dist/ like Vercel would: the vercel.json headers (the CSP also allows the local test API and Hygraph stand-in) and a real 404
// for paths the rewrites do not cover, and api/page.js (the bot-ready job, company and salary pages) run against the
// local test API. Used by playwright.csp.config.mjs.
import { createServer } from 'node:http';
import { handle } from '../src/lib/seo/botReady.js';
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join, extname } from 'node:path';
import { robotsTxt } from '../src/lib/robots.js';
const root = process.argv[2];
const v = JSON.parse(readFileSync(join(root, '..', 'vercel.json'), 'utf8'));
const local = (key, value) => (key === 'Content-Security-Policy' && !value.includes("connect-src 'none'") ? value.replace('connect-src', 'connect-src http://localhost:8001 http://localhost:5199').replace('; upgrade-insecure-requests', '') : value);
// every rule whose source matches the path, in order (a later rule's header replaces an earlier one's, as on Vercel)
const rules = v.headers.map((r) => ({ re: new RegExp(`^${r.source.replace(/:path\*/g, '(.*)').replace(/(?<!\?):([a-z]+)(\()?/g, (_, n, g) => (g ? '(' : '([^/]+)'))}$`), hs: r.headers }));
const headersFor = (p) => { const out = new Map(); rules.filter((r) => r.re.test(p)).forEach((r) => r.hs.forEach(({ key, value }) => out.set(key, local(key, value)))); return out; };
const types = { '.wasm': 'application/wasm', '.ttf': 'font/ttf', '.mjs': 'text/javascript', '.zip': 'application/zip', '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html', '.svg': 'image/svg+xml', '.png': 'image/png', '.xml': 'application/xml', '.txt': 'text/plain', '.json': 'application/json' };
createServer(async (req, res) => {
  const p = decodeURIComponent(req.url.split('?')[0]);
  // on Vercel /robots.txt is a function (api/robots.js); here: its fallback answer (training crawlers allowed)
  if (p === '/robots.txt') { res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' }); res.end(robotsTxt()); return; }
  let f = join(root, p);
  let status = 200;
  // a rewrite's destination with its :params filled in (/blog/:slug → /blog/<slug>/index.html); :slug(...) takes its own
  // pattern, and (?:...) groups inside it are not params
  const target = (r) => {
    // a rewrite only for some visitors (vercel.json "has": the link-preview robots of a shared job): their header must match
    if (r.has && !r.has.every((h) => h.type === 'header' && new RegExp(`^${h.value}$`).test(req.headers[h.key] || ''))) return null;
    const names = [];
    const re = new RegExp(`^${r.source.replace(/:path\*/g, () => { names.push('path'); return '(.*)'; }).replace(/(?<!\?):([a-z]+)(\()?/g, (_, n, g) => { names.push(n); return g ? '(' : '([^/]+)'; })}$`);
    const m = p.match(re);
    if (!m) return null;
    return names.reduce((d, n, i) => d.replace(`:${n}`, m[i + 1]), r.destination);
  };
  if (!existsSync(f) || statSync(f).isDirectory()) {
    const dest = v.rewrites.map(target).find(Boolean);
    if (dest?.startsWith('/api/page?')) { // the Vercel Edge Function, as on nm7.si
      const r = await handle(new Request(`http://localhost:5182${dest}`), { env: { NM7_API_BASE: 'http://localhost:8001' } });
      headersFor(p).forEach((val, k) => res.setHeader(k, val));
      res.writeHead(r.status, Object.fromEntries(r.headers));
      return res.end(await r.text());
    }
    if (dest && existsSync(join(root, dest)) && !statSync(join(root, dest)).isDirectory()) f = join(root, dest);
    else { f = join(root, '404.html'); status = 404; }
  }
  headersFor(p).forEach((val, k) => res.setHeader(k, val));
  res.writeHead(status, { 'Content-Type': types[extname(f)] || 'application/octet-stream' });
  res.end(readFileSync(f));
}).listen(5182);
