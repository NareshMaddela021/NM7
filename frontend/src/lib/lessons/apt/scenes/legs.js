// Aptitude scene for average speed: legs. A trip in stretches [{ label, km, speed }], each drawn as a bar as long as the
// time it takes. Total distance, total time, the true average (total distance / total time) and the plain middle of
// the speeds (the common mistake) are worked out here; `upto` shows only the first stretches.
import { show } from '../num.js';

const legs = {
  compute(v) {
    const all = (v.legs || []).map((l) => ({ ...l, hours: l.km / l.speed }));
    const upto = v.upto === undefined ? all.length : v.upto;
    const shown = all.slice(0, upto);
    const distance = all.reduce((s, l) => s + l.km, 0);
    const time = all.reduce((s, l) => s + l.hours, 0);
    const avg = distance / time;
    const mean = all.reduce((s, l) => s + l.speed, 0) / Math.max(1, all.length);
    const values = { distance, time, average: avg, mean, upto };
    all.forEach((l, k) => { values[`hours.${k}`] = l.hours; });
    const sd = shown.reduce((s, l) => s + l.km, 0);
    const st = shown.reduce((s, l) => s + l.hours, 0);
    const tracker = [['Distance', `${show(sd)} km`], ['Time', `${show(st)} hours`]];
    if (upto >= all.length && all.length) tracker.push(['Whole trip', `${show(distance)} / ${show(time)} = ${show(avg)} km/h`]);
    return { legs: all, upto, maxHours: Math.max(1e-9, ...all.map((l) => l.hours)), values, tracker };
  },
  check(v) {
    const out = [];
    const ls = v.legs || [];
    if (ls.length < 1 || ls.length > 4) out.push('needs 1 to 4 legs');
    for (const l of ls) if (!l.label || !(l.km > 0) || !(l.speed > 0)) out.push('each leg needs a label, km and speed');
    if (v.upto !== undefined && !(Number.isInteger(v.upto) && v.upto >= 0 && v.upto <= ls.length)) out.push('upto is 0 to the number of legs');
    return out;
  },
};

export const SCENES = { legs };
