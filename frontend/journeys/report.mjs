// Makes the plain report of a journeys run: journeys-report/report.md and journeys-report/index.html (with the
// screenshots), from journeys-report/results/*.json. Prints the Markdown summary (for the GitHub job summary) and
// writes journeys-report/status.txt: "passed", or "failed N" when N journeys failed (skipped ones are not failures).
//   node journeys/report.mjs
import { appendFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { REPORT, RESULTS, SAMPLE_FILE } from './paths.mjs';
import { hide } from './lib.mjs';

const KINDS = ['student', 'fresher', 'experienced', 'senior'];
const SIZES = ['desktop', 'phone'];

export function build(users, meta = {}) {
  const runs = []; // one row per (user, size, journey)
  const order = [];
  for (const u of users) {
    for (const size of SIZES) {
      for (const j of u.sizes?.[size]?.journeys || []) {
        if (!order.some((o) => o.id === j.id)) order.push({ id: j.id, name: j.name });
        runs.push({ ...j, size, user: u.user });
      }
    }
  }
  const count = (rs) => ({ passed: rs.filter((r) => r.status === 'passed').length, failed: rs.filter((r) => r.status === 'failed').length, skipped: rs.filter((r) => r.status === 'skipped').length });
  const cell = (rs) => {
    if (!rs.length) return '-';
    const c = count(rs);
    if (c.skipped === rs.length) return 'skipped';
    const ran = c.passed + c.failed;
    return `${c.passed} of ${ran} passed${c.failed ? ` (${c.failed} failed)` : ''}${c.skipped ? `, ${c.skipped} skipped` : ''}`;
  };
  const total = count(runs);
  const failed = runs.filter((r) => r.status === 'failed');
  const refused = users.filter((u) => u.refused);
  const errors = users.filter((u) => u.error && !u.refused);
  const who = (u) => `test user #${u.n} (${u.kind}, resume: ${u.resume})`;
  const stepLine = (r) => {
    const bad = r.steps.find((s) => !s.ok);
    return [bad ? `step "${bad.name}" failed: ${bad.detail}` : '', ...r.problems].filter(Boolean).map(hide).join('; ');
  };

  const md = [];
  md.push('# Nm7 user journeys', '');
  md.push(`Site: ${meta.site || '?'} · started ${meta.startedAt || '?'} · ${users.length} test users · ${SIZES.join(' and ')}`, '');
  md.push(`**${failed.length || refused.length || errors.length ? 'Some journeys failed' : 'All journeys passed'}**: ${total.passed} passed, ${total.failed} failed, ${total.skipped} skipped (not available).`, '');
  if (refused.length) md.push(`**Refused to run** for ${refused.map((u) => `#${u.user.n}`).join(', ')}: ${refused.map((u) => u.refused).join('; ')}`, '');
  if (errors.length) md.push(`**Run stopped** for ${errors.map((u) => `#${u.user.n}`).join(', ')}: ${errors.map((u) => u.error).join('; ')}`, '');
  md.push('## By journey and user type', '');
  md.push(`| Journey | ${KINDS.join(' | ')} | Desktop | Phone |`, `|---|${KINDS.map(() => '---').join('|')}|---|---|`);
  for (const o of order) {
    const rs = runs.filter((r) => r.id === o.id);
    md.push(`| ${o.name} | ${KINDS.map((k) => cell(rs.filter((r) => r.user.kind === k))).join(' | ')} | ${SIZES.map((s) => cell(rs.filter((r) => r.size === s))).join(' | ')} |`);
  }
  md.push('');
  md.push('## Failures', '');
  if (!failed.length) md.push('None.', '');
  for (const r of failed) md.push(`- **${r.name}**, ${who(r.user)}, ${r.size}: ${stepLine(r)}${r.screenshot ? ` ([screenshot](${r.screenshot}))` : ''}`);
  if (failed.length) md.push('');
  const skipped = runs.filter((r) => r.status === 'skipped');
  if (skipped.length) {
    md.push('## Skipped', '');
    for (const [name, why] of [...new Set(skipped.map((r) => `${r.name}\u0000${r.notes[0] || ''}`))].map((x) => x.split('\u0000'))) md.push(`- ${name}: ${why}`);
    md.push('');
  }
  const blocked = [...new Set(users.flatMap((u) => SIZES.flatMap((sz) => u.sizes?.[sz]?.blocked || [])))];
  md.push('## Writes the browser stopped', '');
  md.push(blocked.length ? blocked.map((b) => `- ${b}`).join('\n') : 'None.', '');
  md.push('## Each test user', '');
  for (const u of users) {
    md.push(`### ${who(u.user)}`, '');
    md.push('| Journey | Desktop | Phone |', '|---|---|---|');
    for (const o of order) {
      const at = (s) => {
        const r = (u.sizes?.[s]?.journeys || []).find((x) => x.id === o.id);
        if (!r) return '-';
        return `${r.status}${r.screenshot ? ` ([screenshot](${r.screenshot}))` : ''}`;
      };
      md.push(`| ${o.name} | ${at('desktop')} | ${at('phone')} |`);
    }
    const notes = [...new Set(SIZES.flatMap((s) => (u.sizes?.[s]?.journeys || []).flatMap((r) => r.notes.map((n) => `${r.name}: ${n}`))))];
    if (notes.length) { md.push('', 'Notes:', ...notes.slice(0, 30).map((n) => `- ${hide(n)}`)); }
    md.push('');
  }

  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const badge = (st) => `<span class="st ${st}">${st}</span>`;
  const html = [];
  html.push('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Nm7 user journeys</title>');
  html.push('<style>body{font:15px/1.5 system-ui,sans-serif;margin:24px;color:#1b1b1f;background:#fff}table{border-collapse:collapse;margin:8px 0 20px}td,th{border:1px solid #ccd;padding:6px 8px;text-align:left;vertical-align:top}th{background:#f2f2f6}.st{font-weight:600}.passed{color:#11703a}.failed{color:#b3261e}.skipped{color:#666}img{width:180px;border:1px solid #ccd;display:block;margin-top:4px}li{margin:4px 0}.muted{color:#555}</style></head><body>');
  html.push('<h1>Nm7 user journeys</h1>');
  html.push(`<p class="muted">Site: ${esc(meta.site)} · started ${esc(meta.startedAt)} · ${users.length} test users · desktop and phone (390 px)</p>`);
  html.push(`<p><strong>${failed.length || refused.length || errors.length ? 'Some journeys failed' : 'All journeys passed'}</strong>: ${total.passed} passed, ${total.failed} failed, ${total.skipped} skipped (not available).</p>`);
  if (refused.length) html.push(`<p class="failed"><strong>Refused to run</strong>: ${esc(refused.map((u) => u.refused).join('; '))}</p>`);
  if (errors.length) html.push(`<p class="failed"><strong>Run stopped</strong>: ${esc(errors.map((u) => `#${u.user.n}: ${u.error}`).join('; '))}</p>`);
  html.push('<h2>By journey and user type</h2><table><tr><th>Journey</th>', ...KINDS.map((k) => `<th>${k}</th>`), '<th>Desktop</th><th>Phone</th></tr>');
  for (const o of order) {
    const rs = runs.filter((r) => r.id === o.id);
    html.push(`<tr><td>${esc(o.name)}</td>${KINDS.map((k) => `<td>${esc(cell(rs.filter((r) => r.user.kind === k)))}</td>`).join('')}${SIZES.map((s) => `<td>${esc(cell(rs.filter((r) => r.size === s)))}</td>`).join('')}</tr>`);
  }
  html.push('</table><h2>Failures</h2>');
  html.push(failed.length ? `<ul>${failed.map((r) => `<li><strong>${esc(r.name)}</strong>, ${esc(who(r.user))}, ${r.size}: ${esc(stepLine(r))}${r.screenshot ? `<a href="${esc(r.screenshot)}"><img src="${esc(r.screenshot)}" alt="Screenshot: ${esc(r.name)}, ${r.size}" loading="lazy"></a>` : ''}</li>`).join('')}</ul>` : '<p>None.</p>');
  html.push('<h2>Each test user</h2>');
  for (const u of users) {
    html.push(`<h3>${esc(who(u.user))}</h3><table><tr><th>Journey</th><th>Desktop</th><th>Phone</th></tr>`);
    for (const o of order) {
      const at = (s) => {
        const r = (u.sizes?.[s]?.journeys || []).find((x) => x.id === o.id);
        if (!r) return '<td>-</td>';
        const steps = r.steps.map((x) => `<li class="${x.ok ? 'passed' : 'failed'}">${esc(x.name)}${x.ok ? '' : `: ${esc(x.detail)}`}</li>`).join('');
        const more = [...r.problems.map((p) => `<li class="failed">${esc(hide(p))}</li>`), ...r.notes.map((n) => `<li class="muted">${esc(hide(n))}</li>`)].join('');
        return `<td>${badge(r.status)} <span class="muted">${Math.round(r.ms / 1000)} s</span><ul>${steps}${more}</ul>${r.screenshot ? `<a href="${esc(r.screenshot)}"><img src="${esc(r.screenshot)}" alt="Screenshot: ${esc(r.name)}, ${s}" loading="lazy"></a>` : ''}</td>`;
      };
      html.push(`<tr><td>${esc(o.name)}</td>${at('desktop')}${at('phone')}</tr>`);
    }
    html.push('</table>');
  }
  html.push('</body></html>');
  const bad = failed.length + refused.length + errors.length;
  return { md: md.join('\n'), html: html.join('\n'), status: bad ? `failed ${bad}` : 'passed', total };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const users = existsSync(RESULTS) ? readdirSync(RESULTS).filter((f) => f.endsWith('.json')).sort().map((f) => JSON.parse(readFileSync(join(RESULTS, f), 'utf8'))) : [];
  mkdirSync(REPORT, { recursive: true });
  const meta = existsSync(SAMPLE_FILE) ? JSON.parse(readFileSync(SAMPLE_FILE, 'utf8')) : {};
  const out = users.length ? build(users, meta) : { md: '# Nm7 user journeys\n\nNo results: the run stopped before any journey (see the job log).', html: '<!doctype html><title>Nm7 user journeys</title><p>No results: the run stopped before any journey (see the job log).</p>', status: 'failed setup' };
  writeFileSync(join(REPORT, 'report.md'), out.md);
  writeFileSync(join(REPORT, 'index.html'), out.html);
  writeFileSync(join(REPORT, 'status.txt'), out.status);
  // the whole report in the log; the job summary gets everything up to the per-user tables (those are in the artifact)
  console.log(out.md);
  console.log(`\nStatus: ${out.status}`);
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${out.md.split('\n## Each test user')[0]}\n`);
}
