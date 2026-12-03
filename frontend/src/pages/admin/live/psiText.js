// Admin -> Daily report -> PageSpeed: the small formatting rules (no React, tested on their own).

export const secs = (msv) => (msv == null ? '-' : `${(msv / 1000).toFixed(1)} s`);
export const msv = (v) => (v == null ? '-' : `${Math.round(v).toLocaleString('en-IN')} ms`);
export const clsText = (v) => (v == null ? '-' : String(Number(v.toFixed(3))));
export const score = (v) => (v == null ? '-' : String(v));

/** Is this number flagged? perf below the limit, CLS above it. */
export function isBad(key, v, limits) {
  if (v == null) return false;
  if (key === 'perf') return v < limits.perfMin;
  if (key === 'cls') return v > limits.clsMax;
  return false;
}

/** The trend in words for screen readers: "Performance over 4 runs: 90, 88, 75, 76." */
export function trendText(rows, key = 'perf', label = 'Performance') {
  const vals = (rows || []).map((r) => r[key]).filter((v) => v != null);
  if (!vals.length) return `${label}: no runs yet.`;
  return `${label} over ${vals.length} ${vals.length === 1 ? 'run' : 'runs'}: ${vals.join(', ')}.`;
}

/** Checks grouped for the table: the site-wide ones, then one row per page (title, canonical). */
export function groupChecks(checks, pages) {
  const site = (checks || []).filter((c) => !/^(title|canonical)_/.test(c.key));
  const byKey = Object.fromEntries((checks || []).map((c) => [c.key, c]));
  const rows = (pages || []).filter((p) => p.url).map((p) => ({ key: p.key, label: p.label, url: p.url, title: byKey[`title_${p.key}`], canonical: byKey[`canonical_${p.key}`] }));
  return { site, rows };
}
