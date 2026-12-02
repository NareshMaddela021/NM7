// Project mode: the file tree (folders open and close; new file, new folder, rename, delete; open a file to edit).
// The changes themselves are lib/playground/project/tree.js (pure), so the rules are the same as the server's.
import { useState } from 'react';
import { buildTree, dirName } from '../../../lib/playground/project/tree';

function Node({ node, depth, active, open, toggle, onOpen, onAct, readOnly, t }) {
  const pad = { paddingInlineStart: 8 + depth * 14 };
  if (node.type === 'file') {
    return (
      <li role="treeitem" aria-selected={node.path === active} className={`pgl-node${node.path === active ? ' on' : ''}`}>
        <button type="button" className="pgl-node-btn" style={pad} onClick={() => onOpen(node.path)} title={node.path}>{node.name}</button>
        {!readOnly && <NodeActions node={node} onAct={onAct} t={t} />}
      </li>
    );
  }
  const isOpen = open[node.path] !== false;
  return (
    <li role="treeitem" aria-expanded={isOpen} className="pgl-node">
      <div className="row pgl-folder">
        <button type="button" className="pgl-node-btn" style={pad} onClick={() => toggle(node.path)} title={node.path}>
          <span aria-hidden="true">{isOpen ? 'v ' : '> '}</span>{node.name}/
        </button>
        {!readOnly && <NodeActions node={node} onAct={onAct} t={t} />}
      </div>
      {isOpen && node.children.length > 0 && (
        <ul role="group" className="pgl-tree">
          {node.children.map((c) => <Node key={c.path} node={c} depth={depth + 1} active={active} open={open} toggle={toggle} onOpen={onOpen} onAct={onAct} readOnly={readOnly} t={t} />)}
        </ul>
      )}
    </li>
  );
}

function NodeActions({ node, onAct, t }) {
  return (
    <span className="row pgl-node-acts">
      {node.type === 'folder' && <button type="button" className="pgl-icon" onClick={() => onAct('new-file', node.path)} aria-label={t('pgl.tree.newFileIn', { name: node.name })}>+</button>}
      <button type="button" className="pgl-icon" onClick={() => onAct('rename', node.path)} aria-label={t('pgl.tree.renameName', { name: node.name })}>{t('pgl.tree.renameShort')}</button>
      <button type="button" className="pgl-icon" onClick={() => onAct('delete', node.path)} aria-label={t('pgl.tree.deleteName', { name: node.name })}>x</button>
    </span>
  );
}

/** `onChange(kind, path, to?)`: 'new-file' | 'new-folder' | 'rename' | 'delete'. The page does the change and
 * returns an error key ('name', 'taken', 'limit') or nothing. */
export default function FileTree({ files, folders, active, onOpen, onChange, readOnly, t }) {
  const [open, setOpen] = useState({});
  const [ask, setAsk] = useState(null); // { kind, path, value }
  const [err, setErr] = useState('');
  const tree = buildTree(files, folders);
  const toggle = (p) => setOpen((o) => ({ ...o, [p]: o[p] === false }));

  const onAct = (kind, path) => {
    setErr('');
    if (kind === 'delete') {
      if (window.confirm(t('pgl.tree.deleteConfirm', { name: path }))) onChange('delete', path);
      return;
    }
    if (kind === 'rename') setAsk({ kind, path, value: path });
    else setAsk({ kind, path, value: path ? `${path}/` : '' });
  };
  const submit = (e) => {
    e.preventDefault();
    const target = ask.value;
    const error = onChange(ask.kind, ask.path, target);
    if (error) { setErr(t(`pgl.tree.err.${error}`)); return; }
    if (ask.kind !== 'rename' && dirName(target)) setOpen((o) => ({ ...o, [dirName(target)]: true }));
    setAsk(null);
  };

  return (
    <section className="pgl-files stack g4" aria-label={t('pgl.tree.title')}>
      <div className="row between g4">
        <h2 className="pg-pane-title">{t('pgl.tree.title')}</h2>
        {!readOnly && (
          <span className="row g4">
            <button type="button" className="btn btn-ghost pg-small" onClick={() => onAct('new-file', '')} data-testid="pgl-new-file">{t('pgl.tree.newFile')}</button>
            <button type="button" className="btn btn-ghost pg-small" onClick={() => onAct('new-folder', '')} data-testid="pgl-new-folder">{t('pgl.tree.newFolder')}</button>
          </span>
        )}
      </div>
      {ask && (
        <form className="stack g4" onSubmit={submit}>
          <label className="xs muted" htmlFor="pgl-ask">{t(ask.kind === 'rename' ? 'pgl.tree.renameTo' : ask.kind === 'new-folder' ? 'pgl.tree.folderName' : 'pgl.tree.fileName')}</label>
          <input id="pgl-ask" className="input pg-small" value={ask.value} autoFocus onChange={(e) => setAsk({ ...ask, value: e.target.value })} data-testid="pgl-ask" />
          <span className="xs muted">{t('pgl.tree.nameHint')}</span>
          {err && <span className="xs error" role="alert">{err}</span>}
          <span className="row g4">
            <button type="submit" className="btn btn-outline pg-small">{t('pgl.ok')}</button>
            <button type="button" className="btn btn-ghost pg-small" onClick={() => { setAsk(null); setErr(''); }}>{t('pgl.cancel')}</button>
          </span>
        </form>
      )}
      <ul role="tree" className="pgl-tree" aria-label={t('pgl.tree.title')} data-testid="pgl-tree">
        {tree.map((n) => <Node key={n.path} node={n} depth={0} active={active} open={open} toggle={toggle} onOpen={onOpen} onAct={onAct} readOnly={readOnly} t={t} />)}
      </ul>
    </section>
  );
}
