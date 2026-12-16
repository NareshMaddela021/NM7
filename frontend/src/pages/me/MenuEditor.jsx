// "Edit menu" 2.0 for the job seeker / student dashboard (/me), also used by Admin > Setup > Dashboard menu for the
// site default. Reorder items (drag the grip, or the up / down arrows), move an item to another section ("Move to", or
// drag it there), move whole groups, hide items into "Hidden" (nothing is deleted) and, on phones, pick up to 3 items
// for the bottom bar next to Home. Every change can be undone one step at a time (Undo); nothing is saved until Done,
// and Cancel throws all changes away. The rules live in lib/meMenu.js. Dragging works only from the grip: a mouse drags
// at once; on touch the grip needs a long press (about half a second), so a finger that taps or scrolls the list never
// moves an item. No drag library, no native dialogs.
// Admin mode (Admin > Setup > Dashboard menu, `admin`): rename sections and items with the pencil (the old name in grey,
// "Reset name" back to nm7's), "Also use as the page heading", a "New" tag with an end date, add sections and items
// (shortcuts to an nm7 page from the allow-list, or an https outside link with its tick), and remove the ones Admin
// added (nm7's own items can only be switched Off). Names are plain text and rendered as text only (lib/meMenu.js rules).
// PR MS (admin mode): every section has an On/Off switch (Overview always on, and a section holding Profile & settings
// or Help & referral stays on) and a "Starts open / Starts closed" choice; every item has an On/Off switch instead of
// Hide / Show. An Off item stays in its place, greyed; the items of an Off section are greyed and their switches locked.
// Off means people don't see it anywhere, also people with a menu of their own (lib/meMenu.js applyOff, mergeMenu).
import { useEffect, useRef, useState } from 'react';
import { Icon, Spinner } from '../../components/ui';
import { IcEdit, IcExternal, IcEye, IcEyeOff, IcPlus, IcTrash, IcUndo } from '../../components/icons';
import {
  FIRST_GROUP, ITEM_NAME, KEEP, LAST_GROUP, DEFAULT_CLOSED, groupLocked, groupOff, setGroupOff, setStartClosed, MAX_ITEMS, MAX_SECTIONS, MAX_TABS, MENU_ICONS, SECTION_ID, SECTION_NAME, TARGETS,
  GROUP_TITLE, addItem, addSection, cleanName, groupLabel, groupOf, itemOf, menuIssues, moveGroup, moveItem, moveTo, nameIssue, newId, placeItem,
  pushHistory, removeItem, removeSection, renameGroup, renameItem, setHeading, setHidden, setNewUntil, setTab, startHistory, targetIssue,
  undoHistory, updateItem,
} from '../../lib/meMenu';
import { navEntry } from './menuNav';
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
  moveTo: 'Move to', // Admin: "Move to section" (PR J)
};

/** Six dots: the drag handle. */
const Grip = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
    {[4, 8, 12].flatMap((y) => [5, 11].map((x) => <circle key={`${x}-${y}`} cx={x} cy={y} r="1.4" fill="currentColor" />))}
  </svg>
);

const domId = (s) => String(s).replace(/[^a-z0-9]+/gi, '-');

/** A name box with Save and Cancel (Enter saves, Escape cancels); `check(value)` gives the problem or ''. */
function NameEdit({ id, value, max, check, onSave, onCancel, label }) {
  const [v, setV] = useState(value);
  const [err, setErr] = useState('');
  const save = () => { const e = check(v); if (e) { setErr(e); return; } onSave(cleanName(v)); };
  return (
    <div className="mm-name-edit row g8" role="group" aria-label={label}>
      <input id={id} className="input mm-input" value={v} maxLength={max + 10} aria-label={label} aria-invalid={!!err || undefined} aria-describedby={err ? `${id}-err` : undefined}
        onChange={(e) => { setV(e.target.value); setErr(''); }}
        onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); save(); } if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); onCancel(); } }}
        data-testid={id} />
      <button type="button" className="btn btn-signal mm-to" onClick={save} data-testid={`${id}-save`}>Save name</button>
      <button type="button" className="btn btn-ghost mm-to" onClick={onCancel}>Cancel</button>
      {err && <span id={`${id}-err`} className="xs mm-err" role="alert" data-testid={`${id}-err`}>{err}</span>}
    </div>
  );
}

