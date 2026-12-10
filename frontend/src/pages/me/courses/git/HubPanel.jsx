// nm7 Courses, Git and GitHub basics: the practice GitHub inside nm7 (lib/lessons/git/hub.js). A repository page (its
// address to connect or clone, the files and commits of a branch, the live site), pull requests (open one from a
// pushed branch, read its commits and changed lines, reviews, comments, merge it, delete the branch) and a form to
// create a repository. Nothing here talks to the real GitHub: no account, no network. Every action goes through
// onAct(fn, ...args), which returns the new world to the terminal page. G3 (Show your work): a Profile view
// (GitProfile.jsx: bio, profile README, pinned repositories, contribution graph), a repository's About line, Pin to
// profile, and Fork for someone else's repository.
import { useState } from 'react';
import { IcCheckCircle, IcCopy, IcEdit, IcGlobe, IcMessage, IcPin, IcPlus, IcUser, IcX } from '../../../../components/icons';
import { lineDiff } from '../../../../lib/lessons/git/diff';
import { aheadOf, canMerge, closePr, commentPr, createRepo, deleteHubBranch, forkRepo, hubHistory, hubTree, hubUrl, liveSite, mergePr, openPr, pinRepo, reviewPr, reviewStatus, setAbout } from '../../../../lib/lessons/git/hub';
import GitProfile, { Readme } from './GitProfile';
import { short } from '../../../../lib/lessons/git/model';

const ERR = { 'no-branch': 'gx.hub.err.noBranch', 'same-branch': 'gx.hub.err.same', 'nothing-to-compare': 'gx.hub.err.nothing', 'no-title': 'gx.hub.err.title',
  'already-open': 'gx.hub.err.open', conflict: 'gx.hub.err.conflict', 'own-pr': 'gx.hub.err.own', empty: 'gx.hub.err.empty', exists: 'gx.hub.err.exists', 'bad-name': 'gx.hub.err.name',
  'pin-full': 'gx.pf.full', pinned: 'gx.pf.already' };

function createRepoAct(hub, { name, readme }) {
  if (!/^[A-Za-z0-9._-]{1,60}$/.test(name || '')) return { ok: false, error: 'bad-name' };
  if (hub.repos[`${hub.user}/${name}`]) return { ok: false, error: 'exists' };
  createRepo(hub, { name, files: readme ? { 'README.md': `# ${name}` } : null });
  return { ok: true };
}

function TreeView({ tree, t }) {
  const names = Object.keys(tree).sort();
  if (!names.length) return <p className="small muted">{t('gx.hub.emptyRepo')}</p>;
  return <ul className="gx-hub-files">{names.map((n) => <li key={n}><code>{n}</code><span className="xs muted">{t('gx.hub.lines', { n: tree[n].split('\n').length })}</span></li>)}</ul>;
}

function Changes({ before, after, t }) {
  const names = [...new Set([...Object.keys(before), ...Object.keys(after)])].filter((p) => before[p] !== after[p]).sort();
  if (!names.length) return <p className="small muted">{t('gx.hub.noChanges')}</p>;
  return names.map((p) => (
    <div key={p} className="gx-hub-diff">
      <strong className="small"><code>{p}</code></strong>
      <pre className="gx-file-body">{lineDiff(before[p] ?? '', after[p] ?? '').filter((l) => l.s !== 'same').map((l, k) => (
        <span key={k} className="gx-line" data-s={l.s}><span className="gx-sign" aria-hidden="true">{l.s === 'add' ? '+' : '-'}</span>{l.t || ' '}</span>
      ))}</pre>
    </div>
  ));
}

