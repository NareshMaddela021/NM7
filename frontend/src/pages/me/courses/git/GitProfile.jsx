// nm7 Courses, Git and GitHub basics (G3, Show your work): the profile page of the practice GitHub, drawn from the
// pretend hub (lib/lessons/git/hub.js), never a real GitHub profile. Name and bio, the profile README (the README.md
// of the repository named like the user), up to 6 pinned repositories with their About line, and the contribution
// graph (a square per day, darker with more commits). With onAct (the practice terminal) the student can edit the
// bio and pin or unpin repositories; without it (a lesson scene) it is read only.
import { useState } from 'react';
import { IcPin, IcUser, IcX } from '../../../../components/icons';
import { PIN_MAX, activeDays, contributions, hubRepo, mdBlocks, pinRepo, profileReadme, setBio, unpinRepo } from '../../../../lib/lessons/git/hub';
import '../../../../styles/gitprofile.css';

const level = (n) => (n <= 0 ? 0 : n === 1 ? 1 : n <= 3 ? 2 : n <= 5 ? 3 : 4);

/** A README's text as simple blocks (headings, list items, lines). */
export function Readme({ text, testid = 'gx-readme' }) {
  const blocks = mdBlocks(text);
  const items = [];
  blocks.forEach((b, k) => {
    if (b.kind === 'li') {
      const last = items[items.length - 1];
      if (last?.list) last.list.push(b.text); else items.push({ list: [b.text], k });
    } else items.push({ ...b, k });
  });
  return (
    <div className="gx-readme" data-testid={testid}>
      {items.map((b) => (b.list ? <ul key={b.k}>{b.list.map((x) => <li key={x}>{x}</li>)}</ul>
        : b.kind === 'h1' ? <strong key={b.k} className="gx-readme-h1">{b.text}</strong>
          : b.kind === 'h2' || b.kind === 'h3' ? <strong key={b.k} className="gx-readme-h2">{b.text}</strong>
            : <p key={b.k}>{b.text}</p>))}
    </div>
  );
}

/** The contribution graph: 12 weeks of days, a column per week. */
export function ContributionGraph({ hub, t }) {
  const days = contributions(hub);
  const weeks = [];
  for (let k = 0; k < days.length; k += 7) weeks.push(days.slice(k, k + 7));
  const n = activeDays(hub);
  return (
    <figure className="gx-contrib" data-testid="gx-contrib">
      <div className="gx-contrib-grid" role="img" aria-label={t('gx.pf.graphLabel', { n })}>
        {weeks.map((w, k) => <span key={k} className="gx-contrib-week">{w.map((d) => <span key={d.day} className="gx-contrib-day" data-level={level(d.n)} title={t('gx.pf.dayTip', { n: d.n, d: d.day })} />)}</span>)}
      </div>
      <figcaption className="xs muted" data-testid="gx-contrib-days">{t('gx.pf.days', { n })}</figcaption>
    </figure>
  );
}

/** The profile page. `onAct(fn, ...args)` applies a hub action and returns its result (absent in a lesson scene). */
export default function GitProfile({ hub, t, onAct = null }) {
  const p = hub?.profile || { name: '', bio: '', pinned: [] };
  const [bio, setBioText] = useState(null);
  const [msg, setMsg] = useState('');
  if (!hub) return null;
  const readme = profileReadme(hub);
  const mine = Object.values(hub.repos).filter((r) => r.owner === hub.user && r.name !== hub.user);
  const act = (fn, ...args) => { const r = onAct(fn, ...args); setMsg(r?.ok ? '' : t(r?.error === 'pin-full' ? 'gx.pf.full' : 'gx.hub.err.other', { n: PIN_MAX })); return r; };
  return (
    <section className="gx-profile" data-testid="gx-profile">
      <header className="gx-pf-head">
        <span className="gx-pf-avatar" aria-hidden="true"><IcUser size={22} /></span>
        <span className="stack g4">
          <strong data-testid="gx-pf-name">{p.name || hub.user}</strong>
          <span className="xs muted">{hub.user}</span>
          {bio === null ? (
            <span className="small" data-testid="gx-pf-bio">{p.bio || <span className="muted">{t('gx.pf.noBio')}</span>}</span>
          ) : (
            <form className="row g8 wrap" onSubmit={(e) => { e.preventDefault(); act(setBio, { bio }); setBioText(null); }}>
              <label className="sr-only" htmlFor="gx-pf-bio-in">{t('gx.pf.bio')}</label>
              <input id="gx-pf-bio-in" className="input" value={bio} maxLength={160} onChange={(e) => setBioText(e.target.value)} data-testid="gx-pf-bio-in" />
              <button type="submit" className="btn btn-ink" data-testid="gx-pf-bio-save">{t('gx.save')}</button>
            </form>
          )}
          {onAct && bio === null && <button type="button" className="btn btn-ghost btn-sm gx-pf-edit" onClick={() => setBioText(p.bio)} data-testid="gx-pf-bio-edit">{t('gx.pf.editBio')}</button>}
        </span>
      </header>
      {readme !== null && <div className="gx-pf-box"><h4 className="gx-cap">{t('gx.pf.readme', { u: hub.user })}</h4><Readme text={readme} testid="gx-pf-readme" /></div>}
      <div className="gx-pf-box">
        <h4 className="gx-cap">{t('gx.pf.pinned', { n: p.pinned.length, max: PIN_MAX })}</h4>
        {p.pinned.length ? (
          <ul className="gx-pf-pins" data-testid="gx-pf-pins">
            {p.pinned.map((name) => {
              const r = hubRepo(hub, hub.user, name);
              return (
                <li key={name} className="gx-pf-pin" data-testid={`gx-pin-${name}`}>
                  <strong className="small">{name}</strong>
                  <span className="xs muted">{r?.about || t('gx.pf.noAbout')}</span>
                  {r?.site && <span className="xs">{t('gx.pf.live')}</span>}
                  {onAct && <button type="button" className="btn btn-ghost btn-sm" onClick={() => act(unpinRepo, name)} aria-label={t('gx.pf.unpinOne', { r: name })} data-testid={`gx-unpin-${name}`}><IcX size={14} /></button>}
                </li>
              );
            })}
          </ul>
        ) : <p className="small muted">{t('gx.pf.noPins')}</p>}
        {onAct && mine.filter((r) => !p.pinned.includes(r.name)).length > 0 && (
          <div className="row g8 wrap">
            {mine.filter((r) => !p.pinned.includes(r.name)).map((r) => (
              <button key={r.name} type="button" className="btn btn-outline btn-sm" onClick={() => act(pinRepo, r.name)} data-testid={`gx-pin-add-${r.name}`}><IcPin size={14} />{t('gx.pf.pin', { r: r.name })}</button>
            ))}
          </div>
        )}
      </div>
      <div className="gx-pf-box">
        <h4 className="gx-cap">{t('gx.pf.graph')}</h4>
        <ContributionGraph hub={hub} t={t} />
      </div>
      {msg && <p className="cx-feedback cx-feedback-wrong" role="alert">{msg}</p>}
    </section>
  );
}
