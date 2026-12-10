// Company prep packs: the API (backend/app/prep/service.py). The server keeps the packs (the file's defaults with
// Admin's changes), works out progress from existing practice and mocks, and keeps the student's checklist ticks, so
// the preview build (no API) shows a note instead.
import { LIVE, http } from '../services/http';

let call = LIVE ? http : null;

/** True when packs can load (the real site). */
export const prepAvailable = () => !!call;

/** Tests only: a fake server in place of the API (null: none). */
export function _setPrepApiForTests(fn) { call = fn; }

/** { packs: [card with progress], note } */
export const listPacks = () => call('/api/me/prep');
/** One pack: pattern, plan, mocks, interview, checklist, progress. */
export const getPack = (id) => call(`/api/me/prep/${encodeURIComponent(id)}`);
/** Tick or untick one of my own checklist items: { checklist }. */
export const tickItem = (id, key, done) => call(`/api/me/prep/${encodeURIComponent(id)}/checklist`, { method: 'PUT', body: { key, done } });

export const PREP_TABS = ['pattern', 'plan', 'mocks', 'interview', 'checklist'];
/** The tab from ?tab= (the pattern when missing or unknown). */
export const tabOf = (search) => {
  const t = new URLSearchParams(search || '').get('tab');
  return PREP_TABS.includes(t) ? t : 'pattern';
};
/** Minutes as "1 h 30 min" / "45 min". */
export const minutesText = (m) => (m >= 60 ? `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`);