function PrView({ repo, pr, world, onAct, t }) {
  const [text, setText] = useState('');
  const [state, setState] = useState('comment');
  const [msg, setMsg] = useState('');
  const me = world.hub.user;
  const act = (fn, ...args) => { const r = onAct(fn, repo.owner, repo.name, pr.n, ...args); setMsg(r?.ok ? '' : t(ERR[r?.error] || 'gx.hub.err.other')); return r; };
  const mergeable = canMerge(repo, pr);
  const commits = pr.state === 'open' ? aheadOf(repo, pr.from, pr.into) : [];
  const base = pr.state === 'open' ? hubTree(repo, pr.into) : {};
  const head = pr.state === 'open' ? hubTree(repo, pr.from) : {};
  const rs = reviewStatus(pr);
  return (
    <article className="gx-hub-pr" data-testid={`gx-pr-${pr.n}`}>
      <h4 className="gx-hub-h">{pr.title} <span className="muted">#{pr.n}</span></h4>
      <p className="small">
        <span className={`mchip ${pr.state === 'merged' ? 'mchip-accent' : pr.state === 'open' ? 'mchip-ok' : 'mchip-neutral'}`} data-testid="gx-pr-state">{t(`gx.hub.pr.${pr.state}`)}</span>{' '}
        {t('gx.hub.wantsMerge', { who: pr.by, from: pr.from, into: pr.into })}
      </p>
      {pr.text && <p className="small">{pr.text}</p>}
      {pr.state === 'open' && (
        <>
          <h5 className="gx-cap">{t('gx.hub.commits', { n: commits.length })}</h5>
          <ul className="gx-hub-commits">{commits.map((c) => <li key={c.id}><code>{short(c.id)}</code> {c.msg} <span className="xs muted">{c.by}</span></li>)}</ul>
          <h5 className="gx-cap">{t('gx.hub.filesChanged')}</h5>
          <Changes before={base} after={head} t={t} />
        </>
      )}
      <h5 className="gx-cap">{t('gx.hub.conversation')}</h5>
      <ul className="gx-hub-talk" data-testid="gx-pr-talk">
        {pr.reviews.map((r, k) => (
          <li key={`r${k}`} data-review={r.state}><strong>{r.by}</strong> <span className={`mchip ${r.state === 'approve' ? 'mchip-ok' : r.state === 'changes' ? 'mchip-bad' : 'mchip-neutral'}`}>{t(`gx.hub.rv.${r.state}`)}</span> {r.text}</li>
        ))}
        {pr.comments.map((c, k) => <li key={`c${k}`}><IcMessage size={14} /> <strong>{c.by}</strong> {c.text}</li>)}
        {!pr.reviews.length && !pr.comments.length && <li className="muted small">{t('gx.hub.quiet')}</li>}
      </ul>
      {pr.state === 'open' && (
        <div className="stack g8">
          <label className="small" htmlFor={`gx-pr-text-${pr.n}`}>{pr.by === me ? t('gx.hub.addComment') : t('gx.hub.addReview')}</label>
          <textarea id={`gx-pr-text-${pr.n}`} className="input gx-hub-text" rows={2} value={text} onChange={(e) => setText(e.target.value)} data-testid="gx-pr-text" />
          {pr.by !== me && (
            <div className="row g8 wrap" role="radiogroup" aria-label={t('gx.hub.reviewAs')}>
              {['comment', 'approve', 'changes'].map((s) => (
                <label key={s} className="small"><input type="radio" name={`rv-${pr.n}`} checked={state === s} onChange={() => setState(s)} data-testid={`gx-rv-${s}`} /> {t(`gx.hub.rv.${s}`)}</label>
              ))}
            </div>
          )}
          <div className="row g8 wrap">
            <button type="button" className="btn btn-outline" onClick={() => { const r = pr.by === me || state === 'comment' ? act(commentPr, { text }) : act(reviewPr, { state, text }); if (r?.ok) setText(''); }} data-testid="gx-pr-send">{pr.by === me || state === 'comment' ? t('gx.hub.comment') : t('gx.hub.submitReview')}</button>
            <button type="button" className="btn btn-ink" disabled={!mergeable.ok} onClick={() => act(mergePr)} data-testid="gx-pr-merge"><IcCheckCircle size={16} />{t('gx.hub.merge')}</button>
            <button type="button" className="btn btn-ghost" onClick={() => act(closePr)} data-testid="gx-pr-close"><IcX size={16} />{t('gx.hub.close')}</button>
          </div>
          <p className="xs muted" data-testid="gx-pr-mergeable">{mergeable.ok ? t(rs === 'changes' ? 'gx.hub.changesAsked' : rs === 'approved' ? 'gx.hub.approved' : 'gx.hub.canMerge') : t('gx.hub.cantMerge', { f: mergeable.conflicts.join(', ') })}</p>
        </div>
      )}
      {pr.state === 'merged' && repo.branches[pr.from] !== undefined && (
        <button type="button" className="btn btn-outline" onClick={() => onAct(deleteHubBranch, repo.owner, repo.name, pr.from)} data-testid="gx-pr-delete-branch">{t('gx.hub.deleteBranch', { b: pr.from })}</button>
      )}
      {msg && <p className="cx-feedback cx-feedback-wrong" role="alert">{msg}</p>}
    </article>
  );
}

