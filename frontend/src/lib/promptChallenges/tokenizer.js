// Prompt challenges: the exact token count of a prompt, counted in the browser with gpt-tokenizer (MIT licence,
// cl100k_base encoding). The tokenizer and its 1 MB rank table are loaded only by the challenge page, on first use
// (a dynamic import, so they are a chunk of their own and never part of any other page). If the chunk cannot load
// (offline), the count falls back to an estimate of 4 characters a token and says so.
import { useEffect, useState } from 'react';

let loading = null;
/** Resolves to countTokens(text) once the tokenizer is loaded. */
export function loadTokenizer() {
  if (!loading) {
    loading = import('gpt-tokenizer/encoding/cl100k_base').then((m) => m.countTokens).catch((e) => { loading = null; throw e; });
  }
  return loading;
}

export const estimate = (text) => (String(text || '').trim() ? Math.ceil(String(text).length / 4) : 0);

/** { tokens, exact, ready } for the text: exact while the tokenizer is loaded, an estimate before or without it. */
export function useTokenCount(text) {
  const [count, setCount] = useState(null); // countTokens, once loaded
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let on = true;
    loadTokenizer().then((fn) => on && setCount(() => fn), () => on && setFailed(true));
    return () => { on = false; };
  }, []);
  if (count) return { tokens: String(text || '').trim() ? count(text) : 0, exact: true, ready: true };
  return { tokens: estimate(text), exact: false, ready: failed };
}
