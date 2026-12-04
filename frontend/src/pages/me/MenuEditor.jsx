// "Edit menu" for the job seeker / student dashboard (/me): reorder items inside their group (drag the grip, or the
// up / down arrows), move whole groups, hide items into "Hidden" (nothing is deleted) and, on phones, pick up to 3
// items for the bottom bar next to Home. Done saves to the account (the same menu on phone and computer). The rules
// live in lib/meMenu.js. Dragging: a mouse drags at once; on touch the grip needs a long press (about half a second),
// so a finger that just scrolls the list still scrolls. No drag library.
import { useEffect, useRef, useState } from 'react';
import { Icon, Spinner } from '../../components/ui';
import { IcEye } from '../../components/icons';
import { FIRST_GROUP, KEEP, LAST_GROUP, MAX_TABS, moveGroup, moveItem, placeItem, setHidden, setTab } from '../../lib/meMenu';

const LONG_PRESS = 500; // ms
const SLOP = 10; // px a finger may move before the long press counts as a scroll

/** Six dots: the drag handle. */
const Grip = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
    {[4, 8, 12].flatMap((y) => [5, 11].map((x) => <circle key={`${x}-${y}`} cx={x} cy={y} r="1.4" fill="currentColor" />))}
  </svg>
);

export default function MenuEditor({ menu, setMenu, nav, phone = false, busy = false, onDone, onCancel, onReset }) {
  const [say, setSay] = useState('');
  const [dragging, setDragging] = useState(null);
  const drag = useRef(null); // { key, group, pointerId, timer, x, y, started, el }
  const menuRef = useRef(menu);
  menuRef.current = menu;
  const label = (k) => nav.find((n) => n[0] === k)?.[2] || k;
  const iconOf = (k) => nav.find((n) => n[0] === k)?.[3];
  const shown = (keys) => keys.filter((k) => !menu.hidden.includes(k));

  const announce = (k, g) => {
    const keys = shown(menuRef.current.groups.find(([n]) => n === g)[1]);
    setSay(`${label(k)} moved to position ${keys.indexOf(k) + 1} of ${keys.length} in ${g}.`);
  };
  const move = (k, g, d) => {
    const next = moveItem(menu, k, d);
    if (next === menu) return;
    menuRef.current = next;
    setMenu(next);
    announce(k, g);
    // keep the keyboard on the same arrow after the row moves
    requestAnimationFrame(() => document.getElementById(`mm-${k}-${d < 0 ? 'up' : 'down'}`)?.focus());
  };
  const moveG = (g, d) => {
    const next = moveGroup(menu, g, d);
    if (next === menu) return;
    setMenu(next);
    const i = next.groups.findIndex(([n]) => n === g);
    setSay(`${g} group moved to position ${i + 1} of ${next.groups.length}.`);
    requestAnimationFrame(() => document.getElementById(`mg-${g}-${d < 0 ? 'up' : 'down'}`)?.focus());
  };
  const hide = (k, on) => {
    setMenu(setHidden(menu, k, on));
    setSay(on ? `${label(k)} hidden. Find it under Hidden at the end.` : `${label(k)} is back in the menu.`);
  };
  const tab = (k, on) => {
    const next = setTab(menu, k, on);
    if (next === menu && on) { setSay(`The bottom bar is full: Home and ${MAX_TABS - 1} more. Switch one off first.`); return; }
    setMenu(next);
    setSay(on ? `${label(k)} added to the bottom bar.` : `${label(k)} removed from the bottom bar.`);
  };

  /* ---------- drag (pointer events) ---------- */
  const stopTouchScroll = (e) => { if (drag.current?.started) e.preventDefault(); };
  useEffect(() => () => document.removeEventListener('touchmove', stopTouchScroll), []);
  const begin = () => {
    const d = drag.current;
    if (!d) return;
    d.started = true;
    try { d.el.setPointerCapture(d.pointerId); } catch { /* the pointer is gone */ }
    document.addEventListener('touchmove', stopTouchScroll, { passive: false });
    setDragging(d.key);
    setSay(`Moving ${label(d.key)}. Let go to drop it.`);
  };
  const end = () => {
    const d = drag.current;
    drag.current = null;
    if (!d) return;
    clearTimeout(d.timer);
    document.removeEventListener('touchmove', stopTouchScroll);
    if (d.started) { setDragging(null); announce(d.key, d.group); }
  };
  const onDown = (e, k, g) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    drag.current = { key: k, group: g, pointerId: e.pointerId, x: e.clientX, y: e.clientY, started: false, el: e.currentTarget, timer: null };
    if (e.pointerType === 'mouse') { e.preventDefault(); begin(); } else drag.current.timer = setTimeout(begin, LONG_PRESS);
  };
  const onMove = (e) => {
    const d = drag.current;
    if (!d) return;
    if (!d.started) { // a finger that moves before the long press is scrolling: let it
      if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > SLOP) { clearTimeout(d.timer); drag.current = null; }
      return;
    }
    const list = d.el.closest('[data-mm-group]');
    const rows = [...list.querySelectorAll('[data-mm-key]')];
    const keys = rows.map((r) => r.dataset.mmKey);
    const at = rows.findIndex((r) => { const b = r.getBoundingClientRect(); return e.clientY < b.top + b.height / 2; });
    const before = at < 0 ? null : keys[at]; // drop in front of this row (null: at the end)
    if (before === d.key) return;
    const all = menuRef.current.groups.find(([n]) => n === d.group)[1]; // with the hidden ones: place in the full list
    const rest = all.filter((x) => x !== d.key);
    const next = placeItem(menuRef.current, d.key, before ? rest.indexOf(before) : rest.length);
    if (next.groups.find(([n]) => n === d.group)[1].join() !== all.join()) { menuRef.current = next; setMenu(next); }
  };

  const pinned = (g) => g === FIRST_GROUP || g === LAST_GROUP;
  const middle = menu.groups.filter(([g]) => !pinned(g)).map(([g]) => g);
  return (
    <div className="mm stack g12" data-testid="menu-edit">
      <p className="small muted" style={{ margin: 0 }}>Drag the dots, or use the arrows, to change the order. Items move inside their own group. Hidden items wait at the end; nothing is deleted.</p>
      <div className="sr-only" aria-live="polite" data-testid="menu-say">{say}</div>
      {menu.groups.map(([g, keys]) => {
        const gi = middle.indexOf(g);
        const list = shown(keys);
        return (
          <section key={g} className="mm-group stack g4" aria-label={`${g} group`}>
            <div className="row between g8 mm-group-h">
              <strong className="small">{g}</strong>
              {!pinned(g) && (
                <span className="entry-tools" role="group" aria-label={`${g} group controls`}>
                  <button type="button" id={`mg-${g}-up`} className="btn btn-icon entry-btn" aria-label={`Move the ${g} group up`} disabled={gi === 0} onClick={() => moveG(g, -1)}><Icon name="up" size={16} /></button>
                  <button type="button" id={`mg-${g}-down`} className="btn btn-icon entry-btn" aria-label={`Move the ${g} group down`} disabled={gi === middle.length - 1} onClick={() => moveG(g, 1)}><Icon name="down" size={16} /></button>
                </span>
              )}
            </div>
            <ol className="mm-list" data-mm-group={g}>
              {list.map((k, i) => {
                const Ic = iconOf(k);
                const fixed = k === 'home';
                const first = i === 0 || (i === 1 && list[0] === 'home');
                return (
                  <li key={k} className="mm-row" data-mm-key={k} data-dragging={dragging === k || undefined} data-testid={`mm-${k}`}>
                    {fixed ? <span className="mm-grip" aria-hidden="true" /> : (
                      <span className="mm-grip" aria-hidden="true" title="Drag to move" onPointerDown={(e) => onDown(e, k, g)} onPointerMove={onMove} onPointerUp={end} onPointerCancel={end} onContextMenu={(e) => e.preventDefault()}><Grip /></span>
                    )}
                    <span className="mm-label">{Ic && <Ic size={18} style={{ flex: 'none' }} />}<span>{label(k)}</span></span>
                    <span className="entry-tools" role="group" aria-label={`${label(k)} controls`}>
                      {!fixed && <>
                        <button type="button" id={`mm-${k}-up`} className="btn btn-icon entry-btn" aria-label={`Move ${label(k)} up`} disabled={first} onClick={() => move(k, g, -1)}><Icon name="up" size={16} /></button>
                        <button type="button" id={`mm-${k}-down`} className="btn btn-icon entry-btn" aria-label={`Move ${label(k)} down`} disabled={i === list.length - 1} onClick={() => move(k, g, 1)}><Icon name="down" size={16} /></button>
                      </>}
                      {phone && (
                        <button type="button" role="switch" aria-checked={menu.tabs.includes(k)} aria-label={`Show ${label(k)} in the bottom bar`} className="btn btn-outline entry-switch" disabled={fixed} onClick={() => tab(k, !menu.tabs.includes(k))} data-testid={`mm-tab-${k}`}>
                          <span aria-hidden="true" className="entry-track"><span className="entry-knob" /></span>
                          <span aria-hidden="true" className="entry-switch-text">Bar</span>
                        </button>
                      )}
                      {!KEEP.includes(k) && <button type="button" className="btn btn-icon entry-btn" aria-label={`Hide ${label(k)}`} onClick={() => hide(k, true)} data-testid={`mm-hide-${k}`}><IcEye size={16} /></button>}
                    </span>
                  </li>
                );
              })}
            </ol>
          </section>
        );
      })}
      {phone && <p className="xs muted" style={{ margin: 0 }}>Bottom bar: Home plus up to {MAX_TABS - 1} more ({menu.tabs.length - 1} chosen). More is always the last button.</p>}
      {menu.hidden.length > 0 && (
        <section className="mm-group stack g4" aria-label="Hidden items" data-testid="mm-hidden">
          <strong className="small">Hidden</strong>
          <ul className="mm-list">
            {menu.hidden.map((k) => (
              <li key={k} className="mm-row" data-testid={`mm-hidden-${k}`}>
                <span className="mm-grip" aria-hidden="true" />
                <span className="mm-label muted"><span>{label(k)}</span></span>
                <button type="button" className="btn btn-outline" style={{ minHeight: 36 }} onClick={() => hide(k, false)} aria-label={`Show ${label(k)} again`}>Show</button>
              </li>
            ))}
          </ul>
        </section>
      )}
      <div className="row g8 mm-actions">
        <button type="button" className="btn btn-signal" onClick={onDone} disabled={busy} data-testid="menu-done">{busy && <Spinner />}Done</button>
        <button type="button" className="btn btn-outline" onClick={onCancel} disabled={busy}>Cancel</button>
        <button type="button" className="btn btn-ghost" onClick={() => { onReset(); setSay('Back to the default order. Press Done to save.'); }} disabled={busy} data-testid="menu-reset">Reset to default order</button>
      </div>
    </div>
  );
}
