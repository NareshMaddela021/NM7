// nm7 Courses, AI basics for everyone: how the lesson page plays an AI lesson. Everything on screen is pre-written
// lesson data (content/courses/ai/lessons/<id>.json): every word that "appears", every next-word chance, every chat
// reply and every Try it answer. Nothing here calls a model, so a student's lesson costs nothing to run.
//
// A step has one `scene` (a small description, see content/courses/README.md, "AI basics for everyone"). compile()
// turns it into its frames: whole pictures of the stage, played one after another (CSS animates between them), the
// last one being the step's end state. With prefers-reduced-motion the page shows only the end state.
//
// Scene types:
//   keyboard  a phone keyboard: the typed words and a suggestion row; the picked suggestion lights, then is added
//   predict   a text box of word chips, the LLM box pulsing while it scores, next-word chance bars growing with the top
//             one highlighted and the picked one outlined, the picked word added; optional loop diagram (read, score,
//             pick, add) lighting per stage; `then` words added after the rounds; `wrong` words shown in red
//   generate  an ask, then the answer's words appearing one at a time (optional loop diagram, wrong words in red)
//   chat      chat bubbles one at a time (an AI reply shows a short "writing" pulse first); `wrong` phrases in red
//   compare   two columns (left, then right) whose lines appear one at a time
//   tokens    a sentence cut into token chips one at a time, then the count
//   cards     cards one at a time, then their tags
// Every scene may end with a `note` ({text, tone: ok | bad | info}).

export const AI_FRAME_MS = 650;
export const STAGES = ['read', 'score', 'pick', 'add'];
export const SCENE_TYPES = ['keyboard', 'predict', 'generate', 'chat', 'compare', 'tokens', 'cards'];

export const wordsOf = (s) => (Array.isArray(s) ? s.map(String) : String(s || '').split(/\s+/).filter(Boolean));
const noteOf = (n) => (n ? { text: n.text, tone: n.tone || 'info' } : null);
const lastOf = (a) => a[a.length - 1];

/** A chance bar set as the stage shows it: [{ w, p, label }] (data order: highest first). */
export const barsOf = (bars) => (bars || []).map(([w, p, label]) => ({ w: String(w), p: Number(p), label: label || '' }));
/** The word with the highest chance. */
export const topWord = (bars) => barsOf(bars).reduce((a, b) => (b.p > a.p ? b : a), { w: '', p: -1 }).w;

function chipsAdd(chips, w, wrong) {
  return [...chips.map((c) => (c.s === 'new' ? { ...c, s: 'gen' } : c)), { w, s: wrong ? 'wrong' : 'new' }];
}
const settle = (chips) => chips.map((c) => (c.s === 'new' ? { ...c, s: 'gen' } : c));

function predictFrames(sc) {
  const wrong = new Set((sc.wrong || []).map((w) => String(w).toLowerCase()));
  const base = { type: 'predict', showLoop: !!sc.loop, pulse: false, loop: null, bars: null, grown: false, note: null };
  let chips = wordsOf(sc.text).map((w) => ({ w, s: 'given' }));
  const out = [{ ...base, chips }];
  let gate = 0;
  (sc.rounds || []).forEach((r, k) => {
    const bars = barsOf(r.bars);
    const pick = r.pick === null ? null : String(r.pick ?? topWord(r.bars));
    const top = topWord(r.bars);
    out.push({ ...base, chips: settle(chips), loop: 'read', lit: true });
    out.push({ ...base, chips: settle(chips), loop: 'score', pulse: true, bars: bars.map((b) => ({ ...b })), grown: false });
    out.push({ ...base, chips: settle(chips), loop: 'score', bars: bars.map((b) => ({ ...b })), grown: true });
    if (k === 0) gate = out.length - 1;
    if (pick === null) return;
    const marked = bars.map((b) => ({ ...b, top: b.w === top, picked: b.w === pick }));
    out.push({ ...base, chips: settle(chips), loop: 'pick', bars: marked, grown: true });
    chips = chipsAdd(chips, pick, wrong.has(pick.toLowerCase()));
    out.push({ ...base, chips, loop: 'add', bars: marked, grown: true });
  });
  const lastBars = lastOf(out).bars;
  for (const w of wordsOf(sc.then)) {
    chips = chipsAdd(chips, w, wrong.has(w.toLowerCase()));
    out.push({ ...base, chips, loop: sc.loop ? 'add' : null, bars: lastBars, grown: !!lastBars });
  }
  if (sc.note) out.push({ ...lastOf(out), chips: settle(lastOf(out).chips), note: noteOf(sc.note) });
  return { frames: out, gate };
}