function RepoView({ repo, world, onAct, t }) {
  const [branch, setBranch] = useState(repo.main);
  const [view, setView] = useState('code');
  const [pr, setPr] = useState(null);
  const [form, setForm] = useState(null);
  const [msg, setMsg] = useState('');
  const b = repo.branches[branch] !== undefined ? branch : repo.main;
  const others = Object.keys(repo.branches).filter((x) => x !== repo.main);
  const site = liveSite(repo);
  const open = (f) => {
    const r = onAct(openPr, repo.owner, repo.name, { from: f.from, into: repo.main, title: f.title, text: f.text });
    if (r?.ok) { setForm(null); setMsg(''); setPr(r.pr.n); setView('prs'); } else setMsg(t(ERR[r?.error] || 'gx.hub.err.other'));
  };
  const shown = pr && repo.prs.find((p) => p.n === pr);
  const [about, setAboutText] = useState(null);
  const me = world.hub.user;
  const own = repo.owner === me;
  const pinned = (world.hub.profile?.pinned || []).includes(repo.name);
  const act = (fn, ...args) => { const r = onAct(fn, ...args); setMsg(r?.ok ? '' : t(ERR[r?.error] || 'gx.hub.err.other', { n: 6 })); return r; };
  const readme = hubTree(repo, b)['README.md'];
  return (
    <section className="gx-hub-repo" data-testid={`gx-hub-repo-${repo.name}`}>
      <header className="stack g4">
        <h3 className="gx-hub-h">{repo.owner} / <strong>{repo.name}</strong></h3>
        {repo.forkOf && <p className="xs muted" data-testid="gx-hub-forkof">{t('gx.pf.forkOf', { r: repo.forkOf })}</p>}
        {about === null ? (repo.about && <p className="small muted" data-testid="gx-hub-about">{repo.about}</p>) : (
          <form className="gx-hub-about" onSubmit={(e) => { e.preventDefault(); act(setAbout, repo.owner, repo.name, { about }); setAboutText(null); }}>
            <label className="small" htmlFor="gx-about-in">{t('gx.pf.about')}</label>
            <input id="gx-about-in" className="input" value={about} maxLength={160} onChange={(e) => setAboutText(e.target.value)} data-testid="gx-about-in" />
            <button type="submit" className="btn btn-ink" data-testid="gx-about-save">{t('gx.save')}</button>
          </form>
        )}
        <p className="xs gx-hub-url"><IcCopy size={12} />{t('gx.hub.address')} <code data-testid="gx-hub-url">{hubUrl(repo.owner, repo.name)}</code></p>
        <div className="row g8 wrap">
          {own && about === null && <button type="button" className="btn btn-ghost btn-sm" onClick={() => setAboutText(repo.about || '')} data-testid="gx-about-edit"><IcEdit size={14} />{t('gx.pf.editAbout')}</button>}
          {own && repo.name !== me && !pinned && <button type="button" className="btn btn-ghost btn-sm" onClick={() => act(pinRepo, repo.name)} data-testid="gx-hub-pin"><IcPin size={14} />{t('gx.pf.pinThis')}</button>}
          {own && pinned && <span className="xs muted" data-testid="gx-hub-pinned"><IcPin size={12} /> {t('gx.pf.isPinned')}</span>}
          {!own && <button type="button" className="btn btn-outline btn-sm" onClick={() => act(forkRepo, repo.owner, repo.name)} data-testid="gx-hub-fork">{t('gx.pf.fork')}</button>}
        </div>
      </header>
      <div className="row g8 wrap gx-hub-tabs" role="tablist">
        <button type="button" role="tab" aria-selected={view === 'code'} className="btn btn-ghost" onClick={() => setView('code')} data-testid="gx-hub-code">{t('gx.hub.code')}</button>
        <button type="button" role="tab" aria-selected={view === 'prs'} className="btn btn-ghost" onClick={() => setView('prs')} data-testid="gx-hub-prs">{t('gx.hub.prs', { n: repo.prs.filter((p) => p.state === 'open').length })}</button>
      </div>
      {view === 'code' && (
        <div className="stack g8">
          {others.length > 0 && (
            <label className="small">{t('gx.hub.branch')}{' '}
              <select className="input" value={b} onChange={(e) => setBranch(e.target.value)} data-testid="gx-hub-branch">
                {Object.keys(repo.branches).map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </label>
          )}
          {others.filter((x) => !repo.prs.some((p) => p.state === 'open' && p.from === x) && aheadOf(repo, x, repo.main).length).map((x) => (
            <p key={x} className="gx-note" data-tone="info">
              <span>{t('gx.hub.recentPush', { b: x })}</span>
              <button type="button" className="btn btn-ink" onClick={() => { setForm({ from: x, title: '', text: '' }); setView('prs'); }} data-testid={`gx-hub-compare-${x}`}>{t('gx.hub.comparePr')}</button>
            </p>
          ))}
          <TreeView tree={hubTree(repo, b)} t={t} />
          {readme !== undefined && <div className="gx-pf-box"><h4 className="gx-cap">README.md</h4><Readme text={readme} testid="gx-hub-readme" /></div>}
          <h4 className="gx-cap">{t('gx.hub.history', { b })}</h4>
          <ul className="gx-hub-commits" data-testid="gx-hub-history">{hubHistory(repo, b).map((c) => <li key={c.id}><code>{short(c.id)}</code> {c.msg} <span className="xs muted">{c.by}</span></li>)}</ul>
          {repo.site && <div className="gx-site gx-hub-site" data-testid="gx-hub-site"><strong className="small"><IcGlobe size={14} />{t('gx.trk.site')}</strong><span className="gx-site-page">{site ? site.split('\n').map((l) => <span key={l}>{l}</span>) : <span className="muted">{t('gx.trk.noSite')}</span>}</span></div>}
        </div>
      )}
      {view === 'prs' && (
        <div className="stack g12">
          {form ? (
            <form className="stack g8 gx-hub-form" onSubmit={(e) => { e.preventDefault(); open(form); }} data-testid="gx-pr-form">
              <h4 className="gx-hub-h">{t('gx.hub.newPr')}</h4>
              <label className="small">{t('gx.hub.from')}{' '}
                <select className="input" value={form.from} onChange={(e) => setForm({ ...form, from: e.target.value })} data-testid="gx-pr-from">
                  {others.map((x) => <option key={x} value={x}>{x}</option>)}
                </select> {t('gx.hub.into', { b: repo.main })}
              </label>
              <label className="small" htmlFor="gx-pr-title">{t('gx.hub.title')}</label>
              <input id="gx-pr-title" className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} data-testid="gx-pr-title" />
              <label className="small" htmlFor="gx-pr-body">{t('gx.hub.describe')}</label>
              <textarea id="gx-pr-body" className="input" rows={2} value={form.text} onChange={(e) => setForm({ ...form, text: e.target.value })} />
              <div className="row g8"><button type="submit" className="btn btn-ink" data-testid="gx-pr-create">{t('gx.hub.createPr')}</button><button type="button" className="btn btn-ghost" onClick={() => setForm(null)}>{t('gx.hub.cancel')}</button></div>
            </form>
          ) : others.length > 0 && <button type="button" className="btn btn-outline" onClick={() => setForm({ from: others[0], title: '', text: '' })} data-testid="gx-pr-new"><IcPlus size={16} />{t('gx.hub.newPr')}</button>}
          {msg && <p className="cx-feedback cx-feedback-wrong" role="alert">{msg}</p>}
          {repo.prs.length ? (
            <ul className="gx-hub-prlist">{repo.prs.map((p) => (
              <li key={p.n}><button type="button" className="btn btn-ghost" aria-pressed={pr === p.n} onClick={() => setPr(p.n)} data-testid={`gx-pr-open-${p.n}`}>#{p.n} {p.title} <span className="xs muted">{t(`gx.hub.pr.${p.state}`)}</span></button></li>
            ))}</ul>
          ) : !form && <p className="small muted">{t('gx.hub.noPrs')}</p>}
          {shown && <PrView repo={repo} pr={shown} world={world} onAct={onAct} t={t} />}
        </div>
      )}
    </section>
  );
}

