// PR MS: this browser's copy of which /me menu sections a person opened or closed, per role and device ('desk': the
// side menu on a computer, 'phone': the More sheet). The account's saved prefs come first (users.simple.menu_open,
// read in pages/me/MeLayout.jsx); this copy is the fallback when they are not there (offline, or not saved yet).
// Browser storage can be missing or blocked (private windows, blocked site data): every read and write is wrapped.
import { cleanOpen, DEVICES } from './meMenu';

export const OPEN_KEY = 'nm7-me-menu-open';
const ROLES = ['seeker', 'student'];

function readAll() {
  try {
    const v = JSON.parse(window.localStorage.getItem(OPEN_KEY) || '{}');
    return v && typeof v === 'object' && !Array.isArray(v) ? v : {};
  } catch {
    return {};
  }
}

/** { group: open } saved in this browser for the role and device, or null when there is none. */
export function readOpenLocal(role, device) {
  if (!ROLES.includes(role) || !DEVICES.includes(device)) return null;
  const v = readAll()?.[role]?.[device];
  return v && typeof v === 'object' && !Array.isArray(v) ? cleanOpen(v) : null;
}

/** Keep `open` ({ group: open }) for the role and device in this browser (nothing happens when storage is blocked). */
export function writeOpenLocal(role, device, open) {
  if (!ROLES.includes(role) || !DEVICES.includes(device)) return;
  try {
    const all = readAll();
    const mine = all[role] && typeof all[role] === 'object' ? all[role] : {};
    window.localStorage.setItem(OPEN_KEY, JSON.stringify({ ...all, [role]: { ...mine, [device]: cleanOpen(open) } }));
  } catch {
    /* storage blocked or full: the account's copy still has it */
  }
}