function generateFrames(sc) {
  const wrong = new Set(sc.wrong || []); // word indexes shown in red
  const base = { type: 'generate', prompt: sc.prompt, showLoop: !!sc.loop, loop: null, pulse: false, note: null };
  let chips = [];
  const out = [{ ...base, chips, pulse: true }];
  wordsOf(sc.words).forEach((w, i) => {
    chips = chipsAdd(chips, w, wrong.has(i));
    out.push({ ...base, chips, loop: sc.loop ? 'add' : null });
  });
  out.push({ ...base, chips: settle(chips), loop: null, note: noteOf(sc.note) });
  return { frames: out, gate: 0 };
}

function keyboardFrames(sc) {
  const base = { type: 'keyboard', typed: sc.typed, suggest: sc.suggest || [], picked: null, note: null };
  const out = [{ ...base }];
  if (Number.isInteger(sc.pick)) {
    out.push({ ...base, picked: sc.pick });
    out.push({ ...base, typed: `${sc.typed} ${sc.suggest[sc.pick]}`, added: sc.suggest[sc.pick], suggest: sc.next || [], picked: null });
  }
  if (sc.note) out.push({ ...lastOf(out), note: noteOf(sc.note) });
  return { frames: out, gate: 0 };
}

function chatFrames(sc) {
  const msgs = sc.msgs || [];
  const out = [{ type: 'chat', msgs: [], writing: null, note: null }];
  let gate = 0;
  msgs.forEach((m, k) => {
    if (k === msgs.length - 1) gate = out.length - 1;
    const shown = msgs.slice(0, k);
    if (m.from === 'ai') out.push({ type: 'chat', msgs: shown, writing: m.who || '', note: null });
    out.push({ type: 'chat', msgs: msgs.slice(0, k + 1), writing: null, note: null });
  });
  if (sc.note) out.push({ ...lastOf(out), note: noteOf(sc.note) });
  return { frames: out, gate };
}

function compareFrames(sc) {
  const L = sc.left?.lines || [];
  const R = sc.right?.lines || [];
  const base = { type: 'compare', left: { title: sc.left?.title, tone: sc.left?.tone || '' }, right: { title: sc.right?.title, tone: sc.right?.tone || '' }, note: null };
  const out = [{ ...base, l: 0, r: 0 }];
  L.forEach((_, k) => out.push({ ...base, l: k + 1, r: 0 }));
  const gate = out.length - 1;
  R.forEach((_, k) => out.push({ ...base, l: L.length, r: k + 1 }));
  if (sc.note) out.push({ ...lastOf(out), note: noteOf(sc.note) });
  return { frames: out.map((f) => ({ ...f, left: { ...f.left, lines: L.slice(0, f.l) }, right: { ...f.right, lines: R.slice(0, f.r) } })), gate };
}

function tokensFrames(sc) {
  const pieces = sc.pieces || [];
  const base = { type: 'tokens', text: sc.text, count: null, note: null };
  const out = [{ ...base, pieces: [] }];
  pieces.forEach((_, k) => out.push({ ...base, pieces: pieces.slice(0, k + 1) }));
  const gate = out.length - 1;
  out.push({ ...base, pieces, count: pieces.length });
  if (sc.note) out.push({ ...lastOf(out), note: noteOf(sc.note) });
  return { frames: out, gate };
}

function cardsFrames(sc) {
  const items = sc.items || [];
  const base = { type: 'cards', title: sc.title || '', tagged: false, note: null };
  const out = [{ ...base, items: [] }];
  items.forEach((_, k) => out.push({ ...base, items: items.slice(0, k + 1) }));
  const gate = out.length - 1;
  if (items.some((x) => x.tag)) out.push({ ...base, items, tagged: true });
  if (sc.note) out.push({ ...lastOf(out), note: noteOf(sc.note) });
  return { frames: out, gate };
}

