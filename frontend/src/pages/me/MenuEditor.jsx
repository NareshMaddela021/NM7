// "Edit menu" 2.0 for the job seeker / student dashboard (/me), also used by Admin > Setup > Dashboard menu for the
// site default. Reorder items (drag the grip, or the up / down arrows), move an item to another section ("Move to", or
// drag it there), move whole groups, hide items into "Hidden" (nothing is deleted) and, on phones, pick up to 3 items
// for the bottom bar next to Home. Every change can be undone one step at a time (Undo); nothing is saved until Done,
// and Cancel throws all changes away. The rules live in lib/meMenu.js. Dragging works only from the grip: a mouse drags
// at once; on touch the grip needs a long press (about half a second), so a finger that taps or scrolls the list never
// moves an item. No drag library, no native dialogs.
import { useEffect, useRef, useState } from 'react';
import { Icon, Spinner } from '../../components/ui';
import { IcEye, IcEyeOff, IcUndo } from '../../components/icons';
import { FIRST_GROUP, KEEP, LAST_GROUP, MAX_TABS, groupOf, moveGroup, moveItem, moveTo, placeItem, pushHistory, setHidden, setTab, startHistory, undoHistory } from '../../lib/meMenu';
import '../../styles/menu-editor.css';

const LONG_PRESS = 500; // ms
const SLOP = 10; // px a finger may move before the long press counts as a scroll

export const EDITOR_COPY = {
  heading: 'Editing menu',
  line: 'Drag an item or use “Move to” to change its section. Press Done to save.',
  done: 'Done',
  undo: 'Undo',
  reset: 'Reset to default',
  resetAsk: 'Are you sure? This puts the menu back to the default.',
  resetYes: 'Yes, reset',
  cancel: 'Cancel',
};

/** Six dots: the drag handle. */
const Grip = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
    {[4, 8, 12].flatMap((y) => [5, 11].map((x) => <circle key={`${x}-${y}`} cx={x} cy={y} r="1.4" fill="currentColor" />))}
  </svg>
);

const domId = (s) => String(s).replace(/[^a-z0-9]+/gi, '-');

/**
 * initial: the menu to start from (resolveMenu); resetTo: the menu "Reset to default" puts back; onDone(menu) saves;
 * onCancel() closes without saving; onChange(menu) hears every change (Admin's live preview); copy: other button words.
 */
