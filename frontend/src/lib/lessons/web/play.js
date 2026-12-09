// nm7 Courses, How the web works and APIs: what the lesson page needs to play a web lesson (lesson.scene "web").
// A web lesson's step has `frames`: small changes to the network picture, played one after another (and revealFrames
// after a Guess is answered). Each frame is laid over the picture so far (fields below); playing a step shows the
// pictures in turn, and jumping to a step shows the end of the step before it at once.
//
// The picture (a "view"):
//   nodes    which boxes are on the stage, in order: browser, dns, server, db, cdn, auth (lesson.nodes, or a frame's)
//   address  the address bar: { text, lock } (lock: the https lock); null hides the bar
//   notes    { node: "small caption" } under a box (76.76.21.21 under dns); a frame's notes merge in, null clears one
//   wire     the On the wire panel: { request, response } as real HTTP text; null hides it
//   timing   the timing bar: { dns, connect, request, server, download } in ms, upto: the last part shown so far
//   page     what the browser shows: { kind: blank | loading | cards | error | text, items: [{ title, meta }], text }
//   log      the messages of this step so far: [{ from, to, label, kind }] (a list under the stage, also for screen
//            readers and reduced motion)
// Only for the frame it is in (not carried on): msg { from, to, label, kind: ask | ok | bad | data } (the labelled
// message that flies from one box to another; the box it reaches glows) and typing (the address types itself out).
export const NODE_KINDS = ['browser', 'dns', 'server', 'db', 'cdn', 'auth'];
export const MSG_KINDS = ['ask', 'ok', 'bad', 'data'];
export const PAGE_KINDS = ['blank', 'loading', 'cards', 'error', 'text'];
export const TIMING_PARTS = ['dns', 'connect', 'request', 'server', 'download'];

export const FRAME_MS = 1300; // one frame on screen while a step plays (a message takes about 0.9 s to fly)

const CARRIED = ['address', 'wire', 'timing', 'page', 'nodes'];

/** The picture before anything plays. */
export const firstView = (lesson) => ({ nodes: lesson.nodes || ['browser', 'server'], address: null, notes: {}, wire: null, timing: null, page: { kind: 'blank' }, log: [], msg: null, typing: false });

/** One frame laid over a picture (a new object; the old one is not changed). */
export function apply(view, frame) {
  const out = { ...view, msg: frame.msg || null, typing: !!frame.typing };
  for (const k of CARRIED) if (k in frame) out[k] = frame[k];
  if (frame.notes) {
    const notes = { ...view.notes };
    for (const [k, v] of Object.entries(frame.notes)) { if (v === null) delete notes[k]; else notes[k] = v; }
    out.notes = notes;
  }
  if (frame.msg) out.log = [...view.log, frame.msg];
  return out;
}

/** A picture at rest (nothing flying, nothing typing): what a step shows once it has played. */
const settle = (v) => ({ ...v, msg: null, typing: false });
const startStep = (v) => ({ ...settle(v), log: [] });

/** Every picture a list of frames passes through, starting from `from`. */
export function viewsOf(from, frames) {
  const out = [];
  let cur = from;
  for (const f of frames || []) { cur = apply(cur, f); out.push(cur); }
  return out;
}

/** Per step { before, pre, end }: the picture when the step starts, after its frames, after its reveal. */
export function webStates(lesson) {
  let cur = settle(firstView(lesson));
  return (lesson.steps || []).map((st) => {
    const before = cur;
    const played = viewsOf(startStep(before), st.frames);
    const pre = settle(played[played.length - 1] || startStep(before));
    const revealed = viewsOf(pre, st.revealFrames);
    const end = settle(revealed[revealed.length - 1] || pre);
    cur = end;
    return { before, pre, end };
  });
}

let flight = 0;
/** The frames the lesson page's player plays ({ s, ms, fx }); fx.fly makes each message fly again when replayed. */
const toFrames = (views) => views.map((s) => ({ s, ms: FRAME_MS, fx: s.msg ? { fly: (flight += 1) } : {} }));

/** The engine the lesson page's player uses for a web lesson (lib/lessons/engine.js is the SQL one). */
export const WEB_PLAYER = {
  states: webStates,
  frames: (from, step, withReveal) => {
    const played = viewsOf(startStep(from), step.frames);
    const last = played[played.length - 1] || startStep(from);
    return toFrames(withReveal ? [...played, ...viewsOf(settle(last), step.revealFrames)] : played);
  },
  reveal: (from, step) => toFrames(viewsOf(from, step.revealFrames)),
};

/* ---------- On the wire: real HTTP text, split into parts to highlight ---------- */

export const REQUEST_LINE = /^(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS) (\S+) (HTTP\/(?:1\.1|2))$/;
export const STATUS_LINE = /^(HTTP\/(?:1\.1|2)) (\d{3})(?: (.*))?$/;
const HEADER_LINE = /^([A-Za-z][A-Za-z0-9-]*):( ?)(.*)$/;

/** The lines of an HTTP message as parts: [{ kind: 'start' | 'header' | 'blank' | 'body', ... }]. A request starts with
 *  its method, path and version; a response with its version, status code and reason; then headers, a blank line and
 *  the body. */
export function wireLines(text) {
  const lines = String(text || '').split('\n');
  let inBody = false;
  return lines.map((line, i) => {
    if (i === 0) {
      const r = line.match(REQUEST_LINE);
      if (r) return { kind: 'start', method: r[1], path: r[2], version: r[3] };
      const s = line.match(STATUS_LINE);
      if (s) return { kind: 'start', version: s[1], status: s[2], reason: s[3] || '' };
      return { kind: 'body', text: line };
    }
    if (inBody) return { kind: 'body', text: line };
    if (line === '') { inBody = true; return { kind: 'blank' }; }
    const h = line.match(HEADER_LINE);
    return h ? { kind: 'header', name: h[1], value: h[3] } : { kind: 'body', text: line };
  });
}

/** 2xx ok, 3xx moved, 4xx your fault, 5xx the server's fault: the first digit. */
export const statusClass = (code) => String(code || '').charAt(0) || '';

/** The timing bar: [{ part, ms, shown }] and the total of the parts shown. */
export function timingParts(timing) {
  if (!timing) return { parts: [], total: 0 };
  const upto = TIMING_PARTS.indexOf(timing.upto);
  const parts = TIMING_PARTS.map((part, k) => ({ part, ms: Number(timing[part]) || 0, shown: upto < 0 || k <= upto }));
  return { parts, total: parts.filter((p) => p.shown).reduce((a, p) => a + p.ms, 0), all: parts.reduce((a, p) => a + p.ms, 0) };
}
