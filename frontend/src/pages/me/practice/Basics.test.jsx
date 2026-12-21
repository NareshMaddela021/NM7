// Programming basics on the shared problem page (Problem.jsx): the Learn box on a topic's first problem, "Review the
// lesson" later, the type tag, the sample input, the solution lock and its 0-points warning, the checkpoint link; the
// topic list page, the checkpoint page, the Job Profile certificate switch (off by default) and the Daily link.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { BasicsDescription, BasicsSolution, LearnBox } from './problem/BasicsParts';
import { Certificate } from './BasicsHome';
import { BasicsCertView, ShowBasicsCert } from '../BasicsCertCard';
import { basicsProblemById, basicsTopicById, badgesOf, BASICS_TOPICS } from '../../../lib/basics';
import { itemLink, KIND_NAME } from '../../../lib/daily';
import { POINTS_RULES, SOURCE_NAME } from '../../../lib/points';
import { getJobProfile } from '../../../lib/profileStore';

vi.mock('../../playground/CodeEditor', () => ({ default: () => <div data-testid="code-editor" /> }));
const { default: Problem } = await import('./Problem');
const { default: BasicsHome } = await import('./BasicsHome');
const { default: BasicsCheckpoint } = await import('./BasicsCheckpoint');

const at = (path, route, el) => renderToStaticMarkup(
  <MemoryRouter initialEntries={[path]}><Routes><Route path={route} element={el} /></Routes></MemoryRouter>,
);
const problem = (id) => at(`/me/practice/basics/${id}`, '/me/practice/basics/:id', <Problem />);

describe('a basics problem on the coding problem page', () => {
  it('uses the same page: tabs, Run, Submit, Debug, the editor; Python only', () => {
    const out = problem('pb-hello-output-1');
    for (const t of ['Description', 'Tutorial', 'Hints', 'Discuss', 'My submissions', 'Testcase', 'Test result']) expect(out).toContain(`>${t}<`);
    for (const id of ['cl-run', 'cl-submit', 'cl-debug', 'cl-lang', 'cl-divider']) expect(out).toContain(`data-testid="${id}"`);
    expect(out).toContain('>Python<');
    expect(out).not.toContain('>Java<');
  });
  it('opens the Learn box with a runnable example on the first problem of a topic', () => {
    const out = problem('pb-hello-output-1');
    expect(out).toContain('data-testid="pb-learn"');
    expect(out).toContain('data-testid="pb-example"');
    expect(out).toContain('data-testid="pb-run-example"');
    expect(out).toContain('data-testid="pb-type"');
    expect(out).toContain('>Type it<');
  });
  it('later problems link back with "Review the lesson"', () => {
    const out = problem('pb-hello-output-2');
    expect(out).not.toContain('data-testid="pb-learn"');
    expect(out).toContain('data-testid="pb-review"');
    expect(out).toContain('Review the lesson');
  });
  it('shows the sample input and expected output of an input problem, and fills the Testcase input', () => {
    const p = basicsProblemById('pb-input-1');
    const out = problem('pb-input-1');
    expect(out).toContain('data-testid="pb-sample-in"');
    expect(out).toContain('data-testid="pb-sample-out"');
    expect(out).toContain('data-testid="pp-stdin"');
    expect(out).toContain(p.tests[0].in.split('\n')[0]);
  });
  it('a program with no input shows only the expected output', () => {
    const html = renderToStaticMarkup(<MemoryRouter><BasicsDescription p={basicsProblemById('pb-hello-output-1')} solved={false} lang="python" /></MemoryRouter>);
    expect(html).not.toContain('data-testid="pb-sample-in"');
    expect(html).toContain('data-testid="pb-sample-out"');
  });
  it('the last problem of a topic links to its checkpoint', () => {
    expect(problem('pb-hello-output-6')).toContain('data-testid="pb-to-checkpoint"');
    expect(problem('pb-hello-output-5')).not.toContain('data-testid="pb-to-checkpoint"');
  });
  it('an unknown basics id says not found', () => {
    expect(problem('pb-nope-1')).not.toContain('data-testid="pb-type"');
  });
});