/** Where a shortcut opens: an nm7 page from the allow-list, or (with the tick) an https outside link. */
function WhereFields({ id, to, external, onChange }) {
  return (
    <div className="stack g8">
      <label className="mm-check row g8">
        <input type="checkbox" checked={external} onChange={(e) => onChange({ external: e.target.checked, to: e.target.checked ? '' : TARGETS[0].to })} data-testid={`${id}-external`} />
        <span className="small">This opens another website</span>
      </label>
      {external ? (
        <label className="stack g4"><span className="xs muted">Website address (https:// only; it opens in a new tab)</span>
          <input className="input mm-input" type="url" inputMode="url" placeholder="https://" value={to} onChange={(e) => onChange({ to: e.target.value })} data-testid={`${id}-url`} />
        </label>
      ) : (
        <label className="stack g4"><span className="xs muted">Where it opens (an nm7 page)</span>
          <select className="input mm-input" value={to} onChange={(e) => onChange({ to: e.target.value })} data-testid={`${id}-target`}>
            {TARGETS.map((t) => <option key={t.to} value={t.to}>{t.label}</option>)}
          </select>
        </label>
      )}
    </div>
  );
}

function IconPick({ id, value, onChange, icons }) {
  const Ic = icons[value];
  return (
    <label className="stack g4"><span className="xs muted">Icon</span>
      <span className="row g8">{Ic && <Ic size={18} />}
        <select className="input mm-input" value={value} onChange={(e) => onChange(e.target.value)} data-testid={`${id}-icon`}>
          {MENU_ICONS.map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
      </span>
    </label>
  );
}

/**
 * initial: the menu to start from (resolveMenu); resetTo: the menu "Reset to default" puts back; onDone(menu) saves;
 * onCancel() closes without saving; onChange(menu) hears every change (Admin's live preview); copy: other button words.
 */
export default function MenuEditor({ initial, resetTo, nav, phone = false, busy = false, onDone, onCancel, onChange, copy = {}, admin = false, icons = {}, makeId = newId }) {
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
  const label = (k) => navEntry(menu, nav, k)?.label || k;
  const iconOf = (k) => navEntry(menu, nav, k)?.Icon;
  const gName = (g) => groupLabel(menu, g);
  const [renaming, setRenaming] = useState(null); // 'g:<group>' or the item key whose name box is open
  const [editing, setEditing] = useState(null); // the item key whose details are open (admin)
  const [adding, setAdding] = useState(false); // the "Add item" form
  const [draft, setDraft] = useState(null); // the new item: { name, icon, section, to, external }
  const [draftErr, setDraftErr] = useState('');
  const [sectionName, setSectionName] = useState('');
  const [sectionErr, setSectionErr] = useState('');
  const issues = admin ? menuIssues(menu) : [];
  // Admin sees every item in its place (Off ones greyed); a person's hidden items wait in the Hidden list below
  const shown = (keys) => (admin ? keys : keys.filter((k) => !menu.hidden.includes(k)));
  /** Admin's arrows step over nothing (Off items keep their place and can be moved too). */
  const plainly = (fn) => (admin ? { ...fn({ ...menu, hidden: [] }), hidden: menu.hidden } : fn(menu));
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
    const keys = m.groups.find(([n]) => n === g)[1].filter((x) => admin || !m.hidden.includes(x));
    return `${label(k)} moved to position ${keys.indexOf(k) + 1} of ${keys.length} in ${groupLabel(m, g)}`;
  };
  const move = (k, d) => {
    const next = plainly((m) => moveItem(m, k, d));
    if (next.groups === menu.groups) return;
    if (!change(next, where(next, k))) return;
    focusLater(`mm-${k}-${d < 0 ? 'up' : 'down'}`); // keep the keyboard on the same arrow after the row moves
  };
  const sendTo = (k, g) => {
    setMoving(null);
    if (change(moveTo(menu, k, g), `${label(k)} moved to ${gName(g)}`)) focusLater(`mm-${k}-to`);
  };
  const moveG = (g, d) => {
    const next = moveGroup(menu, g, d);
    const i = next.groups.findIndex(([n]) => n === g);
    if (change(next, `${gName(g)} section moved to position ${i + 1} of ${next.groups.length}`)) focusLater(`mg-${domId(g)}-${d < 0 ? 'up' : 'down'}`);
  };
  const hide = (k, on) => change(setHidden(menu, k, on), on ? `${label(k)} hidden. Find it under Hidden at the end` : `${label(k)} is back in the menu`);
  const switchItem = (k, on) => change(setHidden(menu, k, !on), on ? `${label(k)} is On` : `${label(k)} is Off: nobody sees it in the menu, and its page still opens from a direct link`);
  const switchGroup = (g, on) => change(setGroupOff(menu, g, !on), on ? `${gName(g)} section is On` : `${gName(g)} section is Off: it and its items are in nobody’s menu`);
  const startClosed = (g, closed) => change(setStartClosed(menu, g, closed), closed ? `${gName(g)} starts closed` : `${gName(g)} starts open`);
  const tab = (k, on) => {
    const next = setTab(menu, k, on);
    if (next === menu && on) {
      const off = menu.hidden.includes(k) || (menu.offGroups || []).includes(groupOf(menu, k));
      setSay({ text: off ? `${label(k)} is Off. Switch it On first.` : `The bottom bar is full: Home and ${MAX_TABS - 1} more. Switch one off first.`, undo: false });
      return;
    }
    change(next, on ? `${label(k)} added to the bottom bar` : `${label(k)} removed from the bottom bar`);
  };
  const reset = () => {
    setAsking(false);
    if (!change(resetTo, 'Back to the default menu. Press Done to save')) setSay({ text: 'The menu already is the default.', undo: false });
  };

  /* ---------- Admin: names, sections, items ---------- */
  const sectionTaken = (name, except) => menu.groups.some(([g]) => g !== except && gName(g).toLowerCase() === cleanName(name).toLowerCase());
  const checkSection = (g) => (v) => nameIssue(v, SECTION_NAME) || (sectionTaken(v, g) ? `Another section is already called “${cleanName(v)}”.` : '');
  const saveGroupName = (g, v) => {
    setRenaming(null);
    const before = gName(g);
    if (!change(renameGroup(menu, g, v), `${before} section renamed to ${v}`)) setSay({ text: 'The name did not change.', undo: false });
  };
  const resetGroupName = (g) => change(renameGroup(menu, g, ''), `${gName(g)} section is called ${g} again`);
  const original = (k) => nav.find((n) => n[0] === k)?.[2] || '';
  const saveItemName = (k, v) => {
    setRenaming(null);
    const before = label(k);
    if (!change(renameItem(menu, k, v, original(k)), `${before} renamed to ${v}`)) setSay({ text: 'The name did not change.', undo: false });
  };
  const resetItemName = (k) => change(setHeading(renameItem(menu, k, '', original(k)), k, false), `${label(k)} is called ${original(k)} again`);
  const newSection = () => {
    const e = checkSection(null)(sectionName) || ((menu.sections || []).length >= MAX_SECTIONS ? `At most ${MAX_SECTIONS} new sections.` : '');
    if (e) { setSectionErr(e); return; }
    const name = cleanName(sectionName);
    if (change(addSection(menu, makeId('s'), name), `${name} section added. An empty section is not shown to people.`)) { setSectionName(''); setSectionErr(''); }
  };
  const dropSection = (g) => change(removeSection(menu, g), `${gName(g)} section removed`);
  const startAdd = () => { setAdding(true); setDraftErr(''); setDraft({ name: '', icon: MENU_ICONS[0], section: menu.groups[0]?.[0] || LAST_GROUP, to: TARGETS[0].to, external: false }); };
  const saveDraft = () => {
    const e = nameIssue(draft.name, ITEM_NAME) || targetIssue(cleanName(draft.to), draft.external) || ((menu.items || []).length >= MAX_ITEMS ? `At most ${MAX_ITEMS} new items.` : '');
    if (e) { setDraftErr(e); return; }
    const key = makeId('x');
    if (change(addItem(menu, { ...draft, key, to: draft.to.trim() }), `${cleanName(draft.name)} added to ${gName(draft.section)}`)) { setAdding(false); setDraft(null); }
  };
  const dropItem = (k) => { setEditing(null); change(removeItem(menu, k), `${label(k)} removed`); };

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
    setSay({ text: g !== groupOf(d.before, d.key) ? `${label(d.key)} moved to ${groupLabel(now, g)}` : where(now, d.key), undo: true });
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
        const gOff = admin && groupOff(menu, g);
        const gLocked = admin && groupLocked(menu, g);
        return (
          <section key={g} className="mm-group stack g4" aria-label={`${gName(g)} section`} data-off={gOff || undefined} data-testid={`mm-group-${domId(g)}`}>
            <div className="row between g8 mm-group-h">
              <strong className="small">
                {gName(g)}
                {admin && menu.groupNames?.[g] && <span className="xs muted mm-was" data-testid={`mg-was-${domId(g)}`}> (was {GROUP_TITLE[g] || g})</span>}
                {admin && SECTION_ID.test(g) && <span className="xs muted mm-was"> (new section)</span>}
                {list.length === 0 && <span className="xs muted mm-empty-tag"> (empty, hidden in the menu)</span>}
                {admin && gOff && <span className="xs muted mm-empty-tag" data-testid={`mg-off-tag-${domId(g)}`}> (Off)</span>}
              </strong>
              <span className="entry-tools" role="group" aria-label={`${gName(g)} section controls`}>
                {admin && <button type="button" className="btn btn-icon entry-btn" aria-label={`Rename the ${gName(g)} section`} onClick={() => setRenaming(renaming === `g:${g}` ? null : `g:${g}`)} data-testid={`mg-rename-${domId(g)}`}><IcEdit size={16} /></button>}
                {admin && menu.groupNames?.[g] && <button type="button" className="btn btn-ghost mm-to" onClick={() => resetGroupName(g)} data-testid={`mg-reset-${domId(g)}`}>Reset name</button>}
                {admin && SECTION_ID.test(g) && keys.length === 0 && <button type="button" className="btn btn-icon entry-btn" aria-label={`Remove the ${gName(g)} section`} onClick={() => dropSection(g)} data-testid={`mg-remove-${domId(g)}`}><IcTrash size={16} /></button>}
                {!pinned(g) && <>
                  <button type="button" id={`mg-${domId(g)}-up`} className="btn btn-icon entry-btn" aria-label={`Move the ${gName(g)} section up`} disabled={gi === 0} onClick={() => moveG(g, -1)}><Icon name="up" size={16} /></button>
                  <button type="button" id={`mg-${domId(g)}-down`} className="btn btn-icon entry-btn" aria-label={`Move the ${gName(g)} section down`} disabled={gi === middle.length - 1} onClick={() => moveG(g, 1)}><Icon name="down" size={16} /></button>
                </>}
              </span>
            </div>
            {admin && (
              <div className="row g8 mm-sec-tools" role="group" aria-label={`${gName(g)} section settings`}>
                <button type="button" role="switch" aria-checked={!gOff} aria-label={`${gName(g)} section on`} className="btn btn-outline entry-switch" disabled={gLocked} onClick={() => switchGroup(g, gOff)} data-testid={`mg-off-${domId(g)}`}>
                  <span aria-hidden="true" className="entry-track"><span className="entry-knob" /></span>
                  <span aria-hidden="true" className="entry-switch-text">{gOff ? 'Off' : 'On'}</span>
                </button>
                {g === FIRST_GROUP ? <span className="xs muted">Always on and open</span> : (
                  <label className="row g8 mm-check"><span className="xs muted">At first</span>
                    <select className="input mm-input mm-start" value={(menu.closed || DEFAULT_CLOSED).includes(g) ? 'closed' : 'open'} onChange={(e) => startClosed(g, e.target.value === 'closed')} aria-label={`${gName(g)} section at first`} data-testid={`mg-start-${domId(g)}`}>
                      <option value="open">Starts open</option>
                      <option value="closed">Starts closed</option>
                    </select>
                  </label>
                )}
                {gLocked && g !== FIRST_GROUP && <span className="xs muted" data-testid={`mg-locked-${domId(g)}`}>Stays on: it holds an item that is always on</span>}
              </div>
            )}
            {admin && renaming === `g:${g}` && (
              <NameEdit id={`mg-name-${domId(g)}`} value={gName(g)} max={SECTION_NAME.max} label={`New name for the ${gName(g)} section`} check={checkSection(g)} onSave={(v) => saveGroupName(g, v)} onCancel={() => setRenaming(null)} />
            )}
            <ol className="mm-list" data-mm-group={g}>
              {list.length === 0 && <li className="mm-empty xs muted">Nothing here. Move an item here, or leave it empty: an empty section is hidden in the menu.</li>}
              {list.map((k, i) => {
                const Ic = iconOf(k);
                const fixed = k === 'home';
                const custom = itemOf(menu, k);
                const renamed = !custom && menu.names?.[k];
                const first = i === 0 || (i === 1 && list[0] === 'home');
                const open = moving === k;
                const kOff = admin && (gOff || menu.hidden.includes(k)) && !KEEP.includes(k);
                return (
                  <li key={k} className="mm-row" data-mm-key={k} data-dragging={dragging === k || undefined} data-off={kOff || undefined} data-testid={`mm-${k}`}>
                    <div className="mm-line">
                      {fixed ? <span className="mm-grip" aria-hidden="true" /> : (
                        <span className="mm-grip" aria-hidden="true" title="Drag to move" data-testid={`mm-grip-${k}`} onPointerDown={(e) => onDown(e, k)} onPointerMove={onMove} onPointerUp={end} onPointerCancel={end} onContextMenu={(e) => e.preventDefault()}><Grip /></span>
                      )}
                      <span className="mm-label">
                        {Ic && <Ic size={18} style={{ flex: 'none' }} />}<span>{label(k)}</span>
                        {custom?.external && <IcExternal size={14} className="mm-ext" label="Opens another website" />}
                        {admin && renamed && <span className="xs muted mm-note mm-was" data-testid={`mm-was-${k}`}>(was {original(k)})</span>}
                        {admin && menu.newUntil?.[k] && <span className="badge b-accent mm-note">New until {menu.newUntil[k]}</span>}
                        {fixed && <span className="xs muted mm-note">Always first</span>}
                      </span>
                      <span className="entry-tools mm-tools" role="group" aria-label={`${label(k)} controls`}>
                        {admin && <button type="button" className="btn btn-icon entry-btn" aria-label={`Rename ${label(k)}`} aria-expanded={editing === k} onClick={() => { setEditing(editing === k ? null : k); setRenaming(editing === k ? null : k); }} data-testid={`mm-rename-${k}`}><IcEdit size={16} /></button>}
                        {!fixed && <>
                          <button type="button" id={`mm-${k}-up`} className="btn btn-icon entry-btn" aria-label={`Move ${label(k)} up`} disabled={first} onClick={() => move(k, -1)}><Icon name="up" size={16} /></button>
                          <button type="button" id={`mm-${k}-down`} className="btn btn-icon entry-btn" aria-label={`Move ${label(k)} down`} disabled={i === list.length - 1} onClick={() => move(k, 1)}><Icon name="down" size={16} /></button>
                          <button type="button" id={`mm-${k}-to`} className="btn btn-outline mm-to" aria-expanded={open} aria-controls={`mm-${k}-to-list`} aria-label={`Move ${label(k)} to another section`} onClick={() => setMoving(open ? null : k)} data-testid={`mm-to-${k}`}>{t.moveTo}</button>
                        </>}
                        {phone && (
                          <button type="button" role="switch" aria-checked={menu.tabs.includes(k)} aria-label={`Show ${label(k)} in the bottom bar`} className="btn btn-outline entry-switch" disabled={fixed} onClick={() => tab(k, !menu.tabs.includes(k))} data-testid={`mm-tab-${k}`}>
                            <span aria-hidden="true" className="entry-track"><span className="entry-knob" /></span>
                            <span aria-hidden="true" className="entry-switch-text">Bar</span>
                          </button>
                        )}
                        {admin ? (
                          <button type="button" role="switch" aria-checked={!kOff} aria-label={`${label(k)} on`} className="btn btn-outline entry-switch" disabled={KEEP.includes(k) || gOff} title={KEEP.includes(k) ? 'Always on' : gOff ? 'Its section is Off' : undefined} onClick={() => switchItem(k, kOff)} data-testid={`mm-off-${k}`}>
                            <span aria-hidden="true" className="entry-track"><span className="entry-knob" /></span>
                            <span aria-hidden="true" className="entry-switch-text">{kOff ? 'Off' : 'On'}</span>
                          </button>
                        ) : !KEEP.includes(k) && <button type="button" className="btn btn-icon entry-btn" aria-label={`Hide ${label(k)}`} onClick={() => hide(k, true)} data-testid={`mm-hide-${k}`}><IcEyeOff size={16} /></button>}
                      </span>
                    </div>
                    {admin && editing === k && (
                      <div className="mm-edit stack g8" role="group" aria-label={`${label(k)} details`} data-testid={`mm-edit-${k}`}>
                        {!custom && <span className="xs muted" data-testid={`mm-original-${k}`}>nm7’s name: {original(k)}</span>}
                        {renaming === k ? (
                          <NameEdit id={`mm-name-${k}`} value={label(k)} max={ITEM_NAME.max} label={`New name for ${label(k)}`} check={(v) => nameIssue(v, ITEM_NAME)} onSave={(v) => saveItemName(k, v)} onCancel={() => setRenaming(null)} />
                        ) : (
                          <div><button type="button" className="btn btn-outline mm-to" onClick={() => setRenaming(k)} data-testid={`mm-name-open-${k}`}><IcEdit size={16} />Change name</button></div>
                        )}
                        {renamed && <div><button type="button" className="btn btn-ghost mm-to" onClick={() => resetItemName(k)} data-testid={`mm-reset-${k}`}>Reset name</button></div>}
                        {!custom && (
                          <label className="mm-check row g8">
                            <input type="checkbox" checked={!!renamed && (menu.heading || []).includes(k)} disabled={!renamed} onChange={(e) => change(setHeading(menu, k, e.target.checked), e.target.checked ? `${label(k)} is the page heading too` : `The page keeps its own heading`)} data-testid={`mm-heading-${k}`} />
                            <span className="small">Also use as the page heading{!renamed && <span className="xs muted"> (rename it first)</span>}</span>
                          </label>
                        )}
                        <label className="row g8 mm-check"><span className="small">“New” tag until</span>
                          <input type="date" className="input mm-input mm-date" value={menu.newUntil?.[k] || ''} onChange={(e) => change(setNewUntil(menu, k, e.target.value), e.target.value ? `${label(k)} shows a New tag until ${e.target.value}` : `${label(k)} has no New tag`)} data-testid={`mm-new-${k}`} />
                          {menu.newUntil?.[k] && <button type="button" className="btn btn-ghost mm-to" onClick={() => change(setNewUntil(menu, k, ''), `${label(k)} has no New tag`)}>No tag</button>}
                        </label>
                        {custom && <>
                          <IconPick id={`mm-${k}`} value={custom.icon} icons={icons} onChange={(icon) => change(updateItem(menu, k, { icon }), `${label(k)} has a new icon`)} />
                          <WhereFields id={`mm-${k}`} to={custom.to} external={custom.external} onChange={(patch) => change(updateItem(menu, k, patch), `${label(k)} opens somewhere else now`)} />
                          {targetIssue(custom.to, custom.external) && <span className="xs mm-err" role="alert">{targetIssue(custom.to, custom.external)}</span>}
                          <div><button type="button" className="btn btn-outline mm-to" onClick={() => dropItem(k)} data-testid={`mm-remove-${k}`}><IcTrash size={16} />Remove item</button></div>
                        </>}
                        <div><button type="button" className="btn btn-ghost mm-to" onClick={() => { setEditing(null); setRenaming(null); }}>Close</button></div>
                      </div>
                    )}
                    {open && (
                      <div className="mm-to-list" id={`mm-${k}-to-list`} role="group" aria-label={`Move ${label(k)} to`} data-testid={`mm-to-list-${k}`}
                        onKeyDown={(e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setMoving(null); focusLater(`mm-${k}-to`); } }}>
                        <span className="xs muted">Move to the end of:</span>
                        {names.map((n) => (
                          <button key={n} type="button" className="btn btn-outline mm-to-btn" disabled={n === g} aria-current={n === g || undefined} onClick={() => sendTo(k, n)} data-testid={`mm-to-${k}-${domId(n)}`}>{gName(n)}{n === g ? ' (here now)' : ''}</button>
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
      {!admin && menu.hidden.length > 0 && (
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
      {admin && (
        <section className="mm-group stack g8" aria-label="Add" data-testid="mm-add">
          <strong className="small">Add a section or an item</strong>
          <div className="row g8 mm-add-row">
            <input className="input mm-input" value={sectionName} placeholder="New section name" aria-label="New section name" maxLength={SECTION_NAME.max + 10} onChange={(e) => { setSectionName(e.target.value); setSectionErr(''); }} data-testid="mm-section-name" />
            <button type="button" className="btn btn-outline mm-to" onClick={newSection} disabled={(menu.sections || []).length >= MAX_SECTIONS} data-testid="mm-add-section"><IcPlus size={16} />Add section</button>
            {sectionErr && <span className="xs mm-err" role="alert" data-testid="mm-section-err">{sectionErr}</span>}
          </div>
          {!adding ? (
            <div><button type="button" className="btn btn-outline mm-to" onClick={startAdd} disabled={(menu.items || []).length >= MAX_ITEMS} data-testid="mm-add-item"><IcPlus size={16} />Add item</button></div>
          ) : (
            <div className="mm-edit stack g8" role="group" aria-label="New item" data-testid="mm-new-item">
              <label className="stack g4"><span className="xs muted">Name ({ITEM_NAME.min} to {ITEM_NAME.max} characters, plain text)</span>
                <input className="input mm-input" value={draft.name} maxLength={ITEM_NAME.max + 10} onChange={(e) => { setDraft({ ...draft, name: e.target.value }); setDraftErr(''); }} data-testid="ai-name" />
              </label>
              <IconPick id="ai" value={draft.icon} icons={icons} onChange={(icon) => setDraft({ ...draft, icon })} />
              <label className="stack g4"><span className="xs muted">Section</span>
                <select className="input mm-input" value={draft.section} onChange={(e) => setDraft({ ...draft, section: e.target.value })} data-testid="ai-section">
                  {menu.groups.map(([g]) => <option key={g} value={g}>{gName(g)}</option>)}
                </select>
              </label>
              <WhereFields id="ai" to={draft.to} external={draft.external} onChange={(patch) => { setDraft({ ...draft, ...patch }); setDraftErr(''); }} />
              {draftErr && <span className="xs mm-err" role="alert" data-testid="ai-err">{draftErr}</span>}
              <div className="row g8">
                <button type="button" className="btn btn-signal mm-to" onClick={saveDraft} data-testid="ai-add">Add item</button>
                <button type="button" className="btn btn-ghost mm-to" onClick={() => { setAdding(false); setDraft(null); }}>Cancel</button>
              </div>
            </div>
          )}
          <p className="xs muted" style={{ margin: 0 }}>nm7’s own items can only be switched Off. Items and sections you add can be removed (a section once it is empty).</p>
        </section>
      )}
      {issues.length > 0 && (
        <div className="mm-ask stack g4" role="alert" data-testid="menu-issues">
          <strong className="small">Fix these before saving:</strong>
          <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>{issues.map((t2) => <li key={t2}>{t2}</li>)}</ul>
        </div>
      )}
      {asking && (
        <div className="mm-ask row g8" role="group" aria-label="Reset the menu" data-testid="menu-reset-ask">
          <span className="small">{t.resetAsk}</span>
          <button type="button" className="btn btn-signal" onClick={reset} data-testid="menu-reset-yes">{t.resetYes}</button>
          <button type="button" className="btn btn-outline" onClick={() => setAsking(false)}>No</button>
        </div>
      )}
      <div className="row g8 mm-actions">
        <button type="button" className="btn btn-signal" onClick={() => onDone(h.now)} disabled={busy || issues.length > 0} data-testid="menu-done">{busy && <Spinner />}{t.done}</button>
        <button type="button" className="btn btn-outline" onClick={undo} disabled={busy || !canUndo} data-testid="menu-undo"><IcUndo size={16} />{t.undo}</button>
        <button type="button" className="btn btn-ghost" onClick={() => setAsking(true)} disabled={busy || asking} data-testid="menu-reset">{t.reset}</button>
        <button type="button" className="btn btn-outline" onClick={onCancel} disabled={busy} data-testid="menu-cancel">{t.cancel}</button>
      </div>
    </div>
  );
}