const BUILD = { predict: predictFrames, generate: generateFrames, keyboard: keyboardFrames, chat: chatFrames, compare: compareFrames, tokens: tokensFrames, cards: cardsFrames };

const memo = new WeakMap();
/** A scene's frames and its gate: the frame a Guess step stops at until it is answered (the rest is the reveal). */
export function compile(scene) {
  if (!scene || typeof scene !== 'object') return { frames: [{ type: 'empty', note: null }], gate: 0 };
  if (memo.has(scene)) return memo.get(scene);
  const build = BUILD[scene.type];
  if (!build) throw new Error(`unknown AI scene type: ${scene.type}`);
  const r = build(scene);
  const gate = Number.isInteger(scene.hold) ? Math.min(Math.max(0, scene.hold), r.frames.length - 1) : r.gate;
  const out = { frames: r.frames, gate };
  memo.set(scene, out);
  return out;
}

/** Per step { before, pre, end }: the picture when the step starts, after its frames (a Guess waits here), after its reveal. */
export function aiStates(lesson) {
  let cur = null;
  return (lesson.steps || []).map((st) => {
    const { frames, gate } = compile(st.scene);
    const before = cur || frames[0];
    const end = lastOf(frames);
    const pre = st.guess ? frames[gate] : end;
    cur = end;
    return { before, pre, end };
  });
}

const asFrames = (list) => list.map((s) => ({ s, ms: AI_FRAME_MS, fx: {} }));
/** The engine the lesson page's player uses for an AI lesson (engine.js is SQL's, dsa/play.js is DSA's). */
export const AI_PLAYER = {
  labels: { trap: 'Common mistake' }, // the student sees Common mistake on a trap step (the data key stays trap)
  states: aiStates,
  frames: (from, step, withReveal) => {
    const { frames, gate } = compile(step.scene);
    return asFrames(step.guess && !withReveal ? frames.slice(0, gate + 1) : frames);
  },
  reveal: (from, step) => {
    const { frames, gate } = compile(step.scene);
    return asFrames(frames.slice(gate + 1));
  },
};

/** A text cut where `marks` (phrases) occur: [{ text, mark }] for drawing confident wrong words in red. */
export function markParts(text, marks) {
  const list = (marks || []).filter(Boolean);
  if (!list.length) return [{ text, mark: false }];
  const esc = list.map((m) => m.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  return String(text).split(new RegExp(`(${esc.join('|')})`, 'g')).filter((x) => x !== '').map((x) => ({ text: x, mark: list.includes(x) }));
}

/* ---------- Try it (all answers are lesson data; the browser judges them like any practice answer) ---------- */

export const TRY_TYPES = ['nextWord', 'findFact', 'workbench', 'sort'];

/** Think like an LLM: a round is right when the picked word has the highest chance. */
export const roundRight = (round, word) => word === topWord(round.bars);
/** Enough rounds right (`pass` of the rounds, default all). */
export const roundsPassed = (tryIt, results) => results.filter(Boolean).length >= (tryIt.pass || tryIt.rounds.length);

/** Find the made-up fact: right when the sentence picked is the made-up one. */
export const factRight = (tryIt, k) => !!tryIt.sentences?.[k]?.made;

/** The prompt workbench: the choice's option (good or not). */
export const benchChoice = (tryIt, step, k) => tryIt.steps?.[step]?.options?.[k] || null;
/** The prompt and answer on the workbench after `stepsDone` right choices. */
export function benchAt(tryIt, stepsDone) {
  let cur = { prompt: tryIt.start.prompt, answer: tryIt.start.answer };
  for (let s = 0; s < stepsDone; s += 1) {
    const good = tryIt.steps[s].options.find((o) => o.good);
    cur = { prompt: good.prompt, answer: good.answer };
  }
  return cur;
}

/** Card sorting: [true | false] per card for the bins picked (null: not sorted yet counts as wrong). */
export const sortResults = (tryIt, picks) => tryIt.cards.map((c, k) => picks[k] === c.bin);
