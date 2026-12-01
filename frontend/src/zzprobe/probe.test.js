// TEMPORARY probe, removed before the PR is ready: prints the blog posts that describe Nm7's own features into the CI log.
import { test } from 'vitest';
const get = async (u, opt) => { try { const r = await fetch(u, opt); return { s: r.status, t: await r.text() }; } catch (e) { return { s: 0, t: String(e) }; } };
const text = (n) => (n == null ? '' : typeof n === 'string' ? n : Array.isArray(n) ? n.map(text).join(' ') : typeof n === 'object' ? (n.text != null ? n.text : '') + ' ' + text(n.children) + (['paragraph', 'heading-one', 'heading-two', 'heading-three', 'list-item', 'table_row'].includes(n.type) ? '\n' : '') : '');
const RE = /fully live|not (yet )?live|not fully|resume reviewer|instant hiring/i;
test('probe', async () => {
  const out = [];
  for (let pg = 1; pg <= 8; pg++) {
    const r = await get(`https://nm7-api.onrender.com/api/blog/legacy?per_page=100&page=${pg}&content=1`);
    let d; try { d = JSON.parse(r.t); } catch { out.push(`LEG fail ${pg} ${r.s} ${r.t.slice(0, 200)}`); continue; }
    if (pg === 1) out.push(`LEG keys=${Object.keys(d)} total=${d.total} pages=${d.pages} postkeys=${d.posts?.[0] ? Object.keys(d.posts[0]) : ''}`);
    for (const p of d.posts || []) {
      const body = text(p.content) + ' ' + JSON.stringify(p.faq || '');
      const nm = /nm7/i.test(body);
      if (RE.test(body) && nm) {
        const hits = [...body.matchAll(new RegExp(RE.source, 'gi'))].map((m) => body.slice(Math.max(0, m.index - 200), m.index + 200).replace(/\s+/g, ' '));
        out.push(`HIT ${p.slug} | ${p.title} | pub=${p.publishedAt} upd=${p.updatedAt} | ${hits.length} hits`);
        hits.slice(0, 6).forEach((h) => out.push(`  ctx: ${h}`));
        if (/fully live|not fully|not (yet )?live/i.test(body)) out.push(`FULL ${p.slug}\n${body.slice(0, 12000)}\nENDFULL`);
      }
    }
    if (!d.posts?.length) break;
  }
  const own = await get('https://api-ap-south-1.hygraph.com/v2/cmup9f6ob0ktu06w8zze56jn9/master', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ query: '{ posts(first: 100) { slug title updatedAt content { raw } } }' }) });
  try { for (const p of JSON.parse(own.t).data.posts) { const b = text(p.content?.raw); if (RE.test(b)) { out.push(`OWNHIT ${p.slug} | ${p.title} | ${p.updatedAt}`); [...b.matchAll(new RegExp(RE.source, 'gi'))].slice(0, 6).forEach((m) => out.push(`  ctx: ${b.slice(Math.max(0, m.index - 200), m.index + 200).replace(/\s+/g, ' ')}`)); } } } catch { out.push(`OWN fail ${own.s} ${own.t.slice(0, 300)}`); }
  const jobs = await get('https://nm7-api.onrender.com/api/jobs?limit=1');
  out.push(`JOBS ${jobs.s} ${jobs.t.slice(0, 600)}`);
  console.log(`PROBESTART\n${out.join('\n')}\nPROBEEND`);
}, 240_000);
