// nm7 Courses, DSA visually: draws one recorded snapshot of a DSA lesson (lib/lessons/dsa: the snapshot is a whole
// picture, recorded by running the real algorithm). Left, the stage: one or more views, each a DSA scene type: an array
// of boxes with index labels and named pointers that slide (low, mid, high, i, j, left, right ...), swaps, greyed
// discarded ranges with a dashed outline, a window, a found box that pops green and the scan highlight; hash buckets;
// a stack of plates; a queue or deque; linked list nodes with arrows; tree nodes; graph nodes and edges with the visit
// order; a grid; a DP table filling cell by cell; the recursion call stack. Right (below on phones), past a drag handle
// (its width remembered in this browser): the code panel (one compact list: Plain steps, Python, Java, C++, JavaScript;
// Wrap long lines; Expand code, a larger view that still lights the running line; the running line lit, a common
// mistake step's buggy line marked), the tracker box with the live variables and the race bar (this way against the simple way). Moving things move with CSS between
// snapshots; prefers-reduced-motion turns that off (the same steps, no movement).
import { useCallback, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { IcMaximize, IcMenu, IcX } from '../../../components/icons';
import { CODE_LANGS, codeLines, raceOf, showValue } from '../../../lib/lessons/dsa/play';
import Divider, { clampTo } from '../practice/problem/Divider';
import { CardsView, FlowView } from './PyViews';
import { ChartView } from './ChartView';
import { scaleOf } from './sceneScale';

export const LANG_LABEL = { plain: 'Plain steps', python: 'Python', java: 'Java', cpp: 'C++', javascript: 'JavaScript' };

const cellText = (v) => (v === null || v === undefined ? '' : String(v));

/** Pointers under the boxes: several on one index stack up. */
function Pointers({ ptrs, n }) {
  const rows = {};
  const list = Object.entries(ptrs || {}).map(([name, at]) => {
    rows[at] = (rows[at] || 0) + 1;
    return { name, at, row: rows[at] - 1 };
  });
  const height = Math.max(1, ...Object.values(rows));
  return (
    <div className="dx-ptrs" style={{ '--rows': height }} aria-hidden="true">
      {list.map((p) => (
        <span key={p.name} className="dx-ptr" data-ptr={p.name} data-off={p.at < 0 || p.at >= n || undefined} style={{ '--at': p.at, '--row': p.row }}>
          <i className="dx-ptr-tip" /><b>{p.name}</b>
        </span>
      ))}
    </div>
  );
}

function ArrayView({ v }) {
  const n = v.items.length;
  const state = (i) => {
    if (v.found === i) return 'found';
    if (v.marks?.[i]) return v.marks[i];
    if (v.scan === i) return 'scan';
    return undefined;
  };
  const outside = (i) => (v.out || []).some(([a, b]) => i >= a && i <= b);
  const swapFrom = (i) => (v.swap && (v.swap[0] === i || v.swap[1] === i) ? (v.swap[0] === i ? v.swap[1] - i : v.swap[0] - i) : 0);
  const ptrText = Object.entries(v.ptrs || {}).map(([k, at]) => `${k} at ${at}`).join(', ');
  return (
    <figure className="dx-view dx-array" style={{ '--n': Math.max(n, 1) }} data-testid="dx-array">
      {v.name && <figcaption className="dx-name">{v.name}</figcaption>}
      <div className="dx-track">
        <ol className="dx-boxes" aria-label={`${v.name || 'list'}: ${v.items.map(cellText).join(', ') || 'empty'}${ptrText ? `; ${ptrText}` : ''}`}>
          {v.items.map((x, i) => (
            <li key={`${i}:${cellText(x)}`} className="dx-box" data-st={state(i)} data-out={outside(i) || undefined} data-win={v.win && i >= v.win[0] && i <= v.win[1] ? true : undefined}
              data-swap={swapFrom(i) ? true : undefined} style={{ '--i': i, '--from': swapFrom(i) }}>
              <span className="dx-v">{cellText(x)}</span>
              <span className="dx-idx">{i}</span>
              {v.addr && <span className="dx-addr">{v.addr.base + i * v.addr.size}</span>}
            </li>
          ))}
          {!n && <li className="dx-box dx-empty-box"><span className="dx-v" /></li>}
        </ol>
        {(v.out || []).map(([a, b]) => <span key={`o${a}-${b}`} className="dx-out" style={{ '--a': a, '--b': b }} aria-hidden="true" />)}
        {v.win && <span className="dx-winbox" style={{ '--a': v.win[0], '--b': v.win[1] }} aria-hidden="true" />}
        {v.ptrs && <Pointers ptrs={v.ptrs} n={n} />}
      </div>
    </figure>
  );
}

function BucketsView({ v }) {
  const at = (b, j, key) => Array.isArray(v[key]) && v[key][0] === b && v[key][1] === j;
  return (
    <figure className="dx-view dx-buckets" data-testid="dx-buckets">
      <figcaption className="dx-name">{v.name || 'buckets'}</figcaption>
      <ol className="dx-blist">
        {v.buckets.map((entries, b) => (
          <li key={b} className="dx-bucket" data-probe={v.probe === b || undefined} aria-label={`bucket ${b}: ${entries.map((e) => e.join(' ')).join(', ') || 'empty'}`}>
            <span className="dx-bnum">{b}</span>
            <span className="dx-chain">
              {entries.map((e, j) => (
                <span key={`${j}:${e.join(':')}`} className="dx-entry" data-st={at(b, j, 'found') ? 'found' : at(b, j, 'hit') ? 'lit' : undefined}>
                  {e.length > 1 ? <><b>{cellText(e[0])}</b><i>{cellText(e[1])}</i></> : <b>{cellText(e[0])}</b>}
                </span>
              ))}
            </span>
          </li>
        ))}
      </ol>
    </figure>
  );
}

function StackView({ v }) {
  return (
    <figure className="dx-view dx-stack" data-testid="dx-stack">
      <figcaption className="dx-name">{v.name || 'stack'}</figcaption>
      <div className="dx-plates" aria-label={`stack, top first: ${[...v.items].reverse().join(', ') || 'empty'}`}>
        {v.popped !== undefined && v.popped !== null && <span key={`p${v.items.length}:${v.popped}`} className="dx-plate dx-gone" aria-hidden="true">{v.popped}</span>}
        {[...v.items].map((x, k) => ({ x, k })).reverse().map(({ x, k }) => (
          <span key={`${k}:${x}`} className="dx-plate" data-top={k === v.items.length - 1 || undefined} data-new={v.pushed && k === v.items.length - 1 ? true : undefined}>{cellText(x)}</span>
        ))}
        {!v.items.length && <span className="dx-hollow">empty</span>}
      </div>
    </figure>
  );
}

function QueueView({ v }) {
  return (
    <figure className="dx-view dx-queue" data-testid="dx-queue">
      <figcaption className="dx-name">{v.name || (v.deque ? 'deque' : 'queue')}</figcaption>
      <div className="dx-qrow" aria-label={`${v.deque ? 'deque' : 'queue'}, front first: ${v.items.join(', ') || 'empty'}`}>
        <span className="dx-end">front</span>
        {v.popped !== undefined && v.popped !== null && v.out === 'front' && <span className="dx-qitem dx-gone dx-gone-left" aria-hidden="true">{v.popped}</span>}
        {v.items.map((x, k) => <span key={`${k}:${x}:${v.items.length}`} className="dx-qitem" data-new={(v.in === 'back' && k === v.items.length - 1) || (v.in === 'front' && k === 0) ? v.in : undefined}>{cellText(x)}</span>)}
        {!v.items.length && <span className="dx-hollow">empty</span>}
        {v.popped !== undefined && v.popped !== null && v.out === 'back' && <span className="dx-qitem dx-gone" aria-hidden="true">{v.popped}</span>}
        <span className="dx-end">back</span>
      </div>
    </figure>
  );
}

function ListView({ v }) {
  const byId = Object.fromEntries(v.nodes.map((nd) => [nd.id, nd]));
  const order = [];
  for (let id = v.head, guard = 0; id && guard < v.nodes.length; id = byId[id]?.next, guard += 1) order.push(byId[id]);
  const ptrsAt = (id) => Object.entries(v.ptrs || {}).filter(([, at]) => at === id).map(([k]) => k);
  const tail = order[order.length - 1];
  const loopTo = tail?.next && order.includes(byId[tail.next]) ? byId[tail.next] : null; // a loop: the tail points back
  return (
    <figure className="dx-view dx-list" data-testid="dx-list">
      <figcaption className="dx-name">{v.name || 'linked list'}</figcaption>
      <ol className="dx-nodes" aria-label={`${v.name || 'list'}: ${order.map((nd) => nd.v).join(' then ') || 'empty'}${loopTo ? `, then back to ${loopTo.v}` : ''}`}>
        {order.map((nd, k) => (
          <li key={nd.id} className="dx-node" data-st={v.marks?.[nd.id]}>
            <span className="dx-nv">{cellText(nd.v)}</span>
            <span className="dx-arrow" aria-hidden="true">{!nd.next ? 'null' : k === order.length - 1 && loopTo ? `back to ${cellText(loopTo.v)}` : ''}</span>
            {ptrsAt(nd.id).length > 0 && <span className="dx-nptr">{ptrsAt(nd.id).join(', ')}</span>}
          </li>
        ))}
        {!order.length && <li className="dx-hollow">null</li>}
      </ol>
    </figure>
  );
}

function TreeView({ v }) {
  const byId = Object.fromEntries(v.nodes.map((nd) => [nd.id, nd]));
  const pos = {};
  let x = 0;
  let depth = 0;
  const walk = (id, d) => { if (!id || !byId[id]) return; walk(byId[id].l, d + 1); pos[id] = { x: x += 1, d }; depth = Math.max(depth, d); walk(byId[id].r, d + 1); };
  walk(v.root, 0);
  const W = Math.max(1, x) + 1;
  const H = depth + 1;
  const px = (id) => (pos[id].x / W) * 100;
  const py = (id) => ((pos[id].d + 0.5) / H) * 100;
  const visit = (id) => (v.order ? v.order.indexOf(id) : -1);
  return (
    <figure className="dx-view dx-tree" data-testid="dx-tree" style={{ '--h': H }}>
      <figcaption className="dx-name">tree</figcaption>
      <div className="dx-canvas" role="img" aria-label={`tree${v.order ? `, visited: ${v.order.map((id) => byId[id].v).join(', ')}` : ''}`}>
        <svg className="dx-edges" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {Object.keys(pos).flatMap((id) => [byId[id].l, byId[id].r].filter((c) => c && pos[c]).map((c) => <line key={`${id}-${c}`} x1={px(id)} y1={py(id)} x2={px(c)} y2={py(c)} />))}
        </svg>
        {Object.keys(pos).map((id) => (
          <span key={id} className="dx-tnode" data-st={v.cur === id ? 'scan' : v.marks?.[id] || (visit(id) >= 0 ? 'ok' : undefined)} style={{ left: `${px(id)}%`, top: `${py(id)}%` }}>
            {cellText(byId[id].v)}{visit(id) >= 0 && <i className="dx-badge">{visit(id) + 1}</i>}
          </span>
        ))}
      </div>
    </figure>
  );
}

function GraphView({ v }) {
  const at = Object.fromEntries(v.nodes.map((nd) => [nd.id, nd]));
  const visit = (id) => (v.order ? v.order.indexOf(id) : -1);
  const name = (id) => at[id]?.label ?? id;
  const state = (id) => (v.cur === id ? 'scan' : v.marks?.[id] || (visit(id) >= 0 ? 'ok' : v.frontier?.includes(id) ? 'lit' : undefined));
  // A directed edge stops short of the node it points to, with a dot for its head; a weighted edge shows its weight.
  const end = (a, b, cut) => { const dx = at[b].x - at[a].x; const dy = at[b].y - at[a].y; const d = Math.hypot(dx, dy) || 1; return { x: at[b].x - (dx / d) * cut, y: at[b].y - (dy / d) * cut }; };
  return (
    <figure className="dx-view dx-graph" data-testid="dx-graph">
      <figcaption className="dx-name">{v.directed ? 'directed graph' : 'graph'}</figcaption>
      <div className="dx-canvas" role="img" aria-label={`graph${v.order ? `, visit order: ${v.order.map(name).join(', ')}` : ''}`}>
        <svg className="dx-edges" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {v.edges.map(([a, b]) => {
            const to = v.directed ? end(a, b, 7) : at[b];
            return (
              <g key={`${a}-${b}`} data-on={(visit(a) >= 0 && visit(b) >= 0) || undefined}>
                <line x1={at[a].x} y1={at[a].y} x2={to.x} y2={to.y} />
                {v.directed && <circle className="dx-head" cx={to.x} cy={to.y} r="1.2" />}
              </g>
            );
          })}
        </svg>
        {v.edges.filter((e) => e.length > 2).map(([a, b, w]) => (
          <span key={`w${a}-${b}`} className="dx-weight" style={{ left: `${(at[a].x + at[b].x) / 2}%`, top: `${(at[a].y + at[b].y) / 2}%` }}>{w}</span>
        ))}
        {v.nodes.map((nd) => (
          <span key={nd.id} className="dx-tnode" data-st={state(nd.id)} style={{ left: `${nd.x}%`, top: `${nd.y}%` }}>
            {name(nd.id)}{visit(nd.id) >= 0 && <i className="dx-badge">{visit(nd.id) + 1}</i>}
          </span>
        ))}
      </div>
    </figure>
  );
}

function TableView({ v, kind }) {
  const cols = v.cells[0]?.length || 0;
  const isCur = (r, c) => v.cur && v.cur[0] === r && v.cur[1] === c;
  const isFrom = (r, c) => (v.from || []).some(([a, b]) => a === r && b === c);
  return (
    <figure className={`dx-view dx-${kind}`} data-testid={`dx-${kind}`}>
      {v.name && <figcaption className="dx-name">{v.name}</figcaption>}
      <div className="dx-gridwrap">
        <div className="dx-grid" role="table" aria-label={v.name || kind} style={{ '--cols': cols + (v.rowLabels ? 1 : 0) }}>
          {v.colLabels && (
            <div role="row" className="dx-grow">
              {v.rowLabels && <span role="columnheader" className="dx-glabel" />}
              {v.colLabels.map((l, c) => <span key={c} role="columnheader" className="dx-glabel">{l}</span>)}
            </div>
          )}
          {v.cells.map((row, r) => (
            <div role="row" className="dx-grow" key={r}>
              {v.rowLabels && <span role="rowheader" className="dx-glabel">{v.rowLabels[r]}</span>}
              {row.map((x, c) => (
                <span key={`${c}:${cellText(x)}`} role="cell" className="dx-gcell" data-cur={isCur(r, c) || undefined} data-from={isFrom(r, c) || undefined}
                  data-st={v.marks?.[`${r},${c}`]} data-filled={x !== null && x !== undefined && x !== '' ? true : undefined}>{cellText(x)}</span>
              ))}
            </div>
          ))}
        </div>
      </div>
    </figure>
  );
}

function CallsView({ v }) {
  return (
    <figure className="dx-view dx-calls" data-testid="dx-calls">
      <figcaption className="dx-name">call stack</figcaption>
      <ol className="dx-frames" aria-label={`call stack, top first: ${[...v.frames].reverse().map((f) => f.call).join(', ') || 'empty'}`}>
        {[...v.frames].map((f, k) => ({ f, k })).reverse().map(({ f, k }) => (
          <li key={`${k}:${f.call}`} className="dx-frame" data-top={k === v.frames.length - 1 || undefined} data-new={v.pushed && k === v.frames.length - 1 ? true : undefined}>
            <code>{f.call}</code>{f.note && <span className="dx-fnote">{f.note}</span>}
          </li>
        ))}
        {!v.frames.length && <li className="dx-hollow">{v.popped || 'empty'}</li>}
      </ol>
    </figure>
  );
}

/** The computer's screen (DSA course chapter 1): the lines shown so far, the newest lit, or an error in plain words. */
function ConsoleView({ v }) {
  return (
    <figure className="dx-view dx-console" data-testid="dx-console">
      <figcaption className="dx-name">{v.name || 'screen'}</figcaption>
      <div className="dx-screen" role="img" aria-label={v.error || `screen: ${v.lines.join(', ') || 'empty'}`}>
        {v.lines.map((l, k) => <div key={k} className="dx-sline" data-new={k === v.cur || undefined}>{l || ' '}</div>)}
        {!v.lines.length && !v.error && <div className="dx-sline dx-hollow">empty</div>}
        {v.error && <div className="dx-sline dx-serr">{v.error}</div>}
      </div>
    </figure>
  );
}

const VIEWS = { array: ArrayView, buckets: BucketsView, stack: StackView, queue: QueueView, list: ListView, tree: TreeView, graph: GraphView, calls: CallsView,
  grid: (p) => <TableView {...p} kind="grid" />, dp: (p) => <TableView {...p} kind="dp" />, console: ConsoleView,
  cards: CardsView, flow: FlowView, // PLAN PY: Chapter 0's pictures (PyViews.jsx)
  chart: ChartView }; // a step's graph (ChartView.jsx): the code on its left
export const VIEW_KINDS = Object.keys(VIEWS);

/** The stage: every view of the snapshot. A graph (the "chart" view) right after a view of code goes on its right:
 *  the code on the left, the graph on the right, stacked on phones (styles/courses.css .dx-split). */
export function Stage({ frame }) {
  const views = frame?.views || [];
  const one = (v, k) => {
    const View = VIEWS[v.kind];
    return View ? <View key={`${k}:${v.kind}`} v={v} /> : null;
  };
  const at = views.findIndex((v, k) => k > 0 && v.kind === 'chart');
  return (
    <div className="dx-stage" data-testid="dx-stage">
      {at < 0 ? views.map(one) : [
        ...views.slice(0, at - 1).map(one),
        <div key="split" className="dx-split" data-testid="dx-split">{one(views[at - 1], at - 1)}{one(views[at], at)}</div>,
        ...views.slice(at + 1).map((v, k) => one(v, at + 1 + k)),
      ]}
    </div>
  );
}

/** The code lines, the running line lit (also in the larger Expand code view). */
function Lines({ lines, lang, wrap, testids = true }) {
  return (
    <pre className={`dx-lines${lang === 'plain' ? ' dx-plain' : ''}${wrap ? ' dx-wrap' : ''}`} data-lang={lang}>
      {lines.map((l, k) => (
        <span key={k} className="dx-line" data-hl={l.hl || undefined} data-bug={l.bug || undefined} data-testid={testids && l.hl ? 'dx-hl' : undefined}>{l.text || ' '}{'\n'}</span>
      ))}
    </pre>
  );
}

/** One remembered choice of this browser (the code panel's width, wrap), blocked storage just means the default. */
const remembered = (key, def) => { try { const v = localStorage.getItem(key); return v === null ? def : JSON.parse(v); } catch { return def; } };
const remember = (key, v) => { try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* storage blocked: not remembered */ } };
export const CODE_WIDTH = { key: 'nm7-dx-code-width', min: 250, max: 640, def: 340, step: 20 };
const WRAP_KEY = 'nm7-dx-code-wrap';

