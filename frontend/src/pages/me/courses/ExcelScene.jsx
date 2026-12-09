// nm7 Courses, Excel for data analysts: the Step through scene. It shows one stored snapshot (lib/excel/play.js plays
// them in order): the formula bar with coloured references, the sheet (ExcelGrid.jsx: outlines, arrows, fill box,
// padlocks, marks, filters, frozen rows), any extra views (excelViews.js: E3's pivot tables and charts) and the "How
// Excel works it out" tracker. Under it: Download this sheet (.xlsx), made in the browser from the lesson's sheet, and
// the Google Sheets note when the lesson has one.
import { useState } from 'react';
import { IcDownload, IcInfo } from '../../../components/icons';
import { FormulaBar, SheetGrid, Tracker } from './ExcelGrid';
import { XL_VIEWS } from './excelViews';
import '../../../styles/excel.css';

/** Download this sheet (.xlsx): the writer loads only when pressed. */
export function DownloadSheet({ spec, file, t, testid = 'xl-download' }) {
  const [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true);
    try { (await import('../../../lib/excel/xlsx')).downloadSheet(spec, file); } finally { setBusy(false); }
  };
  return (
    <button type="button" className="btn btn-outline xl-dl" onClick={go} disabled={busy} data-testid={testid}>
      <IcDownload size={16} />{t('xl.download')}
    </button>
  );
}

/** The Google Sheets difference, when there is one. */
export function SheetsNote({ text, t }) {
  if (!text) return null;
  return <p className="xl-note small" data-testid="xl-sheets-note"><IcInfo size={16} /><span><strong>{t('xl.sheetsNote')}:</strong> {text}</span></p>;
}

export default function ExcelScene({ lesson, frame, t }) {
  const s = frame || lesson.start;
  return (
    <div className="xl-scene" data-testid="cx-scene" data-scene="excel">
      <FormulaBar bar={s.bar} keyName={s.key} t={t} />
      <SheetGrid snap={s} view={lesson.view} t={t} label={lesson.title} />
      {(s.views || []).map((v, k) => { const V = XL_VIEWS[v.kind]; return V ? <V key={k} view={v} snap={s} t={t} /> : null; })}
      <Tracker trk={s.trk} t={t} />
    </div>
  );
}
