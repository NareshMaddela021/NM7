// The live facts and the JSON-LD for the official pages (/about and the feature pages).
import { useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';

let cache = null; // one read per visit: GET /api/public/about is cached on the server too

/** GET /api/public/about at view time: { data, failed } (data null while loading or when it can't be read). */
export function useLiveAbout() {
  const [state, setState] = useState(() => ({ data: cache, failed: !LIVE }));
  useEffect(() => {
    if (!LIVE || cache) return undefined;
    let off = false;
    http('/api/public/about').then(
      (d) => { cache = d; if (!off) setState({ data: d, failed: false }); },
      () => { if (!off) setState({ data: null, failed: true }); },
    );
    return () => { off = true; };
  }, []);
  return state;
}

/** Puts these JSON-LD blocks in <head>, replacing the pre-rendered copies (data-nm7="feature"), and takes them out
 * when the page closes. */
export function useJsonLd(blocks) {
  const json = JSON.stringify(blocks);
  useEffect(() => {
    document.head.querySelectorAll('script[data-nm7="feature"]').forEach((el) => el.remove());
    const els = JSON.parse(json).map((b) => {
      const el = document.createElement('script');
      el.type = 'application/ld+json';
      el.dataset.nm7 = 'feature';
      el.textContent = JSON.stringify(b);
      document.head.appendChild(el);
      return el;
    });
    return () => els.forEach((el) => el.remove());
  }, [json]);
}
