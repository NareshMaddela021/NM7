// The share images (Open Graph / Twitter cards, 1200 × 630) that WhatsApp, LinkedIn, X and others show for an Nm7
// link. One frame for all of them (the design Naresh approved on 1 Dec): the soft lavender / peach background, the
// Nm7 logo in the site serif (EB Garamond), a pill badge, a big serif headline, a row of white chips, "nm7.si" at the
// bottom left, a short line at the bottom right, and the home page's dotted orange briefcase (src/pages/newhome/shapes.js,
// the same dots as the 3D art) on the right.
//
// Plain JS: the build (scripts/og-images.mjs writes the fixed images into public/) and the Vercel Edge Function that
// draws one card per job and per blog post (api/og.js, src/lib/seo/ogImage.js) both use it. The card is a plain
// element tree for satori (no React needed). Text from outside (a job title, a company name, a post title) is only
// ever text in the picture, never markup, and is cleaned, shrunk and cut with an ellipsis so it always fits.
// No import of the home page's words here (content.js pulls in every translation, too big for an Edge Function): the
// fixed cards, which use the tagline, are in src/lib/seo/ogStatic.js (build only).
import { shapePoints } from '../../pages/newhome/shapes.js';
import { OG_HEIGHT, OG_WIDTH } from './ogMeta.js';

export * from './ogMeta.js';

const C = {
  bg: '#fbfaff', ink: '#141226', purple: '#7c5cff', badge: '#5b3fd9', badgeLine: '#d8ccff', grey: '#4b5563',
  chipLine: 'rgba(20, 18, 38, 0.12)', orange: '#f08a3c',
};
const SAFE = 72; // every word stays inside this margin
const LEFT_W = 700; // the text column (the briefcase is on the right)
const SERIF = 'EB Garamond';
const SANS = 'Manrope';

/* ---------- cleaning and fitting the words ---------- */

// the Latin fonts cover Basic Latin, Latin-1 and common punctuation (and the rupee sign); anything else would be a box
const UNDRAWABLE = /[^\u0020-\u007e\u00a0-\u00ff\u2010-\u2027\u20b9]/g;
/** One line of plain text: no control characters, no characters the fonts can't draw, spaces squeezed. */
export function cleanText(s) {
  // eslint-disable-next-line no-control-regex -- removing control characters is the point
  return String(s ?? '').replace(/[\u0000-\u001f\u007f-\u009f]/g, ' ').replace(UNDRAWABLE, ' ').replace(/\s+/g, ' ').trim();
}
/** Cut to n characters with an ellipsis. */
export const clip = (s, n) => { const t = cleanText(s); return t.length <= n ? t : `${t.slice(0, n - 1).trimEnd()}…`; };

// average glyph width (in em) of EB Garamond 500 for mixed text, a little generous so a line never runs past the
// column; the column itself stops short of the briefcase
const SERIF_EM = 0.45;
const SIZES = [[92, 2], [80, 2], [68, 3], [58, 3], [50, 3]]; // [font size, most lines at that size]

/** Greedy word wrap of `words` for a column `width` px wide at `size` px; a "\n" word forces a new line.
 * Returns lines as lists of word positions, and the most characters a line holds. */
function wrap(words, size, width) {
  const max = Math.max(4, Math.floor(width / (size * SERIF_EM)));
  const lines = [];
  let cur = []; let len = 0;
  words.forEach((w, i) => {
    if (w === '\n') { if (cur.length) lines.push(cur); cur = []; len = 0; return; }
    if (!cur.length) { cur = [i]; len = w.length; } else if (len + 1 + w.length <= max) { cur.push(i); len += 1 + w.length; } else { lines.push(cur); cur = [i]; len = w.length; }
  });
  if (cur.length) lines.push(cur);
  return { lines, max };
}

const wordsOf = (text) => String(text ?? '').split('\n').map(cleanText).filter(Boolean).flatMap((l, i) => [...(i ? ['\n'] : []), ...l.split(' ')]);

/**
 * The headline's size and lines: the biggest size where it fits (92px on 2 lines, ... 50px on 3), else cut with "…".
 * A "\n" in the text is a line break the design wants. `highlight` words (a phrase in the headline) come back marked.
 * Returns { size, lines: [[ [word, highlighted], ... ], ...] }.
 */
export function fitHeadline(text, highlight = '', width = LEFT_W) {
  let words = wordsOf(text);
  if (!words.length) words = ['Nm7'];
  // a word longer than a whole line at the smallest size is cut
  const longest = Math.floor(width / (SIZES[SIZES.length - 1][0] * SERIF_EM));
  words = words.map((w) => (w.length > longest ? `${w.slice(0, longest - 1)}…` : w));
  const hi = cleanText(highlight).split(' ').filter(Boolean);
  const marked = new Set();
  if (hi.length) {
    for (let i = 0; i + hi.length <= words.length; i += 1) {
      if (hi.every((h, k) => words[i + k] === h)) { hi.forEach((_, k) => marked.add(i + k)); break; }
    }
  }
  const out = (size, lines) => ({ size, lines: lines.map((l) => l.map((i) => [words[i], marked.has(i)])) });
  for (const [size, most] of SIZES) {
    const { lines } = wrap(words, size, width);
    if (lines.length <= most) return out(size, lines);
  }
  const [size, most] = SIZES[SIZES.length - 1];
  const { lines, max } = wrap(words.filter((w) => w !== '\n'), size, width);
  const kept = lines.slice(0, most);
  const res = out(size, kept);
  const last = res.lines[most - 1];
  // the ellipsis must fit on the last line too
  while (last.length > 1 && last.reduce((n, [w]) => n + w.length + 1, 0) > max - 1) last.pop();
  last[last.length - 1] = [`${last[last.length - 1][0].replace(/[\s,.;:–-]+$/, '')}…`, last[last.length - 1][1]];
  return res;
}

