// A CSS media query as React state: true while `query` matches (for example '(min-width: 1200px)'), updated when the
// window crosses it. False where matchMedia is missing (old browsers, some tests).
import { useEffect, useState } from 'react';

export const mediaMatches = (query) => {
  try { return typeof window !== 'undefined' && !!window.matchMedia?.(query).matches; } catch { return false; }
};

export function useMedia(query) {
  const [on, setOn] = useState(() => mediaMatches(query));
  useEffect(() => {
    let mq;
    try { mq = window.matchMedia?.(query); } catch { mq = null; }
    if (!mq) return undefined;
    const set = () => setOn(!!mq.matches);
    set();
    mq.addEventListener?.('change', set);
    return () => mq.removeEventListener?.('change', set);
  }, [query]);
  return on;
}