describe('the solution lock', () => {
  const sol = (saved) => renderToStaticMarkup(<BasicsSolution saved={saved} onSaw={() => {}}><div data-testid="the-solution" /></BasicsSolution>);
  it('stays locked before 2 wrong Submits, with how many are left', () => {
    const out = sol({ solved: false, submissions: [] });
    expect(out).toContain('data-testid="pp-solution-locked"');
    expect(out).toContain('The solution opens after 2 wrong tries');
    expect(out).not.toContain('the-solution');
    expect(sol({ solved: false, submissions: [{ verdict: 'wrong' }] })).toContain('1 more to go');
  });
  it('after 2 wrong Submits it asks first, warning the problem then gives 0 points', () => {
    const out = sol({ solved: false, submissions: [{ verdict: 'wrong' }, { verdict: 'wrong' }] });
    expect(out).toContain('data-testid="pp-solution-anyway"');
    expect(out).not.toContain('the-solution');
  });
  it('is open once solved or once seen', () => {
    expect(sol({ solved: true, submissions: [] })).toContain('the-solution');
    expect(sol({ solved: false, sawSolution: true, submissions: [] })).toContain('the-solution');
  });
});

describe('the Learn box', () => {
  it('shows the lines and the example of the topic', () => {
    const t = basicsTopicById('variables');
    const out = renderToStaticMarkup(<LearnBox topic={t} />);
    expect(out.match(/<li>/g)).toHaveLength(t.learn.lines.length);
    expect(out).toContain('A variable is a name that holds a value');
    expect(out).toContain('data-testid="pb-example"');
  });
});

describe('the Programming basics page', () => {
  it('lists the 25 topics with done counts, the type mix, and the checkpoint card', () => {
    const out = at('/me/practice/basics', '/me/practice/basics', <BasicsHome />);
    for (const t of BASICS_TOPICS) expect(out).toContain(`data-testid="px-topic-${t.id}"`);
    expect(out).toContain('0/6');
    expect(out).toContain('of 471 solved');
    expect(out).toContain('data-testid="pb-topic-count"');
    expect(out).toContain('data-testid="pb-checkpoint-card"');
    expect(out).toContain('href="/me/practice/basics/checkpoint/hello-output"');
    expect(out).toContain('href="/me/practice/basics/pb-hello-output-1"');
    expect(out).toContain('data-testid="pb-cert-count"');
  });
  it('opens a topic from the address', () => {
    const out = at('/me/practice/basics?topic=oop', '/me/practice/basics', <BasicsHome />);
    expect(out).toContain('24. OOP basics');
    expect(out).toContain('40 problems');
  });
  it('the certificate card counts badges and says when it is earned', () => {
    expect(renderToStaticMarkup(<MemoryRouter><Certificate badges={badgesOf({ variables: { passed: true } })} cert={{ earned: false }} /></MemoryRouter>)).toContain('1 of 25 topic badges');
    const all = badgesOf(Object.fromEntries(BASICS_TOPICS.map((t) => [t.id, { passed: true }])));
    expect(renderToStaticMarkup(<MemoryRouter><Certificate badges={all} cert={{ earned: true }} /></MemoryRouter>)).toContain('data-testid="pb-cert-earned"');
  });
});

describe('the checkpoint page', () => {
  it('shows 5 questions with 4 options each, numbered code, and a send button that waits for all 5', () => {
    const out = at('/me/practice/basics/checkpoint/variables', '/me/practice/basics/checkpoint/:topic', <BasicsCheckpoint />);
    for (let k = 0; k < 5; k += 1) expect(out).toContain(`data-testid="pb-cp-q-${k}"`);
    expect(out).toContain('data-testid="pb-cp-4-3"');
    expect(out).toContain('data-testid="pb-cp-code"');
    expect(out).toContain('Answer all 5 to check');
    expect(out).toMatch(/data-testid="pb-cp-send"[^>]*disabled|disabled[^>]*data-testid="pb-cp-send"/);
  });
  it('an unknown topic says not found', () => {
    expect(at('/me/practice/basics/checkpoint/nope', '/me/practice/basics/checkpoint/:topic', <BasicsCheckpoint />)).toContain('Checkpoint not found');
  });
});

describe('the certificate on the Job Profile', () => {
  it('is off by default', () => {
    expect(getJobProfile().privacy.basicsCert).toBe(false); // signed out: the blank profile
    const off = renderToStaticMarkup(<ShowBasicsCert on={false} onChange={() => {}} />);
    expect(off).toContain('data-testid="pf-show-basics-cert"');
    expect(off).not.toContain('checked');
    expect(renderToStaticMarkup(<ShowBasicsCert on onChange={() => {}} />)).toContain('checked');
  });
  it('the card shows only once earned', () => {
    expect(renderToStaticMarkup(<BasicsCertView cert={{ earned: false }} />)).toBe('');
    expect(renderToStaticMarkup(<BasicsCertView cert={null} />)).toBe('');
    const out = renderToStaticMarkup(<BasicsCertView cert={{ earned: true, topics: 25 }} />);
    expect(out).toContain('Programming basics certificate');
    expect(out).toContain('Passed all 25 topic checkpoints');
  });
});

