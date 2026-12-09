// The phone dashboard's "More" bottom sheet: a header with Back and Close (both close it), and the phone's back
// gesture / browser Back closes the sheet instead of leaving the page.
import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Dialog } from '../../components/ui';
import { IcArrowLeft, IcX } from '../../components/icons';

const TAP = { minWidth: 44, minHeight: 44 };
let pending = null; // a closed sheet's entry, taken off on the next tick unless the sheet mounts again at once

/** While mounted, one extra history entry (same URL, same router state) stands for the open sheet: Back pops it and
 * calls close(). When the sheet closes any other way, the entry is taken back off, unless a link already moved on. */
export function useBackCloses(close) {
  const closeRef = useRef(close);
  closeRef.current = close;
  useEffect(() => {
    let mark;
    if (pending && window.history.state?.nm7Sheet === pending.mark) {
      // remounted straight away (React StrictMode in development): keep the entry instead of back + push
      clearTimeout(pending.timer); mark = pending.mark;
    } else {
      mark = `sheet-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      window.history.pushState({ ...(window.history.state || {}), nm7Sheet: mark }, '');
    }
    pending = null;
    let popped = false;
    const onPop = () => { popped = true; closeRef.current(); };
    window.addEventListener('popstate', onPop);
    return () => {
      window.removeEventListener('popstate', onPop);
      if (popped || window.history.state?.nm7Sheet !== mark) return;
      const p = { mark, timer: setTimeout(() => { if (pending === p) pending = null; if (window.history.state?.nm7Sheet === mark) window.history.back(); }, 0) };
      pending = p;
    };
  }, []);
}

export default function MoreSheet({ id, onClose, children, overlayStyle, panelStyle }) {
  const navigate = useNavigate();
  useBackCloses(onClose);
  // a link inside the sheet replaces the sheet's history entry, so Back from the new page returns to the page below
  const onClickCapture = (e) => {
    const a = e.target.closest?.('a[href]');
    if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (a.target && a.target !== '_self') return;
    const url = new URL(a.href, window.location.href);
    if (url.origin !== window.location.origin) return;
    e.preventDefault();
    const hash = url.hash.startsWith('#/') ? url.hash.slice(1) : null; // HashRouter links
    navigate(hash || `${url.pathname}${url.search}${url.hash}`, { replace: true });
  };
  return (
    <Dialog title="More" onClose={onClose} overlayStyle={overlayStyle} panelStyle={panelStyle}>
      <div className="row between g8" data-testid="more-sheet-head" style={{ position: 'sticky', top: 0, background: 'inherit', zIndex: 1 }}>
        <button type="button" className="btn btn-ghost row g8" style={{ ...TAP, paddingInline: 8 }} aria-label="Back, close the More menu" onClick={onClose}>
          <IcArrowLeft size={20} /><span>Back</span>
        </button>
        <strong style={{ fontSize: 17 }}>More</strong>
        <button type="button" className="btn btn-icon" style={TAP} aria-label="Close the More menu" onClick={onClose}><IcX size={20} /></button>
      </div>
      <div id={id} className="stack" style={{ gap: 4 }} onClickCapture={onClickCapture}>{children}</div>
    </Dialog>
  );
}
