// Admin -> SEO: small pure helpers for the AI visibility log and the AI referral table (tested in seoText.test.js).

export const cellKey = (q, engine, t) => `${q}|${engine}|${t}`;

/** The month's saved cells as { "q|engine|try": { cited, who, note } }. */
export function cellMap(cells) {
  const out = {};
  for (const c of cells || []) out[cellKey(c.q, c.engine, c.try)] = { cited: c.cited ?? null, who: c.who || '', note: c.note || '' };
  return out;
}

const BLANK = { cited: null, who: '', note: '' };
const same = (a, b) => (a.cited ?? null) === (b.cited ?? null) && (a.who || '').trim() === (b.who || '').trim() && (a.note || '').trim() === (b.note || '').trim();

/** The cells the person changed since the last save, ready for PUT /api/admin/seo/ai-log/{month}. */
export function changedCells(saved, draft) {
  const out = [];
  for (const [k, v] of Object.entries(draft)) {
    if (same(saved[k] || BLANK, v)) continue;
    const [q, engine, t] = k.split('|');
    out.push({ q, engine, try: Number(t), cited: v.cited ?? null, who: (v.who || '').trim(), note: (v.note || '').trim() });
  }
  return out;
}

/** "3 of 4 (75%)" or "Nothing logged". */
export function shareText(s) {
  if (!s || !s.logged) return 'Nothing logged';
  return `${s.cited} of ${s.logged} (${s.share}%)`;
}

/** "+10 pts", "-5 pts", "no change" or "" (nothing to compare). */
export function changeText(change) {
  if (change == null) return '';
  if (change === 0) return 'no change';
  return `${change > 0 ? '+' : ''}${change} pts`;
}

/** "Nov 2026" from "2026-11". */
export function monthLabel(m) {
  const [y, mm] = String(m || '').split('-').map(Number);
  if (!y || !mm) return m || '';
  return new Date(Date.UTC(y, mm - 1, 1)).toLocaleDateString('en-IN', { month: 'short', year: 'numeric', timeZone: 'UTC' });
}

/** "Week of 30 Nov 2026" from the Monday "2026-11-30". */
export function weekLabel(w) {
  const d = new Date(`${w}T00:00:00Z`);
  if (Number.isNaN(d.getTime())) return w || '';
  return `Week of ${d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })}`;
}

/** Sources that appear in any week, in the server's order: the table's columns. */
export function sourcesSeen(sources, weeks) {
  const seen = new Set((weeks || []).flatMap((w) => Object.keys(w.bySource || {})));
  return (sources || []).filter((s) => seen.has(s.key));
}

/** The question list typed in a textarea, one per line, matched back to the saved ids by text or position. */
export function questionsFromText(text, saved) {
  const lines = String(text || '').split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean);
  const byText = new Map((saved || []).map((q) => [q.text.toLowerCase(), q.id]));
  return lines.map((t, i) => ({ id: byText.get(t.toLowerCase()) || (saved?.[i] && !lines.some((l) => l.toLowerCase() === saved[i].text.toLowerCase()) ? saved[i].id : undefined), text: t }));
}
