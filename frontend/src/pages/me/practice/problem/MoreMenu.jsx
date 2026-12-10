// The editor toolbar's More menu on the coding and SQL practice pages, so the toolbar stays one row: the page's own
// tools first (Format, Reset), then Dark / Light, font size, Full screen, Layouts and Focus mode (all remembered
// through lib/practicePrefs). Not a menu of menu items but a small panel (it holds a select), so it is a non-modal
// dialog: Esc or a click outside closes it and gives focus back to the More button. It stays inside the toolbar (fixed
// position, placed with placeMenu) so it also shows in full screen.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { IcCheck, IcMaximize, IcMinimize, IcMoon, IcMore, IcSun } from '../../../../components/icons';
import { FONT_SIZES, LAYOUTS } from '../../../../lib/practicePrefs';
import { LayoutPicture, placeMenu } from './EditorTools';

/**
 * tools(close): the page's own buttons (Format, Reset), given close() to shut the panel after one is used.
 * Dark and font size keep the panel open (people try a few); the others close it.
 */
export default function MoreMenu({ tools, dark, fontSize, setPrefs, phone, full, onFullscreen, layout, setLayout, focus, setFocus, layouts = LAYOUTS }) {
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(null);
  const btn = useRef(null);
  const panel = useRef(null);
  useLayoutEffect(() => {
    if (!open) { setAt(null); return undefined; }
    const place = () => {
      if (!btn.current || !panel.current) return;
      const r = panel.current.getBoundingClientRect();
      setAt(placeMenu(btn.current.getBoundingClientRect(), { width: r.width, height: r.height }, { width: window.innerWidth, height: window.innerHeight }));
    };
    place();
    window.addEventListener('resize', place);
    window.addEventListener('scroll', place, true);
    return () => { window.removeEventListener('resize', place); window.removeEventListener('scroll', place, true); };
  }, [open]);
  useEffect(() => {
    if (!open) return undefined;
    const off = (e) => { if (!btn.current?.contains(e.target) && !panel.current?.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === 'Escape') { setOpen(false); btn.current?.focus(); } };
    document.addEventListener('pointerdown', off);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', off); document.removeEventListener('keydown', esc); };
  }, [open]);
  const close = () => setOpen(false);
  const pick = (fn) => () => { fn(); close(); };
  return (
    <span className="pp-more">
      <button ref={btn} type="button" className="pp-tool" aria-haspopup="dialog" aria-expanded={open} onClick={() => setOpen(!open)} data-testid="pp-more"><IcMore size={16} />More</button>
      {open && (
        <div ref={panel} className="pp-menu pp-more-panel" role="dialog" aria-label="More editor tools" style={at ? { left: at.left, top: at.top } : { left: -9999, top: 0 }} data-testid="pp-more-panel">
          <div className="pp-more-row">
            {tools?.(close)}
            <button type="button" className="pp-tool" onClick={() => setPrefs({ dark: !dark })} aria-pressed={dark} data-testid="pp-dark">{dark ? <IcSun size={16} /> : <IcMoon size={16} />}{dark ? 'Light' : 'Dark'}</button>
            <label className="pp-font row g4"><span className="small">Font</span>
              <select className="input" value={fontSize} onChange={(e) => setPrefs({ fontSize: Number(e.target.value) })} aria-label="Font size" data-testid="pp-font">
                {FONT_SIZES.map((s) => <option key={s} value={s}>{s}px</option>)}
              </select>
            </label>
            {!phone && <button type="button" className="pp-tool" onClick={pick(onFullscreen)} data-testid="pp-full">{full ? <IcMinimize size={16} /> : <IcMaximize size={16} />}{full ? 'Exit full screen' : 'Full screen'}</button>}
          </div>
          {!phone && (
            <>
              <span className="small muted pp-more-h" id="pp-more-layouts">Layouts</span>
              <div className="pp-menu-grid" role="group" aria-labelledby="pp-more-layouts" data-testid="pp-layout-menu">
                {layouts.map((l) => (
                  <button key={l.id} type="button" aria-pressed={!focus && layout === l.id} className="pp-menu-card" onClick={pick(() => { setFocus(false); setLayout(l.id); })} data-testid={`pp-layout-${l.id}`}>
                    <LayoutPicture id={l.id} />
                    <span className="pp-menu-name">{!focus && layout === l.id && <IcCheck size={14} />}{l.label}</span>
                  </button>
                ))}
              </div>
              <button type="button" aria-pressed={focus} className="pp-menu-card pp-menu-focus" onClick={pick(() => setFocus(!focus))} data-testid="pp-focus">
                <LayoutPicture id="focus" />
                <span className="stack"><span className="pp-menu-name">{focus && <IcCheck size={14} />}{focus ? 'Exit focus' : 'Focus mode'}</span><span className="small muted">{focus ? 'Shows the question again' : 'Hides the question'}</span></span>
              </button>
            </>
          )}
        </div>
      )}
    </span>
  );
}
