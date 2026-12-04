// Masked phone numbers on pages other people see: the country code and the first 2 digits stay.
// '+91 98765 43210' -> '+91 98XXX XXXXX'. Same rules as backend/app/me/phone_mask.py. The owner's own builder,
// preview and downloads are never masked; a shared page reveals the number only through "Show number" (server).
const KEEP = 2;
export function maskPhone(phone) {
  const s = String(phone || '').trim();
  if (!s) return '';
  let head = ''; let rest = s;
  const m = s.match(/^(\+\d{1,3})(?=[\s\-.()])/);
  if (m) { head = m[1]; rest = s.slice(m[0].length); } else if (s.startsWith('+91') && s.replace(/\D/g, '').length === 12) { head = '+91 '; rest = s.slice(3); } else if (s.startsWith('+')) { head = `${s.slice(0, 3)} `; rest = s.slice(3); }
  let kept = 0;
  return head + [...rest].map((ch) => (/\d/.test(ch) ? (kept++ < KEEP ? ch : 'X') : ch)).join('');
}
/** The resume with its phone masked (the sample person in the template gallery, the preview's share page). */
export function withMaskedPhone(d) {
  const full = String(d?.personal?.phone || '').trim();
  if (!full) return d;
  const masked = maskPhone(full);
  const swap = (v) => (typeof v === 'string' ? v.split(full).join(masked) : Array.isArray(v) ? v.map(swap) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, swap(x)])) : v);
  const out = swap(d);
  return { ...out, personal: { ...out.personal, phone: masked } };
}
