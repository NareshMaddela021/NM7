import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import PGL from '../../../i18n/playground-learn.json';
import { explainByRules } from '../../../lib/playground/tutor/rules';

vi.mock('../CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> }));
const { default: DebugPage } = await import('./DebugPage');
const { default: ChallengesPage } = await import('../challenges/ChallengesPage');
const { default: TutorPanel } = await import('../tutor/TutorPanel');
const { learnT } = await import('../ModeNav');

const html = (el, path) => renderToStaticMarkup(<MemoryRouter initialEntries={[path]}><Routes><Route path="/playground/*" element={el} /></Routes></MemoryRouter>);

describe('/playground/debug', () => {
  it('shows the code with tappable line numbers, Debug, the tutor and the honest limits', () => {
    const out = html(<DebugPage />, '/playground/debug');
    expect(out).toContain('data-testid="pgl-debug"');
    expect(out).toContain('data-testid="pgl-dbg-code"');
    expect(out).toContain('Breakpoint on line 1');
    expect(out).toContain('data-testid="pgl-tutor"');
    expect(out).toContain('records up to 400 steps');
  });
  it('acorn loads only when a JavaScript program is debugged', () => {
    const page = readFileSync(new URL('./DebugPage.jsx', import.meta.url), 'utf8');
    expect(page).toMatch(/import\('\.\.\/\.\.\/\.\.\/lib\/playground\/debug\/jstrace'\)/);
    expect(page).not.toMatch(/from '\.\.\/\.\.\/\.\.\/lib\/playground\/debug\/jstrace'/);
  });
});

describe('/playground/challenges', () => {
  it('renders before the challenge arrives (the problem loads from the server)', () => {
    const out = html(<ChallengesPage />, '/playground/challenges');
    expect(out).toContain('Daily coding challenge');
    expect(out).toContain('href="/playground/challenges"');
  });
});

describe('the AI tutor', () => {
  const t = learnT('en');
  it('without signing in, explains the error by rules only (no AI buttons)', () => {
    const out = renderToStaticMarkup(<MemoryRouter><TutorPanel language="python" code="x" error="NameError" lang="en" t={t} /></MemoryRouter>);
    expect(out).toContain('Explain the error');
    expect(out).not.toContain('pgl-tutor-review');
  });
  it('rules know the common errors in Python and JavaScript, and the line', () => {
    expect(explainByRules("NameError: name 'x' is not defined")).toEqual({ key: 'name', line: null });
    expect(explainByRules('ReferenceError: total is not defined')).toMatchObject({ key: 'name' });
    expect(explainByRules('Traceback\n  File "<exec>", line 4\nZeroDivisionError: division by zero')).toEqual({ key: 'zero', line: 4 });
    expect(explainByRules("TypeError: Cannot read properties of undefined (reading 'x')").key).toBe('attr');
    expect(explainByRules('IndentationError: expected an indented block').key).toBe('indent');
    expect(explainByRules('Stopped after 10 seconds').key).toBe('loop');
    expect(explainByRules('weird').key).toBe('other');
    for (const k of ['indent', 'syntax', 'name', 'call', 'type', 'index', 'key', 'attr', 'zero', 'value', 'recursion', 'module', 'eof', 'loop', 'other']) {
      expect(PGL.en, k).toHaveProperty([`pgl.tutor.rule.${k}`]);
    }
  });
});
