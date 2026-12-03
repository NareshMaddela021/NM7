// G3: the bot-ready first HTML of the report pages (/reports and /reports/fresher-hiring/<month>). Pure builders in
// the shape of the bot-ready pages of #347 (src/lib/seo/botReady.js, its KINDS): each returns
// { status, meta, body, jsonLd }, escapes every value and reads only the public API's answer.
// After #347 is merged, wire them in with two KINDS entries and two vercel.json rewrites (the PR body has the lines);
// until then the app page sets the same title, description and JSON-LD in the browser.
import { esc } from '../blog/richtext.js';
import { ORIGIN, DEFAULT_IMAGE } from '../blog/seo.js';
import { REPORTS_DESC, REPORTS_PATH, REPORTS_TITLE, cell, csvPath, header, methodology, monthLabel, reportJsonLd, reportMeta, reportPath } from '../reports.js';

const IMAGE = DEFAULT_IMAGE;
const HIDE_WRAP = (inner) => `<div class="nm7-ssr"><main id="main" class="container">${inner}</main></div>`;
const clip = (s, n) => { const t = String(s ?? '').replace(/\s+/g, ' ').trim(); return t.length <= n ? t : `${t.slice(0, n - 1).trimEnd()}…`; };
const meta = (title, description, path, noindex = false, type = 'website') => ({ title, description: clip(description, 160), canonical: `${ORIGIN}${path}`, noindex, type, image: IMAGE });

function table(t) {
  const head = `<tr>${t.columns.map((c) => `<th scope="col">${esc(header(c))}</th>`).join('')}</tr>`;
  const rows = t.rows.map((r) => `<tr>${r.map((v, i) => (i === 0 ? `<th scope="row">${esc(cell(v, t.columns[i]))}</th>` : `<td>${esc(cell(v, t.columns[i]))}</td>`)).join('')}</tr>`).join('');
  const body = t.rows.length ? `<table><thead>${head}</thead><tbody>${rows}</tbody></table>` : '<p>Too few jobs to show this table.</p>';
  return `<section><h2>${esc(t.title)}</h2>${body}${t.note ? `<p>${esc(t.note)}</p>` : ''}</section>`;
}

/** One published report: answer first (key findings), the tables, the methodology, the CSV and the month links. */
export function reportPage(d) {
  const path = reportPath(d.month);
  const m = reportMeta(d);
  const crumbs = `<nav aria-label="Breadcrumb"><a href="/">Home</a> / <a href="${REPORTS_PATH}">Reports</a> / <span>${esc(d.label)}</span></nav>`;
  const when = d.publishedAt ? new Date(d.publishedAt).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Kolkata' }) : '';
  const by = `<p>By ${esc(d.author)}${when ? ` · Published ${esc(when)}` : ''} · Data for ${esc(d.period.start)} to ${esc(d.period.end)}</p>`;
  const findings = `<section><h2>Key findings</h2><ul>${(d.summary || []).map((s) => `<li>${esc(s)}</li>`).join('')}</ul></section>`;
  const how = `<section><h2>Methodology</h2>${methodology(d).map(([h, t]) => `<h3>${esc(h)}</h3><p>${esc(t)}</p>`).join('')}</section>`;
  const csv = `<p><a href="${esc(csvPath(d.month))}" download>Download the data (CSV)</a></p>`;
  const months = [d.prev && `<a href="${esc(reportPath(d.prev))}" rel="prev">Previous: ${esc(monthLabel(d.prev))}</a>`, d.next && `<a href="${esc(reportPath(d.next))}" rel="next">Next: ${esc(monthLabel(d.next))}</a>`, `<a href="${REPORTS_PATH}">All reports</a>`].filter(Boolean).join(' · ');
  const body = `${crumbs}<article><h1>${esc(d.title)}</h1>${by}${findings}${csv}${(d.tables || []).map(table).join('')}${how}<nav aria-label="Other months"><p>${months}</p></nav></article>`;
  return { status: 200, meta: meta(`${m.title} · Nm7`, m.description, path, false, 'article'), body: HIDE_WRAP(body), jsonLd: reportJsonLd(d, ORIGIN) };
}

/** The list of published reports (noindex while there are none). */
export function reportsIndexPage(d) {
  const items = d.items || [];
  const list = items.length ? `<ul>${items.map((i) => `<li><a href="${esc(i.path)}">${esc(i.title)}</a>${i.summary ? `<p>${esc(i.summary)}</p>` : ''}</li>`).join('')}</ul>` : '<p>The first report is on its way.</p>';
  const body = `<nav aria-label="Breadcrumb"><a href="/">Home</a> / <span>Reports</span></nav><h1>Reports</h1><p>${esc(REPORTS_DESC)}</p>${list}`;
  const crumbs = { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: [['Home', `${ORIGIN}/`], ['Reports', `${ORIGIN}${REPORTS_PATH}`]].map(([name, item], i) => ({ '@type': 'ListItem', position: i + 1, name, item })) };
  return { status: 200, meta: meta(`${REPORTS_TITLE} · Nm7`, REPORTS_DESC, REPORTS_PATH, items.length === 0), body: HIDE_WRAP(body), jsonLd: [crumbs] };
}
