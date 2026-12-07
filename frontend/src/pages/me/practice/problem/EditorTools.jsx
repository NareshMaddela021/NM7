// The editor tools shared by the coding and SQL practice pages: Dark / Light, font size, Full screen, the Layouts menu
// and Focus mode (all remembered through lib/practicePrefs), plus the phone check and the full screen hook.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { IcCheck, IcColumns, IcFocus, IcMaximize, IcMinimize, IcMoon, IcSun } from '../../../../components/icons';
import { FONT_SIZES, LAYOUTS } from '../../../../lib/practicePrefs';

const PHONE = '(max-width: 760px)';
export function usePhone() {
  const [on, setOn] = useState(() => typeof window !== 'undefined' && !!window.matchMedia?.(PHONE).matches);
  useEffect(() => {
    const m = window.matchMedia?.(PHONE);
    if (!m) return undefined;
    const f = () => setOn(m.matches);
    m.addEventListener?.('change', f);
    return () => m.removeEventListener?.('change', f);
  }, []);
  return on;
}

/** [full, toggle]: whether `root` is full screen now, and a toggle (onFail says when the browser can't). */
export function useFullscreen(root, onFail) {
  const [full, setFull] = useState(false);
  useEffect(() => {
    const f = () => setFull(!!root.current && document.fullscreenElement === root.current);
    document.addEventListener('fullscreenchange', f);
    return () => document.removeEventListener('fullscreenchange', f);
  }, [root]);
  const toggle = () => {
    if (document.fullscreenElement) document.exitFullscreen?.();
    else {
      const p = root.current?.requestFullscreen?.();
      if (p?.catch) p.catch(() => onFail?.());
      else if (!p) onFail?.();
    }
  };
  return [full, toggle];
}

/* Small pictures of each layout: Q question, C code, T tests, N notes, D debug. */
const PICTURES = {
  default: [['Q'], ['C', 'T']],
  side: [['Q'], ['C'], ['T']],
  notes: [['Q'], ['C'], ['N', 'T']],
  debug: [['Q'], ['C'], ['D', 'T']],
  focus: [['C', 'T']],
};
const PART = { Q: 'Question', C: 'Code', T: 'Tests', N: 'Notes', D: 'Debug' };

export function LayoutPicture({ id }) {
  return (
    <span className="pp-pic" aria-hidden="true">
      {PICTURES[id].map((col, k) => (
        <span key={k} className="pp-pic-col">
          {col.map((x) => <span key={x} className={`pp-pic-box pp-pic-${x}`} title={PART[x]}>{x}</span>)}
        </span>
      ))}
    </span>
  );
}

/** Where the open menu goes: under the button, or above it when there is no room, always inside the window. */
export function placeMenu(btn, menu, view) {
  const gap = 6;
  const left = Math.min(Math.max(8, btn.right - menu.width), Math.max(8, view.width - menu.width - 8));
  let top = btn.bottom + gap;
  if (top + menu.height > view.height - 8) top = btn.top - gap - menu.height >= 8 ? btn.top - gap - menu.height : Math.max(8, view.height - menu.height - 8);
  return { left, top };
}

/** The Layouts button and its menu. `layouts` is the list offered (all four on the coding page). */
export function LayoutMenu({ layout, setLayout, focus, setFocus, layouts = LAYOUTS }) {
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(null);
  const btn = useRef(null);
  const menu = useRef(null);
  useLayoutEffect(() => {
    if (!open) { setAt(null); return undefined; }
    const place = () => {
      if (!btn.current || !menu.current) return;
      const r = menu.current.getBoundingClientRect();
      setAt(placeMenu(btn.current.getBoundingClientRect(), { width: r.width, height: r.height }, { width: window.innerWidth, height: window.innerHeight }));
    };
    place();
    window.addEventListener('resize', place);
    window.addEventListener('scroll', place, true);
    return () => { window.removeEventListener('resize', place); window.removeEventListener('scroll', place, true); };
  }, [open]);
  useEffect(() => {
    if (!open) return undefined;
    const off = (e) => { if (!btn.current?.contains(e.target) && !menu.current?.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === 'Escape') { setOpen(false); btn.current?.focus(); } };
    document.addEventListener('pointerdown', off);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', off); document.removeEventListener('keydown', esc); };
  }, [open]);
  const pick = (fn) => { fn(); setOpen(false); };
  const list = (
    <div ref={menu} className="pp-menu" role="menu" aria-label="Layouts" style={at ? { left: at.left, top: at.top } : { left: -9999, top: 0 }} data-testid="pp-layout-menu">
      <div className="pp-menu-grid">
        {layouts.map((l) => (
          <button key={l.id} type="button" role="menuitemradio" aria-checked={!focus && layout === l.id} className="pp-menu-card" onClick={() => pick(() => { setFocus(false); setLayout(l.id); })} data-testid={`pp-layout-${l.id}`}>
            <LayoutPicture id={l.id} />
            <span className="pp-menu-name">{!focus && layout === l.id && <IcCheck size={14} />}{l.label}</span>
          </button>
        ))}
      </div>
      <button type="button" role="menuitemcheckbox" aria-checked={focus} className="pp-menu-card pp-menu-focus" onClick={() => pick(() => setFocus(!focus))} data-testid="pp-layout-focus">
        <LayoutPicture id="focus" />
        <span className="stack"><span className="pp-menu-name">{focus && <IcCheck size={14} />}Focus mode</span><span className="small muted">{focus ? 'Click again to show the question' : 'Hides the question'}</span></span>
      </button>
    </div>
  );
  return (
    <>
      <button ref={btn} type="button" className="pp-tool" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)} data-testid="pp-layouts"><IcColumns size={16} />Layouts</button>
      {open && createPortal(list, document.body)}
    </>
  );
}

/** Dark, font size, Full screen, Layouts and Focus mode, for the editor's toolbar (the last three not on a phone). */
export function ViewTools({ dark, fontSize, setPrefs, phone, full, onFullscreen, layout, setLayout, focus, setFocus, layouts }) {
  return (
    <>
      <button type="button" className="pp-tool" onClick={() => setPrefs({ dark: !dark })} aria-pressed={dark} data-testid="pp-dark">{dark ? <IcSun size={16} /> : <IcMoon size={16} />}{dark ? 'Light' : 'Dark'}</button>
      <label className="pp-font"><span className="sr-only">Font size</span>
        <select className="input" value={fontSize} onChange={(e) => setPrefs({ fontSize: Number(e.target.value) })} aria-label="Font size" data-testid="pp-font">
          {FONT_SIZES.map((s) => <option key={s} value={s}>{s}px</option>)}
        </select>
      </label>
      {!phone && <button type="button" className="pp-tool" onClick={onFullscreen} data-testid="pp-full">{full ? <IcMinimize size={16} /> : <IcMaximize size={16} />}{full ? 'Exit full screen' : 'Full screen'}</button>}
      {!phone && <LayoutMenu layout={layout} setLayout={setLayout} focus={focus} setFocus={setFocus} layouts={layouts} />}
      {!phone && <button type="button" className="pp-tool" aria-pressed={focus} onClick={() => setFocus(!focus)} data-testid="pp-focus"><IcFocus size={16} />{focus ? 'Exit focus' : 'Focus mode'}</button>}
    </>
  );
}
