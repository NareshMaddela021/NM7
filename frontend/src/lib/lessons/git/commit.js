// nm7 Courses, Git and GitHub basics: a commit object for the simulated Git (model.js) and the practice GitHub
// (hub.js). Ids are 7 hex characters made from the commit's content and a counter, so the same commands always give
// the same ids: lessons, tests and the student's screen agree.

function hash(s) {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i += 1) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return (h >>> 0).toString(16).padStart(8, '0').slice(0, 7);
}

/** A new commit object { id, msg, parents, tree, lane, by, seq } (not yet on any branch). */
export function makeCommit(commits, { msg, parents, tree, lane, by, seq }) {
  let id = hash(`${seq}|${parents.join(',')}|${msg}|${by}|${JSON.stringify(tree)}`);
  while (commits[id]) id = hash(`${id}+`);
  return { id, msg, parents, tree: { ...tree }, lane, by, seq };
}
