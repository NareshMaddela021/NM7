// Python editor: Enter after a line that ends in ":" (if / while / for / def / else / a dict ...) starts the next line
// one indent level deeper. Monaco's own rule for this can miss when typing fast, so the editor uses this instead.

/** The text before the caret without a trailing "# comment" (a "#" inside quotes is not a comment). */
function stripComment(line) {
  let q = '';
  for (let k = 0; k < line.length; k += 1) {
    const ch = line[k];
    if (q) { if (ch === '\\') k += 1; else if (ch === q) q = ''; } else if (ch === '"' || ch === "'") q = ch;
    else if (ch === '#') return line.slice(0, k);
  }
  return line;
}

/** Enter at the caret: before = the line's text up to the caret, after = the rest of the line.
 *  Returns the text to insert (and how many spaces after the caret to drop), or null to let the editor do its usual Enter. */
export function pythonEnter(before, after, tabSize = 4) {
  if (!/:\s*$/.test(stripComment(before))) return null;
  const indent = (before.match(/^[ \t]*/) || [''])[0];
  return { text: `\n${indent}${' '.repeat(tabSize)}`, drop: (after.match(/^[ \t]*/) || [''])[0].length };
}
