// SQL course mode (PR CM1): the full-height dark navy course sidebar. The header: Course, SQL step by step, "X of N
// done", 10 chapters, the total time and a bar. Then the rows: Start here, Chapter 1..10 and Course exam, each with its
// time and Completed (green) or "x/y done"; the exam row says Locked until every chapter is complete (PR #593). A click
// opens or closes a row (several can be open). The row holding the item on screen opens when the student arrives in it;
// after that each row keeps what the student chose while they move through items (a row they opened or closed stays
// so), remembered for this course in this browser (ROWS_KEY), so a pick or Next unit never flips a row by itself. The menu opens scrolled to the
// item on screen (only when it is out of sight, so a pick never makes the list jump). Inside, the items
// sit on a vertical timeline: a dot (a green tick when done), the type icon (video, read, pen, code, lock), the name,
// and the time (a video's real length, or none until it is known: B5). On a
// phone it slides in over the page (Esc or a pick closes).
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcBookOpen, IcChevronRight, IcClock, IcCode, IcLock, IcPen, IcVideo, IcX } from '../../../../components/icons';
import { countOf, itemTime, timeText } from './items';

const ICONS = { video: IcVideo, read: IcBookOpen, pen: IcPen, code: IcCode, lock: IcLock };
export const ROWS_KEY = 'nm7-sqlcourse-rows'; // { rowId: true (open) | false (closed) }: the student's own choices
const readRows = (key) => { try { const v = JSON.parse(localStorage.getItem(key) || '{}'); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; } catch { return {}; } };
const saveRows = (key, v) => { try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* not remembered */ } };

/** Scrolls the list so the item on screen is in sight (centred), only when it is not already fully in sight. */
export function scrollToCurrent(list, el) {
  if (!list || !el) return;
  const a = list.getBoundingClientRect();
  const b = el.getBoundingClientRect();
  if (b.top >= a.top && b.bottom <= a.bottom) return;
  list.scrollTop += (b.top - a.top) - (a.height - b.height) / 2;
}

function ItemRow({ item, done, now, locked, onPick }) {
  const Icon = ICONS[item.icon] || IcBookOpen;
  const inner = (
    <>
      <span className="cm-dot" aria-hidden="true" />
      <span className="cm-item-name">
        <span>{item.title}</span>
        <Icon size={15} className="cm-type" />
      </span>
      {itemTime(item) ? <span className="cm-item-time" data-testid={`cm-time-${item.key}`}><IcClock size={11} />{itemTime(item)}</span> : null}
      {done && <span className="sr-only">Done</span>}
    </>
  );
  const cls = `cm-item${done ? ' cm-item-done' : ''}${locked ? ' cm-item-lock' : ''}${now ? ' cm-item-on' : ''}`;
  return (
    <li>
      <Link className={cls} to={item.path} onClick={onPick} data-done={done || undefined} aria-current={now ? 'page' : undefined} data-testid={`cm-item-${item.key}`}>{inner}</Link>
    </li>
  );
}

