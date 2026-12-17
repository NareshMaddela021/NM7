// nm7 Courses, PR L6-SQL: the lesson intro card and the topic intro (format: content/courses/EXTRAS.md). Their own
// chunk, loaded by the lesson page for a lesson that has an intro, and by the topic intro page.
// - LessonIntroCard: "What is X?" in about a minute, above the step bar: the one-line definition, when to use it, a
//   tiny picture, a real example, You need (earlier lessons, linked) and Used in. Got it records the Intro step; once
//   read it folds to one line that opens again.
// - TopicIntroBody: the chapter's topic intro: What is it?, Why do we need it?, a real-life example, See it (small
//   tables, lines for the matches, the result and the SQL), the types in one line each with a small picture where it
//   fits, key words, In this chapter (the lessons, the chapter quiz, the grand assignment), "I've read this, start
//   lesson N.1" and Download as PDF (made in the browser; jsPDF loads only on the click).
// Pictures are data drawn by the SQL scene engine (lib/lessons/extras/picture.js, the same Scene as Step through).
import { useId, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcBook, IcCheck, IcCheckCircle, IcChevronDown, IcDownload, IcStar } from '../../../components/icons';
import { lessonInfo, lessonPath } from '../../../lib/lessons';
import { pictureState } from '../../../lib/lessons/extras/picture';
import { hasQuiz } from '../../../lib/lessons/quiz';
import Scene from './Scene';
import '../../../styles/course-intros.css';

const TABLES = { scene: 'tables' };

/** A picture drawn by the scene engine, at its end state (no movement), with its caption. */
export function IntroPicture({ pic, small = false, t }) {
  const state = useMemo(() => { try { return pictureState(pic); } catch { return null; } }, [pic]);
  if (!state) return null;
  return (
    <figure className={`ix-pic${small ? ' ix-pic-small' : ''}`} data-testid="ix-pic">
      <div className="ix-pic-scene" role="img" aria-label={pic.caption || t('ix.picture')}>
        <Scene lesson={TABLES} state={state} />
      </div>
      {pic.caption && <figcaption className="small muted">{pic.caption}</figcaption>}
    </figure>
  );
}

/** "You need": the earlier lessons, linked when they are live. */
function Needs({ course, ids, t }) {
  const list = ids.map((id) => lessonInfo(course, id)).filter(Boolean);
  if (!list.length) return null;
  return (
    <p className="ix-meta" data-testid="ix-needs">
      <strong>{t('ix.youNeed')}:</strong>{' '}
      {list.map((l, k) => (
        <span key={l.id}>
          {k > 0 && ', '}
          {l.live ? <Link to={lessonPath(course, l.id)}>{l.chapter}.{l.n} {l.title}</Link> : `${l.chapter}.${l.n} ${l.title}`}
        </span>
      ))}
    </p>
  );
}

/** The lesson intro card. `read`: the Intro step is done (the card folds to one line); `onRead`: Got it. */
export function LessonIntroCard({ intro, course, read, onRead, open: openIn, onToggle, t }) {
  const [openSelf, setOpenSelf] = useState(!read);
  const open = openIn ?? openSelf;
  const toggle = () => (onToggle ? onToggle(!open) : setOpenSelf(!open));
  const id = useId();
  const title = t('ix.whatIs', { x: intro.name });
  if (!open) {
    return (
      <section className="mcard mcard-tight ix-card ix-card-folded" data-testid="ix-card" data-read={read || undefined}>
        <span className="mchip mchip-accent">{t('ix.intro')}</span>
        <span className="ix-fold-t"><strong>{title}</strong> <span className="muted">{intro.definition}</span></span>
        {read && <span className="mchip mchip-ok ix-read"><IcCheck size={14} />{t('ix.read')}</span>}
        <button type="button" className="btn btn-ghost btn-sm" onClick={toggle} aria-expanded="false" data-testid="ix-card-show">{t('ix.show')}<IcChevronDown size={16} /></button>
      </section>
    );
  }
  return (
    <section className="mcard ix-card" aria-labelledby={id} data-testid="ix-card" data-read={read || undefined}>
      <div className="ix-card-head">
        <span className="mchip mchip-accent">{t('ix.intro')}</span>
        <h2 className="mcard-title ix-card-title" id={id}>{title}</h2>
      </div>
      <p className="ix-def" data-testid="ix-def">{intro.definition}</p>
      <div className="ix-card-grid">
        <div className="stack g8">
          <p className="ix-meta"><strong>{t('ix.when')}:</strong> {intro.when}</p>
          <p className="ix-meta"><strong>{t('ix.example')}:</strong> {intro.example}</p>
          <Needs course={course} ids={intro.needs || []} t={t} />
          <p className="ix-meta" data-testid="ix-used"><strong>{t('ix.usedIn')}:</strong> {intro.usedIn}</p>
        </div>
        <IntroPicture pic={intro.picture} small t={t} />
      </div>
      <div className="ix-actions">
        {read
          ? <span className="mchip mchip-ok"><IcCheckCircle size={14} />{t('ix.read')}</span>
          : <button type="button" className="btn btn-ink" onClick={onRead} data-testid="ix-got-it"><IcCheck size={16} />{t('ix.gotIt')}</button>}
        <button type="button" className="btn btn-ghost btn-sm" onClick={toggle} aria-expanded="true" data-testid="ix-card-hide">{t('ix.hide')}</button>
      </div>
    </section>
  );
}

