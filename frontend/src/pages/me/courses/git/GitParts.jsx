// nm7 Courses, Git and GitHub basics: the pieces the lesson scene and the practice terminal share, each drawn from the
// simulated repository (lib/lessons/git), never by hand. The commit graph (main on top, one lane per branch, the HEAD
// tag, branch names, merge lines), the file box (a file's lines against the last commit: + added in green, - removed
// in red, conflict markers marked), the command bar (a command typing, then its answer) and the repository tracker
// (HEAD, branches, commits, staged and changed files, the live site). styles/gitcourse.css; reduced motion turns every
// movement off.
import { useMemo } from 'react';
import { IcAlert, IcCheckCircle, IcEdit, IcFile, IcGlobe, IcInfo } from '../../../../components/icons';
import { lineDiff } from '../../../../lib/lessons/git/diff';
import { layout } from '../../../../lib/lessons/git/graph';
import { MARKER, fileState, headTree, short } from '../../../../lib/lessons/git/model';
import { trackerOf } from '../../../../lib/lessons/git/tasks';
import { newWordsOf } from '../../../../lib/lessons/git/glossary';
import '../../../../styles/gitcourse.css';

/** The New words list under the lesson title: each term with its meaning in plain words. */
export function NewWords({ lesson, t }) {
  const words = newWordsOf(lesson);
  if (!words.length) return null;
  return (
    <section className="gx-words" aria-labelledby="gx-words-h" data-testid="gx-new-words">
      <h2 className="gx-words-h" id="gx-words-h">{t('gx.newWords')}</h2>
      <dl>
        {words.map((w) => <div key={w.term} className="gx-word" data-testid={`gx-word-${w.term}`}><dt>{w.term}</dt><dd>{w.means}</dd></div>)}
      </dl>
    </section>
  );
}

const cut = (s, n) => (s.length > n ? `${s.slice(0, n - 1)}...` : s);

/** The commit graph. `compact` for the terminal's side panel. */
export function Graph({ repo, t, compact = false }) {
  const g = useMemo(() => layout(repo), [repo]);
  if (!repo.inited) return <p className="gx-graph-empty small muted" data-testid="gx-graph-empty">{t('gx.noRepo')}</p>;
  if (!g.nodes.length) return <p className="gx-graph-empty small muted" data-testid="gx-graph-empty">{t('gx.noCommits', { b: g.unborn || 'main' })}</p>;
  const label = t('gx.graphLabel', { n: g.nodes.length, b: g.lanes.length });
  return (
    <div className="gx-graph-scroll" data-compact={compact || undefined}>
      <svg className="gx-graph" width={g.width} height={g.height + 26} viewBox={`0 0 ${g.width} ${g.height + 26}`} role="img" aria-label={label} data-testid="gx-graph">
        {g.lanes.map((l) => (
          <g key={l.name}>
            <line x1="8" x2={g.width - 8} y1={l.y} y2={l.y} className="gx-lane" />
            <text x="6" y={l.y - 12} className="gx-lane-name" data-testid={`gx-lane-${l.name}`}>{l.name}</text>
          </g>
        ))}
        {g.edges.map((e) => (
          <path key={`${e.from}-${e.to}`} className="gx-edge" data-merge={e.merge || undefined}
            d={e.y1 === e.y2 ? `M${e.x1},${e.y1} L${e.x2},${e.y2}` : `M${e.x1},${e.y1} C${e.x1 + 30},${e.y1} ${e.x2 - 30},${e.y2} ${e.x2},${e.y2}`} />
        ))}
        {g.nodes.map((n) => (
          <g key={n.id} className="gx-node" data-head={n.head || undefined} data-merge={n.merge || undefined} data-testid={`gx-commit-${n.id}`} transform={`translate(${n.x},${n.y})`}>
            <title>{`${short(n.id)} ${n.msg}${n.by ? ` (${n.by})` : ''}`}</title>
            <circle r={n.merge ? 9 : 8} />
            {!compact && <text y="24" className="gx-node-msg">{cut(n.msg, 12)}</text>}
            {n.refs.concat(n.head && g.detached ? [{ name: 'HEAD', kind: 'head' }] : []).map((r, k) => (
              <g key={r.name} transform={`translate(${-6},${-20 - k * 17})`} className="gx-ref" data-kind={r.kind} data-current={r.current || undefined} data-testid={`gx-ref-${r.name}`}>
                <rect x="-4" y="-11" rx="5" width={(r.current ? r.name.length + 8 : r.name.length) * 6.6 + 10} height="15" />
                <text x="1" y="0">{r.current ? `HEAD -> ${r.name}` : r.name}</text>
              </g>
            ))}
          </g>
        ))}
      </svg>
    </div>
  );
}

const STATE_TONE = { untracked: 'warn', modified: 'warn', staged: 'accent', committed: 'ok', conflict: 'bad', deleted: 'bad', ignored: 'muted' }; // ignored: G3 (.gitignore)

