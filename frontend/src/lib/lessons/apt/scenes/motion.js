// Aptitude scene for speed, distance and time: move. Trains, boats or people on a straight track. Two movers close
// the gap at the sum of their speeds (towards each other) or the difference (same way); a train passing a pole or a
// platform covers its own length plus the platform's; a boat goes at its speed plus the stream downstream and minus
// it upstream. kmh: true takes speeds in km/h and turns them into m/s (x 5/18) for lengths in metres. Every position
// and time shown comes from the view's data.
import { frac, mul, show, value } from '../num.js';

const toMs = (kmh) => value(mul(frac(Math.round(kmh * 1000), 1000), frac(5, 18)));

const move = {
  compute(v) {
    const unit = v.kmh ? 'm/s' : v.unit || 'km/h';
    const sp = (x) => (v.kmh ? toMs(x) : x);
    const a = { name: v.a.name, length: v.a.length || 0, speed: sp(v.a.speed) };
    const values = {};
    const tracker = [];
    if (v.kmh) tracker.push([`${v.a.name}'s speed`, `${show(v.a.speed)} x 5/18 = ${show(a.speed)} m/s`]);
    let b = null;
    let rel = a.speed;
    let effective = a.speed;
    if (v.mode === 'boat') {
      const s = v.stream || 0;
      values.down = a.speed + s;
      values.up = a.speed - s;
      effective = v.dir === 'up' ? values.up : values.down;
      rel = effective;
      tracker.push(['Downstream', `${show(a.speed)} + ${show(s)} = ${show(values.down)} ${unit}`], ['Upstream', `${show(a.speed)} - ${show(s)} = ${show(values.up)} ${unit}`]);
    } else if (v.b) {
      b = { name: v.b.name, length: v.b.length || 0, speed: sp(v.b.speed || 0), dir: v.b.dir || 'opposite' };
      rel = b.dir === 'same' ? Math.abs(a.speed - b.speed) : a.speed + b.speed;
      tracker.push([b.dir === 'same' ? 'Gap closes at' : 'Closing speed', `${show(a.speed)} ${b.dir === 'same' ? '-' : '+'} ${show(b.speed)} = ${show(rel)} ${unit}`]);
    }
    const distance = (v.gap || 0) + a.length + (b ? b.length : 0);
    const time = rel > 0 ? distance / rel : 0;
    const t = v.t || 0;
    const covered = Math.min(distance, t * rel);
    Object.assign(values, { rel, effective, distance, time, covered, t });
    if (distance) tracker.push(['To cover', `${show(distance)}${v.kmh ? ' m' : ''}`], ['Time', `${show(t)} of ${show(time)}`]);
    // positions on the track (0..1) for the picture
    const track = Math.max(distance, 1) * 1.15;
    const ax = Math.min(1, (t * a.speed) / track);
    const bx = b ? (b.dir === 'same' ? ((v.gap || 0) + a.length + t * b.speed) / track : 1 - Math.min(1, (t * b.speed) / track)) : null;
    return { mode: v.mode || 'road', a, b, unit, rel, distance, time, ax, bx, track, values, tracker };
  },
  check(v) {
    const out = [];
    if (!v.a || !v.a.name || !(v.a.speed > 0)) out.push('needs a {name, speed}');
    if (v.mode === 'boat' && !(v.stream >= 0 && v.stream < (v.a?.speed || 0))) out.push('a boat needs a stream slower than the boat');
    if (v.b && !v.b.name) out.push('b needs a name');
    if (v.b && !['same', 'opposite'].includes(v.b.dir || 'opposite')) out.push('b.dir is same or opposite');
    if (v.mode && !['road', 'train', 'boat'].includes(v.mode)) out.push('mode is road, train or boat');
    return out;
  },
};

export const SCENES = { move };