/** rowsKey and startLabel: the course's own (PLAN DSA-BEGINNER: courseConfig.js), SQL's when left out. */
export default function CourseSidebar({ title, start = null, rows, items, isDone, exam, current, open, phone, onClose, rowsKey = ROWS_KEY, startLabel = 'Start here · What is SQL?' }) {
  const here = items.find((i) => i.key === current)?.group || null;
  // the student's choices per row; a row never chosen is open when it holds the item on screen
  const arrive = (c, id) => { if (!id || c[id] !== false) return c; const { [id]: _closed, ...rest } = c; return rest; };
  const [chosen, setChosen] = useState(() => arrive(readRows(rowsKey), here));
  const [hereWas, setHereWas] = useState(here);
  if (hereWas !== here) { // arriving in another row opens it; moving inside a row changes nothing
    setHereWas(here);
    setChosen((c) => arrive(c, here));
  }
  useEffect(() => { saveRows(rowsKey, chosen); }, [rowsKey, chosen]);
  const isOpenRow = (id) => (id in chosen ? !!chosen[id] : id === here);
  const nav = useRef(null);
  useEffect(() => { // in sight when the menu opens and when the item on screen changes
    if (open && current) scrollToCurrent(nav.current, nav.current?.querySelector('[aria-current="page"]'));
  }, [open, current]);
  useEffect(() => {
    if (!phone || !open) return undefined;
    const onKey = (e) => { if (e.key === 'Escape') { e.preventDefault(); onClose?.(); } };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [phone, open, onClose]);
  const toggle = (id) => setChosen((c) => ({ ...c, [id]: !isOpenRow(id) }));
  const all = countOf(items, isDone);
  const chapters = rows.filter((r) => Number.isInteger(r.n)).length; // (chapter 0 too: PLAN PY)
  const pct = all.total ? Math.round((all.done / all.total) * 100) : 0;
  const pick = phone ? onClose : undefined;
  const examLocked = !!exam?.locked && !exam?.passed;
  return (
    <>
      {phone && open && <button type="button" className="cm-backdrop" aria-label="Close the course menu" onClick={onClose} data-testid="cm-backdrop" />}
      <nav id="cm-side" ref={nav} className="cm-side" aria-label="Course contents" data-open={open ? 'true' : 'false'} data-phone={phone || undefined} hidden={!open && !phone} data-testid="cm-sidebar">
        <div className="cm-side-head">
          <div className="cm-side-top">
            <span className="cm-side-kicker">Course</span>
            {phone && <button type="button" className="cm-side-close" onClick={onClose} aria-label="Close the course menu" data-testid="cm-side-close"><IcX size={16} /></button>}
          </div>
          <strong className="cm-side-title">{title}</strong>
          <span className="cm-side-sum" data-testid="cm-summary">{all.done} of {all.total} done · {chapters} chapters · {timeText(all.minutes)}</span>
          <span className="cm-bar" role="progressbar" aria-valuemin={0} aria-valuemax={all.total} aria-valuenow={all.done} aria-label="Course progress" data-testid="cm-bar"><span style={{ width: `${pct}%` }} /></span>
          {start && (
            <p className="cm-side-start" data-testid="cm-side-start">
              <Link to={start.first} onClick={pick} data-testid="cm-start-ch0">{start.note}</Link>{' '}
              <span>Already code? <Link to={start.check} onClick={pick} data-testid="cm-start-check">Take the quick check</Link> to skip it.</span>
            </p>
          )}
        </div>
        <ol className="cm-rows">
          {rows.map((r) => {
            const isExam = r.id === 'exam';
            const isStart = r.id === 'start';
            const c = countOf(r.items, isDone);
            const complete = c.total > 0 && c.done === c.total;
            const isOpen = isOpenRow(r.id);
            const status = isExam
              ? (exam?.passed ? <span className="cm-row-ok">Completed</span> : examLocked ? <span className="cm-row-lock" data-testid="cm-exam-locked">Locked</span> : <span>Open</span>)
              : isStart ? <span data-testid="cm-row-status-start">{complete ? <span className="cm-row-ok">Completed</span> : 'Begin with this'}</span>
                : complete ? <span className="cm-row-ok" data-testid={`cm-row-status-${r.id}`}>Completed</span> : <span data-testid={`cm-row-status-${r.id}`}>{c.done}/{c.total} done</span>;
            const label = isStart ? startLabel : Number.isInteger(r.n) ? `Chapter ${r.n} · ${r.title}` : r.title;
            return (
              <li key={r.id} className="cm-row" data-open={isOpen || undefined} data-complete={complete || undefined} data-current={here === r.id || undefined}>
                <button type="button" className="cm-topic" aria-expanded={isOpen} onClick={() => toggle(r.id)} data-testid={`cm-row-${r.id}`}>
                  <span className="cm-topic-text">
                    <span className="cm-topic-title">{label}</span>
                    <small className="cm-topic-meta"><IcClock size={11} />{timeText(c.minutes)} · {status}</small>
                  </span>
                  <IcChevronRight size={14} className="cm-chev" />
                </button>
                {isOpen && (
                  <ol className="cm-items" data-testid={`cm-items-${r.id}`}>
                    {r.items.map((it) => <ItemRow key={it.key} item={it} done={isDone(it)} now={it.key === current} locked={isExam && examLocked} onPick={pick} />)}
                  </ol>
                )}
              </li>
            );
          })}
        </ol>
      </nav>
    </>
  );
}
