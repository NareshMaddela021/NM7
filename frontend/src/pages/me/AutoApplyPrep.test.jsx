// Interview prep: the card on an interview reply (inbox) and its open button; the prep view's sections (role questions,
// the common questions when there is no set, the job's skills and lines, the company page only when Nm7 has one, the
// AI likely questions or their button), and the strings in all three languages.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { PrepBody, PrepCard } from './AutoApplyPrep';
import { Entry } from './AutoApplyReplies';
import REPLIES from '../../i18n/replies.json';

const t = (k, v) => (v ? `${k}:${JSON.stringify(v)}` : k);
const tg = (k) => k;
const base = {
  itemId: 'i1', job: { title: 'Sales Executive', company: 'Orbit Labs', slug: 'sales-exec' }, invite: { subject: 'Interview on Friday', from: 'Priya', at: 1 },
  role: { test: 'Sales', role: 'Field sales executive' }, questions: [{ id: 'sales-i1', kind: 'experience', q: 'Tell me about your field sales work?', lang: 'en' }],
  common: [], skills: ['Negotiation'], fromPost: ['Meet the monthly sales target'], companyPage: null, ai: null, aiOn: true, practice: '/me/simple/practice', lang: 'en',
};
const body = (d, extra = {}) => renderToStaticMarkup(<MemoryRouter><PrepBody d={{ ...base, ...d }} t={t} tg={tg} onAi={vi.fn()} busy={false} note="" {...extra} /></MemoryRouter>);
const row = (over) => ({ id: 'r:1', source: 'email', channel: 'email', label: 'Email', itemId: 'i1', company: 'Orbit', title: '', from: 'hr@o.in', fromName: '', subject: 'Re', text: 'Hi', at: 1, kind: 'interview', kindText: 'Interview invite', replyLabel: 'interview', replyLabelBy: 'rules', interview: true, unread: false, ...over });

describe('interview prep', () => {
  it('the card shows on an interview reply only, and opens the prep view', () => {
    const entry = (e) => renderToStaticMarkup(<Entry e={e} onOpen={vi.fn()} onRead={vi.fn()} onLabel={vi.fn()} onNotSelected={vi.fn()} onPrep={vi.fn()} />);
    expect(entry(row({ prep: true }))).toContain('data-testid="aa2-prep-card"');
    expect(entry(row({ prep: false, replyLabel: 'task', interview: false }))).not.toContain('aa2-prep-card');
    const onOpen = vi.fn();
    const card = PrepCard({ t, onOpen });
    const btn = card.props.children.find((c) => c?.type === 'button');
    btn.props.onClick();
    expect(onOpen).toHaveBeenCalled();
  });

  it('role questions, skills, the post, the AI button; nothing about the company without a page', () => {
    const h = body({});
    expect(h).toContain('aa.prep.role.h:{&quot;role&quot;:&quot;Field sales executive&quot;}');
    expect(h).toContain('Tell me about your field sales work?');
    expect(h).toContain('aa.prep.skills.q:{&quot;skill&quot;:&quot;Negotiation&quot;}');
    expect(h).toContain('Meet the monthly sales target');
    expect(h).toContain('data-testid="aa2-prep-company-none"');
    expect(h).not.toContain('aa2-prep-company-link');
    expect(h).toContain('data-testid="aa2-prep-ai-make"');
    expect(h).toContain('href="/me/simple/practice"');
    expect(body({ practice: null })).not.toContain('aa2-prep-practice'); // the Easy dashboard is off
    expect(h).toContain('aa.prep.invite');
  });

  it('the common questions with no set, the company page when Nm7 has one, cached AI questions, English-only note', () => {
    let h = body({ role: null, questions: [], common: ['q1', 'q2'] });
    expect(h).toContain('data-testid="aa2-prep-common"');
    expect(h).toContain('simple.pr.q1');
    h = body({ companyPage: { name: 'Orbit Labs Pvt Ltd', slug: 'orbit', about: 'We make billing apps.', industry: 'Software', website: '' } });
    expect(h).toContain('We make billing apps.');
    expect(h).toContain('href="/companies/orbit"');
    h = body({ ai: { questions: ['How do you plan your shop visits?'], lang: 'en', at: 1 } });
    expect(h).toContain('How do you plan your shop visits?');
    expect(h).not.toContain('aa2-prep-ai-make');
    expect(body({ aiOn: false })).not.toContain('aa2-prep-ai');
    expect(body({ lang: 'te' })).toContain('aa2-prep-enonly');
    expect(body({}, { note: 'x' })).toContain('aa2-prep-ai-off');
  });

  it('every string in English, Telugu and Hindi', () => {
    const keys = Object.keys(REPLIES.en).filter((k) => k.startsWith('aa.prep.'));
    expect(keys.length).toBeGreaterThan(20);
    for (const k of keys) {
      expect(REPLIES.te[k], k).toMatch(/[ఀ-౿]/);
      expect(REPLIES.hi[k], k).toMatch(/[ऀ-ॿ]/);
    }
  });
});
