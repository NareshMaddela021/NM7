// Aptitude methods for Speed, distance and time (chapter 5). Each works a question two ways: the shortcut (the lines
// in the Shortcut panel and after a right Try it) and a separately worked long way (minute by minute, metres per hour,
// a made-up road length, or two sums), compared in aptLessons.test.js.
import { add, div, frac, fracText, lcm, mul, show, value } from '../num.js';

const one = (x, unit) => (x === 1 && unit === 'hours' ? 'hour' : unit);
const done = (answer, unit, short, long, check) => ({ answer, unit, text: `${show(answer)} ${one(answer, unit)}`, short, long, check });
const HOURS = { time: 'hours', distance: 'km', speed: 'km/h' };

/** The triangle: two of distance (km), speed (km/h) and time (hours) give the third. find: 'time' | 'distance' | 'speed'. */
export function sdt({ distance, speed, time, find }) {
  let answer;
  let short;
  if (find === 'time') { answer = distance / speed; short = ['Hide Time in the triangle: Time = Distance / Speed', `${show(distance)} / ${show(speed)} = ${show(answer)} hours`]; }
  else if (find === 'distance') { answer = speed * time; short = ['Hide Distance in the triangle: Distance = Speed x Time', `${show(speed)} x ${show(time)} = ${show(answer)} km`]; }
  else { answer = distance / time; short = ['Hide Speed in the triangle: Speed = Distance / Time', `${show(distance)} / ${show(time)} = ${show(answer)} km/h`]; }
  // the long way: go minute by minute
  let long;
  let check;
  if (find === 'time') {
    const perMin = div(frac(Math.round(speed * 100), 100), frac(60, 1));
    const mins = div(frac(Math.round(distance * 100), 100), perMin);
    long = [`In 1 minute: ${show(speed)} / 60 = ${fracText(perMin)} km`, `Minutes: ${show(distance)} / ${perMin[1] === 1 ? fracText(perMin) : `(${fracText(perMin)})`} = ${fracText(mins)}`, `${fracText(mins)} / 60 = ${show(value(mins) / 60)} hours`];
    check = value(mins) / 60;
  } else if (find === 'distance') {
    const mins = time * 60;
    long = [`${show(time)} hours = ${show(mins)} minutes`, `In 1 minute: ${show(speed)} / 60 = ${show(speed / 60)} km`, `${show(mins)} x ${show(speed / 60)} = ${show((mins * speed) / 60)} km`];
    check = (mins * speed) / 60;
  } else {
    const mins = time * 60;
    long = [`${show(time)} hours = ${show(mins)} minutes`, `In 1 minute: ${show(distance)} / ${show(mins)} = ${show(distance / mins)} km`, `In 60 minutes: 60 x ${show(distance / mins)} = ${show((60 * distance) / mins)} km`];
    check = (60 * distance) / mins;
  }
  return done(answer, HOURS[find], short, long, check);
}

/** km/h into m/s (x 5/18), or back (x 18/5). */
export function speedUnits({ kmh, ms }) {
  if (kmh !== undefined) {
    const answer = value(mul(frac(kmh, 1), frac(5, 18)));
    const short = ['km/h to m/s: x 5/18', `${show(kmh)} x 5 / 18 = ${show(answer)} m/s`];
    const long = [`${show(kmh)} km in 1 hour = ${show(kmh * 1000)} m in 3600 seconds`, `${show(kmh * 1000)} / 3600 = ${show((kmh * 1000) / 3600)} m each second`];
    return done(answer, 'm/s', short, long, (kmh * 1000) / 3600);
  }
  const answer = value(mul(frac(ms, 1), frac(18, 5)));
  const short = ['m/s to km/h: x 18/5', `${show(ms)} x 18 / 5 = ${show(answer)} km/h`];
  const long = [`${show(ms)} m each second = ${show(ms * 3600)} m in 1 hour`, `${show(ms * 3600)} m = ${show((ms * 3600) / 1000)} km, so ${show((ms * 3600) / 1000)} km/h`];
  return done(answer, 'km/h', short, long, (ms * 3600) / 1000);
}

/** Average speed over two stretches of the same length at two speeds: 2ab / (a + b) (shortcut) against a made-up road
 *  length of LCM(a, b) km, total distance over total time. */
export function averageSpeed({ speeds }) {
  const [a, b] = speeds;
  const answer = (2 * a * b) / (a + b);
  const short = ['Same distance both ways: 2 x a x b / (a + b)', `2 x ${a} x ${b} / (${a} + ${b}) = ${2 * a * b} / ${a + b} = ${show(answer)} km/h`];
  const road = lcm(a, b);
  const t1 = road / a;
  const t2 = road / b;
  const long = [`Say the road is LCM(${a}, ${b}) = ${road} km`, `Going ${road} / ${a} = ${show(t1)} hours, back ${road} / ${b} = ${show(t2)} hours`, `${2 * road} km / ${show(t1 + t2)} hours = ${show((2 * road) / (t1 + t2))} km/h`];
  return done(answer, 'km/h', short, long, (2 * road) / (t1 + t2));
}

