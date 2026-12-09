// nm7 Courses, Excel for data analysts: the sheet as nm7 draws it (our own grid, not a copy of any spreadsheet app).
// One picture (a snapshot: lib/excel/recorder.js) becomes column letters and row numbers, the cells (numbers on the
// right, text on the left, like a spreadsheet), the formula bar with each reference in its colour, the matching
// coloured outlines on the cells, arrows from the cells a formula reads to its cell, the dashed fill box, padlocks on
// locked cells, marks, filter buttons, frozen rows and the "How Excel works it out" tracker. The lesson scene
// (ExcelScene.jsx) plays stored snapshots; the live sheet (LiveSheet.jsx) draws the same picture from the engine.
// Every position comes from the same column widths and row height, so outlines and arrows always sit on their cells.
// Phones: the grid scrolls sideways inside its box; the page never does.
import { useId } from 'react';
import { IcFilter, IcLock } from '../../../components/icons';
import { addr, colName, parseRange } from '../../../lib/excel/refs';
import { pieces } from '../../../lib/excel/colour';

export const HEAD_W = 40;
export const HEAD_H = 28;
export const ROW_H = 32;
const MIN_W = 64;
const MAX_W = 200;
const CHAR_W = 8;

/** Column widths, x of each column, the rows on screen and their y. */
export function geometry(snap, view = {}) {
  const g = snap?.g || [];
  const cols = Math.max(view.cols || 0, ...g.map((r) => r.length), 1);
  const rows = Math.max(view.rows || 0, g.length, 1);
  const widths = Array.from({ length: cols }, (_, c) => {
    const longest = Math.max(2, ...g.map((r) => String(r[c] ?? '').length));
    return Math.min(MAX_W, Math.max(MIN_W, longest * CHAR_W + 22));
  });
  const xs = [];
  let x = HEAD_W;
  for (const w of widths) { xs.push(x); x += w; }
  const hidden = new Set(snap?.hide || []);
  const freeze = snap?.freeze || 0;
  const top = snap?.top || 0;
  const shown = [];
  for (let r = 0; r < rows; r += 1) if (!hidden.has(r + 1) && !(freeze ? r >= freeze && r < freeze + top : r < top)) shown.push(r);
  const ys = {};
  shown.forEach((r, i) => { ys[r] = HEAD_H + i * ROW_H; });
  return { cols, rows, widths, xs, shown, ys, width: x, height: HEAD_H + shown.length * ROW_H, freeze };
}

/** The box of a range on screen (rows hidden by a filter are skipped), or null when none of it is on screen. */
export function rectOf(geo, range) {
  const g = parseRange(range);
  if (!g) return null;
  const on = geo.shown.filter((r) => r >= g.r1 && r <= g.r2);
  if (!on.length || g.c1 >= geo.cols) return null;
  const c2 = Math.min(g.c2, geo.cols - 1);
  const left = geo.xs[g.c1];
  const top = geo.ys[on[0]];
  return { left, top, width: geo.xs[c2] + geo.widths[c2] - left, height: geo.ys[on[on.length - 1]] + ROW_H - top };
}

const LOCK_KEY = { full: 'xl.locked', row: 'xl.lockRow', col: 'xl.lockCol' };

/** The coloured formula text. */
export function FormulaText({ text, typing }) {
  return (
    <span className="xl-ftext" data-testid="xl-ftext">
      {pieces(text).map((p, k) => (p.colour === undefined ? <span key={k}>{p.text}</span> : <span key={k} className={`xl-tok xl-c${p.colour}`}>{p.text}</span>))}
      {typing && <span className="xl-caret" aria-hidden="true" />}
    </span>
  );
}

/** The formula bar: the cell's name, then its formula or value; a key chip when a key was just pressed (F4). */
export function FormulaBar({ bar, keyName, t, children }) {
  return (
    <div className="xl-bar" role="group" aria-label={t('xl.formulaBar')} data-testid="xl-bar">
      <span className="xl-namebox" aria-label={t('xl.nameBox')} data-testid="xl-namebox">{bar?.cell || ''}</span>
      <span className="xl-fx" aria-hidden="true"><i>f</i>x</span>
      {children || <span className="xl-bartext" data-testid="xl-bartext">{bar ? <FormulaText text={bar.text} typing={bar.typing} /> : null}</span>}
      {keyName && <kbd className="xl-key" aria-label={`${t('xl.key')}: ${keyName}`} data-testid="xl-key">{keyName}</kbd>}
    </div>
  );
}

/** "How Excel works it out": the formula worked out one piece at a time, ending in the answer. */
export function Tracker({ trk, t }) {
  if (!trk) return null;
  const n = trk.lines.length;
  return (
    <section className="xl-tracker" aria-label={t('xl.tracker')} data-testid="xl-tracker">
      <h3 className="xl-h">{t('xl.tracker')} <span className="xl-trk-cell">{trk.cell}</span></h3>
      <ol>
        {trk.lines.slice(0, trk.at + 1).map((line, k) => (
          <li key={k} data-now={k === trk.at || undefined} data-last={k === n - 1 || undefined}>
            <code>{line}</code>
            {k === n - 1 && <span className="mchip mchip-ok xl-answer">{t('xl.answer')}</span>}
          </li>
        ))}
      </ol>
      {trk.at === n - 1 && trk.shows && <p className="xs muted">{t('xl.cellShows', { v: trk.shows })}</p>}
    </section>
  );
}

const ALIGN = { n: 'r', b: 'c', e: 'c' };

