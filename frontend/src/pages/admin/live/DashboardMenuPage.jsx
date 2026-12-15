// Admin -> Setup -> Dashboard menu: the site's default menu for the /me dashboard, per role (Job seekers / Students),
// made with the same editor people use (pages/me/MenuEditor.jsx, in admin mode), with a live preview for computer and
// phone and "Preview as student". Admin can rename sections and items, add sections and items (shortcuts to nm7 pages
// from an allow-list, or https outside links with their tick), give an item a "New" tag with an end date, and copy the
// other role's menu. Which menu a person sees: their own saved menu (its order and hiding) with Admin's names, sections
// and items > this default > Nm7's built-in order (lib/meMenu.js mergeMenu). "Apply to everyone" clears every saved
// menu of the role (inline "Are you sure?"). Owner only: every save, "Undo last save" (7 days) and "Apply to everyone"
// asks for the Owner's two-step code; the server checks it and logs every rename, add, remove and "Move to section"
// with old -> new (/api/admin/me-menu). PR J: "Move to section" moves any item, nm7's own too, e.g. between Manual
// apply and Jobs automation (lib/meMenu.js moveTo). PR MS: On/Off switches for every section (Overview always on) and
// item, and "Starts open / Starts closed" per section; Off is left out for everyone, also people with a menu of their
// own, and the preview shows the menu as people see it (lib/meMenu.js applyOff). Menu content only: no personal data.
// The admin console's own menu is not part of this.
import { useEffect, useState } from 'react';
import { Dialog, useToast } from '../../../components/ui';
import { IcChevronDown, IcExternal, IcLock, IcMenu, IcMobile, IcMonitor, IcUndo } from '../../../components/icons';
import MenuEditor from '../../me/MenuEditor';
import { ME_NAV, meGroups } from '../../me/MeLayout';
import { MENU_ICON, navEntry } from '../../me/menuNav';
import { FIRST_GROUP, adminMenu, applyOff, groupLabel, isNew, isOpen, localToday, sameAdminMenu, toAdminSaved, undoOpen, visibleGroups } from '../../../lib/meMenu';
import { phoneTabs } from '../../../lib/meTabs';
import { useSiteFlags } from '../../../lib/siteFlags';
import { Hero } from './SetupKit';
import { Loading, http, useAction, useApi } from './common';

export const ROLE_LABEL = { seeker: 'Job seekers', student: 'Students' };
const PEOPLE = { seeker: 'job seekers', student: 'students' };
const ONE = { seeker: 'job seeker', student: 'student' };
const OTHER = { seeker: 'student', student: 'seeker' };

export const ADMIN_COPY = {
  heading: 'Editing the default menu',
  line: 'Switch sections and items On or Off, choose whether a section starts open or closed, drag an item or use “Move to section” to put it in another section (nm7’s items too), and use the pencil to rename. Press Save to make it the default.',
  moveTo: 'Move to section',
  done: 'Save',
  reset: 'Reset to Nm7 original',
  resetAsk: 'Are you sure? This puts back Nm7’s original menu (names, sections and items too). Press Save to keep it.',
  resetYes: 'Yes, reset',
  cancel: 'Discard changes',
};

/** What people will see on their first visit: the side menu on a computer, and the bottom bar with the More sheet on a
 * phone. Off sections and items are left out; a section that starts closed shows its arrow turned and no items. Names
 * are rendered as text; an outside link shows the small external-link icon; "New" shows until its end date. */