/** The topic intro. `chapter`: the course.json chapter (built: lessons with n, live, title); `onStart`: the button
 *  "I've read this, start lesson N.1" (records the Topic step, then opens the lesson); `onPdf`: Download as PDF. */
export function TopicIntroBody({ intro, chapter, onStart, onPdf, pdf = 'idle', quiz = true, t }) {
  const first = chapter.lessons[0];
  const n = `${chapter.n}.${first?.n || 1}`;
  return (
    <article className="ix-topic stack g16" data-testid="ix-topic">
      <section className="mcard ix-sec">
        <h2 className="ix-h">{t('ix.whatIsIt')}</h2>
        <p className="ix-lead" data-testid="ix-what">{intro.what}</p>
        <h3 className="ix-h3">{t('ix.why')}</h3>
        <ul className="ix-list">{intro.why.map((w) => <li key={w}>{w}</li>)}</ul>
        <h3 className="ix-h3">{t('ix.realLife')}</h3>
        <p>{intro.example}</p>
      </section>
      <section className="mcard ix-sec" data-testid="ix-see">
        <h2 className="ix-h">{t('ix.seeIt')}</h2>
        <IntroPicture pic={intro.picture} t={t} />
      </section>
      <section className="mcard ix-sec" data-testid="ix-types">
        <h2 className="ix-h">{t('ix.types')}</h2>
        <ul className="ix-types">
          {intro.types.map((x) => (
            <li key={x.name} className="ix-type">
              <span><strong>{x.name}</strong>: {x.line}</span>
              {x.picture && <IntroPicture pic={x.picture} small t={t} />}
            </li>
          ))}
        </ul>
      </section>
      <section className="mcard ix-sec" data-testid="ix-keywords">
        <h2 className="ix-h">{t('ix.keywords')}</h2>
        <dl className="ix-words">
          {intro.keywords.map((w) => (
            <div key={w.word}><dt>{w.word}</dt><dd>{w.meaning}</dd></div>
          ))}
        </dl>
      </section>
      <section className="mcard ix-sec" data-testid="ix-chapter">
        <h2 className="ix-h">{t('ix.inChapter')}</h2>
        <ol className="ix-lessons">
          {chapter.lessons.map((l) => (
            <li key={l.id}><IcBook size={16} /><span>{chapter.n}.{l.n} {l.title}</span></li>
          ))}
          {quiz && <li><IcStar size={16} /><span>{t('cx.quiz')}</span></li>}
          <li data-testid="ix-grand"><IcStar size={16} /><span><strong>{t('ix.grand')}</strong>: {t('ix.grandSub')}</span></li>
        </ol>
      </section>
      <div className="ix-actions ix-actions-end">
        {first && <button type="button" className="btn btn-ink" onClick={onStart} data-testid="ix-start">{t('ix.start', { n })}<IcArrowRight size={16} /></button>}
        <button type="button" className="btn btn-outline" onClick={onPdf} disabled={pdf === 'busy'} data-testid="ix-pdf"><IcDownload size={16} />{pdf === 'busy' ? t('ix.pdfBusy') : t('ix.pdf')}</button>
        {pdf === 'failed' && <span className="small cx-feedback-wrong" role="alert">{t('ix.pdfFailed')}</span>}
      </div>
    </article>
  );
}

/** Download as PDF, with its state: idle | busy | failed. The PDF maker (and jsPDF) load on the click only. */
export function useTopicPdf(intro, course, chapter) {
  const [pdf, setPdf] = useState('idle');
  const download = async () => {
    setPdf('busy');
    try {
      const { downloadTopicPdf } = await import('../../../lib/lessons/extras/topicPdf');
      await downloadTopicPdf({ intro, course, chapter });
      setPdf('idle');
    } catch {
      setPdf('failed');
    }
  };
  return [pdf, download];
}

/** The Topic step inside a chapter's first lesson: the same topic intro, its button records the step and goes on. */
export function TopicIntroPart({ intro, course, lesson, onStart, t }) {
  const chapter = course.chapters.find((c) => c.n === lesson.chapter) || null;
  const [pdf, download] = useTopicPdf(intro, course, chapter);
  if (!chapter) return null;
  return (
    <section className="stack g12" aria-labelledby="ix-topic-h" data-testid="ix-topic-part">
      <header className="stack g4">
        <span className="small muted">{t('ix.topicOf', { n: chapter.n })}</span>
        <h2 className="mcard-title ix-h" id="ix-topic-h">{intro.name}</h2>
      </header>
      <TopicIntroBody intro={intro} chapter={chapter} onStart={onStart} onPdf={download} pdf={pdf} quiz={hasQuiz(course.id, chapter.quiz)} t={t} />
    </section>
  );
}
