// nm7 Courses, Git and GitHub basics: the commit graph as the scenes and the terminal draw it, worked out from the
// simulated repository (model.js), never written by hand. Each commit sits in the lane of the branch it was made on
// (main on top), left to right in the order the commits were made; lines join a commit to its parents (a merge
// commit has two); branch names, origin/<branch> and the HEAD tag sit on the commits they point at.
import { currentBranch, headId } from './model';

export const LANE_H = 46;
export const STEP_W = 70;
export const PAD = 34;

/**
 * { nodes: [{ id, x, y, lane, msg, merge, refs: [{ name, kind: 'branch' | 'remote' | 'head' }], head }],
 *   edges: [{ from, to, x1, y1, x2, y2, merge }], lanes: [{ name, y }], width, height }
 */
export function layout(repo, { remotes = true } = {}) {
  const tips = [...Object.values(repo.branches), headId(repo), ...(remotes ? Object.values(repo.tracking) : [])].filter(Boolean);
  const seen = new Set();
  const todo = [...tips];
  while (todo.length) {
    const c = todo.pop();
    if (!c || seen.has(c) || !repo.commits[c]) continue;
    seen.add(c);
    todo.push(...repo.commits[c].parents);
  }
  const list = [...seen].map((id) => repo.commits[id]).sort((a, b) => a.seq - b.seq || a.id.localeCompare(b.id));
  const laneNames = ['main'];
  for (const c of list) if (!laneNames.includes(c.lane)) laneNames.push(c.lane);
  const used = laneNames.filter((n) => n === 'main' || list.some((c) => c.lane === n));
  const laneY = (name) => PAD + used.indexOf(name) * LANE_H;
  const pos = new Map();
  list.forEach((c, i) => pos.set(c.id, { x: PAD + i * STEP_W, y: laneY(c.lane) }));
  const cur = currentBranch(repo);
  const hid = headId(repo);
  const nodes = list.map((c) => {
    const refs = [];
    for (const [b, at] of Object.entries(repo.branches)) if (at === c.id) refs.push({ name: b, kind: 'branch', current: b === cur });
    if (remotes) for (const [b, at] of Object.entries(repo.tracking)) if (at === c.id) refs.push({ name: b, kind: 'remote' });
    refs.sort((a, b) => (a.kind === b.kind ? (a.name === 'main' ? -1 : b.name === 'main' ? 1 : a.name.localeCompare(b.name)) : a.kind === 'branch' ? -1 : 1));
    return { id: c.id, ...pos.get(c.id), lane: c.lane, msg: c.msg, by: c.by, merge: c.parents.length > 1, refs, head: c.id === hid };
  });
  const edges = [];
  for (const c of list) {
    c.parents.forEach((p, k) => {
      if (!pos.has(p)) return;
      const a = pos.get(p);
      const b = pos.get(c.id);
      edges.push({ from: p, to: c.id, x1: a.x, y1: a.y, x2: b.x, y2: b.y, merge: k > 0 });
    });
  }
  return {
    nodes, edges,
    lanes: used.map((name) => ({ name, y: laneY(name) })),
    width: PAD * 2 + Math.max(0, list.length - 1) * STEP_W + 90,
    height: PAD * 2 + Math.max(0, used.length - 1) * LANE_H + 18,
    detached: repo.head.id !== undefined,
    unborn: !hid ? cur : null,
  };
}
