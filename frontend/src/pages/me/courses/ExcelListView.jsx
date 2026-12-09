// nm7 Courses, Excel for data analysts (E2): the drop-down list a cell gets with Data validation, drawn under the sheet
// from a snapshot's view { kind: 'list', cell, items, from?, at?, bad? } (recorder action "dropdown",
// lib/excel/actionsE2.js): the allowed items, the one being picked, or the stop message for a value not in the list.
import { IcAlert, IcCheck, IcChevronDown } from '../../../components/icons';
import '../../../styles/excel-e2.css';

export default function ExcelListView({ view, t }) {
  return (
    <div className="xl-list" data-testid="xl-list" role="group" aria-label={t('xl.listIn', { c: view.cell })}>
      <p className="xl-list-head small">
        <IcChevronDown size={16} />
        <strong>{t('xl.listIn', { c: view.cell })}</strong>
        {view.from && <span className="muted">{t('xl.listFrom', { r: view.from })}</span>}
      </p>
      <ul className="xl-list-items">
        {view.items.map((x, k) => (
          <li key={k} data-on={k === view.at ? '' : undefined}>
            {k === view.at && <IcCheck size={14} />}<span>{x}</span>
          </li>
        ))}
      </ul>
      {view.bad !== undefined && (
        <p className="xl-list-bad small" role="alert"><IcAlert size={16} /><span>{t('xl.listStop', { v: view.bad })}</span></p>
      )}
    </div>
  );
}
