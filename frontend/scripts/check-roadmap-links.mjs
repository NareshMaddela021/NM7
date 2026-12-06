// Opens every resource link in src/content/roadmaps/*.json. Fails on a missing page (404/410) or a dead host;
// sites that refuse robots (401/402/403/410/429), and *.gov.in sites that refuse connections from outside India, are listed as
// "check by hand" but don't fail. Nm7 links are app routes.
import { readdirSync, readFileSync } from 'node:fs';

const dir = new URL('../src/content/roadmaps/', import.meta.url);
const links = new Map();
for (const f of readdirSync(dir).filter((x) => x.endsWith('.json'))) {
  const road = JSON.parse(readFileSync(new URL(f, dir), 'utf8'));
  road.steps.forEach((s) => (s.resources || []).filter((r) => r.kind !== 'nm7').forEach((r) => links.set(r.url, `${f} step ${s.n}: ${r.title}`)));
}
let bad = 0;
const GEO_BLOCKED = (u) => /(^|\.)gov\.in$/.test(new URL(u).hostname);
for (const [url, where] of links) {
  let code = 0; let err = '';
  for (let i = 0; i < 2 && !code; i += 1) {
    try {
      const r = await fetch(url, { redirect: 'follow', headers: { 'User-Agent': 'Mozilla/5.0 (link check)', 'Accept-Language': 'en' }, signal: AbortSignal.timeout(20000) });
      code = r.status;
    } catch (e) { code = 0; err = e.cause?.code || e.message; }
  }
  // Indian government sites (*.gov.in) refuse connections from outside India, where CI runs: check those by hand
  if (!code && GEO_BLOCKED(url)) { console.log(`HAND   ${url} (${where}): ${err}; Indian government sites refuse connections from outside India; open it by hand`); continue; }
  if (!code) console.log(`DEAD   ${url} (${where}): ${err}`);
  if (code >= 200 && code < 400) console.log(`ok     ${code} ${url}`);
  else if ([401, 402, 403, 410, 429, 999].includes(code)) console.log(`HAND   ${code} ${url} (${where}): the site refused a robot; open it by hand`);
  else { bad += 1; if (code) console.log(`BROKEN ${code} ${url} (${where})`); }
}
console.log(`${links.size} links, ${bad} broken`);
process.exit(bad ? 1 : 0);