export default function MenuEditor({ initial, resetTo, nav, phone = false, busy = false, onDone, onCancel, onChange, copy = {} }) {
  const t = { ...EDITOR_COPY, ...copy };
  const [h, setH] = useState(() => startHistory(initial));
  const [say, setSay] = useState({ text: '', undo: false });
  const [asking, setAsking] = useState(false); // the inline "Are you sure?" for Reset
  const [moving, setMoving] = useState(null); // the key whose "Move to" list is open
  const [dragging, setDragging] = useState(null);
  const drag = useRef(null); // { key, group, pointerId, timer, x, y, started, el, before }
  const root = useRef(null);
  const hRef = useRef(h);
  hRef.current = h;
  const menu = h.now;
  const label = (k) => nav.find((n) => n[0] === k)?.[2] || k;
  const iconOf = (k) => nav.find((n) => n[0] === k)?.[3];
  const shown = (keys) => keys.filter((k) => !menu.hidden.includes(k));
  const names = menu.groups.map(([g]) => g);
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;
  useEffect(() => { onChangeRef.current?.(h.now); }, [h.now]);

  const focusLater = (id) => requestAnimationFrame(() => document.getElementById(id)?.focus());
  /** A change: on the Undo stack, with a short message (and an Undo link). False when nothing changed. */
  const change = (next, text) => {
    const nh = pushHistory(hRef.current, next);
    if (nh === hRef.current) return false;
    hRef.current = nh;
    setH(nh);
    setSay({ text, undo: true });
    return true;
  };
  const undo = () => {
    const nh = undoHistory(hRef.current);
    if (nh === hRef.current) return;
    hRef.current = nh;
    setH(nh);
    setAsking(false);
    setSay({ text: nh.past.length ? 'Change undone. Press Undo again to step back further.' : 'Change undone. This is where you started.', undo: false });
  };
  const where = (m, k) => {
    const g = groupOf(m, k);
    const keys = m.groups.find(([n]) => n === g)[1].filter((x) => !m.hidden.includes(x));
    return `${label(k)} moved to position ${keys.indexOf(k) + 1} of ${keys.length} in ${g}`;
  };
  const move = (k, d) => {
    const next = moveItem(menu, k, d);
    if (!change(next, where(next, k))) return;
    focusLater(`mm-${k}-${d < 0 ? 'up' : 'down'}`); // keep the keyboard on the same arrow after the row moves
  };
  const sendTo = (k, g) => {
    setMoving(null);
    if (change(moveTo(menu, k, g), `${label(k)} moved to ${g}`)) focusLater(`mm-${k}-to`);
  };
  const moveG = (g, d) => {
    const next = moveGroup(menu, g, d);
    const i = next.groups.findIndex(([n]) => n === g);
    if (change(next, `${g} section moved to position ${i + 1} of ${next.groups.length}`)) focusLater(`mg-${domId(g)}-${d < 0 ? 'up' : 'down'}`);
  };
  const hide = (k, on) => change(setHidden(menu, k, on), on ? `${label(k)} hidden. Find it under Hidden at the end` : `${label(k)} is back in the menu`);
  const tab = (k, on) => {
    const next = setTab(menu, k, on);
    if (next === menu && on) { setSay({ text: `The bottom bar is full: Home and ${MAX_TABS - 1} more. Switch one off first.`, undo: false }); return; }
    change(next, on ? `${label(k)} added to the bottom bar` : `${label(k)} removed from the bottom bar`);
  };
  const reset = () => {
    setAsking(false);
    if (!change(resetTo, 'Back to the default menu. Press Done to save')) setSay({ text: 'The menu already is the default.', undo: false });
  };

  /* ---------- drag (pointer events, from the grip only) ---------- */
  const stopTouchScroll = (e) => { if (drag.current?.started) e.preventDefault(); };
  useEffect(() => () => document.removeEventListener('touchmove', stopTouchScroll), []);
  const begin = () => {
    const d = drag.current;
    if (!d) return;
    d.started = true;
    d.before = hRef.current.now;
    try { d.el.setPointerCapture(d.pointerId); } catch { /* the pointer is gone */ }
    document.addEventListener('touchmove', stopTouchScroll, { passive: false });
    setDragging(d.key);
    setMoving(null);
    setSay({ text: `Moving ${label(d.key)}. Let go to drop it.`, undo: false });
  };
  const end = () => {
    const d = drag.current;
    drag.current = null;
    if (!d) return;
    clearTimeout(d.timer);
    document.removeEventListener('touchmove', stopTouchScroll);
    if (!d.started) return;
    setDragging(null);
    // the whole drag is one change on the Undo stack
    const now = hRef.current.now;
    const nh = pushHistory({ past: hRef.current.past, now: d.before }, now);
    if (nh.now === d.before) { setSay({ text: `${label(d.key)} stayed where it was.`, undo: false }); return; }
    hRef.current = nh;
    setH(nh);
    const g = groupOf(now, d.key);
    setSay({ text: g !== groupOf(d.before, d.key) ? `${label(d.key)} moved to ${g}` : where(now, d.key), undo: true });
  };
  const onDown = (e, k) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    drag.current = { key: k, pointerId: e.pointerId, x: e.clientX, y: e.clientY, started: false, el: e.currentTarget, timer: null, before: null };
    if (e.pointerType === 'mouse') { e.preventDefault(); begin(); } else drag.current.timer = setTimeout(begin, LONG_PRESS);
  };
  const onMove = (e) => {
    const d = drag.current;
    if (!d) return;
    if (!d.started) { // a finger that moves before the long press is scrolling: let it
      if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > SLOP) { clearTimeout(d.timer); drag.current = null; }
      return;
    }
    // the section under the pointer (or the nearest one), then the row to drop in front of
    const lists = [...(root.current?.querySelectorAll('[data-mm-group]') || [])];
    if (!lists.length) return;
    const dist = (l) => { const b = l.getBoundingClientRect(); return e.clientY < b.top ? b.top - e.clientY : e.clientY > b.bottom ? e.clientY - b.bottom : 0; };
    const list = lists.reduce((best, l) => (dist(l) < dist(best) ? l : best), lists[0]);
    const g = list.dataset.mmGroup;
    const rows = [...list.querySelectorAll('[data-mm-key]')];
    const keys = rows.map((r) => r.dataset.mmKey);
    const at = rows.findIndex((r) => { const b = r.getBoundingClientRect(); return e.clientY < b.top + b.height / 2; });
    const before = at < 0 ? null : keys[at]; // drop in front of this row (null: at the end)
    if (before === d.key) return;
    const cur = hRef.current.now;
    const all = cur.groups.find(([n]) => n === g)[1]; // with the hidden ones: place in the full list
    const rest = all.filter((x) => x !== d.key);
    const next = placeItem(cur, d.key, before ? rest.indexOf(before) : rest.length, g);
    if (next !== cur) { const nh = { ...hRef.current, now: next }; hRef.current = nh; setH(nh); }
  };

  const pinned = (g) => g === FIRST_GROUP || g === LAST_GROUP;
  const middle = names.filter((g) => !pinned(g));
  const canUndo = h.past.length > 0;
  return (
    <div className="mm stack g12" data-testid="menu-edit" ref={root}>
      <div className="stack g4">
        <h2 className="mm-h">{t.heading}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t.line}</p>
      </div>
      <div className="mm-say small" role="status" aria-live="polite" data-testid="menu-say" data-empty={!say.text || undefined}>
        {say.text && <span>{say.text}</span>}
        {say.text && say.undo && canUndo && <><span aria-hidden="true" className="mm-dot">·</span><button type="button" className="mm-link" onClick={undo} data-testid="menu-say-undo">Undo</button></>}
      </div>
      {menu.groups.map(([g, keys]) => {
        const gi = middle.indexOf(g);
        const list = shown(keys);
        return (
          <section key={g} className="mm-group stack g4" aria-label={`${g} section`} data-testid={`mm-group-${domId(g)}`}>
            <div className="row between g8 mm-group-h">
              <strong className="small">{g}{list.length === 0 && <span className="xs muted mm-empty-tag"> (empty, hidden in the menu)</span>}</strong>
              {!pinned(g) && (
                <span className="entry-tools" role="group" aria-label={`${g} section controls`}>
                  <button type="button" id={`mg-${domId(g)}-up`} className="btn btn-icon entry-btn" aria-label={`Move the ${g} section up`} disabled={gi === 0} onClick={() => moveG(g, -1)}><Icon name="up" size={16} /></button>
                  <button type="button" id={`mg-${domId(g)}-down`} className="btn btn-icon entry-btn" aria-label={`Move the ${g} section down`} disabled={gi === middle.length - 1} onClick={() => moveG(g, 1)}><Icon name="down" size={16} /></button>
                </span>
              )}
            </div>
            <ol className="mm-list" data-mm-group={g}>
              {list.length === 0 && <li className="mm-empty xs muted">Nothing here. Move an item here, or leave it empty: an empty section is hidden in the menu.</li>}
              {list.map((k, i) => {
                const Ic = iconOf(k);
                const fixed = k === 'home';
                const first = i === 0 || (i === 1 && list[0] === 'home');
                const open = moving === k;
                return (
                  <li key={k} className="mm-row" data-mm-key={k} data-dragging={dragging === k || undefined} data-testid={`mm-${k}`}>
                    <div className="mm-line">
                      {fixed ? <span className="mm-grip" aria-hidden="true" /> : (
                        <span className="mm-grip" aria-hidden="true" title="Drag to move" data-testid={`mm-grip-${k}`} onPointerDown={(e) => onDown(e, k)} onPointerMove={onMove} onPointerUp={end} onPointerCancel={end} onContextMenu={(e) => e.preventDefault()}><Grip /></span>
                      )}
                      <span className="mm-label">{Ic && <Ic size={18} style={{ flex: 'none' }} />}<span>{label(k)}</span>{fixed && <span className="xs muted mm-note">Always first</span>}</span>
                      <span className="entry-tools mm-tools" role="group" aria-label={`${label(k)} controls`}>
                        {!fixed && <>
                          <button type="button" id={`mm-${k}-up`} className="btn btn-icon entry-btn" aria-label={`Move ${label(k)} up`} disabled={first} onClick={() => move(k, -1)}><Icon name="up" size={16} /></button>
                          <button type="button" id={`mm-${k}-down`} className="btn btn-icon entry-btn" aria-label={`Move ${label(k)} down`} disabled={i === list.length - 1} onClick={() => move(k, 1)}><Icon name="down" size={16} /></button>
                          <button type="button" id={`mm-${k}-to`} className="btn btn-outline mm-to" aria-expanded={open} aria-controls={`mm-${k}-to-list`} aria-label={`Move ${label(k)} to another section`} onClick={() => setMoving(open ? null : k)} data-testid={`mm-to-${k}`}>Move to</button>
                        </>}
                        {phone && (
                          <button type="button" role="switch" aria-checked={menu.tabs.includes(k)} aria-label={`Show ${label(k)} in the bottom bar`} className="btn btn-outline entry-switch" disabled={fixed} onClick={() => tab(k, !menu.tabs.includes(k))} data-testid={`mm-tab-${k}`}>
                            <span aria-hidden="true" className="entry-track"><span className="entry-knob" /></span>
                            <span aria-hidden="true" className="entry-switch-text">Bar</span>
                          </button>
                        )}
                        {!KEEP.includes(k) && <button type="button" className="btn btn-icon entry-btn" aria-label={`Hide ${label(k)}`} onClick={() => hide(k, true)} data-testid={`mm-hide-${k}`}><IcEyeOff size={16} /></button>}
                      </span>
                    </div>
                    {open && (
                      <div className="mm-to-list" id={`mm-${k}-to-list`} role="group" aria-label={`Move ${label(k)} to`} data-testid={`mm-to-list-${k}`}
                        onKeyDown={(e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setMoving(null); focusLater(`mm-${k}-to`); } }}>
                        <span className="xs muted">Move to the end of:</span>
                        {names.map((n) => (
                          <button key={n} type="button" className="btn btn-outline mm-to-btn" disabled={n === g} aria-current={n === g || undefined} onClick={() => sendTo(k, n)} data-testid={`mm-to-${k}-${domId(n)}`}>{n}{n === g ? ' (here now)' : ''}</button>
                        ))}
                        <button type="button" className="btn btn-ghost mm-to-btn" onClick={() => { setMoving(null); focusLater(`mm-${k}-to`); }}>Close</button>
                      </div>
                    )}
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
                <div className="mm-line">
                  <span className="mm-grip" aria-hidden="true" />
                  <span className="mm-label muted"><span>{label(k)}</span></span>
                  <button type="button" className="btn btn-outline mm-to" onClick={() => hide(k, false)} aria-label={`Show ${label(k)} again`} data-testid={`mm-show-${k}`}><IcEye size={16} />Show</button>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
      {asking && (
        <div className="mm-ask row g8" role="group" aria-label="Reset the menu" data-testid="menu-reset-ask">
          <span className="small">{t.resetAsk}</span>
          <button type="button" className="btn btn-signal" onClick={reset} data-testid="menu-reset-yes">{t.resetYes}</button>
          <button type="button" className="btn btn-outline" onClick={() => setAsking(false)}>No</button>
        </div>
      )}
      <div className="row g8 mm-actions">
        <button type="button" className="btn btn-signal" onClick={() => onDone(h.now)} disabled={busy} data-testid="menu-done">{busy && <Spinner />}{t.done}</button>
        <button type="button" className="btn btn-outline" onClick={undo} disabled={busy || !canUndo} data-testid="menu-undo"><IcUndo size={16} />{t.undo}</button>
        <button type="button" className="btn btn-ghost" onClick={() => setAsking(true)} disabled={busy || asking} data-testid="menu-reset">{t.reset}</button>
        <button type="button" className="btn btn-outline" onClick={onCancel} disabled={busy} data-testid="menu-cancel">{t.cancel}</button>
      </div>
    </div>
  );
}