/** The code panel: the language in one compact list (Plain steps, Python, Java, C++, JavaScript), Wrap long lines,
 *  Expand code (a larger view that still lights the running line, Esc or Close shuts it), the running line lit. */
/** only (PLAN DSA-BEGINNER, the course mode): the languages offered, in order (no Plain steps there: the steps are the
 *  video's words); with one language the list is hidden (chapter 1 is Python only). */
export function CodePanel({ lesson, frame, step, lang, onLang, t, only = null }) {
  const lines = codeLines(lesson, lang, frame, step);
  const [wrap, setWrap] = useState(() => remembered(WRAP_KEY, false) === true);
  const [big, setBig] = useState(false);
  const closeBtn = useRef(null);
  const opener = useRef(null);
  useEffect(() => {
    if (!big) return undefined;
    closeBtn.current?.focus();
    const esc = (e) => { if (e.key === 'Escape') setBig(false); };
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('keydown', esc); opener.current?.focus?.(); };
  }, [big]);
  const toggleWrap = () => { setWrap((w) => { remember(WRAP_KEY, !w); return !w; }); };
  const langs = (only || CODE_LANGS).filter((l) => lesson.code?.[l]);
  const name = (l) => (l === 'plain' ? t('dx.plain') : LANG_LABEL[l]);
  return (
    <section className="dx-code" aria-label={t('dx.code')} data-testid="dx-code">
      <div className="dx-code-bar">
        <label className="dx-lang-pick" hidden={langs.length < 2 || undefined}>
          <span className="sr-only">{t('dx.codeIn')}</span>
          <select className="input" value={lang} onChange={(e) => onLang(e.target.value)} aria-label={t('dx.codeIn')} data-testid="dx-lang">
            {langs.map((l) => <option key={l} value={l}>{name(l)}</option>)}
          </select>
        </label>
        <button type="button" className="dx-code-tool" aria-pressed={wrap} onClick={toggleWrap} data-testid="dx-wrap"><IcMenu size={14} />{t('dx.wrap')}</button>
        <button type="button" ref={opener} className="dx-code-tool" onClick={() => setBig(true)} data-testid="dx-expand"><IcMaximize size={14} />{t('dx.expand')}</button>
      </div>
      <Lines lines={lines} lang={lang} wrap={wrap} />
      {step?.bug && <p className="xs dx-bugnote" data-testid="dx-bugnote">{t('dx.bugLine')}</p>}
      {big && createPortal(
        <div className="dx-code-big" role="dialog" aria-modal="true" aria-label={`${t('dx.code')}: ${name(lang)}`} data-testid="dx-code-big">
          <div className="dx-code-big-in">
            <div className="dx-code-bar">
              <strong className="dx-code-big-t">{t('dx.code')}: {name(lang)}</strong>
              <button type="button" className="dx-code-tool" aria-pressed={wrap} onClick={toggleWrap}><IcMenu size={14} />{t('dx.wrap')}</button>
              <button type="button" ref={closeBtn} className="dx-code-tool" onClick={() => setBig(false)} data-testid="dx-expand-close"><IcX size={14} />{t('dx.close')}</button>
            </div>
            <Lines lines={lines} lang={lang} wrap={wrap} testids={false} />
            {step?.bug && <p className="xs dx-bugnote">{t('dx.bugLine')}</p>}
          </div>
        </div>,
        document.body,
      )}
    </section>
  );
}

