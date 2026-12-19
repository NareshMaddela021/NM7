// SQL course mode (PR CM1): the full-height dark navy course sidebar. The header: Course, SQL step by step, "X of N
// done", 10 chapters, the total time and a bar. Then the rows: Start here, Chapter 1..10 and Course exam, each with its
// time and Completed (green) or "x/y done"; the exam row says Locked until every chapter is complete (PR #593). A click
// opens or closes a row (several can be open; the row holding the item on screen opens by itself). Inside, the items
// sit on a vertical timeline: a dot (a green tick when done), the type icon (video, read, pen, code, lock), the name,
// a New or Moved badge on a lesson's Video, and the time (a video's real length, or none until it is known: B5). On a phone it slides in over the page (Esc or a pick closes).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcBookOpen, IcChevronRight, IcClock, IcCode, IcLock, IcPen, IcVideo, IcX } from '../../../../components/icons';
import { countOf, itemTime, timeText } from './items';

const ICONS = { video: IcVideo, read: IcBookOpen, pen: IcPen, code: IcCode, lock: IcLock };
const BADGE = { new: 'New', moved: 'Moved' };

function ItemRow({ item, done, now, locked, onPick }) {
  const Icon = ICONS[item.icon] || IcBookOpen;
  const inner = (
    <>
      <span className="cm-dot" aria-hidden="true" />
      <span className="cm-item-name">
        <span>{item.title}{item.badge && <span className={`cm-badge cm-badge-${item.badge}`} data-testid={`cm-badge-${item.key}`}>{BADGE[item.badge]}</span>}</span>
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

export default function CourseSidebar({ title, rows, items, isDone, exam, current, open, phone, onClose }) {
  const here = items.find((i) => i.key === current)?.group || null;
  const [openRows, setOpenRows] = useState(() => new Set(here ? ['start', here] : ['start']));
  useEffect(() => { if (here) setOpenRows((s) => (s.has(here) ? s : new Set([...s, here]))); }, [here]);
  useEffect(() => {
    if (!phone || !open) return undefined;
    const onKey = (e) => { if (e.key === 'Escape') { e.preventDefault(); onClose?.(); } };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [phone, open, onClose]);
  const toggle = (id) => setOpenRows((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const all = countOf(items, isDone);
  const chapters = rows.filter((r) => r.n).length;
  const pct = all.total ? Math.round((all.done / all.total) * 100) : 0;
  const pick = phone ? onClose : undefined;
  const examLocked = !!exam?.locked && !exam?.passed;
  return (
    <>
      {phone && open && <button type="button" className="cm-backdrop" aria-label="Close the course menu" onClick={onClose} data-testid="cm-backdrop" />}
      <nav id="cm-side" className="cm-side" aria-label="Course contents" data-open={open ? 'true' : 'false'} data-phone={phone || undefined} hidden={!open && !phone} data-testid="cm-sidebar">
        <div className="cm-side-head">
          <div className="cm-side-top">
            <span className="cm-side-kicker">Course</span>
            {phone && <button type="button" className="cm-side-close" onClick={onClose} aria-label="Close the course menu" data-testid="cm-side-close"><IcX size={16} /></button>}
          </div>
          <strong className="cm-side-title">{title}</strong>
          <span className="cm-side-sum" data-testid="cm-summary">{all.done} of {all.total} done · {chapters} chapters · {timeText(all.minutes)}</span>
          <span className="cm-bar" role="progressbar" aria-valuemin={0} aria-valuemax={all.total} aria-valuenow={all.done} aria-label="Course progress" data-testid="cm-bar"><span style={{ width: `${pct}%` }} /></span>
        </div>
        <ol className="cm-rows">
          {rows.map((r) => {
            const isExam = r.id === 'exam';
            const isStart = r.id === 'start';
            const c = countOf(r.items, isDone);
            const complete = c.total > 0 && c.done === c.total;
            const isOpen = openRows.has(r.id);
            const status = isExam
              ? (exam?.passed ? <span className="cm-row-ok">Completed</span> : examLocked ? <span className="cm-row-lock" data-testid="cm-exam-locked">Locked</span> : <span>Open</span>)
              : isStart ? <span data-testid="cm-row-status-start">{complete ? <span className="cm-row-ok">Completed</span> : 'Begin with this'}</span>
                : complete ? <span className="cm-row-ok" data-testid={`cm-row-status-${r.id}`}>Completed</span> : <span data-testid={`cm-row-status-${r.id}`}>{c.done}/{c.total} done</span>;
            const label = isStart ? 'Start here · What is SQL?' : r.n ? `Chapter ${r.n} · ${r.title}` : r.title;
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
