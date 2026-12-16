// @vitest-environment happy-dom
// Edit menu 2.0: the panel's words, Undo one step at a time, "Move to", Hide / Show, the inline "Are you sure?" for
// Reset, nothing saved until Done, and Cancel throwing all changes away.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import MenuEditor from './MenuEditor';
import { ME_NAV, meGroups } from './MeLayout';
import { mergeMenu, resolveMenu } from '../../lib/meMenu';
import { MENU_ICON } from './menuNav';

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
    expect([...list.querySelectorAll('button')].map((b) => b.textContent)).toEqual(['Overview', 'Jobs', 'Jobs automation', 'Resume tools', 'Learning (here now)', 'More', 'Close']);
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
    expect(keysIn('Resume tools')).not.toContain('covers');
    click($('mm-show-covers'));
    expect($('mm-hidden')).toBeNull();
    expect(keysIn('Resume tools')).toContain('covers');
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
    for (const k of ['templates', 'resumes', 'ats', 'covers', 'share']) { click($(`mm-to-${k}`)); click($(`mm-to-${k}-Manual-apply`)); }
    expect(keysIn('Resume tools')).toEqual([]);
    expect($('mm-group-Resume-tools').textContent).toContain('empty, hidden in the menu');
  });
});

describe('Admin mode: names, sections and items', () => {
  const type = (el, v) => act(() => {
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, v);
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  });
  let n = 0;
  const makeId = (kind) => `${kind}_test${++n}`;
  const adminMount = (props = {}) => mount({ admin: true, icons: MENU_ICON, makeId, initial: mergeMenu(DEF, null, null, { defaultTabs: ['home', 'orders', 'resumes', 'jobs'] }), ...props });
  beforeEach(() => { n = 0; });

  it('people’s own editor has no pencil, Add section or Add item', () => {
    mount();
    expect($('mm-rename-practice')).toBeNull();
    expect($('mm-add')).toBeNull();
  });

  it('the pencil renames an item; the old name shows in grey as “(was X)”; Reset name goes back', () => {
    const p = adminMount();
    click($('mm-rename-practice'));
    expect($('mm-original-practice').textContent).toBe('nm7’s name: Practice');
    type($('mm-name-practice'), 'Practice zone');
    click($('mm-name-practice-save'));
    expect($('mm-practice').textContent).toContain('Practice zone');
    expect($('mm-was-practice').textContent).toBe('(was Practice)');
    click($('mm-reset-practice'));
    expect($('mm-was-practice')).toBeNull();
    expect($('mm-practice').textContent).toContain('Practice');
    click($('menu-undo')); // a reset can be undone
    expect($('mm-was-practice')).not.toBeNull();
    click($('menu-done'));
    expect(p.onDone.mock.calls[0][0].names).toEqual({ practice: 'Practice zone' });
  });

  it('names are checked: length, < >, links, and section names that are already taken', () => {
    adminMount();
    click($('mm-rename-practice'));
    for (const [v, msg] of [['P', 'at least 2'], ['x'.repeat(29), 'at most 28'], ['<b>Hi</b>', 'no < or >'], ['Go to nm7.si', 'No links'], ['https://x.com', 'No links']]) {
      type($('mm-name-practice'), v);
      click($('mm-name-practice-save'));
      expect($('mm-name-practice-err').textContent).toContain(msg);
    }
    click($('mg-rename-Manual-apply'));
    type($('mg-name-Manual-apply'), 'resume TOOLS');
    click($('mg-name-Manual-apply-save'));
    expect($('mg-name-Manual-apply-err').textContent).toContain('Another section is already called');
    type($('mg-name-Manual-apply'), 'x'.repeat(25));
    click($('mg-name-Manual-apply-save'));
    expect($('mg-name-Manual-apply-err').textContent).toContain('at most 24');
    type($('mg-name-Manual-apply'), 'Work');
    click($('mg-name-Manual-apply-save'));
    expect($('mm-group-Manual-apply').textContent).toContain('Work');
    expect($('mg-was-Manual-apply').textContent).toBe(' (was Jobs)'); // PR D1: the section id stays Manual apply
    click($('mg-reset-Manual-apply'));
    expect($('mg-was-Manual-apply')).toBeNull();
  });

  it('Overview and More can be renamed but stay first and last', () => {
    adminMount();
    click($('mg-rename-More'));
    type($('mg-name-More'), 'Everything else');
    click($('mg-name-More-save'));
    const sections = [...host.querySelectorAll('[data-testid^="mm-group-"]')];
    expect(sections.at(-1).textContent).toContain('Everything else');
    expect(sections[0].dataset.testid).toBe('mm-group-Overview');
    expect(host.querySelector('#mg-More-up')).toBeNull(); // no arrows: it stays last
  });

  it('the h1 tick needs a rename first and is saved with it', () => {
    const p = adminMount();
    click($('mm-rename-practice'));
    expect($('mm-heading-practice').disabled).toBe(true);
    type($('mm-name-practice'), 'Practice zone');
    click($('mm-name-practice-save'));
    expect($('mm-heading-practice').disabled).toBe(false);
    click($('mm-heading-practice'));
    expect($('mm-heading-practice').checked).toBe(true);
    click($('menu-done'));
    expect(p.onDone.mock.calls[0][0].heading).toEqual(['practice']);
  });

  it('Add section adds an empty section (hidden in the menu) that can be removed while empty', () => {
    adminMount();
    type($('mm-section-name'), 'learning');
    click($('mm-add-section'));
    expect($('mm-section-err').textContent).toContain('Another section is already called');
    type($('mm-section-name'), 'Tests & more');
    click($('mm-add-section'));
    const g = $('mm-group-s-test1');
    expect(g.textContent).toContain('Tests & more');
    expect(g.textContent).toContain('empty, hidden in the menu');
    const ids = [...host.querySelectorAll('[data-testid^="mm-group-"]')].map((x) => x.dataset.testid);
    expect(ids.at(-2)).toBe('mm-group-s-test1'); // before More
    click($('mg-remove-s-test1'));
    expect($('mm-group-s-test1')).toBeNull();
  });

  it('Add item: an nm7 page from the allow-list, in its section; a custom item can be removed', () => {
    const p = adminMount();
    click($('mm-add-item'));
    type($('ai-name'), 'Mock tests');
    type($('ai-icon'), 'book');
    type($('ai-section'), 'Learning');
    expect([...$('ai-target').options].map((o) => o.value)).toEqual(expect.arrayContaining(['/me/prep#mock-tests', '/me/practice/daily', '/me/find-jobs?experience=fresher']));
    type($('ai-target'), '/me/prep#mock-tests');
    click($('ai-add'));
    expect(keysIn('Learning').at(-1)).toBe('x_test1');
    expect($('mm-x_test1').textContent).toContain('Mock tests');
    click($('menu-done'));
    expect(p.onDone.mock.calls[0][0].items).toEqual([{ key: 'x_test1', name: 'Mock tests', icon: 'book', to: '/me/prep#mock-tests', external: false, section: 'Learning' }]);
    click($('mm-rename-x_test1'));
    click($('mm-remove-x_test1'));
    expect($('mm-x_test1')).toBeNull();
    // nm7's own items have no Remove, only the On/Off switch (PR MS: instead of Hide)
    click($('mm-rename-practice'));
    expect($('mm-remove-practice')).toBeNull();
    expect($('mm-hide-practice')).toBeNull();
    expect($('mm-off-practice').getAttribute('role')).toBe('switch');
  });

  it('an outside link needs the tick and https; it shows the external-link icon', () => {
    adminMount();
    click($('mm-add-item'));
    type($('ai-name'), 'Govt jobs');
    expect($('ai-url')).toBeNull(); // no address box without the tick
    click($('ai-external'));
    for (const bad of ['javascript:alert(1)', 'http://example.org', '//example.org', 'data:text/html,hi', 'https://user@example.org']) {
      type($('ai-url'), bad);
      click($('ai-add'));
      expect($('ai-err').textContent).toContain('https://');
    }
    type($('ai-url'), 'https://example.org/jobs');
    click($('ai-add'));
    const row = $('mm-x_test1');
    expect(row.textContent).toContain('Govt jobs');
    expect(row.querySelector('svg[aria-label="Opens another website"]')).not.toBeNull();
  });

  it('the New tag takes an end date', () => {
    const p = adminMount();
    click($('mm-rename-practice'));
    type($('mm-new-practice'), '2026-12-31');
    expect($('mm-practice').textContent).toContain('New until 2026-12-31');
    click($('menu-done'));
    expect(p.onDone.mock.calls[0][0].newUntil).toEqual({ practice: '2026-12-31' });
  });

  it('Save is blocked while a name breaks the rules (e.g. two sections with one name)', () => {
    const initial = mergeMenu(DEF, null, { groupNames: { 'Manual apply': 'Learning' } }, {});
    adminMount({ initial });
    expect($('menu-issues').textContent).toContain('Two sections are called');
    expect($('menu-done').disabled).toBe(true);
  });
});
