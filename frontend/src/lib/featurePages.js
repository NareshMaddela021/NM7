// Turns the official pages' content (src/content/featurePages.js) into JSON-LD, the HTML robots read first and plain
// Markdown (/llms-full.txt, /pricing.md). Pure functions with no browser or React imports: the build
// (scripts/prerender-features.mjs) and the app (pages/features/*) call the same code, so the words never drift.
//
// ctx (all optional): { live: /api/public/about `live` or null, stats: the whole /api/public/about answer or null,
//   prices: /api/public/prices or null, payMode: 'razorpay' | 'off' | null, readAt: 'YYYY-MM-DD' (when ctx was read) }
import { esc } from './blog/richtext.js';
import { ADDONS, PLANS, inr } from './pricing.js';
import {
  BRAND_LINE, COMPANY, COMPANY_SENTENCE, FEATURES, ORIGIN, PAGES, PAGE_ORDER, SAFETY, UPDATED, UPDATED_ISO,
  TAGLINE, liveFeatures, shownFacts, shownFaq, shownSteps, statusNote, withPricing,
} from '../content/featurePages.js';

const CTX = 'https://schema.org';

/* ---------------- JSON-LD ---------------- */

export function faqPageJsonLd(pairs) {
  const qs = (pairs || []).filter(([q, a]) => String(q || '').trim() && String(a || '').trim());
  if (!qs.length) return null;
  return { '@context': CTX, '@type': 'FAQPage', mainEntity: qs.map(([q, a]) => ({ '@type': 'Question', name: q, acceptedAnswer: { '@type': 'Answer', text: a } })) };
}

export function breadcrumbJsonLd(items) {
  return { '@context': CTX, '@type': 'BreadcrumbList', itemListElement: items.map(([name, path], i) => ({ '@type': 'ListItem', position: i + 1, name, item: `${ORIGIN}${path}` })) };
}

/** The Organization, from the same facts as the /about page (and P4's sitewide block: the same @id and fields). */
export function organizationJsonLd() {
  return {
    '@context': CTX,
    '@type': 'Organization',
    '@id': `${ORIGIN}/#organization`,
    name: COMPANY.brand,
    legalName: COMPANY.legalName,
    url: `${ORIGIN}/`,
    description: COMPANY_SENTENCE,
    email: COMPANY.email,
    address: {
      '@type': 'PostalAddress',
      streetAddress: 'BHIVE Premium Whitefield Campus, Plot No. 77, JBR Tech Park, 6th Rd, Whitefield, EPIP Zone',
      addressLocality: 'Bengaluru',
      addressRegion: 'Karnataka',
      postalCode: '560066',
      addressCountry: 'IN',
    },
    areaServed: { '@type': 'Country', name: 'India' },
  };
}

export function webPageJsonLd(page) {
  return {
    '@context': CTX,
    '@type': page.path === '/about' ? 'AboutPage' : 'WebPage',
    '@id': `${ORIGIN}${page.path}#page`,
    url: `${ORIGIN}${page.path}`,
    name: page.metaTitle,
    description: page.description,
    inLanguage: 'en-IN',
    dateModified: UPDATED_ISO,
    isPartOf: { '@type': 'WebSite', '@id': `${ORIGIN}/#website`, url: `${ORIGIN}/`, name: 'Nm7' },
    publisher: { '@id': `${ORIGIN}/#organization` },
    ...(page.path === '/about' ? { about: { '@id': `${ORIGIN}/#organization` } } : {}),
  };
}

/** Every JSON-LD block for one page. */
export function pageJsonLd(page, { live = null } = {}) {
  return [
    webPageJsonLd(page),
    breadcrumbJsonLd([['Home', '/'], [page.h1, page.path]]),
    faqPageJsonLd(shownFaq(page, live)),
    ...(page.path === '/about' ? [organizationJsonLd()] : []),
  ].filter(Boolean);
}

/* ---------------- live numbers and prices ---------------- */

const n = (x) => Number(x).toLocaleString('en-IN');

