// nm7 Courses, Aptitude visually: the engine for lesson.scene "apt" (README.md, Aptitude section). Lessons are data;
// there is no code per lesson. A step names a scene view ({ kind, ...data }) and may play one value of it from a number
// to another (play: { "day": [1, 6] } paints the wall day by day). The scenes (lib/lessons/apt/scenes/*.js) work out
// every number they show, and the tracker, from the view's data; the methods (lib/lessons/apt/methods/*.js) work the
// Shortcut panel and Try it's working two ways. Both registries are filled from their folders, so a new scene or
// method is a new file there and nothing here changes.
const SCENE_FILES = import.meta.glob(['./scenes/*.js', '!./scenes/*.test.js'], { eager: true });
const METHOD_FILES = import.meta.glob(['./methods/*.js', '!./methods/*.test.js'], { eager: true });

/** kind -> { compute(view) -> { tracker, values, ... }, check(view) -> [problems] } */
export const SCENES = Object.assign({}, ...Object.values(SCENE_FILES).map((m) => m.SCENES || {}));
/** name -> (args) -> { answer, unit, text, short: [lines], long: [lines], check } */
export const METHODS = Object.assign({}, ...Object.values(METHOD_FILES).map((m) => m.METHODS || {}));

export const FRAME_MS = 650; // one value of a playing step on screen
export const FAST_MS = 300; // a step with "speed": "fast"
export const TRY_SECONDS = 45; // Try it's clock, like a real test question

const clone = (x) => JSON.parse(JSON.stringify(x));

/** A copy of `obj` with the value at a dotted path set ("rows.0.shaded"). */
export function setPath(obj, path, val) {
  const out = clone(obj);
  const keys = path.split('.');
  let cur = out;
  keys.slice(0, -1).forEach((k) => { if (cur[k] === undefined || cur[k] === null) cur[k] = {}; cur = cur[k]; });
  cur[keys[keys.length - 1]] = val;
  return out;
}

/** The view a step starts from: its own view when it names a kind, else its view laid over the view before. */
export function stepBase(prev, view) {
  if (!view) return prev;
  if (view.kind || !prev) return clone(view);
  return { ...clone(prev), ...clone(view) };
}

/** The values a play range goes through: [from, to] or [from, to, by]. */
export function rangeOf(r) {
  const [from, to, by = from <= to ? 1 : -1] = r;
  const out = [];
  if (!by) return [from];
  for (let x = from; by > 0 ? x <= to + 1e-9 : x >= to - 1e-9; x += by) out.push(Math.round(x * 1000) / 1000);
  return out;
}

/** The views a play object goes through, from `base` ({ key: range }; one key). */
export function playViews(base, play) {
  const entries = Object.entries(play || {});
  if (!entries.length) return [base];
  const [key, r] = entries[0];
  return rangeOf(r).map((x) => setPath(base, key, x));
}

const last = (a) => a[a.length - 1];

/** One step's views: frames (played on arrival), and for a Guess step revealFrames (played after the answer). */
export function stepViews(prevEnd, step) {
  const base = stepBase(prevEnd, step.view);
  const frames = playViews(base, step.play);
  let revealFrames = [];
  if (step.reveal) {
    const rb = stepBase(last(frames), step.reveal.view);
    revealFrames = step.reveal.play || step.reveal.view ? playViews(rb, step.reveal.play) : [];
  }
  return { frames, revealFrames };
}

/** Per step { before, pre, end } (views): when the step starts, after its frames, after its reveal. */
export function aptStates(lesson) {
  let cur = null;
  const out = [];
  for (const st of lesson.steps || []) {
    const { frames, revealFrames } = stepViews(cur, st);
    const before = cur || frames[0];
    const pre = last(frames);
    const end = revealFrames.length ? last(revealFrames) : pre;
    out.push({ before, pre, end });
    cur = end;
  }
  return out;
}

const asFrames = (views, step) => views.map((s) => ({ s, ms: step.speed === 'fast' ? FAST_MS : FRAME_MS, fx: {} }));

/** The engine the lesson page's player uses for an Aptitude lesson (lib/lessons/engine.js is SQL's, dsa/play.js DSA's). */
export const APT_PLAYER = {
  states: aptStates,
  frames: (from, step, withReveal) => {
    const v = stepViews(from, step);
    return asFrames([...v.frames, ...(withReveal ? v.revealFrames : [])], step);
  },
  reveal: (from, step) => asFrames(stepViews(from, step).revealFrames, step),
  // step names this course shows instead of the engine's LABELS: the "trap" step reads Common mistake
  labels: { trap: 'Common mistake' },
};