export function MenuPreview({ menu: edited, today = localToday(), person = false }) {
  const menu = applyOff(edited);
  const groups = visibleGroups(menu);
  const sheet = groups.map(([g, keys]) => [g, keys.filter((k) => !menu.tabs.includes(k))]).filter(([, keys]) => keys.length);
  const head = (g) => {
    const open = isOpen(null, menu, g);
    return (
      <span className="dm-group-h xs" data-closed={!open || undefined}>
        {groupLabel(menu, g)}
        {g !== FIRST_GROUP && <IcChevronDown size={14} className="dm-arrow" />}
        {!open && <span className="dm-closed"> (starts closed)</span>}
      </span>
    );
  };
  const items = (g, keys, size, cls) => (isOpen(null, menu, g) ? <ul className="dm-list">{keys.map((k) => item(k, size, cls))}</ul> : null);
  const item = (k, size, cls) => {
    const e = navEntry(menu, ME_NAV, k);
    if (!e) return null;
    const { Icon } = e;
    return (
      <li key={k} className={`dm-item ${cls}`} data-testid={`dm-item-${k}`}>
        {size && <Icon size={size} />}<span>{e.label}</span>
        {isNew(menu, k, today) && <span className="badge b-accent dm-new">New</span>}
        {e.external && <IcExternal size={14} label="Opens another website" />}
      </li>
    );
  };
  return (
    <div className="dm-preview" data-testid={person ? 'dm-person' : 'dm-preview'}>
      <section className="dm-pane" aria-label="Computer preview" data-testid={person ? 'dm-person-computer' : 'dm-preview-computer'}>
        <h3 className="dm-pane-h small"><IcMonitor size={16} />Computer</h3>
        <div className="dm-side">
          {groups.map(([g, keys]) => (
            <div key={g} className="dm-group" data-testid={person ? undefined : `dm-group-${g}`}>
              {head(g)}
              {items(g, keys, 16, 'small')}
            </div>
          ))}
        </div>
      </section>
      <section className="dm-pane" aria-label="Phone preview" data-testid={person ? 'dm-person-phone' : 'dm-preview-phone'}>
        <h3 className="dm-pane-h small"><IcMobile size={16} />Phone</h3>
        <div className="dm-phone">
          <div className="dm-sheet">
            <span className="xs muted">More sheet</span>
            {sheet.map(([g, keys]) => (
              <div key={g} className="dm-group">
                {head(g)}
                {items(g, keys, 0, 'xs')}
              </div>
            ))}
          </div>
          <ul className="dm-tabs" aria-label="Bottom bar" data-testid={person ? 'dm-person-tabs' : 'dm-preview-tabs'}>
            {menu.tabs.map((k) => { const e = navEntry(menu, ME_NAV, k); if (!e) return null; const { Icon } = e; return <li key={k}><Icon size={18} /><span>{e.tab}</span></li>; })}
            <li><IcMenu size={18} /><span>More</span></li>
          </ul>
        </div>
      </section>
    </div>
  );
}

/** The Owner's two-step code (6 digits from the authenticator app), asked for each save. */
function CodeAsk({ text, yes, busy, onYes, onNo }) {
  const [code, setCode] = useState('');
  const ok = /^\d{6}$/.test(code);
  return (
    <div className="mm-ask stack g8" role="group" aria-label="Two-step code" data-testid="dm-code-ask">
      <span className="small">{text}</span>
      <label className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <IcLock size={16} /><span className="small">Your two-step code</span>
        <input className="input" style={{ maxWidth: 140, minHeight: 44 }} inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
          onKeyDown={(e) => { if (e.key === 'Enter' && ok) onYes(code); }} data-testid="dm-code" />
      </label>
      <div className="row g8">
        <button type="button" className="btn btn-signal" disabled={busy || !ok} onClick={() => onYes(code)} data-testid="dm-code-yes">{yes}</button>
        <button type="button" className="btn btn-outline" disabled={busy} onClick={onNo} data-testid="dm-code-no">Cancel</button>
      </div>
    </div>
  );
}