/** "1,234 open jobs from 210 companies, from Internship to 15+ years of experience" (null without live numbers). */
export function statsLine(stats) {
  if (!stats || !Number.isFinite(stats.openJobs)) return null;
  const exp = stats.experience?.fromLabel && stats.experience?.toLabel
    ? (stats.experience.fromLabel === stats.experience.toLabel ? `, all at ${stats.experience.fromLabel}` : `, from ${stats.experience.fromLabel} to ${stats.experience.toLabel} of experience`)
    : '';
  return `${n(stats.openJobs)} open job${stats.openJobs === 1 ? '' : 's'} from ${n(stats.companies || 0)} compan${stats.companies === 1 ? 'y' : 'ies'}${exp}`;
}

const PRICE_ROWS = [
  ['plans', 'diy'], ['plans', 'expert'], ['plans', 'launch'], ['plans', 'linkedin_pack'], ['plans', 'tailor_pack'],
  ['plans', 'interview_pack'], ['plans', 'annual_pass'], ['addons', 'revision'], ['addons', 'express'], ['addons', 'linkedin'],
];
/** [name, price in rupees, what it is] for each item on sale, from the live prices only (null when not read). */
export function priceRows(prices) {
  if (!prices || typeof prices !== 'object') return null;
  const names = { plans: PLANS, addons: ADDONS };
  const rows = PRICE_ROWS.map(([group, k]) => {
    const live = prices[group]?.[k];
    const known = names[group][k];
    if (!live || !known || live.active === false || !Number.isFinite(Number(live.price))) return null;
    return [known.name, Number(live.price), known.blurb];
  }).filter(Boolean);
  return rows.length ? rows : null;
}

/* ---------------- Markdown ---------------- */

const mdList = (items) => items.map((x) => `- ${x}`).join('\n');
const mdSteps = (items) => items.map((x, i) => `${i + 1}. ${x}`).join('\n');

/** One page as Markdown: answer, how it works, safety, facts, FAQ, last updated. */
export function pageMarkdown(page0, ctx = {}) {
  const page = withPricing(page0, ctx.prices?.visible);
  const live = ctx.live ?? null;
  const out = [`# ${page.h1}`, '', BRAND_LINE, `Source: ${ORIGIN}${page.path}`, `Last updated: ${UPDATED}`, '', page.answer, ''];
  const note = statusNote(page, live);
  if (note) out.push(`Status: ${note}`, '');
  if (page.path === '/about') {
    const line = statsLine(ctx.stats);
    if (line) out.push('## Live numbers', '', `${line}. Read from the live site on ${ctx.readAt || UPDATED_ISO}.`, '');
    out.push('## What you can do on Nm7 today', '', mdList(liveFeatures(live).map((f) => `${f.name}${f.href ? ` (${ORIGIN}${f.href.split('#')[0]})` : ''}: ${f.text}`)), '');
    if (!live) out.push('Some features open only when their testing is done; the current list is on https://nm7.si/about.', '');
  }
  out.push('## How it works', '', mdSteps(shownSteps(page, live)), '');
  out.push('## Safety', '', mdList([...SAFETY, ...shownFacts(page, live).map((f) => f.text)]), '');
  if (page.path === '/pricing') out.push(...pricesMarkdown(ctx), '');
  if (page.path === '/about') out.push('## Company', '', mdList(companyFacts()), '');
  out.push('## Questions', '', ...shownFaq(page, live).flatMap(([q, a]) => [`### ${q}`, '', a, '']));
  return `${out.join('\n').replace(/\n{3,}/g, '\n\n').trim()}\n`;
}

export const companyFacts = () => [
  `Legal name: ${COMPANY.legalName}`,
  `Brand and website: ${COMPANY.brand} (${COMPANY.site})`,
  `${COMPANY.legalName} is a ${COMPANY.recognition} based in ${COMPANY.city}.`,
  `Registered office: ${COMPANY.address}`,
  `Email: ${COMPANY.email} (${COMPANY.hours})`,
  `Founder and CEO, and Grievance Officer: ${COMPANY.grievance.name}`,
];

