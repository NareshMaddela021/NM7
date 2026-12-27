// Phase 6 S8: /verify/<number>, the public check for an internship or live-project certificate, and (nm7 Courses L3)
// a course certificate by its verify code (kind "course": passed the course exam). English, Telugu and
// Hindi (verify.*).
import { PageArt } from '../components/PageHero';
import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import Header from '../components/Header';
import SiteFooter from '../components/SiteFooter';
import { headerLabels, useLang } from '../lib/i18n';
import { http } from '../services/http';
import { IcCheckCircle } from '../components/icons';

export default function Verify() {
  const { token } = useParams();
  const [t, lang] = useLang();
  const [d, setD] = useState(undefined);
  useEffect(() => { http(`/api/public/certificates/${encodeURIComponent(token)}`).then(setD, () => setD(null)); }, [token]);
  return (
    <>
      <Header labels={headerLabels(t)} lang={lang} />
      <main id="main" className="container stack g16" style={{ maxWidth: 720, padding: '24px 16px 64px' }} data-testid="verify">
        <div className="ph-row"><div className="stack g12"><p className="kicker">Nm7 certificates</p><h1 className="display" style={{ fontSize: 28 }}>{t('verify.title')}</h1></div><PageArt shape="badge" /></div>
        {d === undefined && <p className="muted">{t('verify.loading')}</p>}
        {d === null && <p className="error" role="alert" data-testid="verify-none">{t('verify.none')}</p>}
        {d && (
          <section className="card stack g8" data-testid="verify-ok">
            <strong className="row g4" style={{ alignItems: 'center' }}><IcCheckCircle size={18} style={{ color: 'var(--success)' }} />{t('verify.ok')}</strong>
            <p style={{ margin: 0 }} data-kind={d.kind === 'course' || d.kind === 'program' ? d.kind : undefined}>{d.kind === 'course'
              ? t('verify.course', { name: d.name, title: d.title, percent: d.percent, pass: d.passMark, date: d.date })
              : d.kind === 'program' ? t('verify.program', { name: d.name, title: d.title, date: d.date })
              : t('verify.line', { name: d.name, title: d.title, company: d.company, from: d.from, to: d.to })}</p>
            <span className="xs muted">{t('verify.number', { n: d.number })}</span>
          </section>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
