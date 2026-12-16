// nm7 Courses, Git and GitHub basics: the safe practice terminal (a lesson's Try it and every Git practice task). A pure
// JavaScript Git (lib/lessons/git/model.js) runs in the browser: no real Git, no files on the computer, no network.
// The task's goals tick as the world reaches them; the commit graph, the files (with an editor) and the repository
// tracker follow every command; errors are written to help (committing on main when the task says branch first is
// called out as the common mistake); Hint gives the rule for the last mistake. When the task has a practice GitHub,
// a second tab shows it (HubPanel.jsx). Up and down bring back earlier commands; Reset starts the task again.
import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import { IcCheck, IcCheckCircle, IcDot, IcGlobe, IcHelp, IcRefresh, IcSpark } from '../../../../components/icons';
import { HUB_ADDRESS, hubAct } from '../../../../lib/lessons/git/hub';
import { currentBranch, run, writeFile } from '../../../../lib/lessons/git/model';
import { goalsDone, hintFor, setupWorld } from '../../../../lib/lessons/git/tasks';
import { FileBox, Graph, Note, Tracker } from './GitParts';
import HubPanel from './HubPanel';

const MAX_LOG = 200;

export default function GitTerminal({ task, t, onSolved, solvedBefore = false }) {
  const start = useMemo(() => setupWorld(task.start), [task]);
  const [world, setWorld] = useState(start);
  const [log, setLog] = useState([]);
  const [history, setHistory] = useState([]);
  const [input, setInput] = useState('');
  const [back, setBack] = useState(-1);
  const [hint, setHint] = useState('');
  const [editing, setEditing] = useState(null); // { path, text }
  const [tab, setTab] = useState('term');
  const reported = useRef(false);
  const screen = useRef(null);
  const field = useRef(null);
  const inputId = `gx-input${useId().replace(/:/g, '')}`; // two terminals on a page (Try it and the side playground)
  const ctx = useMemo(() => ({ history, start }), [history, start]);
  const done = useMemo(() => goalsDone(task, world, ctx), [task, world, ctx]);
  const allDone = done.length > 0 && done.every(Boolean);
  useEffect(() => {
    if (allDone && !reported.current) { reported.current = true; onSolved?.(history.length, history); }
  }, [allDone]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { const el = screen.current; if (el) el.scrollTop = el.scrollHeight; }, [log]);

  const submit = (e) => {
    e.preventDefault();
    const line = input.trim();
    if (!line) return;
    const r = run(world, line, task);
    setInput('');
    setBack(-1);
    setHint('');
    setHistory((h) => [...h, line]);
    if (r.code === 'clear') { setLog([]); setWorld(r.world); return; }
    setLog((l) => [...l, { cmd: line, lines: r.lines, tone: r.tone, branch: currentBranch(world.repo) }].slice(-MAX_LOG));
    setWorld(r.world);
  };
  const onKey = (e) => {
    if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
    e.preventDefault();
    if (!history.length) return;
    const k = e.key === 'ArrowUp' ? (back < 0 ? history.length - 1 : Math.max(0, back - 1)) : back < 0 ? -1 : back + 1;
    if (k < 0 || k >= history.length) { setBack(-1); setInput(''); return; }
    setBack(k);
    setInput(history[k]);
  };
  const reset = () => {
    setWorld(start); setLog([]); setHistory([]); setInput(''); setHint(''); setEditing(null); reported.current = false;
    field.current?.focus();
  };
  const saveEdit = () => {
    setWorld((w) => writeFile(w, editing.path, editing.text));
    setLog((l) => [...l, { note: t('gx.youEdit', { f: editing.path }) }]);
    setEditing(null);
  };
  const onAct = useCallback((fn, ...args) => {
    const { world: next, res } = hubAct(world, fn, ...args);
    if (res?.ok !== false) {
      setWorld(next);
      setLog((l) => [...l, { note: t('gx.hub.did') }]);
    }
    return res;
  }, [world, t]);
  const prompt = `${world.repo.folder}${world.repo.inited && currentBranch(world.repo) ? ` (${currentBranch(world.repo)})` : ''} $`;

  return (
    <div className="gx-term-wrap" data-testid="gx-term">
      {task.goals?.length > 0 && (
        <section className="gx-goals" aria-labelledby="gx-goals-h">
          <h3 className="gx-cap" id="gx-goals-h">{t('gx.goals')}</h3>
          <ol>
            {(task.goals || []).map((g, k) => (
              <li key={k} data-done={done[k] || undefined} data-testid={`gx-goal-${k}`}>
                <span className="gx-goal-ic">{done[k] ? <IcCheck size={14} label={t('cx.doneMark')} /> : <IcDot size={14} />}</span>
                <span>{g.text}{g.cmd && <> <code>{g.cmd}</code></>}</span>
              </li>
            ))}
          </ol>
          {(allDone || solvedBefore) && <p className="cx-feedback cx-feedback-right" role="status" data-testid="gx-solved"><IcCheckCircle size={18} /><span>{t('gx.allDone')}</span></p>}
        </section>
      )}
      {world.hub && (
        <div className="row g8 gx-tabs" role="tablist" aria-label={t('gx.where')}>
          <button type="button" role="tab" aria-selected={tab === 'term'} className="btn btn-ghost" onClick={() => setTab('term')} data-testid="gx-tab-term">{t('gx.terminal')}</button>
          <button type="button" role="tab" aria-selected={tab === 'hub'} className="btn btn-ghost" onClick={() => setTab('hub')} data-testid="gx-tab-hub"><IcGlobe size={14} />{t('gx.hub.name')}</button>
        </div>
      )}
      <div className="gx-term-grid">
        <div className="stack g12 gx-term-main">
          {tab === 'term' ? (
            <div className="gx-term" onClick={() => field.current?.focus()} role="presentation">
              <div className="gx-term-screen" ref={screen} aria-live="polite" data-testid="gx-term-screen">
                <p className="gx-term-line gx-term-muted">{t('gx.termIntro')}</p>
                {log.map((x, k) => (x.note ? <p key={k} className="gx-term-line gx-term-muted">{x.note}</p> : (
                  <div key={k} className="gx-term-entry" data-tone={x.tone}>
                    <p className="gx-term-line"><span className="gx-prompt">$</span> {x.cmd}</p>
                    {x.lines.length > 0 && <pre className="gx-term-out">{x.lines.join('\n')}</pre>}
                  </div>
                )))}
              </div>
              <form className="gx-term-input" onSubmit={submit}>
                <label className="gx-prompt" htmlFor={inputId}>{prompt}</label>
                <input id={inputId} ref={field} className="gx-term-field" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={onKey}
                  autoComplete="off" autoCapitalize="off" autoCorrect="off" spellCheck={false} aria-label={t('gx.typeHere')} data-testid="gx-input" />
                <button type="submit" className="btn btn-ink gx-run" data-testid="gx-run">{t('gx.run')}</button>
              </form>
            </div>
          ) : <HubPanel world={world} onAct={onAct} t={t} allowCreate={!!task.start?.hub?.allowCreate} />}
          <div className="row g8 wrap">
            <button type="button" className="btn btn-outline" onClick={() => setHint(hintFor(task, world, ctx))} data-testid="gx-hint"><IcHelp size={16} />{t('gx.hint')}</button>
            <button type="button" className="btn btn-ghost" onClick={reset} data-testid="gx-reset"><IcRefresh size={16} />{t('gx.reset')}</button>
          </div>
          {hint && <Note tone="info"><span data-testid="gx-hint-text">{hint}</span></Note>}
          {world.hub && <p className="xs muted"><IcSpark size={12} /> {t('gx.hubAddress', { a: HUB_ADDRESS })}</p>}
        </div>
        <aside className="stack g12 gx-term-side">
          <section className="gx-panel" aria-label={t('gx.graph')}>
            <h3 className="gx-cap">{t('gx.graph')}</h3>
            <Graph repo={world.repo} t={t} compact />
          </section>
          <section className="gx-panel" aria-label={t('gx.tracker')}>
            <h3 className="gx-cap">{t('gx.tracker')}</h3>
            <Tracker world={world} t={t} site={!!task.start?.site} />
          </section>
          <section className="gx-panel" aria-label={t('gx.files')}>
            <h3 className="gx-cap">{t('gx.files')}</h3>
            {editing ? (
              <div className="stack g8" data-testid="gx-editor">
                <label className="small" htmlFor="gx-edit-text">{t('gx.editing', { f: editing.path })}</label>
                <textarea id="gx-edit-text" className="input gx-edit-text" rows={6} value={editing.text} onChange={(e) => setEditing({ ...editing, text: e.target.value })} spellCheck={false} data-testid="gx-edit-text" />
                <div className="row g8"><button type="button" className="btn btn-ink" onClick={saveEdit} data-testid="gx-edit-save">{t('gx.save')}</button><button type="button" className="btn btn-ghost" onClick={() => setEditing(null)}>{t('gx.hub.cancel')}</button></div>
              </div>
            ) : <FileBox repo={world.repo} focus={task.start?.focus} t={t} onEdit={(p) => setEditing({ path: p, text: world.repo.files[p] ?? '' })} />}
          </section>
        </aside>
      </div>
    </div>
  );
}
