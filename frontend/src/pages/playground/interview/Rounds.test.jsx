import { readFileSync, readdirSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import RD from '../../../i18n/rounds.json';
import { clock, leftMs, practiceScore, sameOutput } from '../../../lib/playground/rounds';

vi.mock('../CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> })); // Monaco loads in the browser only
const { default: MockInterview, MockSetup, RoundList } = await import('./MockInterview');
const { default: TimedRound, Report } = await import('./TimedRound');
const { translate } = await import('../../../lib/i18n');

const t = (k, v) => translate('en', k, v, RD);
const at = (path, el, route) => renderToStaticMarkup(<MemoryRouter initialEntries={[path]}><Routes><Route path={route} element={el} /></Routes></MemoryRouter>);

describe('timed rounds: the clock and the score are the server\'s', () => {
  it('counts down on the server\'s clock, whatever this device\'s clock says', () => {
    const round = { endsAt: 1_000_000 + 10 * 60_000, serverNow: 1_000_000 };
    expect(leftMs(round, 1_000_000, 1_000_000)).toBe(10 * 60_000);
    // this device is 5 minutes ahead: still 10 minutes left at the moment of fetching
    expect(leftMs(round, 1_300_000, 1_300_000)).toBe(10 * 60_000);
    expect(leftMs(round, 1_000_000, 1_000_000 + 11 * 60_000)).toBe(0);
    expect(clock(65_000)).toBe('1:05');
    expect(clock(3_725_000)).toBe('1:02:05');
    expect(clock(-5)).toBe('0:00');
  });
  it('compares output like the server and turns a practice run into a hint only', () => {
    expect(sameOutput('6  \n\n', '6\n')).toBe(true);
    expect(sameOutput('6 7', '6\n7')).toBe(false);
    expect(practiceScore([{ passed: true }, { passed: false }])).toBe(50);
    expect(practiceScore(null)).toBe(null);
  });
});

describe('pages', () => {
  it('the mock interview asks to sign in when signed out', () => {
    const out = at('/playground/interview', <MockInterview />, '/playground/interview');
    expect(out).toContain('Mock coding interview');
    expect(out).toContain('data-testid="rd-signin"');
  });
  it('no code sandbox yet: "open soon" with the way to the playground, and no Start or pickers; ready: the setup', () => {
    const props = { list: [{ id: 'sum-even', title: 'Sum of even numbers' }], pick: 'sum-even', minutes: 30, busy: false, msg: '', t,
      onPick: () => {}, onMinutes: () => {}, onStart: () => {}, practice: <a href="/playground" data-testid="rd-practice">{t('rd.soonLink')}</a> };
    const soon = renderToStaticMarkup(<MockSetup {...props} ready={false} />);
    expect(soon).toContain('data-testid="rd-soon"');
    expect(soon).toContain('Mock interviews open soon');
    expect(soon).toContain('data-testid="rd-practice"');
    expect(soon).not.toMatch(/rd-start|rd-problem|rd-minutes|paused/);
    const ready = renderToStaticMarkup(<MockSetup {...props} ready />);
    expect(ready).not.toContain('rd-soon');
    expect(ready).toMatch(/<button[^>]*data-testid="rd-start"/);
    expect(ready).not.toMatch(/<button[^>]*disabled[^>]*data-testid="rd-start"/);
    expect(ready).toContain('Sum of even numbers');
    expect(renderToStaticMarkup(<MockSetup {...props} ready={null} />)).toMatch(/<button[^>]*disabled[^>]*data-testid="rd-start"/); // still asking
  });
  it('a round shows loading first, and the list shows each round\'s state', () => {
    expect(at('/playground/round/abc', <TimedRound />, '/playground/round/:id')).toContain('Loading the round');
    const out = renderToStaticMarkup(<MemoryRouter><RoundList t={t} rounds={[
      { id: '1', kind: 'mock', title: 'Sum', status: 'done', passed: 3, total: 5 },
      { id: '2', kind: 'company', title: 'Word', label: 'Acme', status: 'started' },
    ]} /></MemoryRouter>);
    expect(out).toContain('3 of 5 hidden tests passed');
    expect(out).toContain('Company coding test · Acme');
    expect(out).toContain('In progress');
  });
  it('the self-review report shows the numbers and the person\'s notes form', () => {
    const round = { id: 'r', report: { score: 60, passed: 3, total: 5, usedMs: 20 * 60_000, limitMs: 30 * 60_000, runs: 4, failingSamples: ['Sample 2'], typed: 120, pasted: 0, timedOut: false, self: null } };
    const out = renderToStaticMarkup(<Report round={round} t={t} onSaved={() => {}} />);
    expect(out).toContain('3 of 5 hidden tests passed (60/100)');
    expect(out).toContain('Time used: 20 of 30 minutes');
    expect(out).toContain('Sample tests that did not pass: Sample 2');
    expect(out).toContain('Only you see this report');
  });
});

describe('strings and chunks', () => {
  it('every rd. key used in the code exists in English, Telugu and Hindi', () => {
    const dir = new URL('.', import.meta.url);
    const src = readdirSync(dir).filter((f) => f.endsWith('.jsx') && !f.includes('.test.')).map((f) => readFileSync(new URL(f, dir), 'utf8')).join('\n');
    const used = [...src.matchAll(/t\('(rd\.[\w.]+)'/g)].map((m) => m[1]);
    expect(used.length).toBeGreaterThan(20);
    for (const k of used) for (const l of ['en', 'te', 'hi']) expect(RD[l][k], `${l} ${k}`).toBeTruthy();
    for (const kind of ['mock', 'company', 'college', 'drive']) for (const l of ['en', 'te', 'hi']) expect(RD[l][`rd.kind.${kind}`]).toBeTruthy();
    expect(Object.keys(RD.te).sort()).toEqual(Object.keys(RD.en).sort());
    expect(Object.keys(RD.hi).sort()).toEqual(Object.keys(RD.en).sort());
  });
  it('no empty band above the setup card: the heading in the page column does not take .pg-head\'s 260px flex-basis', () => {
    expect(readFileSync(new URL('./MockInterview.jsx', import.meta.url), 'utf8')).toContain('className="pg-head rd-head"');
    expect(readFileSync(new URL('../../../styles/rounds.css', import.meta.url), 'utf8')).toMatch(/\.rd-head \{ flex: none; \}/);
  });
  it('the pages are their own chunks and the Easy dashboard never imports them', () => {
    const entry = readFileSync(new URL('../Entry.jsx', import.meta.url), 'utf8');
    expect(entry).toMatch(/lazy\(\(\) => import\('\.\/interview\/MockInterview'\)\)/);
    expect(entry).toMatch(/lazy\(\(\) => import\('\.\/interview\/TimedRound'\)\)/);
    expect(readFileSync(new URL('../../../App.jsx', import.meta.url), 'utf8')).not.toMatch(/interview\/(MockInterview|TimedRound)/);
    const simpleDir = new URL('../../me/simple/', import.meta.url);
    let simple = '';
    try { simple = readdirSync(simpleDir).filter((f) => f.endsWith('.jsx') || f.endsWith('.js')).map((f) => readFileSync(new URL(f, simpleDir), 'utf8')).join('\n'); } catch { /* none */ }
    expect(simple).not.toMatch(/rounds\.json|playground\/interview/);
  });
});

describe('My coding tests, company and college views', async () => {
  const { TestRow } = await import('./MyTests');
  const CompanyCodingTests = (await import('./CompanyCodingTests')).default;
  const OrgCodingSets = (await import('./OrgCodingSets')).default;
  const row = (x) => renderToStaticMarkup(<MemoryRouter><TestRow x={x} t={t} lang="en" onStart={() => {}} onShare={() => {}} /></MemoryRouter>);
  const base = { id: 't1', kind: 'company', title: 'Backend screen', by: 'Acme', problem: 'Sum', minutes: 40, state: 'not_started', roundId: null, share: { on: false } };
  it('the share choice shows only once the test is started, off until the person turns it on', () => {
    expect(row(base)).not.toContain('data-testid="rd-share"');
    expect(row(base)).toContain('data-testid="rd-start-test"');
    const started = row({ ...base, roundId: 'r1', state: 'started' });
    expect(started).toContain('data-testid="rd-share"');
    expect(started).not.toContain('checked=""');
    expect(started).toContain('with Acme. They always see my score');
    expect(row({ ...base, roundId: 'r1', state: 'done', share: { on: true } })).toContain('checked=""');
  });
  it('a college set shows its kind and a drive-day window', () => {
    const out = row({ ...base, kind: 'drive', by: 'JNTU', opensAt: Date.UTC(2026, 10, 3, 4), closesAt: Date.UTC(2026, 10, 3, 6) });
    expect(out).toContain('Drive-day coding round');
    expect(out).not.toContain('data-testid="rd-share"');
  });
  it('the company card shows nothing until the server answers, and the org card says code stays private', () => {
    expect(renderToStaticMarkup(<CompanyCodingTests c={{ id: 'c1' }} />)).toBe('');
    expect(renderToStaticMarkup(<OrgCodingSets orgId="o1" groups={[{ id: 'g', name: 'B.Tech' }]} canManage />)).toContain('not their code');
  });
  it('company and college pages load them lazily', () => {
    expect(readFileSync(new URL('../../company/CompanyHire.jsx', import.meta.url), 'utf8')).toMatch(/lazy\(\(\) => import\('\.\.\/playground\/interview\/CompanyCodingTests'\)\)/);
    expect(readFileSync(new URL('../../org/Drives.jsx', import.meta.url), 'utf8')).toMatch(/lazy\(\(\) => import\('\.\.\/playground\/interview\/OrgCodingSets'\)\)/);
  });
});
