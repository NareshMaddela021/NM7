// The header shows only the Nm7 logo, never a path label such as "/me", "/builder" or "/admin" next to it.
// The code playground has entry points in the For students menu and the footer.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import Header from './Header';
import SiteFooter from './SiteFooter';
import { headerLabels } from '../lib/i18n';

describe('Header logo', () => {
  it.each(['me', 'builder', 'admin', 'expert', 'public'])('no path label next to the logo (%s)', (variant) => {
    const html = renderToStaticMarkup(<MemoryRouter initialEntries={['/me']}><Header variant={variant} /></MemoryRouter>);
    const logo = html.match(/<a[^>]*class="logo"[^>]*>.*?<\/a>/)[0];
    expect(logo).not.toMatch(/\/(me|builder|admin|expert)</);
    expect(logo).toContain('Nm<mark>7</mark>');
  });
});

describe('code playground entry points', () => {
  it('"For students" lists Code playground, linking to /playground', () => {
    const html = renderToStaticMarkup(<MemoryRouter initialEntries={['/']}><Header variant="public" /></MemoryRouter>);
    const menu = html.match(/<div id="students-menu"[^>]*>.*?<\/div>/)[0];
    expect(menu).toMatch(/<a[^>]*href="\/playground"[^>]*>Code playground<\/a>/);
    expect(menu.match(/<a /g)).toHaveLength(7); // Student home, Build a resume, Ready resumes, Templates, LinkedIn, Free scan, Code playground
    expect(menu).toMatch(/<a[^>]*href="\/ready-resumes"[^>]*>Ready resumes<\/a>/);
  });
  it('the site footer links Code playground', () => {
    const html = renderToStaticMarkup(<MemoryRouter><SiteFooter /></MemoryRouter>);
    expect(html).toMatch(/<a [^>]*href="\/playground"[^>]*>Code playground<\/a>/);
  });
  it('the translated header labels include the playground', () => {
    expect(headerLabels((k) => k).playground).toBe('nav.playground');
  });
});
