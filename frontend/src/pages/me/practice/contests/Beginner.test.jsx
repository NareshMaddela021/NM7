// @vitest-environment happy-dom
// The Beginner Contest pages: the card (IST time, countdown, Register only for students new to coding, the friendly
// note for everyone else), the outline before the start (no titles), the problem list once live, the board with my
// row pinned, the basics-style problem page (samples, the server's plain messages, solutions after the end) and the
// IST and countdown helpers. Fake data only.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { BEGINNER_BASE, NOTE, clock, countdown, istText, standing } from '../../../../lib/contests/beginner';

vi.mock('../../../playground/CodeEditor', () => ({ default: () => <div data-testid="code-editor" /> }));
const { BeginnerCardView, Board, ProblemList, default: BeginnerContest } = await import('./BeginnerContest');
const { ProblemBody, Verdict } = await import('./BeginnerProblem');

const START = Date.UTC(2026, 11, 12, 12, 30); // Sat 12 Dec, 6:00 pm IST
const OUTLINE = [
  { id: 'b-a', letter: 'A', level: 'easy', points: 2 }, { id: 'b-b', letter: 'B', level: 'easy', points: 2 },
  { id: 'b-c', letter: 'C', level: 'medium', points: 3 }, { id: 'b-d', letter: 'D', level: 'medium', points: 3 },
];
const PROBLEM = {
  id: 'b-a', letter: 'A', level: 'easy', points: 2, title: 'Practice stub title', statement: 'Read a number and print `Total: ` and twice the number.',
  inputFormat: 'One whole number.', outputFormat: 'One line.', samples: [{ stdin: '3\n', expected: 'Total: 6\n', note: 'Twice 3.' }],
  hiddenCount: 4, compareRule: 'Spaces at the ends of lines and one final new line are ignored. Capital letters count.', basics: true,
  languages: [{ key: 'python', label: 'Python 3', starter: '# Read the input\n' }],
};
const contest = (kw = {}) => ({
  id: 'beginner-2026-12-12', title: 'Beginner Contest, 12 Dec 2026', startAt: START, endAt: START + 3600e3, minutes: 60,
  phase: 'upcoming', secondsToStart: 2 * 86400 + 3 * 3600, secondsLeft: 0, rated: false, eligible: true, note: '',
  registered: false, canRegister: true, practice: false, outline: OUTLINE, problems: [], ...kw,
});

const host = (html) => { const el = document.createElement('div'); el.innerHTML = html; return el; };
const draw = (node) => host(renderToStaticMarkup(<MemoryRouter>{node}</MemoryRouter>));
const q = (el, id) => el.querySelector(`[data-testid="${id}"]`);

describe('helpers', () => {
  it('shows times in IST whatever the browser zone, and counts down', () => {
    expect(istText(START)).toBe('Sat 12 Dec, 6:00 pm IST');
    expect(istText(Date.UTC(2026, 11, 12, 18, 45))).toBe('Sun 13 Dec, 12:15 am IST'); // the IST day, not the UTC day
    expect(countdown(2 * 86400 + 3 * 3600 + 59)).toBe('2d 3h');
    expect(countdown(3600 + 5 * 60)).toBe('1h 05m');
    expect(countdown(249)).toBe('4m 09s');
    expect(countdown(-5)).toBe('0m 00s');
    expect(clock(3 * 60 + 7)).toBe('03:07');
    expect(clock(3600 + 61)).toBe('1:01:01');
  });

  it('says what to do next for each phase', () => {
    expect(standing(null)).toMatch(/No Beginner Contest/);
    expect(standing(contest())).toMatch(/Register before it starts/);
    expect(standing(contest({ registered: true }))).toMatch(/registered/);
    expect(standing(contest({ eligible: false }))).toBe(NOTE);
    expect(standing(contest({ phase: 'live', registered: false }))).toMatch(/Registration closed/);
    expect(standing(contest({ phase: 'ended', eligible: false }))).toMatch(/Practise/);
  });
});

describe('the card', () => {
  it('is where C1 links a beginner contest (registerKindPage)', async () => {
    const { kindPage } = await import('../../../../lib/contests');
    expect(kindPage('beginner', 'beginner-2026-12-12')).toBe(BEGINNER_BASE);
    expect(kindPage('coding', 'coding-2026-12-13')).toBe('/me/practice/contests/coding-2026-12-13');
  });

  it('shows the Saturday slot, a countdown and Register for a student new to coding', () => {
    const el = draw(<BeginnerCardView c={contest()} onRegister={() => {}} />);
    expect(q(el, 'bc-title').textContent).toBe('Beginner Contest, 12 Dec 2026');
    expect(q(el, 'bc-when').textContent).toContain('Sat 12 Dec, 6:00 pm IST');
    expect(q(el, 'bc-when').textContent).toContain('60 min');
    expect(q(el, 'bc-countdown').textContent).toBe('Starts in 2d 3h');
    expect(q(el, 'bc-register').textContent).toBe('Register (free)');
    expect(el.textContent).toContain('Easy 2, Easy 2, Medium 3, Medium 3 points. Not rated.');
    expect(el.textContent).not.toMatch(/Hard/);
    expect(q(el, 'bc-note')).toBeNull();
    expect(q(el, 'bc-open').getAttribute('href')).toBe(BEGINNER_BASE);
  });

  it('shows the friendly note and no Register button to students who already code', () => {
    const el = draw(<BeginnerCardView c={contest({ eligible: false, canRegister: false, note: NOTE })} />);
    expect(q(el, 'bc-note').textContent).toContain('for students new to coding');
    expect(q(el, 'bc-register')).toBeNull();
  });

  it('says Registered once registered, and the time left while live', () => {
    expect(q(draw(<BeginnerCardView c={contest({ registered: true, canRegister: false })} />), 'bc-registered')).not.toBeNull();
    const live = draw(<BeginnerCardView c={contest({ phase: 'live', secondsLeft: 1500, canRegister: false, registered: true })} />);
    expect(q(live, 'bc-countdown').textContent).toBe('25m 00s left');
    expect(q(live, 'bc-phase').textContent).toBe('Live now');
  });
});

