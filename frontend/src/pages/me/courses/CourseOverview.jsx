// nm7 Courses, the course page's overview (PR L2): About this course (the course's intro), What you'll learn (5 or 6
// points), total hours with how they are worked out, This course includes (real counts from the lesson files and their
// extras, only what exists), the 6 step dots of each lesson (from the 6-step lesson's step records) and Download all
// cheat sheets (one PDF per chapter, made in this browser; the PDF writer loads only when a Download is pressed;
// chapters without cheat sheets yet say Coming soon). The numbers come from lib/lessons/overview.js. This file is its own
// chunk, loaded by the course page after its first paint (with its words, lib/lessons/overviewStrings.js), so the
// course page itself stays as small as before.
import { useEffect, useState } from 'react';
import { IcBook, IcCap, IcCheck, IcClock, IcDownload, IcEdit, IcFile, IcPlay, IcStar, IcTarget } from '../../../components/icons';
import { STEPS, chapterSheets, courseHours, courseIncludes, lessonDots, loadCourseWords, stepTotals } from '../../../lib/lessons/overview';
import { OVERVIEW_STRINGS } from '../../../lib/lessons/overviewStrings';
import { translate, useLang } from '../../../lib/i18n';

const INC_ICON = { lessons: IcBook, videos: IcPlay, cheatSheets: IcFile, quizzes: IcStar, assignments: IcEdit, chapterQuizzes: IcTarget, exam: IcClock, certificate: IcCap };
/** The page's (key, vars) => text, with the overview's own words (co.*) added. */
function useOT(t) {
  const [, lang] = useLang();
  return (k, v) => (k.startsWith('co.') ? translate(lang, k, v, OVERVIEW_STRINGS) : t(k, v));
}
const fmtHours = (h) => (Number.isInteger(h) ? String(h) : h.toFixed(1));

/** The course's About and What you'll learn words (content/courses/<course>/overview.json): undefined while they load,
 *  null when the course has none. */
function useCourseWords(id) {
  const [w, setW] = useState(undefined);
  useEffect(() => {
    let on = true;
    setW(undefined);
    loadCourseWords(id).then((x) => on && setW(x));
    return () => { on = false; };
  }, [id]);
  return w;
}

/** About this course, What you'll learn, total hours (and how) and This course includes. */
export function CourseAbout({ course, t: pageT }) {
  const t = useOT(pageT);
  const hours = courseHours(course);
  const inc = courseIncludes(course);
  const words = useCourseWords(course.id);
  return (
    <section className="co-about" data-testid="co-about">
      {words === undefined
        ? <div className="mcard co-about-main co-about-wait" aria-busy="true" data-testid="co-about-loading" />
        : words && (
          <div className="mcard stack g12 co-about-main">
            {words.intro && (
              <>
                <h2 className="mcard-title">{t('co.about')}</h2>
                <p className="co-intro" data-testid="co-intro">{words.intro}</p>
              </>
            )}
            {words.learn?.length > 0 && (
              <>
                <h3 className="co-h">{t('co.learn')}</h3>
                <ul className="co-learn" data-testid="co-learn">
                  {words.learn.map((x) => <li key={x}><IcCheck size={16} /><span>{x}</span></li>)}
                </ul>
              </>
            )}
          </div>
        )}
      <aside className="mcard mcard-flat stack g12 co-inc" aria-labelledby="co-inc-h" data-testid="co-includes">
        {hours.minutes > 0 && (
          <div className="stack g4">
            <strong className="row g8 co-hours" data-testid="co-hours"><IcClock size={18} />{t(hours.hours === 1 ? 'co.hours.one' : 'co.hours', { n: fmtHours(hours.hours) })}</strong>
            <details className="co-how" data-testid="co-hours-how">
              <summary className="xs">{t('co.hoursHow')}</summary>
              <ul className="xs muted">
                {hours.parts.map((p) => <li key={p.key} data-testid={`co-hours-${p.key}`}>{t(`co.part.${p.key}`, { n: p.n, e: p.each, t: p.minutes })}</li>)}
              </ul>
              <p className="xs muted">{t('co.hoursSum', { m: hours.minutes })}</p>
            </details>
          </div>
        )}
        <h3 className="co-h" id="co-inc-h">{t('co.includes')}</h3>
        <ul className="co-inc-list">
          {inc.map(({ key, n }) => {
            const Ic = INC_ICON[key] || IcCheck;
            return <li key={key} data-testid={`co-inc-${key}`}><Ic size={16} /><span>{t(`co.inc.${key}`, { n })}</span></li>;
          })}
        </ul>
      </aside>
    </section>
  );
}