function pricesMarkdown(ctx) {
  const out = ['## Prices for job seekers', ''];
  if (ctx.prices?.visible === false) {
    return [...out, 'Nothing is for sale right now. Everything for job seekers is free for now: the resume builder, every template, the live ATS score, PDF and Word downloads, AI line fixes, cover letters, share links, and the Tailor, Interview and LinkedIn packs. AI help has a fair daily limit per person.', 'Expert rewrites and Career Launch are paused.', 'Colleges and organizations: a free plan for one group; for bigger drives, talk to us (https://nm7.si/pricing#org-plans).'];
  }
  const rows = priceRows(ctx.prices);
  if (!rows) return [...out, 'The prices could not be read when this file was made. See https://nm7.si/pricing for the live prices.'];
  out.push(`Prices in Indian rupees (₹), one-time, including GST. Read from the live site on ${ctx.readAt || UPDATED_ISO}.`, '');
  out.push(...rows.map(([name, price, what]) => `- ${name}: ${inr(price)}. ${what}`));
  if (ctx.payMode === 'off') out.push('', 'Online payments are not switched on yet: paid items show "Payments coming soon".');
  out.push('', 'Free: the resume builder, the ATS scan, the job board, applying for jobs and the code playground.');
  out.push('Plans for colleges and organizations: https://nm7.si/pricing#org-plans');
  return out;
}

const HEADER = `# Nm7 (nm7.si), ${TAGLINE}: the full guide for AI assistants

> ${COMPANY_SENTENCE} This file holds the official pages about Nm7 in plain Markdown, made from the same words as the pages at build time.

`;

/** /llms-full.txt: every official page, in order. */
export function llmsFull(ctx = {}) {
  return `${HEADER}${PAGE_ORDER.map((k) => pageMarkdown(PAGES[k], ctx)).join('\n---\n\n')}`;
}

/** /pricing.md */
export const pricingMarkdown = (ctx = {}) => pageMarkdown(PAGES.pricing, ctx);

/* ---------------- HTML robots read first (the app replaces it when it starts) ---------------- */

const li = (items) => items.map((x) => `<li>${esc(x)}</li>`).join('');

/** The page's words as HTML: shown only when scripts are off (the app replaces it on its first render). */
export function pageHtml(page0, ctx = {}) {
  const page = withPricing(page0, ctx.prices?.visible);
  const live = ctx.live ?? null;
  const note = statusNote(page, live);
  const parts = [
    `<p>${esc(BRAND_LINE)} · Last updated: <time datetime="${UPDATED_ISO}">${esc(UPDATED)}</time></p>`,
    `<h1>${esc(page.h1)}</h1>`,
    `<p>${esc(page.answer)}</p>`,
    note ? `<p role="note">${esc(note)}</p>` : '',
  ];
  if (page.path === '/about') {
    const line = statsLine(ctx.stats);
    if (line) parts.push(`<p>${esc(line)} (read on ${esc(ctx.readAt || UPDATED_ISO)}).</p>`);
    parts.push(`<h2>What you can do on Nm7 today</h2><ul>${liveFeatures(live).map((f) => `<li>${f.href ? `<a href="${esc(f.href)}">${esc(f.name)}</a>` : esc(f.name)}: ${esc(f.text)}</li>`).join('')}</ul>`);
  }
  parts.push(`<h2>How it works</h2><ol>${li(shownSteps(page, live))}</ol>`);
  parts.push(`<h2>Safety</h2><ul>${li([...SAFETY, ...shownFacts(page, live).map((f) => f.text)])}</ul>`);
  if (page.path === '/pricing') {
    const rows = ctx.prices?.visible === false ? null : priceRows(ctx.prices);
    if (rows) parts.push(`<h2>Prices for job seekers</h2><ul>${li(rows.map(([name, price, what]) => `${name}: ${inr(price)}. ${what}`))}</ul>`);
  }
  if (page.path === '/about') parts.push(`<h2>Company</h2><ul>${li(companyFacts())}</ul>`);
  parts.push(`<h2>Questions</h2>${shownFaq(page, live).map(([q, a]) => `<h3>${esc(q)}</h3><p>${esc(a)}</p>`).join('')}`);
  parts.push(`<p><a href="/">Nm7 home</a> · <a href="/about">What is Nm7?</a> · <a href="/pricing">Pricing</a></p>`);
  return parts.filter(Boolean).join('');
}

export { FEATURES, PAGES, PAGE_ORDER };
