// Written English: the API (backend/app/seek/essay/router.py). The server keeps the essays, the feedback and the
// daily count of AI checks, so the preview build (no API) cannot check an essay; the pages say so.
import { LIVE, http } from '../../services/http';

let call = LIVE ? http : null;

/** True when essays can be saved and checked (the real site, signed in). */
export const essayAvailable = () => !!call;

/** Tests only: a fake server in place of the API (null: none). */
export function _setApiForTests(fn) { call = fn; }

const req = (path, opts) => call(`/api/me/essays${path}`, opts);
const one = (id) => `/${encodeURIComponent(id)}`;
const AI_WAIT = 120_000; // an AI check (and its one retry on the stronger model) can take longer than a normal request

/** { themes, topics, essays (newest first), left, perDay, aiOn, minutes, target } */
export const listEssays = () => req('');
/** Saves and checks an essay: the essay with its feedback (or the basic checks and a note). */
export const sendEssay = (body) => req('', { method: 'POST', body, timeout: AI_WAIT });
/** One of my essays (a queued one is checked when a check is left today). */
export const getEssay = (id) => req(one(id), { timeout: AI_WAIT });
/** Check a saved essay now (uses one of today's checks). */
export const checkEssay = (id) => req(`${one(id)}/check`, { method: 'POST', timeout: AI_WAIT });
/** "Check tomorrow": the essay is checked the next time it is opened on a day with a check left. */
export const queueEssay = (id) => req(`${one(id)}/queue`, { method: 'POST' });
