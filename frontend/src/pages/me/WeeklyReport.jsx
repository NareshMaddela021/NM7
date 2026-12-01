// P2e: the weekly report email switch (Profile & settings -> Notifications). Opt-in with its own consent (DPDP
// purpose "weekly_report"): the text is shown and ticked before it turns on; Turn off takes the consent back (the
// same as the email's "Stop these emails"). Strings in src/i18n/weekly.json (English, Telugu, Hindi), this chunk only.
import { useEffect, useState } from 'react';
import { LIVE } from '../../lib/auth';
import { translate, useLang } from '../../lib/i18n';
import { http } from '../../services/http';
import WEEKLY from '../../i18n/weekly.json';

export const tFor = (lang) => (key, vars) => translate(lang, key, vars, WEEKLY);

/** The switch as drawn (no fetching), so it can be tested on its own. */
export function WeeklyReportView({ d, t, agree, busy, err, onAgree, onOn, onOff }) {
  return (
    <div className="acc-switch small stack g8" data-testid="weekly-report">
      <span><strong>{t('weekly.title')}</strong> — {t('weekly.sub')}</span>
      {d.on ? (
        <span className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
          <span data-testid="weekly-report-on">{t('weekly.on')}</span>
          <button type="button" className="link-btn small" disabled={busy} onClick={onOff} data-testid="weekly-report-off">{t('weekly.off')}</button>
        </span>
      ) : (
        <>
          <label className="row g8" style={{ alignItems: 'flex-start' }}>
            <input type="checkbox" checked={agree} onChange={(e) => onAgree(e.target.checked)} data-testid="weekly-report-agree" />
            <span className="xs">{t('weekly.consent')}</span>
          </label>
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} disabled={busy || !agree} onClick={onOn} data-testid="weekly-report-turn-on">{t('weekly.turnOn')}</button>
        </>
      )}
      <span className="xs faint">{t('weekly.saved', { n: d.minutesPerApplication })}</span>
      {err && <span role="alert" className="xs" style={{ color: 'var(--danger)' }}>{t('weekly.error')}</span>}
    </div>
  );
}

export default function WeeklyReport() {
  const [, lang] = useLang();
  const t = tFor(lang);
  const [d, setD] = useState(null);
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(false);
  useEffect(() => { if (LIVE) http('/api/me/weekly-report').then(setD, () => {}); }, []);
  if (!d) return null;
  const put = async (on) => {
    setBusy(true); setErr(false);
    try { setD(await http('/api/me/weekly-report', { method: 'PUT', body: { on, consent: on && agree } })); setAgree(false); } catch { setErr(true); } finally { setBusy(false); }
  };
  return <WeeklyReportView d={d} t={t} agree={agree} busy={busy} err={err} onAgree={setAgree} onOn={() => put(true)} onOff={() => put(false)} />;
}