/** The grid of one snapshot. onCell(address) makes cells clickable (the live sheet). */
export function SheetGrid({ snap, view, t, onCell, label, testid = 'xl-grid' }) {
  const id = useId().replace(/:/g, '');
  const geo = geometry(snap, view);
  const marks = snap?.marks || {};
  const cf = snap?.cf || {};
  const flash = new Set(snap?.flash || []);
  const st = snap?.st || {};
  const head = snap?.head ? parseRange(snap.head.range) : null;
  const headCol = snap?.head ? snap.head.col : null;
  const cells = [];
  for (const r of geo.shown) {
    for (let c = 0; c < geo.cols; c += 1) {
      const a = addr(c, r);
      const text = snap?.g?.[r]?.[c] ?? '';
      const kind = snap?.k?.[r]?.[c] || '-';
      const inHead = head && r === head.r1 && c >= head.c1 && c <= head.c2;
      const style = { left: geo.xs[c], top: geo.ys[r], width: geo.widths[c], height: ROW_H };
      const props = {
        key: a, className: 'xl-cell', style, 'data-cell': a, 'data-align': ALIGN[kind] || 'l', 'data-kind': kind,
        'data-mark': marks[a] || undefined, 'data-cf': cf[a] || undefined, 'data-flash': flash.has(a) || undefined, 'data-st': st[a] || undefined,
        'data-formula': snap?.f?.[a] ? 'yes' : undefined,
      };
      const body = (
        <>
          <span className="xl-v">{text}</span>
          {inHead && <span className="xl-fbtn" data-on={colName(c) === headCol || undefined}><IcFilter size={12} label={colName(c) === headCol ? t('xl.filterOn') : undefined} /></span>}
        </>
      );
      cells.push(onCell
        ? <button type="button" {...props} role="gridcell" aria-label={`${a} ${text}`} onClick={() => onCell(a)}>{body}</button>
        : <span {...props} role="cell">{body}</span>);
    }
  }
  const sel = snap?.sel ? rectOf(geo, snap.sel) : null;
  const fill = snap?.fill ? rectOf(geo, snap.fill) : null;
  const centre = (range) => { const b = rectOf(geo, range); return b && { x: b.left + b.width / 2, y: b.top + b.height / 2, b }; };
  const arrows = (snap?.arrows || []).map(([from, to, colour]) => {
    const a = centre(from); const b = centre(to);
    if (!a || !b) return null;
    // stop at the edge of the target cell so the head is visible
    const dx = b.x - a.x; const dy = b.y - a.y;
    const len = Math.hypot(dx, dy) || 1;
    const back = Math.min(len / 2, Math.abs(dx) > Math.abs(dy) ? b.b.width / 2 : ROW_H / 2) + 2;
    return { key: `${from}-${to}`, x1: a.x, y1: a.y, x2: b.x - (dx / len) * back, y2: b.y - (dy / len) * back, colour };
  }).filter(Boolean);
  return (
    <div className="xl-scroll" data-testid={testid}>
      <div className="xl-grid" role={onCell ? 'grid' : 'table'} aria-label={label || t('xl.sheet')} style={{ width: geo.width, height: geo.height }} data-freeze={geo.freeze || undefined}>
        <span className="xl-corner" style={{ width: HEAD_W, height: HEAD_H }} aria-hidden="true" />
        {geo.widths.map((w, c) => <span key={`h${c}`} className="xl-colh" style={{ left: geo.xs[c], width: w, height: HEAD_H }} aria-hidden="true">{colName(c)}</span>)}
        {geo.shown.map((r) => <span key={`r${r}`} className="xl-rowh" style={{ top: geo.ys[r], width: HEAD_W, height: ROW_H }} data-frozen={r < geo.freeze || undefined} aria-hidden="true">{r + 1}</span>)}
        {cells}
        {geo.freeze > 0 && geo.ys[geo.freeze - 1] !== undefined && <span className="xl-freeze" style={{ top: geo.ys[geo.freeze - 1] + ROW_H - 1, width: geo.width }} aria-hidden="true" data-testid="xl-freeze" />}
        {(snap?.refs || []).map(([range, colour]) => { const b = rectOf(geo, range); return b && <span key={`ref${range}`} className={`xl-ref xl-c${colour}`} style={b} data-ref={range} aria-hidden="true" />; })}
        {fill && <span className="xl-fillbox" style={fill} aria-hidden="true" data-testid="xl-fillbox" />}
        {sel && <span className="xl-sel" style={sel} aria-hidden="true" data-testid="xl-sel"><span className="xl-handle" /></span>}
        {(snap?.locks || []).map(([range, kind]) => {
          const b = rectOf(geo, range);
          return b && <span key={`lock${range}`} className="xl-lock" data-lock={kind} style={{ left: b.left + b.width - 18, top: b.top - 8 }} data-testid={`xl-lock-${range}`}><IcLock size={12} label={t(LOCK_KEY[kind])} /></span>;
        })}
        {arrows.length > 0 && (
          <svg className="xl-arrows" width={geo.width} height={geo.height} aria-hidden="true" data-testid="xl-arrows">
            <defs>
              {[0, 1, 2, 3, 4, 5].map((c) => (
                <marker key={c} id={`${id}-h${c}`} className={`xl-c${c}`} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                  <path d="M0,0 L10,5 L0,10 z" fill="currentColor" />
                </marker>
              ))}
            </defs>
            {arrows.map((a) => (
              <g key={a.key} className={`xl-c${a.colour}`}>
                <circle cx={a.x1} cy={a.y1} r="3" fill="currentColor" />
                <line x1={a.x1} y1={a.y1} x2={a.x2} y2={a.y2} stroke="currentColor" strokeWidth="2" markerEnd={`url(#${id}-h${a.colour})`} />
              </g>
            ))}
          </svg>
        )}
      </div>
    </div>
  );
}
