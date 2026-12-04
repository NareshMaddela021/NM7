// P2 speed: on a job page (/jobs/<slug>) the job itself is asked for as soon as the main script runs, not after the
// job page's own code has loaded; getJob() (lib/jobBoard.js) takes that answer the first time it asks for the same job.
import { LIVE, http } from '../services/http';

let early = null; // { slug, answer }

/** Starts loading the job of a /jobs/<slug> address (live site only). Returns true when it did. */
export function primeJob(path, ask = http) {
  const m = LIVE || ask !== http ? /^\/jobs\/([^/?#]+)\/?$/.exec(path || '') : null;
  if (!m) return false;
  let slug;
  try { slug = decodeURIComponent(m[1]); } catch { return false; }
  const answer = ask(`/api/jobs/${encodeURIComponent(slug)}`);
  answer.catch(() => {}); // a failure is handled where it is used (the job page asks again)
  early = { slug, answer };
  return true;
}

/** The early answer for this job, once (null when there is none). */
export function takeJob(slug) {
  if (!early || early.slug !== slug) return null;
  const { answer } = early;
  early = null;
  return answer;
}
