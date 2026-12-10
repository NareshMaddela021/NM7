// Mock company tests: the API (backend/app/seek/mock/router.py). The server keeps the test, the clock and the
// marks, so the preview build (no API) cannot run one; the pages say so.
import { LIVE, http } from '../../services/http';

let call = LIVE ? http : null;

/** True when the tests can run (the real site, signed in). */
export const mockAvailable = () => !!call;

/** Tests only: a fake server in place of the API (null: none). */
export function _setApiForTests(fn) { call = fn; }

const req = (path, opts) => call(`/api/me/mock${path}`, opts);
const at = (id) => `/attempts/${encodeURIComponent(id)}`;

/** { tests, attempts (newest first), running } */
export const listTests = () => req('');
/** Starts a test (or resumes my running attempt of it): the running attempt. extra: { avoidLast } leaves out the
 *  questions of my last finished attempt of it (a company prep pack's mock 2). */
export const startAttempt = (testId, extra = {}) => req('/attempts', { method: 'POST', body: { testId, ...extra } });
/** Running: the current section and the time left; finished: the report. */
export const getAttempt = (id) => req(at(id));
/** { section, qid, choice? | clear?, flagged?, visited?, seconds? } */
export const saveAnswer = (id, body) => req(`${at(id)}/answers`, { method: 'PUT', body });
/** { section, pid, lang?, code?, result? } */
export const saveCode = (id, body) => req(`${at(id)}/code`, { method: 'PUT', body });
const AI_WAIT = 120_000; // ending the test runs the essay's AI check (Infosys- and Wipro-style tests)
/** The finished attempt's report (the essay is checked first when it is due, so this may take longer). */
export const getReport = (id) => req(at(id), { timeout: AI_WAIT });
/** { section, text }: the essay of an essay section. */
export const saveEssay = (id, body) => req(`${at(id)}/essay`, { method: 'PUT', body });
export const submitSection = (id, n) => req(`${at(id)}/sections/${n}/submit`, { method: 'POST', timeout: AI_WAIT });
/** A tab switch or a full-screen exit (a warning only). */
export const sendHonesty = (id, kind) => req(`${at(id)}/honesty`, { method: 'POST', body: { kind } });
/** Moves to another section of the current shared-timer block (the server refuses any other section). */
export const openSection = (id, n) => req(`${at(id)}/sections/${n}/open`, { method: 'POST' });
/** Submits the whole test: the current section (or block) and every later one close on the server (later ones count
 * as unanswered with 0 time). Safe to repeat: a finished attempt sends its report again. */
export const submitTest = (id) => req(`${at(id)}/submit`, { method: 'POST', timeout: AI_WAIT });