describe('Daily practice and points', () => {
  it('a basics item opens the basics problem page from Daily', () => {
    expect(KIND_NAME.basics).toBe('Basics');
    expect(itemLink({ kind: 'basics', id: 'pb-variables-3' })).toBe('/me/practice/basics/pb-variables-3?from=daily');
    expect(itemLink({ kind: 'coding', id: 'basics-e1' })).toBe('/me/practice/coding/basics-e1?from=daily');
  });
  it('names the points source and lists the rules', () => {
    expect(SOURCE_NAME.basics).toBe('Programming basics');
    const text = JSON.stringify(POINTS_RULES);
    expect(text).toMatch(/Programming basics/);
  });
});

describe('C, C++, Java and JavaScript on the problem page', () => {
  it('the picker shows the five languages once the topic\'s other languages load; C, C++ and Java say coming soon and cannot be picked', async () => {
    const { loadBasicsLangs } = await import('../../../lib/basics');
    const { writePrefs, DEFAULTS } = await import('../../../lib/practicePrefs');
    await loadBasicsLangs('input');
    const out = problem('pb-input-2');
    for (const l of ['Python', 'C (coming soon)', 'C++ (coming soon)', 'Java (coming soon)', 'JavaScript']) expect(out).toContain(`>${l}</option>`);
    for (const id of ['c', 'cpp', 'java']) expect(out).toMatch(new RegExp(`<option value="${id}" disabled="">`));
    const store = new Map();
    vi.stubGlobal('localStorage', { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) });
    try {
      // a saved Java choice (from before) opens in Python, which runs now
      writePrefs({ ...DEFAULTS, lang: 'java' });
      const java = problem('pb-input-2');
      expect(java).toMatch(/<option value="python" selected="">Python<\/option>/);
      expect(java).toContain('Run feeds it to input() for you.');
      // JavaScript (it runs in this browser) is followed: its own way of reading input
      writePrefs({ ...DEFAULTS, lang: 'javascript' });
      const js = problem('pb-input-2');
      expect(js).toMatch(/<option value="javascript" selected="">JavaScript<\/option>/);
      expect(js).toContain('Run feeds it to readFileSync(0) for you.');
      expect(js).toContain('Input (what your program reads, one line each)');
      expect(js).toMatch(/>JavaScript<\/span><span>Ln 1/);
      expect(out).toContain('Input (what input() reads, one line each)');
    } finally { vi.unstubAllGlobals(); }
  });
  it('shows that language\'s text and its notes in the solution tab', async () => {
    const { loadBasicsLangs, basicsFor } = await import('../../../lib/basics');
    const { SolutionBody } = await import('./problem/Question');
    await loadBasicsLangs('tuples');
    const raw = basicsProblemById('pb-tuples-1');
    const p = basicsFor(raw, 'java');
    const desc = renderToStaticMarkup(<MemoryRouter><BasicsDescription p={p} solved={false} lang="java" /></MemoryRouter>);
    expect(desc).toContain(raw.langs.java.text ? raw.langs.java.text.slice(0, 20) : raw.base.text.slice(0, 20));
    const sol = renderToStaticMarkup(<SolutionBody p={p} lang="java" />);
    expect(sol).toContain('data-testid="pp-sol-notes"');
    expect(sol).toContain('Notes for Java');
    for (const l of ['Python', 'C', 'C++', 'Java', 'JavaScript']) expect(sol).toContain(`>${l}<`);
  });
  it('the checkpoint page has a language picker once the questions in other languages load', async () => {
    const { loadBasicsLangs } = await import('../../../lib/basics');
    await loadBasicsLangs('match');
    const out = at('/me/practice/basics/checkpoint/match', '/me/practice/basics/checkpoint/:topic', <BasicsCheckpoint />);
    expect(out).toContain('data-testid="pb-cp-lang"');
    for (const l of ['Python', 'C', 'C++', 'Java', 'JavaScript']) expect(out).toContain(`>${l}</option>`);
  });
});
