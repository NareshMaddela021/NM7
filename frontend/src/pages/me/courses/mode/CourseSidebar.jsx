// SQL course mode (PR CM1): the full-height dark navy course sidebar. The header: Course, SQL step by step, "X of N
// done", 10 chapters, the total time and a bar. Then the rows: Start here, Chapter 1..10 and Course exam, each with its
// time and Completed (green) or "x/y done"; the exam row says Locked until every chapter is complete (PR #593). A click
// opens or closes a row (several can be open; the row holding the item on screen opens by itself). Inside, the items
// sit on a vertical timeline: a dot (a green tick when done), the type icon (video, read, pen, code, lock), the name,
// a New or Moved badge on a lesson's Video, and the time. On a phone it slides in over the page (Esc or a pick closes).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcBook, IcCheck, IcChevronDown, IcChevronRight, IcClock, IcCode, IcEdit, IcLock, IcVideo, IcX } from '../../../../components/icons';
import { countOf, timeText } from './items';

const ICONS = { video: IcVideo, read: IcBook, pen: IcEdit, code: IcCode, lock: IcLock };
const BADGE = { new: 'New', moved: 'Moved' };

function ItemRow({ item, done, now, locked, onPick }) {
  const Icon = ICONS[item.icon] || IcBook;
  const inner = (
    <>
      <span className="cm-dot" data-done={done || undefined} aria-hidden="true">{done ? <IcCheck size={12} /> : null}</span>
      <Icon size={15} className="cm-type" />
      <span className="cm-item-name">{item.title}</span>
      {item.badge && <span className={`cm-badge cm-badge-${item.badge}`} data-testid={`cm-badge-${item.key}`}>{BADGE[item.badge]}</span>}
      <span className="cm-item-time"><IcClock size={11} />{timeText(item.minutes)}</span>
      {done && <span className="sr-only">Done</span>}
    </>
  );
  if (locked) return <li><span className="cm-item cm-item-off" aria-disabled="true" data-testid={`cm-item-${item.key}`}>{inner}<span className="sr-only">Locked</span></span></li>;
  return (
    <li>
      <Link className="cm-item" to={item.path} onClick={onPick} data-done={done || undefined} aria-current={now ? 'page' : undefined} data-testid={`cm-item-${item.key}`}>{inner}</Link>
    </li>
  );
}

export default function CourseSidebar({ title, rows, items, isDone, exam, current, open, phone, onClose }) {
  const here = items.find((i) => i.key === current)?.group || null;
  const [openRows, setOpenRows] = useState(() => new Set(here ? [here] : ['start']));
  useEffect(() => { if (here) setOpenRows((s) => (s.has(here) ? s : new Set([...s, here]))); }, [here]);
  useEffect(() => {
    if (!phone || !open) return undefined;
    const onKey = (e) => { if (e.key === 'Escape') { e.preventDefault(); onClose?.(); } };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [phone, open, onClose]);
  const toggle = (id) => setOpenRows((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const all = countOf(items.filter((i) => i.kind !== 'exam'), isDone);
  const chapters = rows.filter((r) => r.n).length;
  const pct = all.total ? Math.round((all.done / all.total) * 100) : 0;
  const pick = phone ? onClose : undefined;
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
          <span className="cm-side-sum" data-testid="cm-summary">{all.done} of {all.total} done</span>
          <span className="cm-side-meta"><span>{chapters} chapters</span><span><IcClock size={12} />{timeText(all.minutes)}</span></span>
          <span className="cm-bar" role="progressbar" aria-valuemin={0} aria-valuemax={all.total} aria-valuenow={all.done} aria-label="Course progress" data-testid="cm-bar"><span style={{ width: `${pct}%` }} /></span>
        </div>
        <ol className="cm-rows">
          {rows.map((r) => {
            const isExam = r.id === 'exam';
            const c = countOf(r.items, isDone);
            const complete = c.total > 0 && c.done === c.total;
            const isOpen = openRows.has(r.id);
            const locked = isExam && exam?.locked && !exam?.passed;
            const status = isExam
              ? (exam?.passed ? <span className="cm-row-ok">Completed</span> : locked ? <span className="cm-row-lock"><IcLock size={12} />Locked</span> : <span className="cm-row-count">Open</span>)
              : complete ? <span className="cm-row-ok" data-testid={`cm-row-status-${r.id}`}>Completed</span> : <span className="cm-row-count" data-testid={`cm-row-status-${r.id}`}>{c.done}/{c.total} done</span>;
            return (
              <li key={r.id} className="cm-row" data-open={isOpen || undefined} data-complete={complete || undefined} data-current={here === r.id || undefined}>
                <button type="button" className="cm-row-btn" aria-expanded={isOpen} onClick={() => toggle(r.id)} data-testid={`cm-row-${r.id}`}>
                  {isOpen ? <IcChevronDown size={14} /> : <IcChevronRight size={14} />}
                  <span className="cm-row-text">
                    <span className="cm-row-title">{r.n ? <><span className="cm-row-n">Chapter {r.n}</span>{r.title}</> : r.title}</span>
                    <span className="cm-row-meta"><span className="cm-row-time"><IcClock size={11} />{timeText(c.minutes)}</span>{status}</span>
                  </span>
                </button>
                {isOpen && (
                  <ol className="cm-items" data-testid={`cm-items-${r.id}`}>
                    {isExam && locked && (
                      <li className="cm-exam-note" data-testid="cm-exam-locked">Finish all chapters to open the exam. {exam.chapters_done ?? 0} of {exam.chapters_total ?? chapters} chapters complete.</li>
                    )}
                    {r.items.map((it) => <ItemRow key={it.key} item={it} done={isDone(it)} now={it.key === current} locked={false} onPick={pick} />)}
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