/* ---------- the briefcase (the home page's dots, seen from the front, with a centre clasp) ---------- */

let briefcaseCache = '';
/** The dotted briefcase as an SVG data URI (420 × 420), orange like the home page. */
export function briefcaseSvg() {
  if (briefcaseCache) return briefcaseCache;
  const N = 620;
  const p = shapePoints('briefcase', N);
  const pts = [];
  for (let i = 0; i < N; i += 1) pts.push([p[i * 3], p[i * 3 + 1], p[i * 3 + 2]]);
  // the centre clasp: a small rounded box on the lid seam, at the front
  const clasp = [[-0.09, 0.0], [0.09, 0.0], [0.09, 0.17], [-0.09, 0.17]];
  for (let s = 0; s < 4; s += 1) {
    const [a, b] = [clasp[s], clasp[(s + 1) % 4]];
    for (let k = 0; k < 4; k += 1) pts.push([a[0] + ((b[0] - a[0]) * k) / 4, a[1] + ((b[1] - a[1]) * k) / 4, 0.21]);
  }
  const size = 420;
  const [turn, tilt] = [-0.32, 0.16];
  const [cy, sy, cx, sx] = [Math.cos(turn), Math.sin(turn), Math.cos(tilt), Math.sin(tilt)];
  const dots = pts.map(([x, y, z]) => {
    const x1 = x * cy + z * sy; const z1 = -x * sy + z * cy;
    const y2 = y * cx - z1 * sx; const z2 = y * sx + z1 * cx;
    return [size / 2 + x1 * size * 0.46, size / 2 - y2 * size * 0.46 - 10, z2];
  }).sort((a, b) => a[2] - b[2]);
  const circles = dots.map(([x, y, z]) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.1" fill-opacity="${Math.min(1, Math.max(0.35, 0.72 + z * 0.4)).toFixed(2)}"/>`).join('');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><g fill="${C.orange}">${circles}</g></svg>`;
  briefcaseCache = `data:image/svg+xml;base64,${btoa(svg)}`;
  return briefcaseCache;
}

/* ---------- the background ---------- */

const BACKGROUND = `<svg xmlns="http://www.w3.org/2000/svg" width="${OG_WIDTH}" height="${OG_HEIGHT}" viewBox="0 0 ${OG_WIDTH} ${OG_HEIGHT}">`
  + '<defs>'
  + '<radialGradient id="l" cx="150" cy="40" r="620" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#e3dcff"/><stop offset="0.5" stop-color="#f3efff"/><stop offset="1" stop-color="#fbfaff" stop-opacity="0"/></radialGradient>'
  + '<radialGradient id="p" cx="960" cy="330" r="560" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffe2c8"/><stop offset="0.5" stop-color="#fff1e4"/><stop offset="1" stop-color="#fbfaff" stop-opacity="0"/></radialGradient>'
  + '</defs>'
  + `<rect width="${OG_WIDTH}" height="${OG_HEIGHT}" fill="#fbfaff"/><rect width="${OG_WIDTH}" height="${OG_HEIGHT}" fill="url(#p)"/><rect width="${OG_WIDTH}" height="${OG_HEIGHT}" fill="url(#l)"/>`
  + '</svg>';
let backgroundCache = '';
/** The background (#fbfaff with the two soft glows) as an SVG data URI. */
export const backgroundSvg = () => (backgroundCache ||= `data:image/svg+xml;base64,${btoa(BACKGROUND)}`);

/* ---------- the frame ---------- */

const el = (type, style, children, extra = {}) => ({ type, props: { style, ...extra, ...(children === undefined ? {} : { children }) } });

/** The headline lines as rows of spans, the highlighted words in purple. */
function headlineRows(lines, size) {
  return lines.map((line, i) => {
    const parts = [];
    line.forEach(([w, hi], k) => {
      const text = k ? ` ${w}` : w;
      const last = parts[parts.length - 1];
      if (last && last[1] === hi) last[0] += text; else parts.push([text, hi]);
    });
    return el('div', { display: 'flex', whiteSpace: 'pre', height: Math.round(size * 1.04), alignItems: 'center' },
      parts.map(([t, hi]) => el('span', { color: hi ? C.purple : C.ink }, t)), { key: String(i) });
  });
}

/** One run of the bottom-right line: [text, bold]. */
// a space at the edge of a span would be dropped: it becomes a small margin instead
const runs = (parts) => parts.filter(([t]) => t.trim()).map(([t, bold]) => el('span', { fontWeight: bold ? 800 : 600, color: C.ink, marginLeft: /^\s/.test(t) ? 7 : 0, marginRight: /\s$/.test(t) ? 7 : 0 }, t.trim()));

/**
 * The card. opts: badge (pill text), headline, highlight (words in purple), chips (up to 4 short words),
 * foot ([[text, bold], …] for the bottom right).
 */
export function card({ badge = 'Nm7', headline = 'Nm7', highlight = '', chips = [], foot = [] } = {}) {
  const { size, lines } = fitHeadline(headline, highlight);
  const chipList = chips.map((c) => clip(c, 28)).filter(Boolean).slice(0, 4);
  const footRuns = runs(foot.map(([t, b]) => [`${/^\s/.test(t) ? ' ' : ''}${clip(t, 60)}${/\s$/.test(t) ? ' ' : ''}`, b]));
  return el('div', { width: OG_WIDTH, height: OG_HEIGHT, display: 'flex', position: 'relative', background: C.bg, fontFamily: SANS, color: C.ink, overflow: 'hidden' }, [
    // the soft glows: lavender top left, peach on the right
    el('img', { position: 'absolute', left: 0, top: 0, width: OG_WIDTH, height: OG_HEIGHT }, undefined, { src: backgroundSvg(), width: OG_WIDTH, height: OG_HEIGHT }),
    // the briefcase
    el('img', { position: 'absolute', right: 40, top: 96, width: 420, height: 420 }, undefined, { src: briefcaseSvg(), width: 420, height: 420 }),
    // the words
    el('div', { position: 'absolute', left: SAFE, top: 52, right: SAFE, bottom: 56, display: 'flex', flexDirection: 'column' }, [
      el('div', { display: 'flex', fontFamily: SERIF, fontWeight: 600, fontSize: 50, letterSpacing: -0.5, color: C.ink, lineHeight: 1 }, [el('span', {}, 'Nm'), el('span', { color: C.purple }, '7')]),
      el('div', { display: 'flex', marginTop: 26 }, [
        el('div', { display: 'flex', background: '#ffffff', border: `2px solid ${C.badgeLine}`, borderRadius: 999, padding: '8px 22px', color: C.badge, fontWeight: 800, fontSize: 24, maxWidth: LEFT_W }, clip(badge, 46)),
      ]),
      el('div', { display: 'flex', flexDirection: 'column', marginTop: 18, width: LEFT_W + 40, fontFamily: SERIF, fontWeight: 500, fontSize: size, letterSpacing: size >= 80 ? -1.5 : -1, color: C.ink, lineHeight: 1.04 },
        headlineRows(lines, size)),
      chipList.length ? el('div', { display: 'flex', marginTop: 24, gap: 12 }, chipList.map((c, i) => el('div', { display: 'flex', background: '#ffffff', border: `1.5px solid ${C.chipLine}`, borderRadius: 18, padding: '10px 22px', fontWeight: 600, fontSize: 24, color: C.ink }, c, { key: String(i) }))) : el('div', { display: 'flex' }),
      el('div', { display: 'flex', marginTop: 'auto', justifyContent: 'space-between', alignItems: 'flex-end', width: '100%' }, [
        el('div', { display: 'flex', color: C.grey, fontWeight: 600, fontSize: 28 }, 'nm7.si'),
        el('div', { display: 'flex', fontSize: 26, whiteSpace: 'pre' }, footRuns),
      ]),
    ]),
  ]);
}

/* ---------- what each card says ---------- */

/** "8,000+" from a live count: rounded DOWN (to the thousand from 1,000, to the hundred from 100), never up.
 * Under 100 or unknown: '' (the card then shows no number at all). */
export function roundedCount(n) {
  const v = Math.floor(Number(n));
  if (!Number.isFinite(v) || v < 100) return '';
  const step = v >= 1000 ? 1000 : 100;
  return `${(Math.floor(v / step) * step).toLocaleString('en-IN')}+`;
}

/** The bottom-right line of the home and /jobs cards: "8,000+ jobs · freshers to 15+ years" (no number if unknown). */
export const countFoot = (count) => {
  const r = roundedCount(count);
  return r ? [[r, true], [' jobs · freshers to 15+ years', false]] : [['Jobs for freshers to 15+ years', false]];
};

/** A job's card: badge = company, headline = title, chips = city, experience, work type; "Apply on Nm7". */
export function jobCard({ title, company, city, experience, workType }) {
  return card({ badge: company || 'Jobs on Nm7', headline: title, chips: [city, experience, workType].filter(Boolean), foot: [['Apply on ', false], ['Nm7', true]] });
}

/** A blog post's card: badge "Nm7 Blog", headline = the post title, a chip for its category. */
export function blogCard({ title, category }) {
  return card({ badge: 'Nm7 Blog', headline: title, chips: category ? [category] : [], foot: [['Read on ', false], ['Nm7', true]] });
}
