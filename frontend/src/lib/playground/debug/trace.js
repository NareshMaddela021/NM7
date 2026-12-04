// The playground's debugger (/playground/debug) records first, then steps: the program runs ONCE in the existing
// engine (Python: engine-py.js with sys.settrace; JavaScript: engine-js.js with the code instrumented, jstrace.js),
// writing one marked line per step it reaches (up to MAX_STEPS). The page then steps through that recording,
// forwards and backwards, stops at breakpoints and shows the variables at each step. Because it is a recording,
// input comes from the Input box and the program can't be changed mid-run (said on the page).
// A step line: { l: line, f: function, k: frame key, e: event, v: { changed vars }, x: [removed vars], o: output
// length so far, d: depth }. The end line: { stopped: true (the step limit) | false, error }.

export const MAX_STEPS = 400;
export const STEP = '__nm7_dbg__';
export const END = '__nm7_dbg_end__';

/** The recording from the run's output lines: { steps: [{ line, fn, depth, event, vars, out }], output, end }. */
export function readTrace(lines) {
  const steps = [];
  const plain = [];
  let end = null;
  const frames = new Map();
  for (const l of lines) {
    const t = String(l.text ?? l);
    if (t.startsWith(STEP)) {
      let s;
      try { s = JSON.parse(t.slice(STEP.length)); } catch { continue; }
      const key = String(s.k ?? s.f);
      const vars = { ...(frames.get(key) || {}), ...(s.v || {}) };
      for (const x of s.x || []) delete vars[x];
      frames.set(key, vars);
      steps.push({ line: Number(s.l) || 0, fn: String(s.f || ''), depth: Number(s.d) || 0, event: String(s.e || 'line'), vars, out: Number(s.o) || 0 });
    } else if (t.startsWith(END)) {
      try { end = JSON.parse(t.slice(END.length)); } catch { end = { stopped: false, error: '' }; }
    } else if (l.stream !== 'stderr') plain.push(t);
  }
  return { steps, output: plain.join('\n'), end };
}

/** The next step (after `from`) on a breakpoint line, or the last step. `dir` -1 looks backwards. */
export function nextStop(steps, from, breakpoints, dir = 1) {
  for (let i = from + dir; i >= 0 && i < steps.length; i += dir) if (breakpoints.has(steps[i].line)) return i;
  return dir > 0 ? steps.length - 1 : 0;
}

/** "Step over": the next step at the same depth or shallower (calls made by this line are skipped). */
export function stepOver(steps, from) {
  const d = steps[from]?.depth ?? 0;
  for (let i = from + 1; i < steps.length; i++) if (steps[i].depth <= d) return i;
  return steps.length - 1;
}

/** What the program had printed by step i (the recorded output cut at that step). */
export const outputAt = (trace, i) => trace.output.slice(0, trace.steps[i]?.out ?? trace.output.length);