/** The tracker box: the live variables. */
export function Tracker({ frame, t }) {
  return (
    <section className="dx-tracker" aria-label={t('dx.tracker')} data-testid="dx-tracker">
      <h3 className="dx-h">{t('dx.tracker')}</h3>
      <dl>
        {(frame?.vars || []).map(([name, value]) => (
          <div key={name} className="dx-var"><dt>{name}</dt><dd key={showValue(value)}>{showValue(value)}</dd></div>
        ))}
      </dl>
    </section>
  );
}

/** A count for the race bar; past a million million it reads "about 10^k" (a recursion can need more steps than atoms). */
export const raceNum = (n) => (Number(n) >= 1e15 ? `about 10^${Math.floor(Math.log10(Number(n)))}` : Number(n).toLocaleString('en-IN'));

/** The race bar: this algorithm's checks against the simple way's, now or (on the cost step) for a big input. */
export function RaceBar({ lesson, frame, step, t }) {
  const r = raceOf(lesson, frame, step);
  const max = Math.max(1, r.mine, r.other);
  const unit = lesson.race?.unit || t('dx.checks');
  const bar = (label, n, kind) => (
    <div className="dx-race-row" data-kind={kind}>
      <span className="dx-race-l">{label}</span>
      <span className="dx-race-bar"><span style={{ width: `${Math.max(n ? 3 : 0, (n / max) * 100)}%` }} /></span>
      <span className="dx-race-n" data-testid={`dx-race-${kind}`}>{raceNum(n)}</span>
    </div>
  );
  return (
    <section className="dx-race" aria-label={t('dx.race')} data-testid="dx-race">
      <h3 className="dx-h">{r.n ? t('dx.raceFor', { u: unit, n: raceNum(r.n) }) : t('dx.raceNow', { u: unit })}</h3>
      {bar(lesson.race?.mine || t('dx.thisWay'), r.mine, 'mine')}
      {bar(lesson.race?.simple || t('dx.simpleWay'), r.other, 'other')}
    </section>
  );
}

