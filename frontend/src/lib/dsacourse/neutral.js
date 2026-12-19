// DSA course (PLAN DSA-BEGINNER): videos are language-neutral. The lesson steps (what the videos are made from) carry
// the idea only: plain steps and pictures, never real code. Code lives in the separate code panel (lesson.code: Plain
// steps plus Python, or the 4 languages after chapter 1) and in the practice problems. codeIn(text) says why a piece
// of step text looks like code ('' when it is plain words), so content.test.js can refuse it.
// Allowed: maths a beginner reads (5 + 3 = 8, i < n, O(n), O(n squared), O(log n)), names of boxes and pointers
// (best, i, low), the index of a box written a[i] in the tracker. Not allowed: brackets that call something (print(),
// len(a)), code keywords (def, elif, lambda, console), braces, semicolons, ==, !=, +=, =>, &&, ||, a dot call (.append),
// a colon at a line end (Python blocks), quotes around code, backticks.

const RULES = [
  [/`/, 'a code span (backticks)'],
  [/\b(?!O\()[A-Za-z_]\w*\(/, 'a call with brackets, like print( or len('],
  [/\b(def|elif|lambda|console|self|printf|cout|System)\b/, 'a code keyword'],
  [/[{};]/, 'braces or a semicolon'],
  [/==|!=|\+=|-=|\*=|\/=|=>|&&|\|\||\/\//, 'a code operator (==, !=, +=, =>, &&, ||, //)'],
  [/\.\w+\(/, 'a method call'],
  [/:\s*$/m, 'a colon at the end of a line (a code block)'],
];

/** Why `text` looks like code ('' when it reads as plain words). */
export function codeIn(text) {
  const s = String(text ?? '');
  for (const [re, why] of RULES) if (re.test(s)) return why;
  return '';
}

/** Every piece of a lesson's steps a video shows: [{ where, text }]. Titles, narration, the Guess (question, options,
 *  right, wrong), the Plain steps code lines and the tracker names (a name may hold [i] but no other code). */
export function videoTexts(lesson) {
  const out = [];
  (lesson?.steps || []).forEach((st, k) => {
    const at = `step ${k + 1}`;
    out.push({ where: `${at} title`, text: st.title }, { where: `${at} text`, text: st.text });
    if (st.guess) {
      out.push({ where: `${at} guess question`, text: st.guess.question }, { where: `${at} guess right`, text: st.guess.right }, { where: `${at} guess wrong`, text: st.guess.wrong });
      (st.guess.options || []).forEach((o, j) => out.push({ where: `${at} guess option ${j + 1}`, text: o }));
    }
    for (const f of [...(st.frames || []), ...(st.revealFrames || [])]) {
      for (const [name] of f.vars || []) out.push({ where: `${at} tracker name`, text: String(name).replace(/\[\w+\]/g, '') });
    }
  });
  (lesson?.code?.plain || []).forEach(([, line], k) => out.push({ where: `Plain steps line ${k + 1}`, text: line }));
  return out;
}

/** The video problems of a lesson: [`<where>: <why> in "<text>"`]. */
export function neutralProblems(lesson) {
  const seen = new Set();
  return videoTexts(lesson).map(({ where, text }) => {
    const why = codeIn(text);
    const key = `${where}|${text}`;
    if (!why || seen.has(key)) return null;
    seen.add(key);
    return `${where}: ${why} in "${String(text).slice(0, 80)}"`;
  }).filter(Boolean);
}
