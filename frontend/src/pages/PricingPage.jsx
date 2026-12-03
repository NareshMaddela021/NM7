// /pricing (round P): prices for job seekers, the free ATS scan, and plans for colleges and organizations, on one page
// in the new design. The sections are the ones the old home page had (home/HomeMore.jsx), so prices, payment mode,
// the annual pass and the plans table work exactly as before. /pricing#scan opens at the scan; a scan that failed
// comes back here with its message. Round G2: the direct answer, "How it works", safety, questions (FAQPage JSON-LD)
// and "Last updated" from src/content/featurePages.js (the same words as /pricing.md).
import { useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import SiteFooter from '../components/SiteFooter';
import PageHero from '../components/PageHero';
import { headerLabels, useLang } from '../lib/i18n';
import { useFlow } from '../lib/flow';
import { OrgPlans, Pricing, ScanBox } from './home/HomeMore';
import { PAGES } from '../content/featurePages';
import FeatureSections, { Answer, LastUpdated } from './features/FeatureSections';
import { useLiveAbout } from './features/featureHooks';
import '../styles/home.css';

export default function PricingPage() {
  const [t, lang] = useLang();
  const nav = useNavigate();
  const { hash, state } = useLocation();
  const { setAddon } = useFlow();
  const live = useLiveAbout().data?.live || null;
  const goPlan = (k) => { if (k === 'diy') nav('/builder'); else { setAddon(k === 'launch'); nav('/checkout'); } };
  useEffect(() => {
    if (!hash) return;
    const el = document.getElementById(hash.slice(1));
    if (el) requestAnimationFrame(() => el.scrollIntoView({ block: 'start' }));
  }, [hash]);
  return (
    <>
      <Header labels={headerLabels(t)} lang={lang} />
      <main id="main" tabIndex={-1} className="pp" lang={lang}>
        <PageHero id="pricing-top" kicker="Pricing" title="Prices for job seekers, colleges and organizations" sub="On Nm7, building your resume, the ATS scan and applying for jobs are free. Pay once only for an expert or extras, with a GST invoice; colleges and organizations have their own plans." shape="badge" />
        <PageHero id="pricing-top" kicker="Pricing" title="Prices for job seekers, colleges and organizations" sub="Building your resume, the ATS scan and applying for jobs are free. Pay once for an expert or extras, with a GST invoice." shape="badge" />
        <section className="h-pad" aria-label="In short" style={{ paddingBottom: 0 }}><div className="h-wrap stack g8" style={{ maxWidth: 760 }}><LastUpdated /><Answer page={PAGES.pricing} /></div></section>
        <section id="pricing" className="h-pad" aria-labelledby="pricing-h"><div className="h-wrap stack g32" id="plans"><Pricing goPlan={goPlan} t={t} /></div></section>
        <section className="h-pad tint-lav" aria-label="Free ATS scan"><div className="h-wrap" style={{ maxWidth: 640 }}><ScanBox scanError={state?.scanError || null} t={t} /></div></section>
        <section id="org-plans" className="h-pad" aria-labelledby="orgplans-h"><div className="h-wrap"><OrgPlans t={t} /></div></section>
        <section id="how-pricing-works" className="h-pad" aria-label="How pricing works"><div className="h-wrap stack g24" style={{ maxWidth: 760 }}><FeatureSections page={PAGES.pricing} live={live} /></div></section>
      </main>
      <SiteFooter />
    </>
  );
}
