// Vercel function behind nm7.si/robots.txt (vercel.json rewrites /robots.txt here). It reads Admin's "Allow AI
// training crawlers" setting from the API and builds the file with src/lib/robots.js. If the API is slow (a sleeping
// Render server) or down, it answers at once with the fallback: training crawlers allowed, private paths closed,
// always 200, so search engines never see an error for robots.txt. The CDN caches the answer.
import { robotsTxt } from '../src/lib/robots.js';

export const API_BASE = 'https://nm7-api.onrender.com';
const TIMEOUT_MS = 2500;

/** { aiTraining, source: 'api' | 'fallback' }. Only a clear `false` from the API turns training crawlers off. */
export async function readSetting({ fetchImpl = globalThis.fetch, base = process.env.ROBOTS_API_BASE || API_BASE, timeoutMs = TIMEOUT_MS } = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const r = await fetchImpl(`${base}/api/public/crawlers`, { signal: ctrl.signal, headers: { accept: 'application/json' } });
    if (!r.ok) return { aiTraining: true, source: 'fallback' };
    const d = await r.json();
    return { aiTraining: d?.aiTraining !== false, source: 'api' };
  } catch {
    return { aiTraining: true, source: 'fallback' };
  } finally {
    clearTimeout(timer);
  }
}

/** The response: the file, cached at the CDN (10 minutes from the API, 1 minute for a fallback answer). */
export async function robotsResponse(opts) {
  const s = await readSetting(opts);
  return new Response(robotsTxt({ aiTraining: s.aiTraining }), {
    status: 200,
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
      'Cache-Control': s.source === 'api' ? 'public, max-age=300, s-maxage=600, stale-while-revalidate=86400' : 'public, max-age=60, s-maxage=60',
      'X-Robots-Source': s.source,
    },
  });
}

export function GET() {
  return robotsResponse();
}
