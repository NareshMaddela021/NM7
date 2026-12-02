// Project mode: download a project as a ZIP and open a ZIP as a project, with fflate (open source, already used for
// the organization export). This file is imported only when someone presses Download / Upload, so fflate is not in
// the page's first download. Nothing leaves the browser: the ZIP is made and read here.
import { strFromU8, strToU8, unzipSync, zipSync } from 'fflate';
import { MAX_CHARS, MAX_FILES, MAX_FOLDERS, cleanPath } from './tree';

export const MAX_ZIP_BYTES = 2 * 1024 * 1024; // a project is at most 300,000 characters: a bigger ZIP isn't one
const SKIP = /(^|\/)(__MACOSX|\.git|node_modules|__pycache__|\.DS_Store)(\/|$)/;

/** The project's files (and empty folders) as ZIP bytes, UTF-8 names. */
export function zipProject(files, folders = []) {
  const tree = {};
  for (const f of files) tree[f.path] = strToU8(f.text);
  for (const d of folders) if (!files.some((f) => f.path.startsWith(`${d}/`))) tree[`${d}/`] = new Uint8Array(0);
  return zipSync(tree, { level: 6 });
}

/** A ZIP's text files as a project: { files, folders, skipped } (skipped: names that were left out and why), or
 * { error: 'big' | 'bad' | 'empty' }. A single top folder (as GitHub's "Download ZIP" makes) is taken off. */
export function unzipProject(bytes) {
  if (!bytes || bytes.length > MAX_ZIP_BYTES) return { error: 'big' };
  let raw;
  try { raw = unzipSync(bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes)); } catch { return { error: 'bad' }; }
  let names = Object.keys(raw).filter((n) => !SKIP.test(n));
  const tops = new Set(names.map((n) => n.split('/')[0]));
  const strip = tops.size === 1 && names.every((n) => n.includes('/')) ? `${[...tops][0]}/` : '';
  if (strip) names = names.filter((n) => n !== strip);
  const files = [];
  const folders = [];
  const skipped = [];
  let chars = 0;
  for (const n of names) {
    const rel = n.slice(strip.length);
    if (rel.endsWith('/')) { const d = cleanPath(rel); if (d && folders.length < MAX_FOLDERS) folders.push(d); continue; }
    const p = cleanPath(rel);
    if (!p) { skipped.push({ name: rel, why: 'name' }); continue; }
    const data = raw[n];
    if (data.includes(0)) { skipped.push({ name: rel, why: 'binary' }); continue; } // pictures and other binary files
    const text = strFromU8(data);
    if (files.length >= MAX_FILES || chars + text.length > MAX_CHARS) { skipped.push({ name: rel, why: 'limit' }); continue; }
    if (files.some((f) => f.path.toLowerCase() === p.toLowerCase())) { skipped.push({ name: rel, why: 'name' }); continue; }
    chars += text.length;
    files.push({ path: p, text });
  }
  if (!files.length) return { error: 'empty' };
  return { files, folders: folders.filter((d) => !files.some((f) => f.path.toLowerCase() === d.toLowerCase())), skipped };
}

/** Saves bytes as a file (a download in the browser). */
export function saveBytes(bytes, name) {
  const url = URL.createObjectURL(new Blob([bytes], { type: 'application/zip' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
