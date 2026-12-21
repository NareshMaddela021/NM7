// The Discuss tab of every coding question: a simple thread per question (backend app/discuss: signed-in students
// post a question or a reply, newest first, and can report a post). A question's thread id is its kind and its id,
// e.g. practice:arrays-e1, dsa:dsa-1-3-q1, sql:sql-1-1-q2, basics:<id>. Without a server (the preview build) there is
// no thread: the tab says the discussion opens soon.
import { LIVE, http } from '../services/http';

const enc = encodeURIComponent;
export const MAX_TEXT = 2000;
export const threadId = (kind, id) => `${kind}:${id}`;
/** Can this build talk to the discussion server at all? */
export const discussLive = () => LIVE;

/** { posts: [{ id, parent, name, text, at, mine, reported, replies: [...] }] } */
export const loadThread = (qid) => http(`/api/me/discuss/${enc(qid)}`);
/** { post } */
export const sendPost = (qid, text, parent = null) => http(`/api/me/discuss/${enc(qid)}`, { method: 'POST', body: { text, parent } });
/** { ok: true } */
export const reportPost = (id, reason = '') => http(`/api/me/discuss/posts/${enc(id)}/report`, { method: 'POST', body: { reason } });
