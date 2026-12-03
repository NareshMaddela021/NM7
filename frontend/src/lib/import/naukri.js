// Profile import (Integrations, step E2): a profile file the person downloaded from Naukri themselves. Naukri gives a
// PDF, a Word file, or a ".doc" that is really a web page (HTML) or RTF; some people save it as plain text. All of them
// are read here, in the browser, with the same resume reader as "Rebuild my old resume" (./resume.js). The file never
// leaves the device; Nm7 never opens naukri.com.
import { readText } from './docxRead';
import { parseResume } from './resume';
import { finish } from './shared';

const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', bull: '•', middot: '·', ndash: '–', mdash: '—' };

/** Plain text of an HTML page: block ends become new lines, tags go, the common entities are decoded. */
export function htmlText(html) {
  return String(html || '')
    .replace(/<(script|style|head)[\s\S]*?<\/\1>/gi, '')
    .replace(/\s+/g, ' ') // line breaks in HTML source mean nothing: only the tags below do
    .replace(/<br\s*\/?>|<\/(p|div|li|tr|h[1-6]|table|ul|ol)>/gi, '\n')
    .replace(/<\/t[dh]>/gi, '   ')
    .replace(/<li[^>]*>/gi, '• ')
    .replace(/<[^>]+>/g, '')
    .replace(/&(#\d+|#x[0-9a-f]+|[a-z]+);/gi, (m, e) => {
      if (e[0] === '#') { const n = e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10); return Number.isFinite(n) ? String.fromCodePoint(n) : ' '; }
      return ENTITIES[e.toLowerCase()] ?? ' ';
    })
    .replace(/[ \t]+\n/g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

/** Plain text of an RTF file (enough for a resume: paragraphs, tabs and escaped characters). */
export function rtfText(rtf) {
  return String(rtf || '')
    .replace(/\{\\\*[^{}]*\}/g, '')
    .replace(/\{\\(fonttbl|colortbl|stylesheet|info)[\s\S]*?\}\s*\}/g, '')
    .replace(/\\par[d]?\b ?|\\line\b ?/g, '\n')
    .replace(/\\tab\b ?/g, '   ')
    .replace(/\\'([0-9a-f]{2})/gi, (m, h) => String.fromCharCode(parseInt(h, 16)))
    .replace(/\\u(-?\d+)\??/g, (m, n) => String.fromCharCode((Number(n) + 65536) % 65536))
    .replace(/\\[a-z]+-?\d* ?/gi, '')
    .replace(/[{}]/g, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

/** The text of an old binary Word (.doc) file: its runs of readable characters (UTF-16 or single-byte). */
export function binaryDocText(bytes) {
  const runs = (chars) => chars.join('').split(/[^\x20-\x7e\u00a0-\u024f\u2010-\u2027\n\r\t]+/).map((x) => x.trim()).filter((x) => x.length >= 4 && /[a-z]{3}/i.test(x));
  const wide = [];
  for (let i = 0; i + 1 < bytes.length; i += 2) wide.push(String.fromCharCode(bytes[i] | (bytes[i + 1] << 8)));
  const narrow = Array.from(bytes, (b) => String.fromCharCode(b));
  const a = runs(wide);
  const b = runs(narrow);
  const pick = a.join(' ').length >= b.join(' ').length ? a : b;
  return pick.join('\n').replace(/\r/g, '\n').replace(/\n{3,}/g, '\n\n');
}

/** The text of a Naukri file that isn't a PDF or a .docx: plain text, HTML or RTF saved as .doc, or an old .doc. */
export function fileText(bytes) {
  const u8 = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  if (u8[0] === 0xd0 && u8[1] === 0xcf && u8[2] === 0x11 && u8[3] === 0xe0) return binaryDocText(u8); // OLE: Word 97
  let s = new TextDecoder('utf-8').decode(u8).replace(/^\uFEFF/, '');
  if (s.includes('�')) s = new TextDecoder('windows-1252').decode(u8);
  const head = s.trimStart().slice(0, 200).toLowerCase();
  if (head.startsWith('{\\rtf')) return rtfText(s);
  if (head.startsWith('<') || /<html|<body|<table|<div/.test(head)) return htmlText(s);
  return s;
}

const HEADLINE = /^\s*(resume headline|profile headline|headline)\s*[:\-–]?\s*(.*)$/i;
const NAUKRI_NOISE = /^\s*(naukri\.com|www\.naukri\.com|powered by naukri|downloaded from naukri.*|page \d+( of \d+)?)\s*$/i;

/** Naukri's "Resume Headline" is read as the headline; the site's own lines are dropped. -> { text, headline } */
export function naukriText(text) {
  const lines = String(text || '').replace(/\r/g, '').split('\n').filter((l) => !NAUKRI_NOISE.test(l));
  let headline = '';
  const i = lines.findIndex((l) => HEADLINE.test(l));
  if (i >= 0) {
    const same = lines[i].match(HEADLINE)[2].trim();
    let j = i;
    if (same) headline = same;
    else {
      j = i + 1;
      while (j < lines.length && !lines[j].trim()) j += 1;
      headline = (lines[j] || '').trim();
    }
    lines.splice(i, j - i + 1);
  }
  return { text: lines.join('\n'), headline: headline.slice(0, 200) };
}

/** A Naukri profile's text -> the resume reader's result (R.data has the builder's shape). */
export function parseNaukriText(text) {
  const { text: body, headline } = naukriText(text);
  const { lines, links } = readText(body);
  const R = parseResume(lines, { links, source: 'naukri' });
  finish(R, { pages: 1 });
  if (headline) R.data.personal.headline = headline;
  return R;
}

/** Reads a Naukri file in the browser. PDF and .docx go through the resume import; the rest is read as text. */
export async function readNaukri(file) {
  const name = file?.name || 'file';
  if (/\.(pdf|docx)$/i.test(name) || file.type === 'application/pdf') {
    const { importResume } = await import('./index');
    return importResume(file, 'resume');
  }
  if (!/\.(doc|txt|rtf|html?)$/i.test(name)) throw Object.assign(new Error('Please upload the file you downloaded from Naukri: PDF, Word (.doc or .docx) or text.'), { code: 'type' });
  if (file.size > 5 * 1024 * 1024) throw Object.assign(new Error('This file is over 5 MB. Try a smaller copy.'), { code: 'size' });
  const text = fileText(new Uint8Array(await file.arrayBuffer()));
  if (text.replace(/\s/g, '').length < 40) throw Object.assign(new Error('We couldn’t read any text in this file. Try the PDF from Naukri instead.'), { code: 'empty' });
  return parseNaukriText(text);
}
