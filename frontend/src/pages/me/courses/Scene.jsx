// nm7 Courses: draws one scene state of the animation engine (lib/lessons/engine.js). The state says what is on
// screen; `fx` says which single things animate in this frame (a row loading in, a row flying into the result and
// landing with a flash, a shake, a crossed-out row sliding away, a pill flying between boxes ...). With
// prefers-reduced-motion the lesson page passes no fx and the CSS turns movement off: the same steps, no movement.
// Two scenes: "tables" (the query, the sample tables side by side, lines from a left row to its matches, the result
// table with its row count, GROUP BY buckets) and "arch" (the app on a phone, the server, the database).
// Tables stack on phones (courses.css); the lines are measured from the rows where they are drawn, so they follow.
import { useLayoutEffect, useRef, useState } from 'react';
import { visibleRows } from '../../../lib/lessons/engine';

const reduced = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** Inside full screen v2 (LessonFullV2.jsx) the scene is scaled with a transform: screen distances are divided by
 *  that scale to draw in the scene's own pixels. Anywhere else it is 1 (nothing changes). */
function scaleOf(el) {
  if (!el?.closest?.('[data-fs2-scale]') || !el.offsetWidth) return 1;
  return el.getBoundingClientRect().width / el.offsetWidth || 1;
}

/** Moves `el` from where `src` is to where it is now (FLIP), with the Web Animations API when there is one. */
function flyFrom(el, src, ms = 560) {
  if (!el || !src || !el.animate || reduced()) return;
  const a = src.getBoundingClientRect();
  const b = el.getBoundingClientRect();
  const k = scaleOf(el);
  const dx = (a.left + a.width / 2 - (b.left + b.width / 2)) / k;
  const dy = (a.top + a.height / 2 - (b.top + b.height / 2)) / k;
  if (!dx && !dy) return;
  el.animate([{ transform: `translate(${dx}px, ${dy}px) scale(.92)`, opacity: 0.4 }, { transform: 'none', opacity: 1 }],
    { duration: ms, easing: 'cubic-bezier(.2,.8,.2,1)' });
}

const Cell = ({ v, fx }) => (
  <span role="cell" className={`cx-cell${fx ? ` cx-${fx}` : ''}`}>{v === null || v === undefined ? <span className="cx-null">NULL</span> : String(v)}</span>
);

function Row({ row, cols, fx, root, k }) {
  const ref = useRef(null);
  const anim = fx[row.id];
  useLayoutEffect(() => {
    if (anim === 'land' && row.from) flyFrom(ref.current, root.current?.querySelector(`[data-row="${row.from}"]`));
  }, [anim, row.from, root]);
  return (
    <div role="row" ref={ref} data-row={row.id} data-st={row.st || undefined} className={`cx-row${anim ? ` cx-${anim}` : ''}`} style={{ '--i': k }}>
      {cols.map((c, j) => <Cell key={c + j} v={row.cells[j]} fx={fx[`${row.id}:${j}`]} />)}
    </div>
  );
}

function Grid({ title, columns, rows, fx, root, count, countFx, label, kind }) {
  return (
    <div className={`cx-table cx-${kind}`} role="table" aria-label={label}>
      <div className="cx-thead">
        <span className="cx-tname">{title}</span>
        {count !== undefined && <span key={count} className={`cx-count${countFx ? ' cx-bump' : ''}`} data-testid="cx-count">{count} {count === 1 ? 'row' : 'rows'}</span>}
      </div>
      <div className="cx-tgrid" style={{ '--cols': columns.length }}>
        <div role="row" className="cx-row cx-head">{columns.map((c, j) => <span role="columnheader" className="cx-cell" key={c + j}>{c}</span>)}</div>
        {rows.map((r, k) => <Row key={r.id} row={r} cols={columns} fx={fx} root={root} k={k} />)}
      </div>
    </div>
  );
}

