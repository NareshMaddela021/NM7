// Aptitude scenes for work: wall (a wall of strips painted per person per day, with a badge for how many strips each
// paints a day) and tank (a tank filling from pipes while a leak drains it). The total is the LCM of the days (or
// hours) unless the view gives `units`, so every strip and every level shown is worked out from the view's data.
import { lcmAll, show } from '../num.js';

const posInt = (x) => Number.isInteger(x) && x > 0;

/* ---------- wall ---------- */
const wall = {
  compute(v) {
    const workers = v.workers || [];
    const total = v.units || lcmAll(workers.map((w) => w.days));
    const withRate = workers.map((w) => ({ ...w, rate: total / w.days }));
    const active = withRate.filter((w) => !v.who || v.who === 'all' || v.who === w.name || (Array.isArray(v.who) && v.who.includes(w.name)));
    const perDay = active.reduce((s, w) => s + w.rate, 0);
    const day = v.day || 0;
    const done = Math.min(total, day * perDay);
    const finish = perDay ? total / perDay : 0;
    // which person painted strip k: day by day, each person's strips in turn
    const owner = [];
    for (let d = 0; d < Math.ceil(day) && owner.length < total; d += 1) {
      for (const w of active) for (let k = 0; k < w.rate && owner.length < total; k += 1) owner.push(w.name);
    }
    owner.length = Math.min(owner.length, Math.floor(done + 1e-9));
    const values = { total, together: perDay, days: finish, done, day };
    for (const w of withRate) values[`rate.${w.name}`] = w.rate;
    let trap = null;
    if (v.trap === 'average') trap = { days: workers.reduce((s, w) => s + w.days, 0) / Math.max(1, workers.length), name: 'average' };
    if (v.trap === 'add') trap = { days: workers.reduce((s, w) => s + w.days, 0), name: 'add' };
    if (trap) values.trapDays = trap.days;
    const tracker = [['Day', show(day)], ['Work done', `${show(done)} of ${total} units`]];
    if (active.length > 1 && v.badges !== false) tracker.push(['Together', `${show(perDay)} units a day`]);
    if (done >= total && day > 0) tracker.push(['Finished in', `${show(finish)} days`]);
    return { total, workers: withRate, active: active.map((w) => w.name), perDay, done, owner, trap, values, tracker };
  },
  check(v) {
    const out = [];
    const ws = v.workers || [];
    if (!ws.length || ws.length > 3) out.push('needs 1 to 3 workers');
    for (const w of ws) if (!w.name || !posInt(w.days)) out.push('each worker needs a name and whole days');
    const total = v.units || lcmAll(ws.map((w) => w.days || 1));
    if (total > 60) out.push('at most 60 units (they are drawn as strips)');
    for (const w of ws) if (w.days && !Number.isInteger(total / w.days)) out.push(`${w.name}'s days must divide the total`);
    if (v.trap && !['average', 'add'].includes(v.trap)) out.push('trap is average or add');
    return out;
  },
};

/* ---------- tank ---------- */
const tank = {
  compute(v) {
    const pipes = v.pipes || [];
    const capacity = v.capacity || lcmAll(pipes.map((p) => p.hours));
    const rated = pipes.map((p) => ({ ...p, rate: (p.out ? -1 : 1) * (capacity / p.hours) }));
    const open = rated.filter((p) => !v.open || v.open.includes(p.name));
    const net = open.reduce((s, p) => s + p.rate, 0);
    const hour = v.hour || 0;
    const level = Math.max(0, Math.min(capacity, hour * net));
    const hours = net > 0 ? capacity / net : 0;
    const values = { capacity, net, hours, level, hour };
    for (const p of rated) values[`rate.${p.name}`] = p.rate;
    const tracker = [['Hour', show(hour)], ['Water', `${show(level)} of ${capacity} units`], ['Each hour', `${net >= 0 ? '+' : ''}${show(net)} units`]];
    if (level >= capacity && hour > 0) tracker.push(['Full after', `${show(hours)} hours`]);
    return { capacity, pipes: rated, open: open.map((p) => p.name), net, level, values, tracker };
  },
  check(v) {
    const out = [];
    const ps = v.pipes || [];
    if (!ps.length || ps.length > 4) out.push('needs 1 to 4 pipes');
    for (const p of ps) if (!p.name || !posInt(p.hours)) out.push('each pipe needs a name and whole hours');
    const cap = v.capacity || lcmAll(ps.map((p) => p.hours || 1));
    for (const p of ps) if (p.hours && !Number.isInteger(cap / p.hours)) out.push(`${p.name}'s hours must divide the capacity`);
    if (cap > 120) out.push('capacity at most 120 units');
    return out;
  },
};

export const SCENES = { wall, tank };
