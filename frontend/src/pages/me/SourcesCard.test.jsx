// The "Job sources" card (step D): drawn through the Integrations registry when the API says "on", with the live
// numbers; "Coming soon" while Admin's switch is off; no buttons and no emoji.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { DEFAULT_CARDS, IntegrationCard } from './MeIntegrations';

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const base = DEFAULT_CARDS.find((c) => c.key === 'sources');

describe('Job sources card', () => {
  it('shows the live counts when on', () => {
    const h = html(<IntegrationCard c={{ ...base, status: 'on', jobs: 1234, companies: 41 }} onOn={vi.fn()} />);
    expect(h).toContain('data-testid="int-card-sources"');
    expect(h).toContain('1,234');
    expect(h).toContain('41');
    expect(h).toContain('India jobs only');
    expect(h).not.toContain('<button');
    expect(h).not.toMatch(/\p{Extended_Pictographic}/u);
  });

  it('uses the singular for one job and one company', () => {
    const h = html(<IntegrationCard c={{ ...base, status: 'on', jobs: 1, companies: 1 }} />);
    expect(h).toMatch(/1<\/strong> job from/);
    expect(h).toMatch(/1<\/strong> company\./);
  });

  it('is "Coming soon" while the switch is off', () => {
    const h = html(<IntegrationCard c={{ ...base, status: 'soon', jobs: 0, companies: 0 }} />);
    expect(h).toContain('int-soon-sources');
    expect(h).not.toContain('int-sources-count');
  });
});
