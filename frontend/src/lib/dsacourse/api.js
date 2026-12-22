// DSA course (PLAN DSA-BEGINNER), browser side of /api/me/dsacourse (backend app/lessons/dsacourse.py). The browser
// runs a Python or JavaScript answer against the problem's tests and reports the result; the server keeps it and
// completes Coding practice and the Assignment. Java and C++ never reach the server from here: they will run on the
// code runner later (no runner is called now, nothing is spent). The Start here quick check is marked on the server.
// Without a server (the preview build) every call answers null and the screens keep the result in this browser.
import { apiOf } from './apiOf';

const DSA = apiOf('dsacourse');
// (each a function of its own, so a test can mock this module's named calls)
export const loadStart = (...a) => DSA.loadStart(...a);
export const sendCheck = (...a) => DSA.sendCheck(...a);
export const loadMine = (...a) => DSA.loadMine(...a);
export const sendResult = (...a) => DSA.sendResult(...a);
export const sendGrand = (...a) => DSA.sendGrand(...a);