/** The query (or the server's SQL): one line per clause, the highlighted clause marked, a caret while typing. */
function Code({ text, hl = -1, typing, fx, label, idle = ' ' }) {
  const lines = text ? text.split('\n') : [];
  return (
    <pre className="cx-code" aria-label={label}>
      {lines.length ? lines.map((l, i) => (
        <span key={i} className={`cx-line${i === hl ? ' cx-hl' : ''}${fx[`q:${i}`] ? ' cx-hlpop' : ''}`}>{l || ' '}{typing && i === lines.length - 1 && <span className="cx-caret" aria-hidden="true" />}{'\n'}</span>
      )) : <span className="cx-line cx-empty">{typing ? <span className="cx-caret" aria-hidden="true" /> : <span className="cx-wait-note">{idle}</span>}</span>}
    </pre>
  );
}

/** Lines from a left row to its matched rows, measured after each draw (they follow the layout, also stacked). */
function Links({ links, fx, root }) {
  const [paths, setPaths] = useState([]);
  const svg = useRef(null);
  useLayoutEffect(() => {
    const box = root.current;
    const frameEl = svg.current?.parentElement;
    if (!box || !frameEl || !links.length) { setPaths((p) => (p.length ? [] : p)); return; }
    const o = frameEl.getBoundingClientRect();
    const k = scaleOf(frameEl);
    const out = [];
    for (const l of links) {
      const a = box.querySelector(`[data-row="${l.from}"]`);
      const b = box.querySelector(`[data-row="${l.to}"]`);
      if (!a || !b) continue;
      const ra = a.getBoundingClientRect();
      const rb = b.getBoundingClientRect();
      const side = rb.left >= ra.right - 4; // side by side: right edge to left edge; stacked: bottom to top
      const x1 = ((side ? ra.right : ra.left + ra.width * 0.3) - o.left) / k;
      const y1 = ((side ? ra.top + ra.height / 2 : ra.bottom) - o.top) / k;
      const x2 = ((side ? rb.left : rb.left + rb.width * 0.3) - o.left) / k;
      const y2 = ((side ? rb.top + rb.height / 2 : rb.top) - o.top) / k;
      const d = side ? `M${x1},${y1} C${(x1 + x2) / 2},${y1} ${(x1 + x2) / 2},${y2} ${x2},${y2}` : `M${x1},${y1} C${x1 - 40},${(y1 + y2) / 2} ${x2 - 40},${(y1 + y2) / 2} ${x2},${y2}`;
      out.push({ key: `${l.from}>${l.to}`, d: d.replace(/-?\d+\.\d+/g, (x) => String(Math.round(Number(x)))) });
    }
    setPaths((p) => (JSON.stringify(p) === JSON.stringify(out) ? p : out));
  });
  return (
    <svg className="cx-links" aria-hidden="true" ref={svg}>
      {paths.map((p) => <path key={p.key} d={p.d} className={fx[p.key] ? 'cx-draw' : undefined} pathLength="1" />)}
    </svg>
  );
}

function Buckets({ buckets, fx }) {
  return (
    <div className="cx-buckets" aria-label={`Groups by ${buckets.by}`}>
      {buckets.groups.map((g) => (
        <div className="cx-bucket" key={String(g.key)}>
          <span className="cx-bkey">{buckets.by} = {g.key === null ? <span className="cx-null">NULL</span> : String(g.key)}</span>
          {g.rows.map((r) => <span key={r.id} className={`cx-brow${fx[r.id] ? ` cx-${fx[r.id]}` : ''}`}>{r.cells.map((c) => (c === null ? 'NULL' : c)).join(' · ')}</span>)}
        </div>
      ))}
    </div>
  );
}

function TablesScene({ s, fx, root }) {
  const sources = s.order.map((n) => s.tables[n]);
  const res = s.result;
  return (
    <>
      <Code text={s.query.text} hl={s.query.hl} typing={fx.query === 'typing'} fx={fx} label="The query" idle="The query appears here" />
      <div className="cx-stage" data-n={sources.length}>
        <div className="cx-sources">
          {sources.map((t) => <Grid key={t.name} kind="src" title={t.name} label={`Table ${t.name}`} columns={t.columns} rows={t.rows.filter((r) => r.st !== 'gone' || fx[r.id])} fx={fx} root={root} />)}
        </div>
        {s.buckets && <Buckets buckets={s.buckets} fx={fx} />}
        {res && (
          <div className={`cx-result-wrap${fx.result ? ' cx-in' : ''}`}>
            <Grid kind="res" title="result" label="Result" columns={res.columns} rows={res.rows.filter((r) => r.st !== 'gone' || fx[r.id])} fx={fx} root={root} count={visibleRows(res).length} countFx={!!fx.count} />
          </div>
        )}
        <Links links={s.links} fx={fx} root={root} />
      </div>
    </>
  );
}