/** A lesson's 6 step dots: filled when done, outlined when still to do, a dash when the lesson does not have the step. */
export function StepDots({ course, lesson, saved, complete, t: pageT }) {
  const t = useOT(pageT);
  const dots = lessonDots(course, lesson, saved, complete);
  const has = dots.filter((d) => d.has);
  const label = t('co.dots', { d: has.filter((d) => d.done).length, n: has.length });
  return (
    <span className="co-dots" role="img" aria-label={label} title={label} data-testid={`co-dots-${lesson.id}`}>
      {dots.map((d) => {
        const name = t(`co.step.${d.step}`);
        return <span key={d.step} className="co-dot" data-step={d.step} data-state={!d.has ? 'none' : d.done ? 'done' : 'todo'} title={t(!d.has ? 'co.stepNone' : d.done ? 'co.stepDone' : 'co.stepTodo', { s: name })} />;
      })}
    </span>
  );
}

/** x of y lesson steps done, under the course's progress bar. */
export function StepCount({ course, steps, done, t: pageT }) {
  const t = useOT(pageT);
  const st = stepTotals(course, steps, done);
  if (!st.total) return null;
  return <span className="xs muted" data-testid="co-steps">{t('co.steps', { d: st.done, n: st.total })}</span>;
}

/** The dots' key, once, above the chapters. */
export function DotsKey({ t: pageT }) {
  const t = useOT(pageT);
  return (
    <p className="xs muted row g8 wrap co-dots-key" data-testid="co-dots-key">
      {STEPS.map((k, i) => <span key={k} className="row g4">{i + 1} {t(`co.step.${k}`)}</span>)}
    </p>
  );
}

/** Download all cheat sheets: one PDF per chapter, or Coming soon for a chapter without any yet. */
export function CheatSheets({ course, t: pageT, load = () => import('../../../lib/lessons/cheatPdf') }) {
  const t = useOT(pageT);
  const [busy, setBusy] = useState({}); // chapter id -> 'making' | 'failed'
  const download = async (ch) => {
    setBusy((b) => ({ ...b, [ch.id]: 'making' }));
    try {
      const m = await load();
      const r = await m.chapterCheatSheets(course, ch);
      if (!r.blob) throw new Error('empty');
      m.saveFile(r.blob, r.file);
      setBusy((b) => ({ ...b, [ch.id]: '' }));
    } catch {
      setBusy((b) => ({ ...b, [ch.id]: 'failed' }));
    }
  };
  return (
    <section className="mcard stack g12 co-sheets" aria-labelledby="co-sheets-h" data-testid="co-sheets">
      <div className="stack g4">
        <h2 className="mcard-title" id="co-sheets-h">{t('co.sheets')}</h2>
        <p className="small muted">{t('co.sheetsSub')}</p>
      </div>
      <ul className="co-sheet-list">
        {course.chapters.map((ch) => {
          const n = chapterSheets(course, ch).length;
          const state = busy[ch.id];
          return (
            <li key={ch.id} className="co-sheet" data-testid={`co-sheet-${ch.n}`} data-soon={n ? undefined : 'yes'}>
              <span className="co-sheet-t"><strong>{t('co.chapter', { n: ch.n, t: ch.title })}</strong>
                <span className="xs muted">{n ? t('co.sheetsN', { n }) : t('co.sheetsSoon')}</span>
              </span>
              {n > 0 && (
                <button type="button" className="btn btn-outline btn-sm" onClick={() => download(ch)} disabled={state === 'making'} data-testid={`co-pdf-${ch.n}`}>
                  <IcDownload size={14} />{state === 'making' ? t('co.making') : t('co.pdf')}
                </button>
              )}
              {state === 'failed' && <span className="xs co-fail" role="alert" data-testid={`co-pdf-failed-${ch.n}`}>{t('co.pdfFailed')}</span>}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
