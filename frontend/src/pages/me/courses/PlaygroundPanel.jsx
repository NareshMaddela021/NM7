// nm7 Courses, the lesson page's side playground (PR L2). Computers (1024 px and wider): the lesson on the left, the
// matching playground on the right (lib/lessons/playground.js: SQL editor, coding editor, Excel sheet, request tester,
// Git practice terminal; none for Aptitude and AI basics). The divider drags (or Left / Right while it has focus) to
// change the width; Hide playground in the lesson toolbar hides it and Show playground brings it back; this browser
// remembers both (localStorage, wrapped: a private window just does not remember). While it shows, Lesson info starts
// closed (its button opens it again). Phones and small screens: the playground is a tab next to the lesson. Focus mode
// keeps the playground; full screen (LessonFullV2.jsx) is the lesson alone, and the playground is back as it was on
// leaving it. Each playground is its own chunk (pg/), loaded only when it is on screen.
import { Suspense, lazy, useCallback, useState } from 'react';
import { IcColumns, IcX } from '../../../components/icons';
import { useMedia } from '../../../lib/useMedia';
import { lazyRetry } from '../../../lib/chunks';
import { PG_WIDTH, clampWidth, playgroundKind, readPg, savePg, widthAt } from '../../../lib/lessons/playground';
import { PLAYGROUND_STRINGS } from '../../../lib/lessons/playgroundStrings';
import { translate, useLang } from '../../../lib/i18n';

export const PG_WIDE = '(min-width: 1024px)';

const BODIES = {
  sql: lazy(lazyRetry(() => import('./pg/SqlPlayground'))),
  code: lazy(lazyRetry(() => import('./pg/CodePlayground'))),
  excel: lazy(lazyRetry(() => import('./pg/ExcelPlayground'))),
  web: lazy(lazyRetry(() => import('./pg/WebPlayground'))),
  git: lazy(lazyRetry(() => import('./pg/GitPlayground'))),
};

/** The page's (key, vars) => text with the playground's own words (pg.*) added. */
export function usePgT(t) {
  const [, lang] = useLang();
  return (k, v) => (k.startsWith('pg.') ? translate(lang, k, v, PLAYGROUND_STRINGS) : t(k, v));
}

/** The playground's state on one lesson page: { kind, mode: 'none' | 'side' | 'hidden' | 'tab', width, tab, ... }. */
export function usePlayground(lesson) {
  const kind = playgroundKind(lesson);
  const wide = useMedia(PG_WIDE);
  const [saved, setSaved] = useState(readPg);
  const [tab, setTab] = useState('lesson');
  const setHidden = useCallback((hidden) => setSaved((s) => { const n = { ...s, hidden }; savePg(n); return n; }), []);
  const setWidth = useCallback((w, keep = true) => setSaved((s) => { const n = { ...s, width: clampWidth(w) }; if (keep) savePg(n); return n; }), []);
  const mode = !kind ? 'none' : wide ? (saved.hidden ? 'hidden' : 'side') : 'tab';
  const shownTab = mode === 'tab' ? tab : 'lesson';
  return { kind, mode, width: saved.width, setHidden, setWidth, tab: shownTab, setTab, lessonHidden: shownTab === 'playground' };
}

/** The lesson's own pane: a tab panel on phones (hidden while the Playground tab is open). */
export const lessonPane = (pg) => (pg.mode === 'tab'
  ? { id: 'cx-main', role: 'tabpanel', 'aria-labelledby': 'pg-tab-lesson', hidden: pg.lessonHidden || undefined }
  : {});

/** In the lesson toolbar (computers): Hide playground / Show playground. */
export function PlaygroundToggle({ pg, t: pageT }) {
  const t = usePgT(pageT);
  if (pg.mode !== 'side' && pg.mode !== 'hidden') return null;
  const on = pg.mode === 'side';
  return (
    <button type="button" className="btn btn-outline cx-tool" aria-pressed={on} onClick={() => pg.setHidden(on)} data-testid="pg-toggle">
      <IcColumns size={16} /><span>{on ? t('pg.hide') : t('pg.show')}</span>
    </button>
  );
}

/** Phones: Lesson | Playground tabs above the lesson. */
export function PlaygroundTabs({ pg, t: pageT }) {
  const t = usePgT(pageT);
  if (pg.mode !== 'tab') return null;
  const tab = (id, label) => (
    <button type="button" role="tab" id={`pg-tab-${id}`} aria-selected={pg.tab === id} aria-controls={id === 'lesson' ? 'cx-main' : 'pg-panel'} className="pg-tab" onClick={() => pg.setTab(id)} data-testid={`pg-tab-${id}`}>{label}</button>
  );
  return <div className="pg-tabs" role="tablist" aria-label={t('pg.tabs')} data-testid="pg-tabs">{tab('lesson', t('pg.lesson'))}{tab('playground', t('pg.title'))}</div>;
}

/** The divider (computers) and the playground itself: beside the lesson, or the Playground tab's page on phones. */
export function PlaygroundSide({ pg, lesson, t: pageT }) {
  const t = usePgT(pageT);
  const side = pg.mode === 'side';
  if (!side && !(pg.mode === 'tab' && pg.tab === 'playground')) return null;
  const Body = BODIES[pg.kind];
  const drag = (e) => {
    const row = e.currentTarget.parentElement;
    if (!row) return;
    e.preventDefault();
    const el = e.currentTarget;
    try { el.setPointerCapture?.(e.pointerId); } catch { /* not supported */ }
    const move = (ev) => pg.setWidth(widthAt(ev.clientX, row.getBoundingClientRect()), false);
    const up = (ev) => {
      el.removeEventListener('pointermove', move);
      el.removeEventListener('pointerup', up);
      el.removeEventListener('pointercancel', up);
      pg.setWidth(widthAt(ev.clientX, row.getBoundingClientRect()));
    };
    el.addEventListener('pointermove', move);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
  };
  const onKey = (e) => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault(); // the lesson's own Left / Right (step through) waits
    pg.setWidth(pg.width + (e.key === 'ArrowLeft' ? PG_WIDTH.step : -PG_WIDTH.step));
  };
  return (
    <>
      {side && (
        <div className="pg-divider" role="separator" aria-orientation="vertical" aria-label={t('pg.resize')} aria-controls="pg-panel" tabIndex={0}
          aria-valuemin={PG_WIDTH.min} aria-valuemax={PG_WIDTH.max} aria-valuenow={pg.width} onPointerDown={drag} onKeyDown={onKey} data-testid="pg-divider" />
      )}
      <aside id="pg-panel" className="mcard cx-pg-side" role={side ? 'complementary' : 'tabpanel'} aria-labelledby={side ? 'pg-h' : 'pg-tab-playground'}
        style={side ? { '--pg-w': `${pg.width}%` } : undefined} data-mode={side ? 'side' : 'tab'} data-kind={pg.kind} data-testid="pg-panel">
        <div className="pg-head">
          <h2 className="mcard-title" id="pg-h">{t('pg.title')}</h2>
          {side && <button type="button" className="btn btn-ghost pg-close" aria-label={t('pg.hide')} title={t('pg.hide')} onClick={() => pg.setHidden(true)} data-testid="pg-close"><IcX size={18} /></button>}
        </div>
        <p className="xs muted">{t(`pg.${pg.kind}`)}</p>
        <Suspense fallback={<div className="cx-wait-part" style={{ minHeight: 240 }} aria-busy="true" data-testid="pg-loading" />}>
          <Body lesson={lesson} t={t} />
        </Suspense>
      </aside>
    </>
  );
}
