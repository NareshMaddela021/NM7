// The end of a reading in the course mode (Plan SQL-COURSE-FIX A2), shared by the SQL and DSA readings: tells
// markGate(true) once it has been on screen (scrolled to, or the reading is short). Without IntersectionObserver the
// end counts as seen at once.
import { useEffect, useRef } from 'react';

export function EndMark({ markGate }) {
  const ref = useRef(null);
  useEffect(() => {
    if (!markGate) return undefined;
    const el = ref.current;
    if (!el || typeof IntersectionObserver !== 'function') { markGate(true); return undefined; }
    markGate(false);
    const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { markGate(true); io.disconnect(); } });
    io.observe(el);
    return () => io.disconnect();
  }, [markGate]);
  return <div ref={ref} className="cm-endmark" aria-hidden="true" data-testid="cm-endmark" />;
}
