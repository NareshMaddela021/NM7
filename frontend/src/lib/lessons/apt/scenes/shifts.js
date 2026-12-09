// Aptitude scene for time and work in turns: shifts. A wall of strips painted day by day like the wall scene, but the
// people working change: phases [{ who: [names], days }] (the last phase may leave out days and goes on until the wall
// is done). With pay (₹), each person's share of it follows the strips they painted. The total is the LCM of the days
// unless the view gives `units`; every strip, day count and share shown is worked out here from the view's data.
import { lcmAll, rupees, show } from '../num.js';

const posInt = (x) => Number.isInteger(x) && x > 0;

/** Walk the phases day by day: per person the units done, and the owner of each strip in order. Stops at `upto` days
 *  (Infinity for the whole job). */
function walk(workers, phases, total, upto) {
  const rate = Object.fromEntries(workers.map((w) => [w.name, total / w.days]));
  const by = Object.fromEntries(workers.map((w) => [w.name, 0]));
  const owner = [];
  const ends = [];
  let done = 0;
  let day = 0;
  phases.forEach((ph, k) => {
    const perDay = ph.who.reduce((s, n) => s + (rate[n] || 0), 0);
    const left = total - done;
    const need = perDay ? left / perDay : Infinity;
    const len = k === phases.length - 1 && ph.days === undefined ? need : Math.min(ph.days || 0, need);
    const start = day;
    const run = Math.max(0, Math.min(len, upto - start));
    for (const n of ph.who) {
      const units = (rate[n] || 0) * run;
      by[n] += units;
    }
    // strips: whole days paint each person's strips in turn; a part day paints its share
    for (let d = 0; d < Math.ceil(run - 1e-9); d += 1) {
      const part = Math.min(1, run - d);
      for (const n of ph.who) for (let s = 0; s < Math.floor((rate[n] || 0) * part + 1e-9); s += 1) if (owner.length < total) owner.push(n);
    }
    done += perDay * run;
    day = start + len;
    ends.push({ start, days: len, perDay, who: ph.who });
  });
  return { by, owner, done: Math.min(total, done), finish: day, ends, rate };
}

const shifts = {
  compute(v) {
    const workers = v.workers || [];
    const phases = v.phases || [{ who: workers.map((w) => w.name) }];
    const total = v.units || lcmAll(workers.map((w) => w.days));
    const whole = walk(workers, phases, total, Infinity);
    const day = v.day || 0;
    const now = walk(workers, phases, total, day);
    const last = whole.ends[whole.ends.length - 1];
    const values = { total, days: whole.finish, more: last.days, done: now.done, left: total - now.done, day };
    workers.forEach((w) => {
      values[`rate.${w.name}`] = whole.rate[w.name];
      values[`units.${w.name}`] = whole.by[w.name];
      if (v.pay) values[`pay.${w.name}`] = (v.pay * whole.by[w.name]) / total;
    });
    const phase = whole.ends.find((p) => day < p.start + p.days - 1e-9) || last;
    const tracker = [['Day', show(day)], ['Work done', `${show(now.done)} of ${total} units`]];
    if (day > 0 || phases.length > 1) tracker.push(['Working now', `${phase.who.join(' + ')}, ${show(phase.perDay)} ${phase.perDay === 1 ? 'unit' : 'units'} a day`]);
    if (now.done >= total - 1e-9 && day > 0) {
      tracker.push(['Finished in', `${show(whole.finish)} days`]);
      if (v.pay) workers.forEach((w) => tracker.push([`${w.name}'s pay`, rupees(values[`pay.${w.name}`])]));
    }
    return { total, workers: workers.map((w) => ({ ...w, rate: whole.rate[w.name] })), owner: now.owner.slice(0, Math.floor(now.done + 1e-9)), active: phase.who, phases: whole.ends, by: now.by, pay: v.pay || 0, values, tracker };
  },
  check(v) {
    const out = [];
    const ws = v.workers || [];
    if (!ws.length || ws.length > 3) out.push('needs 1 to 3 workers');
    for (const w of ws) if (!w.name || !posInt(w.days)) out.push('each worker needs a name and whole days');
    const total = v.units || lcmAll(ws.map((w) => w.days || 1));
    if (total > 60) out.push('at most 60 units (they are drawn as strips)');
    for (const w of ws) if (w.days && !Number.isInteger(total / w.days)) out.push(`${w.name}'s days must divide the total`);
    const names = ws.map((w) => w.name);
    (v.phases || []).forEach((ph, k) => {
      if (!Array.isArray(ph.who) || !ph.who.length || ph.who.some((n) => !names.includes(n))) out.push(`phase ${k + 1} needs workers from the list`);
      if (ph.days !== undefined && !(ph.days > 0)) out.push(`phase ${k + 1} days must be above 0`);
      if (ph.days === undefined && k !== (v.phases.length - 1)) out.push('only the last phase can leave out days');
    });
    if (v.pay !== undefined && !(v.pay > 0)) out.push('pay must be above 0');
    return out;
  },
};

export const SCENES = { shifts };
