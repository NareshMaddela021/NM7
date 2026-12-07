// Lets the mock test page save what a section still holds before Submit section or Submit test (code waiting for its
// autosave, the time on the question on screen): the section adds its flush to the page's set while it is shown.
import { useEffect } from 'react';

export default function useFlusher(flushers, flush) {
  useEffect(() => {
    const set = flushers?.current;
    if (!set) return undefined;
    set.add(flush);
    return () => set.delete(flush);
  });
}