describe('problems and board', () => {
  it('shows only letters, levels and points before the start', () => {
    const el = draw(<ProblemList c={contest()} />);
    const rows = [...q(el, 'bc-outline').querySelectorAll('li')];
    expect(rows.map((r) => r.querySelector('.px-id').textContent)).toEqual(['A', 'B', 'C', 'D']);
    expect(rows[0].textContent).toContain('Opens at the start');
    expect(q(el, 'bc-problems')).toBeNull();
  });

  it('copes with no contest and with a contest that has no problems yet', () => {
    const none = draw(<BeginnerCardView c={null} />);
    expect(q(none, 'bc-standing').textContent).toBe('No Beginner Contest is scheduled yet.');
    expect(q(none, 'bc-register')).toBeNull();
    expect(q(draw(<ProblemList c={null} />), 'bc-outline')).toBeNull();
    const empty = draw(<ProblemList c={contest({ outline: [] })} />);
    expect(q(empty, 'bc-no-problems').textContent).toContain('not been added yet');
    expect(q(empty, 'bc-outline')).toBeNull();
  });

  it('links each problem once the server sends them', () => {
    const el = draw(<ProblemList c={contest({ phase: 'live', problems: [PROBLEM] })} />);
    expect(q(el, 'bc-problem-A').getAttribute('href')).toBe(`${BEGINNER_BASE}/b-a`);
    expect(q(el, 'bc-problem-A').textContent).toContain('Practice stub title');
  });

  it('pins my row on the board', () => {
    const me = { rank: 120, name: 'Sai Varsha', college: '', score: 2, solved: 1, time: 600, me: true };
    const el = draw(<Board board={{ rows: [{ rank: 1, name: 'Anonymous', college: '', score: 10, solved: 4, time: 1900, me: false }], me, total: 130 }} />);
    const rows = [...q(el, 'bc-board').querySelectorAll('tbody tr')];
    expect(rows[0].textContent).toContain('Sai Varsha (you)');
    expect(rows[1].textContent).toContain('Anonymous');
    expect(q(draw(<Board board={{ rows: [], me: null, total: 0 }} />), 'bc-board-empty')).not.toBeNull();
  });
});

describe('the problem page', () => {
  it('shows the task, the samples and the compare rule, but no solution while live', () => {
    const el = draw(<ProblemBody p={PROBLEM} />);
    expect(el.querySelector('h1').textContent).toBe('A. Practice stub title');
    expect(q(el, 'bp-sample-1').textContent).toContain('Total: 6');
    expect(el.textContent).toContain('4 more hidden tests run on Submit');
    expect(q(el, 'bp-solution')).toBeNull();
  });

  it('shows the explanation and solutions after the end', () => {
    const el = draw(<ProblemBody p={{ ...PROBLEM, explanation: 'Multiply by 2.', commonMistake: 'Printing only the number.', solutions: { python: 'print("Total:", int(input()) * 2)' } }} />);
    expect(q(el, 'bp-solution').textContent).toContain('Multiply by 2.');
    expect(q(el, 'bp-solution').textContent).toContain('Common mistake: Printing only the number.');
  });

  it('shows the server verdict with its plain message', () => {
    const el = draw(<Verdict res={{ verdict: 'wrong', passed: 1, total: 2, message: 'Sample 2: Expected 1 line but you printed 2 lines. The extra line 2 is a blank line.' }} />);
    expect(q(el, 'bp-result').textContent).toContain('Wrong answer · 1 of 2 samples passed');
    expect(q(el, 'bp-message').textContent).toContain('The extra line 2 is a blank line.');
    const ok = draw(<Verdict res={{ verdict: 'accepted', passed: 7, total: 7, message: '', practice: true }} submit />);
    expect(q(ok, 'bp-result').textContent).toContain('Accepted · 7 of 7 tests passed');
    expect(q(ok, 'bp-practice')).not.toBeNull();
  });

  it('asks to sign in on the preview build (no API)', () => {
    const el = draw(<BeginnerContest />);
    expect(q(el, 'bc-preview')).not.toBeNull();
    expect(q(el, 'bc-rules').textContent).toContain('No Hard problems');
  });
});