/** Two movers a gap apart: towards each other (dir 'opposite') the gap closes at a + b, the same way at a - b. */
export function relativeMeet({ speeds, gap, dir = 'opposite' }) {
  const [a, b] = speeds;
  const rel = dir === 'same' ? Math.abs(a - b) : a + b;
  const answer = gap / rel;
  const short = [`${dir === 'same' ? 'Same way: take away' : 'Towards each other: add'} the speeds, ${a} ${dir === 'same' ? '-' : '+'} ${b} = ${rel} km/h`, `${gap} / ${rel} = ${show(answer)} ${one(answer, 'hours')}`];
  // the long way: say they meet after T hours and write what each covers
  const t = div(frac(gap, 1), dir === 'same' ? frac(Math.abs(a - b), 1) : add(frac(a, 1), frac(b, 1)));
  const long = dir === 'same'
    ? [`After T hours the faster has gone ${Math.max(a, b)} x T, the slower ${Math.min(a, b)} x T`, `The faster catches up when ${Math.max(a, b)} x T = ${Math.min(a, b)} x T + ${gap}`, `${Math.abs(a - b)} x T = ${gap}, T = ${fracText(t)} ${one(value(t), 'hours')}`]
    : [`After T hours they have gone ${a} x T and ${b} x T`, `They meet when ${a} x T + ${b} x T = ${gap}`, `${a + b} x T = ${gap}, T = ${fracText(t)} ${one(value(t), 'hours')}`];
  return done(answer, 'hours', short, long, value(t));
}

/** A train passing a pole (platform 0), a platform, or another train: seconds. Speeds in km/h, lengths in m;
 *  other = { length, speed, dir: 'opposite' | 'same' }. */
export function trainCross({ length, speed, platform = 0, other = null }) {
  const extra = other ? other.length : platform;
  const dist = length + extra;
  const relKmh = other ? (other.dir === 'same' ? Math.abs(speed - other.speed) : speed + other.speed) : speed;
  const ms = value(mul(frac(relKmh, 1), frac(5, 18)));
  const answer = dist / ms;
  const short = [
    other ? `Speeds ${other.dir === 'same' ? 'take away' : 'add'}: ${speed} ${other.dir === 'same' ? '-' : '+'} ${other.speed} = ${relKmh} km/h` : `Speed: ${speed} km/h`,
    `${relKmh} x 5/18 = ${show(ms)} m/s`,
    `Length to pass: ${length} + ${extra} = ${dist} m; ${dist} / ${show(ms)} = ${show(answer)} seconds`,
  ];
  const perHour = relKmh * 1000;
  const perSec = perHour / 3600;
  const long = [`In 1 hour: ${show(perHour)} m; in 1 second: ${show(perHour)} / 3600 = ${show(perSec)} m`, `${dist} m / ${show(perSec)} = ${show(dist / perSec)} seconds`];
  return done(answer, 'seconds', short, long, dist / perSec);
}

/** Boats: from the downstream and upstream speeds find the stream or the boat (want), or from the boat and stream speeds
 *  find the hours for km going dir ('down' | 'up'). */
export function boatSpeeds({ down, up, boat, stream, km, dir = 'down', want }) {
  if (want) {
    const st = (down - up) / 2;
    const bt = (down + up) / 2;
    const answer = want === 'stream' ? st : bt;
    const short = want === 'stream'
      ? ['Stream = (downstream - upstream) / 2', `(${down} - ${up}) / 2 = ${show(st)} km/h`]
      : ['Still water = (downstream + upstream) / 2', `(${down} + ${up}) / 2 = ${show(bt)} km/h`];
    const b2 = down + up;
    const long = [`Boat + stream = ${down} and boat - stream = ${up}`, `Add them: 2 x boat = ${b2}, so boat = ${show(b2 / 2)}`, `Stream = ${down} - ${show(b2 / 2)} = ${show(down - b2 / 2)}`];
    return done(answer, 'km/h', short, long, want === 'stream' ? down - b2 / 2 : b2 / 2);
  }
  const sp = dir === 'up' ? boat - stream : boat + stream;
  const answer = km / sp;
  const short = [`${dir === 'up' ? 'Upstream: boat - stream' : 'Downstream: boat + stream'} = ${boat} ${dir === 'up' ? '-' : '+'} ${stream} = ${sp} km/h`, `${km} / ${sp} = ${show(answer)} hours`];
  const perMin = sp / 60;
  const long = [`In 1 minute the boat goes ${sp} / 60 = ${show(perMin)} km`, `${km} km takes ${show(km / perMin)} minutes = ${show(km / perMin / 60)} hours`];
  return done(answer, 'hours', short, long, km / perMin / 60);
}

export const METHODS = { sdt, speedUnits, averageSpeed, relativeMeet, trainCross, boatSpeeds };
