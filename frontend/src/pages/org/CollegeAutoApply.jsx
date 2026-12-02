// The college dashboard's "Auto Apply and skill checks" (Drive and Campus): per batch and per student, counts and
// yes / no only (profile set up, Auto Apply on, kits ready, applications sent, skill checks passed) — never a
// student's answers or resume. The Owner turns the college default on or off.
import { useState } from 'react';
import { useLang } from '../../lib/i18n';
import { http } from '../../services/http';
import { useAction, useApi } from '../admin/live/common';
import { IcCap } from '../../components/icons';
import { ct } from '../me/collegeAutoStrings';

const COLS = [['profileDone', 'cp.profile'], ['consented', 'cp.consented'], ['kitsReady', 'cp.kits'], ['sent', 'cp.sent'], ['skillPassed', 'cp.skills']];

/** The section from GET /api/org/{id}/auto-apply (pure, so tests can draw it). */
export function CollegeAutoApplyView({ d, lang = 'en', busy = false, onToggle = () => {}, showStudents = false, setShowStudents = () => {} }) {
  const t = ct(lang);
  if (!d) return null;
  const yn = (v) => (v ? t('cp.yes') : t('cp.no'));
  return (
    <section className="mcard" aria-labelledby="cp-h" data-testid="college-auto-apply-progress">
      <header className="mcard-h"><span className="mcard-ic" aria-hidden="true"><IcCap /></span><span className="mcard-ht"><h2 id="cp-h" className="mcard-title">{t('cp.title')}</h2><span className="mcard-sub">{t('cp.sub')}</span></span></header>
      {!d.available ? <span className="small" data-testid="cp-upgrade">{t('cp.upgrade')}</span> : (
        <>
          <label className="og-toggle-row small">
            <input type="checkbox" checked={!!d.on} disabled={busy || !d.canChange} onChange={(e) => onToggle(e.target.checked)} data-testid="cp-default" />
            <span>{t('cp.default')}{!d.canChange && <> {t('cp.ownerOnly')}</>}</span>
          </label>
          {!d.on && <span className="small" data-testid="cp-off">{t('cp.off')}</span>}
          {!d.launched && <span className="small muted" data-testid="cp-not-launched">{t('cp.notLaunched')}</span>}
          {d.totals?.students ? (
            <div className="table-wrap mtable-wrap" tabIndex={0} role="region" aria-label="Table — scroll sideways to see all columns">
              <table className="table mtable small" data-testid="cp-batches">
                <thead><tr><th scope="col">{t('cp.batch')}</th><th scope="col">{t('cp.students')}</th>{COLS.map(([k, l]) => <th key={k} scope="col">{t(l)}</th>)}</tr></thead>
                <tbody>
                  {d.batches.map((b) => <tr key={b.id}><th scope="row">{b.name}</th><td>{b.students}</td>{COLS.map(([k]) => <td key={k}>{b[k]}</td>)}</tr>)}
                </tbody>
              </table>
            </div>
          ) : <span className="small muted">{t('cp.none')}</span>}
          {d.students?.length > 0 && (
            <details open={showStudents} onToggle={(e) => setShowStudents(e.currentTarget.open)}>
              <summary className="small"><strong>{t('cp.byStudent')}</strong></summary>
              <div className="table-wrap mtable-wrap" tabIndex={0} role="region" aria-label="Table — scroll sideways to see all columns">
                <table className="table mtable small" data-testid="cp-students">
                  <thead><tr><th scope="col">{t('cp.student')}</th><th scope="col">{t('cp.batch')}</th>{COLS.map(([k, l]) => <th key={k} scope="col">{t(l)}</th>)}</tr></thead>
                  <tbody>
                    {d.students.map((s) => (
                      <tr key={s.id}><th scope="row">{s.name}{s.roll && <span className="muted"> · {s.roll}</span>}</th><td>{s.group}</td>
                        <td>{yn(s.profileDone)}</td><td>{yn(s.consented)}</td><td>{s.kitsReady}</td><td>{s.sent}</td><td>{s.skillPassed}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          )}
        </>
      )}
    </section>
  );
}

export default function CollegeAutoApply({ base, toast, group }) {
  const [, lang] = useLang();
  const url = `${base}/auto-apply${group ? `?group=${encodeURIComponent(group)}` : ''}`;
  const st = useApi(url);
  const [busy, run] = useAction(toast);
  const [showStudents, setShowStudents] = useState(false);
  const onToggle = (on) => run(async () => { await http(`${base}/auto-apply`, { method: 'PUT', body: { on } }); st.reload(); }, ct(lang)('cp.saved'));
  return <CollegeAutoApplyView d={st.data} lang={lang} busy={busy} onToggle={onToggle} showStudents={showStudents} setShowStudents={setShowStudents} />;
}
