// @vitest-environment happy-dom
// Edit menu 2.0: the panel's words, Undo one step at a time, "Move to", Hide / Show, the inline "Are you sure?" for
// Reset, nothing saved until Done, and Cancel throwing all changes away.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import MenuEditor from './MenuEditor';
import { ME_NAV, meGroups } from './MeLayout';
import { resolveMenu } from '../../lib/meMenu';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const DEF = meGroups(false);
const start = () => resolveMenu(DEF, null, { defaultTabs: ['home', 'orders', 'resumes', 'jobs'] });
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = (el) => act(() => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); });
const keysIn = (g) => [...host.querySelectorAll(`[data-mm-group="${g}"] [data-mm-key]`)].map((r) => r.dataset.mmKey);
function mount(props = {}) {
  const p = { initial: start(), resetTo: start(), nav: ME_NAV, onDone: vi.fn(), onCancel: vi.fn(), ...props };
  act(() => root.render(createElement(MenuEditor, p)));
  return p;
}

describe('Edit menu 2.0', () => {
  it('shows the panel words and the four buttons, with no native dialog', () => {
    mount();
    expect(host.querySelector('h2').textContent).toBe('Editing menu');
    expect(host.textContent).toContain('Drag an item or use “Move to” to change its section. Press Done to save.');
    expect([...host.querySelectorAll('.mm-actions button')].map((b) => b.textContent)).toEqual(['Done', 'Undo', 'Reset to default', 'Cancel']);
    expect($('menu-undo').disabled).toBe(true);
    expect(host.querySelector('dialog')).toBeNull();
    // Home: always first, no move or hide buttons; Profile & settings can't be hidden
    expect($('mm-to-home')).toBeNull();
    expect($('mm-hide-home')).toBeNull();
    expect($('mm-hide-settings')).toBeNull();
    expect($('mm-to-settings')).not.toBeNull();
    // only the grip drags (the row itself has no pointer handlers)
    expect($('mm-grip-practice')).not.toBeNull();
  });

  it('"Move to" lists the sections and moves the item to the end of one, with a message and an Undo link', () => {
    const p = mount();
    click($('mm-to-practice'));
    const list = $('mm-to-list-practice');
    expect([...list.querySelectorAll('button')].map((b) => b.textContent)).toEqual(['Overview', 'Jobs', 'Resume tools', 'Learning (here now)', 'More', 'Close']);
    click($('mm-to-practice-Resume-tools'));
    expect(keysIn('Resume tools').at(-1)).toBe('practice');
    expect(keysIn('Learning')).not.toContain('practice');
    const say = $('menu-say');
    expect(say.getAttribute('aria-live')).toBe('polite');
    expect(say.textContent).toBe('Practice moved to Resume tools·Undo');
    expect(p.onDone).not.toHaveBeenCalled(); // nothing is saved until Done
    click($('menu-say-undo'));
    expect(keysIn('Learning')).toContain('practice');
    expect(keysIn('Resume tools')).not.toContain('practice');
  });

  it('Undo steps back one change at a time, and Done saves the result', () => {
    const p = mount();
    click($('mm-to-auto'));
    click($('mm-to-auto-More'));
    click($('mm-hide-covers'));
    click(host.querySelector('#mm-hire-up'));
    expect($('mm-hidden-covers')).not.toBeNull();
    click($('menu-undo')); // the up arrow
    expect($('mm-hidden-covers')).not.toBeNull();
    click($('menu-undo')); // the hide
    expect($('mm-hidden-covers')).toBeNull();
    expect(keysIn('More')).toContain('auto');
    click($('menu-done'));
    expect(p.onDone).toHaveBeenCalledTimes(1);
    const saved = p.onDone.mock.calls[0][0];
    expect(saved.groups.find(([g]) => g === 'More')[1].at(-1)).toBe('auto');
    expect(saved.hidden).toEqual([]);
    click($('menu-undo'));
    expect(keysIn('More')).not.toContain('auto');
    expect($('menu-undo').disabled).toBe(true);
  });

  it('hidden items go to Hidden and can be shown again', () => {
    mount();
    click($('mm-hide-covers'));
    expect($('mm-hidden-covers')).not.toBeNull();
    expect(keysIn('More')).not.toContain('covers');
    click($('mm-show-covers'));
    expect($('mm-hidden')).toBeNull();
    expect(keysIn('More')).toContain('covers');
  });

  it('Reset to default asks "Are you sure?" inline first; Cancel throws all changes away', () => {
    const changed = resolveMenu(DEF, { hidden: ['covers'] });
    const p = mount({ initial: changed });
    click($('menu-reset'));
    expect($('menu-reset-ask').textContent).toContain('Are you sure?');
    expect($('mm-hidden-covers')).not.toBeNull(); // not yet
    click($('menu-reset-yes'));
    expect($('menu-reset-ask')).toBeNull();
    expect($('mm-hidden-covers')).toBeNull();
    click($('menu-undo')); // a reset can be undone too
    expect($('mm-hidden-covers')).not.toBeNull();
    click($('menu-cancel'));
    expect(p.onCancel).toHaveBeenCalledTimes(1);
    expect(p.onDone).not.toHaveBeenCalled();
  });

  it('an emptied section says it is hidden in the menu', () => {
    mount();
    for (const k of ['resumes', 'templates', 'profile', 'ats']) { click($(`mm-to-${k}`)); click($(`mm-to-${k}-Jobs`)); }
    expect(keysIn('Resume tools')).toEqual([]);
    expect($('mm-group-Resume-tools').textContent).toContain('empty, hidden in the menu');
  });
});