/** The page body once the defaults are loaded (exported for the render test). */
export function DashboardMenuEditor({ data: loaded, autoOn = false, now }) {
  const toast = useToast();
  const [busy, run] = useAction(toast || (() => {}));
  const [data, setData] = useState(loaded); // each change answers with the fresh defaults, counts and undo
  const [role, setRole] = useState('seeker');
  const [askRole, setAskRole] = useState(null); // switching with unsaved changes: inline "Are you sure?"
  const [askAll, setAskAll] = useState(false); // "Apply to everyone": inline "Are you sure?" with the code
  const [pending, setPending] = useState(null); // { kind: 'save' | 'undo', menu? } waiting for the two-step code
  const [seed, setSeed] = useState(null); // "Copy from ...": the editor starts from the other role's menu
  const [asPerson, setAsPerson] = useState(false); // "Preview as student"
  const [version, setVersion] = useState(0); // remounts the editor (after Save, Discard, Copy or a role switch)
  const opts = { defaultTabs: phoneTabs(autoOn), noTab: autoOn ? [] : ['auto'] };
  const today = data.today || localToday();
  const defaults = meGroups(role === 'student');
  const original = adminMenu(defaults, null, opts);
  const current = adminMenu(defaults, data.default?.[role], opts);
  const [preview, setPreview] = useState(current);
  // the site flags load after the page: Auto Apply's switch changes the default bottom bar, so start again from it
  useEffect(() => { setPreview(current); setSeed(null); setVersion((v) => v + 1); }, [autoOn]); // eslint-disable-line react-hooks/exhaustive-deps
  const dirty = !sameAdminMenu(preview, current);
  const custom = data.customised?.[role] || 0;
  const undo = data.undo?.[role];
  const canUndo = !!undo?.at && undoOpen(undo.at, now || new Date());
  const other = OTHER[role];

  const restart = (menu) => { setPreview(menu); setSeed(null); setPending(null); setVersion((v) => v + 1); };
  const switchTo = (r) => { setAskRole(null); setAskAll(false); setRole(r); restart(adminMenu(meGroups(r === 'student'), data.default?.[r], opts)); };
  const pick = (r) => { if (r === role) return; if (dirty) setAskRole(r); else switchTo(r); };
  const save = (menu) => { setAskAll(false); setPending({ kind: 'save', menu }); };
  const confirmSave = (code) => run(async () => {
    const { menu } = pending;
    const saved = sameAdminMenu(menu, original) ? null : toAdminSaved(menu);
    setData(await http('/api/admin/me-menu', { method: 'PUT', body: { role, saved, code } }));
    restart(menu);
  }, `Default menu for ${PEOPLE[role]} saved`);
  const confirmUndo = (code) => run(async () => {
    const d = await http('/api/admin/me-menu/undo', { method: 'POST', body: { role, code } });
    setData(d);
    restart(adminMenu(defaults, d.default?.[role], opts));
  }, `The last save of the ${PEOPLE[role]} menu was undone`);
  const discard = () => restart(current);
  const copy = () => {
    const from = adminMenu(meGroups(other === 'student'), data.default?.[other], opts);
    const next = adminMenu(defaults, toAdminSaved(from), opts);
    setSeed(next); setPreview(next); setPending(null); setVersion((v) => v + 1);
    toast?.(`Copied from ${ROLE_LABEL[other]}. Press Save to keep it.`);
  };
  const applyAll = (code) => run(async () => {
    setData(await http('/api/admin/me-menu/apply-all', { method: 'POST', body: { role, confirm: true, code } }));
    setAskAll(false);
  }, `Everyone in ${ROLE_LABEL[role]} now gets the default menu`);

  return (
    <div className="stack g16 dm">
      <section className="card stack g12" aria-labelledby="dm-role-h">
        <h2 id="dm-role-h" className="h3" style={{ margin: 0 }}>Menu for</h2>
        <div className="dm-roles" role="radiogroup" aria-label="Menu for" data-testid="dm-roles">
          {Object.entries(ROLE_LABEL).map(([r, l]) => (
            <button key={r} type="button" role="radio" aria-checked={role === r} className={`btn ${role === r ? 'btn-ink' : 'btn-outline'}`} onClick={() => pick(r)} data-testid={`dm-role-${r}`}>{l}</button>
          ))}
        </div>
        {askRole && (
          <div className="mm-ask row g8" role="group" aria-label="Unsaved changes" data-testid="dm-role-ask">
            <span className="small">Are you sure? Your changes to the {PEOPLE[role]} menu are not saved yet.</span>
            <button type="button" className="btn btn-signal" onClick={() => switchTo(askRole)}>Switch without saving</button>
            <button type="button" className="btn btn-outline" onClick={() => setAskRole(null)}>Stay</button>
          </div>
        )}
        <p className="small muted" style={{ margin: 0 }} data-testid="dm-status">
          {data.default?.[role] ? `${ROLE_LABEL[role]} get your saved default menu.` : `${ROLE_LABEL[role]} get Nm7’s original menu (no default saved yet).`}
          {' '}Which menu people see: their own saved menu, else this default, else Nm7’s original. People with their own menu keep its order and what they hid, and get your names, new sections and new items (a new item goes to its section). What you switch Off is left out for everyone, also people with their own menu; its page still opens from a direct link.
        </p>
        <div className="row g8" style={{ flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-outline" disabled={busy || !data.default?.[other]} onClick={copy} data-testid="dm-copy">Copy from {ROLE_LABEL[other]}</button>
          <button type="button" className="btn btn-outline" onClick={() => setAsPerson(true)} data-testid="dm-preview-as">Preview as {ONE[role]}</button>
          {canUndo && <button type="button" className="btn btn-outline" disabled={busy || !!pending} onClick={() => { setAskAll(false); setPending({ kind: 'undo' }); }} data-testid="dm-undo"><IcUndo size={16} />Undo last save</button>}
        </div>
        {canUndo && <p className="xs muted" style={{ margin: 0 }} data-testid="dm-undo-note">Undo last save puts back the menu from before your last save. It is open for 7 days after a save.</p>}
        {!data.default?.[other] && <p className="xs muted" style={{ margin: 0 }}>{ROLE_LABEL[other]} have no saved default yet, so there is nothing to copy.</p>}
      </section>
      {pending && (
        <CodeAsk
          text={pending.kind === 'save' ? `Save the default menu for ${PEOPLE[role]}? Enter your two-step code to confirm.` : `Undo your last save of the ${PEOPLE[role]} menu? Enter your two-step code to confirm.`}
          yes={pending.kind === 'save' ? 'Save menu' : 'Undo last save'} busy={busy}
          onYes={pending.kind === 'save' ? confirmSave : confirmUndo} onNo={() => setPending(null)}
        />
      )}
      <div className="dm-cols">
        <section className="card stack g12" aria-label="Default menu editor">
          <MenuEditor key={`${role}-${version}`} initial={seed || current} resetTo={original} nav={ME_NAV} phone admin icons={MENU_ICON} busy={busy || !!pending} onDone={save} onCancel={discard} onChange={setPreview} copy={ADMIN_COPY} />
          {dirty && <p className="xs muted" style={{ margin: 0 }} data-testid="dm-dirty">Not saved yet: the preview shows your changes.</p>}
        </section>
        <section className="card stack g12" aria-labelledby="dm-prev-h">
          <h2 id="dm-prev-h" className="h3" style={{ margin: 0 }}>Live preview</h2>
          <MenuPreview menu={preview} today={today} />
        </section>
      </div>
      <section className="card stack g12" aria-labelledby="dm-all-h" data-testid="dm-apply">
        <h2 id="dm-all-h" className="h3" style={{ margin: 0 }}>Apply to everyone (optional)</h2>
        <p className="small" style={{ margin: 0 }} data-testid="dm-custom">{custom === 1 ? `1 of your ${PEOPLE[role]} has` : `${custom} of your ${PEOPLE[role]} have`} their own menu. They keep its order and what they hid unless you apply the default to everyone.</p>
        {dirty && <p className="xs muted" style={{ margin: 0 }}>Save your changes first: this applies the saved default.</p>}
        {!askAll ? (
          <div><button type="button" className="btn btn-outline" disabled={busy || dirty || custom === 0} onClick={() => { setPending(null); setAskAll(true); }} data-testid="dm-apply-all">Apply to everyone</button></div>
        ) : (
          <div data-testid="dm-apply-ask">
            <CodeAsk text={`Are you sure? This clears the saved menus of ${custom} ${PEOPLE[role]}, so they get the default menu. It can’t be undone.`} yes="Yes, apply to everyone" busy={busy} onYes={applyAll} onNo={() => setAskAll(false)} />
          </div>
        )}
      </section>
      {asPerson && (
        <Dialog title={`Preview as ${ONE[role]}`} showTitle onClose={() => setAsPerson(false)} panelStyle={{ maxWidth: 760 }}>
          <p className="small muted" style={{ marginTop: 0 }}>What a {ONE[role]} without a menu of their own sees on a first visit with your changes (saved or not). Empty sections and everything that is Off are left out.</p>
          <MenuPreview menu={preview} today={today} person />
        </Dialog>
      )}
    </div>
  );
}

export function LiveDashboardMenu() {
  const st = useApi('/api/admin/me-menu');
  const autoOn = useSiteFlags().autoApply;
  return (
    <div className="stack g16">
      <Hero icon={<IcMenu size={22} />} title="Dashboard menu" sub="The default menu of the job seeker and student dashboards: names, sections and items, their order, what is on or off, which sections start open and the phone’s bottom bar. Owner only." />
      <Loading st={st}>{(d) => <DashboardMenuEditor data={d} autoOn={!!autoOn} />}</Loading>
    </div>
  );
}