/** What a scene shows for a view: { tracker, values, ...drawing data } (null for an unknown kind). */
export function sceneOf(view) {
  const S = view && SCENES[view.kind];
  return S ? S.compute(view) : null;
}

/** A method's result for { name, args } (null when there is none). */
export function methodOf(spec) {
  const m = spec && METHODS[spec.name];
  return m ? m(spec.args || {}) : null;
}

/** The Shortcut vs long way panel of a step: { short, long, answer, text, shortSeconds, longSeconds }. */
export function shortcutOf(step) {
  if (!step?.shortcut) return null;
  const r = methodOf(step.shortcut);
  if (!r) return null;
  return { ...r, shortSeconds: step.shortcut.short || 10, longSeconds: step.shortcut.long || 40 };
}

/* ---------- Try it ---------- */

/** A typed answer as a number: "6", "6 days", "12.5", "1/2", "₹1,200", "45%" (null when it is not a number). */
export function readNumber(text) {
  const t = String(text ?? '').replace(/[₹,\s]/g, '').replace(/(days?|hours?|years?|km|kg|rs\.?|%|m)$/i, '');
  if (!t) return null;
  const f = /^(-?\d+(?:\.\d+)?)\/(\d+(?:\.\d+)?)$/.exec(t);
  if (f) return Number(f[2]) ? Number(f[1]) / Number(f[2]) : null;
  return /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : null;
}

const near = (a, b) => Math.abs(a - b) < 1e-6 * Math.max(1, Math.abs(b));

/** Judge a Try it answer: { right, feedback } where feedback is the specific text for a listed common wrong answer,
 *  else the default hint. tryIt.answer is a number (typed) or an option index (tryIt.options). */
export function judgeTry(tryIt, given) {
  if (tryIt.options) {
    const right = given === tryIt.answer;
    if (right) return { right, feedback: null };
    const w = (tryIt.wrong || []).find((x) => x.option === given);
    return { right, feedback: w ? w.text : tryIt.hint };
  }
  const n = readNumber(given);
  if (n === null) return { right: false, feedback: tryIt.notNumber || 'Type a number, for example 12 or 4.5.', notNumber: true };
  if (near(n, tryIt.answer)) return { right: true, feedback: null };
  const w = (tryIt.wrong || []).find((x) => near(n, x.value));
  return { right: false, feedback: w ? w.text : tryIt.hint };
}

/** Every piece of text a student reads in a lesson, with where it is: [{ where, text }] (the "from zero" test reads
 *  these; "Where it's used" boxes point ahead on purpose and are left out). */
export function lessonTexts(lesson) {
  const out = [];
  const put = (where, text) => { if (typeof text === 'string' && text.trim()) out.push({ where, text }); };
  put('title', lesson.title);
  put('goal', lesson.goal);
  (lesson.newWords || []).forEach((w, k) => { put(`newWords.${k}`, w.word); put(`newWords.${k}.means`, w.means); });
  let prev = null;
  (lesson.steps || []).forEach((st, k) => {
    const p = `steps.${k}`;
    put(`${p}.title`, st.title);
    put(`${p}.text`, st.text);
    if (st.guess) {
      put(`${p}.guess.question`, st.guess.question);
      st.guess.options.forEach((o, i) => put(`${p}.guess.options.${i}`, o));
      put(`${p}.guess.right`, st.guess.right);
      put(`${p}.guess.wrong`, st.guess.wrong);
    }
    const { frames, revealFrames } = stepViews(prev, st);
    for (const v of [...frames, ...revealFrames]) for (const [label, val] of sceneOf(v)?.tracker || []) put(`${p}.tracker`, `${label}: ${val}`);
    prev = (revealFrames.length ? revealFrames : frames).slice(-1)[0];
    const sc = shortcutOf(st);
    if (sc) [...sc.short, ...sc.long].forEach((l) => put(`${p}.shortcut`, l));
  });
  (lesson.recap || []).forEach((r, k) => put(`recap.${k}`, r));
  (lesson.keyPoints || []).forEach((r, k) => put(`keyPoints.${k}`, r));
  const t = lesson.tryIt || {};
  put('tryIt.question', t.question);
  (t.options || []).forEach((o, i) => put(`tryIt.options.${i}`, o));
  (t.wrong || []).forEach((w, k) => put(`tryIt.wrong.${k}`, w.text));
  put('tryIt.hint', t.hint);
  const m = methodOf(t.method);
  if (m) m.short.forEach((l) => put('tryIt.working', l));
  return out;
}
