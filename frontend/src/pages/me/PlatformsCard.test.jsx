// The Job platforms card (Integrations): registered in the page's card registry; off: the platforms to tick, the consent
// text and Turn on (disabled until agreed), the helper's "does nothing on these sites" note; on: the kit form (link
// optional, "Nm7 does not open the link"), kits left today, recent kits, the tracker and the mail hint; a kit with its
// cover note, answers and "I applied". No emoji anywhere.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import PlatformsCard, { KitView } from './PlatformsCard';
import { CARD_REGISTRY, MeIntegrationsView } from './MeIntegrations';

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const PLATFORMS = [['naukri', 'Naukri'], ['foundit', 'Foundit'], ['hirist', 'Hirist'], ['iimjobs', 'IIMjobs'], ['instahyre', 'Instahyre']].map(([key, name]) => ({ key, name }));
const base = (over) => ({
  key: 'platforms', title: 'Job platforms', line: 'Paste a job, get an apply kit, track it.', status: 'off', on: false,
  consent: { purpose: 'job_platforms', title: 'Job platforms', text: 'You tick the job platforms you use. We keep the pasted jobs and kits for 90 days.' },
  keepDays: 90, helperNote: 'The Chrome helper does nothing on these sites. It never fills forms there.',
  platforms: PLATFORMS, chosen: [], kits: [], applications: [], ...over,
});
const EMOJI = /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u;

describe('Job platforms card', () => {
  it('is the live card for "platforms"; a "soon" one stays Coming soon', () => {
    expect(CARD_REGISTRY.platforms).toBe(PlatformsCard);
    const h = html(<MeIntegrationsView cards={[base({ status: 'soon' })]} busy={false} onAct={vi.fn()} />);
    expect(h).toContain('int-soon-platforms');
    expect(h).not.toContain('plat-on');
  });

  it('off: tick the platforms, agree, Turn on; the helper does nothing there; no password asked', () => {
    const h = html(<PlatformsCard c={base()} busy={false} onAct={vi.fn()} />);
    for (const p of PLATFORMS) expect(h).toContain(`plat-tick-${p.key}`);
    expect(h).toContain('90 days');
    expect(h).toMatch(/data-testid="plat-on"[^>]*disabled|disabled[^>]*data-testid="plat-on"/);
    expect(h).toContain('does nothing on these sites');
    expect(h).toContain('never asks for your password');
    expect(h).not.toMatch(/type="password"/);
    expect(h).not.toMatch(EMOJI);
  });

  it('on: the kit form, kits left, recent kits, the tracker and the mail hint', () => {
    const c = base({
      status: 'on', on: true, chosen: ['naukri'], kitLimit: 10, kitsLeft: 7, addressOn: false,
      kits: [{ id: 'k1', platform: 'naukri', platformName: 'Naukri', title: 'Data Analyst', company: 'Orbit Labs', link: '', at: 1, applied: false }],
      applications: [{ id: 'a1', platform: 'hirist', platformName: 'Hirist', company: 'Kappa Tech', role: 'Java Developer', link: '', status: 'applied', from: 'mail', at: 1 }],
    });
    const h = html(<PlatformsCard c={c} busy={false} onAct={vi.fn()} />);
    expect(h).toContain('plat-kit-form');
    expect(h).toContain('Nm7 does not open the link or visit the site');
    expect(h).toContain('7 of 10 kits left today');
    expect(h).toContain('Data Analyst · Orbit Labs');
    expect(h).toContain('Java Developer · Kappa Tech');
    expect(h).toContain('from a mail');
    expect(h).toContain('Turn on your Nm7 application address');
    expect(h).toContain('href="/me/jobs"');
    expect(h).toContain('plat-off');
    expect(h).not.toMatch(EMOJI);
    expect(html(<PlatformsCard c={{ ...c, addressOn: true }} busy={false} onAct={vi.fn()} />)).toContain('Forward the platforms');
  });

  it('a kit: resume PDF, cover note and answers to copy, the job link, and I applied', () => {
    const kit = {
      id: 'k1', platform: 'naukri', platformName: 'Naukri', title: 'Data Analyst', company: 'Orbit Labs', applied: false,
      link: 'https://www.naukri.com/job-listings-data-analyst-1',
      version: { coverNote: ['I am applying for the Data Analyst role.', 'Thank you.'], answers: [{ question: 'What is your notice period?', answer: 'I can join in 30 days.' }], changes: [{ kind: 'skills', label: 'Skills reordered' }] },
    };
    const h = html(<KitView kit={kit} toast={vi.fn()} onApplied={vi.fn()} busy={false} />);
    expect(h).toContain('plat-kit-pdf');
    expect(h).toContain('I am applying for the Data Analyst role.');
    expect(h).toContain('I can join in 30 days.');
    expect(h).toContain('rel="noopener noreferrer"');
    expect(h).toContain('Nm7 does not fill or send anything there');
    expect(h).toContain('plat-kit-applied');
    expect(html(<KitView kit={{ ...kit, applied: true }} toast={vi.fn()} onApplied={vi.fn()} busy={false} />)).toContain('In your tracker');
  });
});
