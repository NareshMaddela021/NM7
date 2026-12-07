// "Sample - replace this": text a ready resume put in as a guide (the template's career objective, its project) that
// the person has not replaced yet. The resume keeps short fingerprints of that text in `sampleLeft` (never the text
// itself), so a part stops being "sample" the moment it is edited, wherever that happens (the ready resume steps or
// the builder). Text with [square brackets] still in it counts as sample too.
//
// Screens show the marker (ResumePreview `marks`); the PDF and Word makers never read it, so a download never carries
// the marker styling. Before a download the ready resume result screen lists what is still sample (sampleParts) and
// offers to go back, to leave those parts out (withoutSample) or to download as it is.

const BRACKETS = /\[[^\]]*\]/;
const t = (v) => String(v ?? '').trim();

function fp(v) {
  let h = 0x811c9dc5;
  for (const c of String(v || '')) { h ^= c.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(36);
}

/** The fingerprint of one part: kind 'summary' (a string) or a list entry ('proj' / 'exp'). */
export function sampleKey(kind, v) {
  if (kind === 'summary') return fp(`summary\n${t(v)}`);
  if (kind === 'proj') return fp(`proj\n${t(v?.title)}\n${t(v?.description)}`);
  if (kind === 'exp') return fp(`exp\n${t(v?.role)}\n${t(v?.company)}\n${t(v?.description)}`);
  return '';
}

const textOf = (kind, v) => (kind === 'summary' ? t(v) : kind === 'proj' ? `${t(v?.title)} ${t(v?.description)}` : `${t(v?.role)} ${t(v?.company)} ${t(v?.description)}`);

/** True while this part is still the sample's text (or still has [brackets] in it). */
export function isSample(d, kind, v) {
  const text = textOf(kind, v);
  if (!text.trim()) return false;
  if (BRACKETS.test(text)) return true;
  return Array.isArray(d?.sampleLeft) && d.sampleLeft.includes(sampleKey(kind, v));
}

const NAMES = { summary: 'Career objective', proj: 'Project', exp: 'Internship' };
/** What is still sample, for the download warning: [{ kind, index, label }]. Switched-off entries don't print. */
export function sampleParts(d) {
  if (!d) return [];
  const out = [];
  if (!d.hidden?.summary && isSample(d, 'summary', d.summary)) out.push({ kind: 'summary', index: -1, label: NAMES.summary });
  for (const kind of ['proj', 'exp']) {
    if (d.hidden?.[kind]) continue;
    (d[kind] || []).forEach((x, i) => { if (!x?.off && isSample(d, kind, x)) out.push({ kind, index: i, label: `${NAMES[kind]}: ${t(x.title || x.role) || 'untitled'}` }); });
  }
  return out;
}

/** The resume without the parts that are still sample (for "Download without them"). */
export function withoutSample(d) {
  if (!d) return d;
  const out = structuredClone(d);
  if (isSample(d, 'summary', d.summary)) out.summary = '';
  for (const kind of ['proj', 'exp']) out[kind] = (d[kind] || []).filter((x) => !isSample(d, kind, x));
  if (!out.exp.length) out.hidden = { ...(out.hidden || {}), exp: true };
  delete out.sampleLeft;
  return out;
}