/** One DSA snapshot with its code panel, tracker and race bar. */
/** The code panel's width in this browser (wide screens; a drag handle between the stage and the panel). */
function useCodeWidth() {
  const fit = clampTo(CODE_WIDTH.min, CODE_WIDTH.max, CODE_WIDTH.def);
  const [w, setW] = useState(() => fit(remembered(CODE_WIDTH.key, CODE_WIDTH.def)));
  const set = useCallback((n) => { setW(n); remember(CODE_WIDTH.key, n); }, []);
  return [w, set, fit];
}
/** The drag handle measures the panel's width from the scene's right edge, in the scene's own pixels (full screen
 *  scales the scene with a transform: sceneScale.js). */
const fromRight = (ev, box, k = 1) => (box.right - ev.clientX) / k;

export default function DsaScene({ lesson, frame, step, lang, onLang, t }) {
  const box = useRef(null);
  const [width, setWidth, fit] = useCodeWidth();
  return (
    <div ref={box} className="cx-scene dx-scene" data-scene="dsa" data-testid="cx-scene" style={{ '--dx-side': `${width}px` }}>
      <Stage frame={frame} />
      <Divider value={width} min={CODE_WIDTH.min} max={CODE_WIDTH.max} def={CODE_WIDTH.def} step={CODE_WIDTH.step} clamp={fit} set={setWidth} boxRef={box} measure={(ev, r) => fromRight(ev, r, scaleOf(box.current))}
        label={t('dx.resizeCode')} testid="dx-divider" />
      <div className="dx-side">
        <CodePanel lesson={lesson} frame={frame} step={step} lang={lang} onLang={onLang} t={t} />
        <Tracker frame={frame} t={t} />
        {lesson.race?.mine && <RaceBar lesson={lesson} frame={frame} step={step} t={t} />}
      </div>
    </div>
  );
}