export default function HubPanel({ world, onAct, t, allowCreate = false }) {
  const repos = Object.values(world.hub?.repos || {});
  const [pick, setPick] = useState(null);
  const [name, setName] = useState('');
  const [readme, setReadme] = useState(true);
  const [msg, setMsg] = useState('');
  const [page, setPage] = useState('repos');
  const repo = repos.find((r) => `${r.owner}/${r.name}` === pick) || repos[0];
  return (
    <div className="gx-hub" data-testid="gx-hub">
      <p className="xs muted gx-hub-safe">{t('gx.hub.safe')}</p>
      <div className="row g8 wrap gx-hub-tabs" role="tablist" aria-label={t('gx.hub.name')}>
        <button type="button" role="tab" aria-selected={page === 'repos'} className="btn btn-ghost" onClick={() => setPage('repos')} data-testid="gx-hub-page-repos">{t('gx.pf.repos')}</button>
        <button type="button" role="tab" aria-selected={page === 'profile'} className="btn btn-ghost" onClick={() => setPage('profile')} data-testid="gx-hub-page-profile"><IcUser size={14} />{t('gx.pf.title')}</button>
      </div>
      {page === 'profile' ? <GitProfile hub={world.hub} t={t} onAct={onAct} /> : <>
      {repos.length > 1 && (
        <label className="small">{t('gx.hub.repo')}{' '}
          <select className="input" value={repo ? `${repo.owner}/${repo.name}` : ''} onChange={(e) => setPick(e.target.value)} data-testid="gx-hub-pick">
            {repos.map((r) => <option key={`${r.owner}/${r.name}`} value={`${r.owner}/${r.name}`}>{r.owner}/{r.name}</option>)}
          </select>
        </label>
      )}
      {allowCreate && (
        <form className="row g8 wrap gx-hub-form" onSubmit={(e) => { e.preventDefault(); const r = onAct(createRepoAct, { name: name.trim(), readme }); if (r?.ok) { setPick(`${world.hub.user}/${name.trim()}`); setName(''); setMsg(''); } else setMsg(t(ERR[r?.error] || 'gx.hub.err.other')); }} data-testid="gx-hub-create">
          <label className="small" htmlFor="gx-new-repo">{t('gx.hub.newRepo')}</label>
          <input id="gx-new-repo" className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="portfolio" data-testid="gx-new-repo" />
          <label className="small"><input type="checkbox" checked={readme} onChange={(e) => setReadme(e.target.checked)} /> {t('gx.hub.withReadme')}</label>
          <button type="submit" className="btn btn-outline" data-testid="gx-new-repo-go"><IcPlus size={16} />{t('gx.hub.create')}</button>
        </form>
      )}
      {msg && <p className="cx-feedback cx-feedback-wrong" role="alert">{msg}</p>}
      {repo ? <RepoView key={`${repo.owner}/${repo.name}`} repo={repo} world={world} onAct={onAct} t={t} /> : <p className="small muted">{t('gx.hub.noRepos')}</p>}
      </>}
    </div>
  );
}