const fill = (tpl, cells) => String(tpl || '').replace(/\{(\d+)\}/g, (_, k) => (cells[k] === null || cells[k] === undefined ? 'NULL' : String(cells[k])));

function Pill({ pill, root, fx }) {
  const ref = useRef(null);
  const flying = fx.pill === 'fly';
  useLayoutEffect(() => {
    if (flying) flyFrom(ref.current, root.current?.querySelector(`[data-box="${pill.from}"]`), 900);
  }, [flying, pill.n, pill.from, root]);
  return <span className="cx-pill-slot"><span ref={ref} className={`cx-pill${flying ? ' cx-flying' : ''}`} data-testid="cx-pill">{pill.text}</span></span>;
}

function ArchScene({ s, fx, root, arch }) {
  const t = s.order.map((n) => s.tables[n])[0];
  const cards = s.arch.screen === 'cards' && s.result ? visibleRows(s.result) : [];
  const pill = s.arch.pill;
  const box = (key, title, body, extra = '') => (
    <section className={`cx-box cx-box-${key}${extra}`} data-box={key} aria-label={title}>
      <span className="cx-box-title">{title}</span>
      {pill?.at === key && <Pill key={pill.n} pill={pill} root={root} fx={fx} />}
      {body}
    </section>
  );
  return (
    <div className="cx-arch">
      {box('app', arch?.app || 'App', (
        <div className="cx-phone">
          <div className="cx-phone-bar"><span className="cx-brand">nm7</span><span>{arch?.app || 'App'}</span></div>
          <div className={`cx-screen${fx.screen ? ' cx-in' : ''}`} data-screen={s.arch.screen}>
            {s.arch.screen === 'skeleton' && [0, 1, 2, 3].map((k) => <span key={k} className="cx-skel" style={{ '--i': k }}><i /><i /></span>)}
            {cards.map((r, k) => (
              <div key={r.id} data-row={r.id} data-st={r.st || undefined} className={`cx-jcard${fx[r.id] ? ` cx-${fx[r.id]}` : ''}`} style={{ '--i': k }}>
                <strong>{fill(arch?.card?.title || '{0}', r.cells)}</strong>
                <span>{fill(arch?.card?.meta || '', r.cells)}</span>
                {r.st === 'stale' && <em className="cx-tag cx-tag-bad">Old data</em>}
                {r.st === 'fresh' && <em className="cx-tag cx-tag-ok">Fresh</em>}
              </div>
            ))}
            {s.arch.screen === 'empty' && <span className="cx-blank">Nothing here yet</span>}
          </div>
        </div>
      ))}
      {box('server', arch?.server || 'Server', (
        <>
          <Code text={s.server} typing={fx.server === 'typing'} fx={{}} label="The server's SQL" idle="Waiting for a request" />
          {s.result && s.arch.screen !== 'cards' && <span className="cx-held">{visibleRows(s.result).length} rows ready</span>}
        </>
      ))}
      {box('db', arch?.db || 'Database', t ? <Grid kind="src" title={t.name} label={`Table ${t.name}`} columns={t.columns} rows={t.rows} fx={fx} root={root} /> : null)}
    </div>
  );
}

export default function Scene({ lesson, state, fx = {} }) {
  const root = useRef(null);
  return (
    <div ref={root} className="cx-scene" data-scene={lesson.scene} data-testid="cx-scene">
      {lesson.scene === 'arch'
        ? <ArchScene s={state} fx={fx} root={root} arch={lesson.arch} />
        : <TablesScene s={state} fx={fx} root={root} />}
    </div>
  );
}