/** The file box: the files with their state, and one file's lines against the last commit. */
export function FileBox({ repo, focus, t, onEdit }) {
  const names = Object.keys({ ...repo.files, ...(repo.inited ? headTree(repo) : {}) }).sort();
  const path = focus && names.includes(focus) ? focus : names[0];
  const before = repo.inited ? headTree(repo)[path] ?? '' : '';
  const now = repo.files[path];
  const lines = now === undefined ? lineDiff(before, '') : repo.inited ? lineDiff(before, now) : lineDiff('', now).map((l) => ({ ...l, s: 'same' }));
  return (
    <div className="gx-files" data-testid="gx-files">
      <ul className="gx-file-list" aria-label={t('gx.files')}>
        {names.map((n) => {
          const st = fileState(repo, n);
          return (
            <li key={n} data-on={n === path || undefined} data-testid={`gx-file-${n}`}>
              <IcFile size={14} /><span className="gx-file-n">{n}</span>
              <span className={`gx-state gx-tone-${STATE_TONE[st]}`} data-testid={`gx-state-${n}`}>{t(`gx.state.${st}`)}</span>
              {onEdit && repo.files[n] !== undefined && <button type="button" className="btn btn-ghost gx-edit" onClick={() => onEdit(n)} aria-label={t('gx.editFile', { f: n })} data-testid={`gx-edit-${n}`}><IcEdit size={14} /></button>}
            </li>
          );
        })}
      </ul>
      {path && (
        <pre className="gx-file-body" aria-label={t('gx.fileLines', { f: path })} data-testid="gx-file-body">
          {lines.length === 0 && <span className="gx-line muted">{t('gx.emptyFile')}</span>}
          {lines.map((l, k) => {
            const mark = MARKER.test(l.t);
            return (
              <span key={k} className="gx-line" data-s={l.s} data-marker={mark || undefined}>
                <span className="gx-sign" aria-hidden="true">{l.s === 'add' ? '+' : l.s === 'del' ? '-' : ' '}</span>
                {l.s !== 'same' && <span className="sr-only">{t(l.s === 'add' ? 'gx.added' : 'gx.removed')} </span>}
                {l.t || ' '}
              </span>
            );
          })}
        </pre>
      )}
    </div>
  );
}

/** The command bar: the command typing (CSS steps), then its answer. */
export function CommandBar({ cmd, t, prompt = '$' }) {
  if (!cmd?.text && !cmd?.edit && !cmd?.hub) return <div className="gx-cmd gx-cmd-empty" data-testid="gx-cmd"><span className="gx-prompt">{prompt}</span><span className="gx-caret" /></div>;
  if (cmd.hub) return <div className="gx-cmd" data-testid="gx-cmd"><IcGlobe size={14} /><span className="gx-edit-note">{t(`gx.hubEvent.${cmd.hub.do}`, { by: cmd.hub.by || '', msg: cmd.hub.msg || cmd.hub.title || '', b: cmd.hub.branch || cmd.hub.from || 'main', n: cmd.hub.n || '' })}</span></div>;
  if (cmd.edit) return <div className="gx-cmd" data-testid="gx-cmd"><IcEdit size={14} /><span className="gx-edit-note">{t('gx.youEdit', { f: cmd.edit })}</span></div>;
  return (
    <div className="gx-cmd" data-tone={cmd.tone} data-testid="gx-cmd">
      <div className="gx-cmd-line">
        <span className="gx-prompt">{prompt}</span>
        <code key={cmd.text} className="gx-typed" data-typing={cmd.typing || undefined} style={{ '--chars': cmd.text.length }} data-testid="gx-typed">{cmd.text}</code>
      </div>
      {!cmd.typing && cmd.lines?.length > 0 && <pre className="gx-out" data-testid="gx-out">{cmd.lines.join('\n')}</pre>}
    </div>
  );
}

/** The repository tracker: HEAD, branches, commits, staged and changed files, and the live site. */
export function Tracker({ world, t, site = false }) {
  const k = trackerOf(world, { site });
  return (
    <dl className="gx-tracker" data-testid="gx-tracker">
      <div><dt>{t('gx.trk.head')}</dt><dd data-testid="gx-trk-head">{!k.inited ? '-' : k.detached ? t('gx.trk.detached', { id: short(k.detached) }) : k.head}</dd></div>
      <div><dt>{t('gx.trk.branches')}</dt><dd data-testid="gx-trk-branches">{k.branches.length ? k.branches.map((b) => b.name).join(', ') : '-'}</dd></div>
      <div><dt>{t('gx.trk.commits')}</dt><dd data-testid="gx-trk-commits">{k.commits}</dd></div>
      <div><dt>{t('gx.trk.staged')}</dt><dd>{k.staged}</dd></div>
      <div><dt>{t('gx.trk.changed')}</dt><dd>{k.changed}</dd></div>
      {k.merging && <div className="gx-trk-warn"><dt><IcAlert size={14} />{t('gx.trk.merging')}</dt><dd>{k.merging.conflicts.join(', ') || t('gx.trk.readyToCommit')}</dd></div>}
      {k.remote && <div><dt>{t('gx.trk.remote')}</dt><dd>{k.remote}</dd></div>}
      {site && (
        <div className="gx-site" data-testid="gx-site">
          <dt><IcGlobe size={14} />{t('gx.trk.site')}</dt>
          <dd><span className="gx-site-page">{k.site ? k.site.split('\n').map((l) => <span key={l}>{l}</span>) : <span className="muted">{t('gx.trk.noSite')}</span>}</span></dd>
        </div>
      )}
    </dl>
  );
}

/** A note under a scene or in the terminal. */
export function Note({ tone = 'info', children }) {
  const Ic = tone === 'ok' ? IcCheckCircle : tone === 'bad' ? IcAlert : IcInfo;
  return <p className="gx-note" data-tone={tone}><Ic size={16} /><span>{children}</span></p>;
}
