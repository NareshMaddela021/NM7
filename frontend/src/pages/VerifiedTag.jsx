// The 10-minute check's verification link: /verified/<token>, sent in an application the person chose to add their
// Verified tag to. Shows only the first name, the role, the score, the date and whether it is still valid. English,
// Telugu and Hindi (verified.* in src/i18n/quick.json).
import { PageArt } from '../components/PageHero';
import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import Header from '../components/Header';
import SiteFooter from '../components/SiteFooter';
import { headerLabels, useLang } from '../lib/i18n';
import { http } from '../services/http';
import { useQuickT } from './jobs/quickWords';
import { IcCheckCircle } from '../components/icons';

const day = (ms) => (ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '');

export default function VerifiedTag() {
  const { token } = useParams();
  const [t0, lang] = useLang();
  const t = useQuickT();
  const [d, setD] = useState(undefined);
  useEffect(() => { http(`/api/public/vetting/verified/${encodeURIComponent(token)}`).then(setD, () => setD(null)); }, [token]);
  return (
    <>
      <Header labels={headerLabels(t0)} lang={lang} />
      <main id="main" className="container stack g16" style={{ maxWidth: 720, padding: '24px 16px 64px' }} data-testid="verified-tag">
        <div className="ph-row"><div className="stack g12"><h1 className="display" style={{ fontSize: 28 }}>{t('verified.title')}</h1></div><PageArt shape="badge" /></div>
        {d === undefined && <p className="muted">{t('verified.loading')}</p>}
        {d === null && <p className="error" role="alert" data-testid="verified-gone">{t('verified.gone')}</p>}
        {d && (
          <section className="card stack g8" data-testid="verified-ok">
            <strong className="row g4" style={{ alignItems: 'center' }}>{d.current && <IcCheckCircle size={18} style={{ color: 'var(--success)' }} />}{t('verified.line', { name: d.name, role: d.role })}</strong>
            <span className="small">{t('verified.score', { score: d.score, date: day(d.at) })}</span>
            <span className="small" data-testid="verified-valid">{d.current ? t('verified.valid', { date: day(d.expiresAt) }) : t('verified.ended', { date: day(d.expiresAt) })}</span>
            <span className="xs muted">{t('verified.about', { questions: d.questions, minutes: d.minutes })}</span>
          </section>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
