// The Replies inbox's labels: tabs filter by label, the header's response rate, the label chip with who decided it, the
// correction picker on every email reply, and "Mark as not selected" only on a "rejected" email reply (never a
// change by itself).
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { Entry, LABELS, filterRows, rateText } from './AutoApplyReplies';

const t = (k, v) => (v ? `${k}:${JSON.stringify(v)}` : k);
const row = (over) => ({ id: 'r:1', source: 'email', channel: 'email', label: 'Email to your apply address', itemId: 'i1', company: 'Kappa', title: '', from: 'hr@kappa.in', fromName: '', subject: 'Re', text: 'Hi', at: 1, kind: 'other', kindText: 'Reply', replyLabel: 'conversation', replyLabelBy: 'rules', interview: false, unread: false, ...over });
const html = (e) => renderToStaticMarkup(<Entry e={e} onOpen={vi.fn()} onRead={vi.fn()} onLabel={vi.fn()} onNotSelected={vi.fn()} />);

describe('reply labels', () => {
  it('tabs filter by label or unread', () => {
    const items = [row({ id: 'a', replyLabel: 'task', unread: true }), row({ id: 'b', replyLabel: 'interview' }), row({ id: 'c', replyLabel: null, source: 'status' })];
    expect(LABELS).toEqual(['conversation', 'task', 'interview', 'offer', 'rejected']);
    expect(filterRows(items, 'all').map((e) => e.id)).toEqual(['a', 'b', 'c']);
    expect(filterRows(items, 'task').map((e) => e.id)).toEqual(['a']);
    expect(filterRows(items, 'interview').map((e) => e.id)).toEqual(['b']);
    expect(filterRows(items, 'unread').map((e) => e.id)).toEqual(['a']);
    expect(filterRows(items, 'offer')).toEqual([]);
  });

  it('the response rate line', () => {
    expect(rateText({ rate: 50, replies: 1, sent: 2 }, t)).toBe('aa.rep.rate:{"rate":50,"n":1,"sent":2}');
    expect(rateText({ rate: null, replies: 0, sent: 0 }, t)).toBe('aa.rep.rateNone');
    expect(rateText(undefined, t)).toBe('aa.rep.rateNone');
  });

  it('an email reply shows its label, who decided and the picker; "Mark as not selected" only when rejected', () => {
    let h = html(row({ replyLabel: 'task', replyLabelBy: 'ai' }));
    expect(h).toContain('data-testid="aa2-inbox-label"');
    expect(h).toContain('Task');
    expect(h).toContain('sorted by AI');
    expect(h).toContain('data-testid="aa2-inbox-relabel"');
    expect(h).not.toContain('aa2-inbox-notselected');
    h = html(row({ replyLabel: 'rejected', replyLabelBy: 'user' }));
    expect(h).toContain('aa2-inbox-notselected');
    expect(h).toContain('Mark as not selected');
    expect(h).toContain('set by you');
    // a company's own "not selected" move: no button, no picker
    h = html(row({ source: 'status', status: 'rejected', replyLabel: 'rejected', replyLabelBy: 'company' }));
    expect(h).not.toContain('aa2-inbox-notselected');
    expect(h).not.toContain('aa2-inbox-relabel');
  });
});

describe('admin: the response rate', () => {
  it('site-wide over 30 days and per person', async () => {
    const { default: AutoApplyNumbers } = await import('../admin/live/AutoApplyNumbers');
    const aa = { channels: [], measures: [], responses: { rate: 25, replies: 1, sent: 4 }, responsePeople: [{ id: 'u1', name: 'Sai', sent: 4, replies: 1, rate: 25 }] };
    const h = renderToStaticMarkup(<AutoApplyNumbers aa={aa} />);
    expect(h).toContain('data-testid="dr-aa-responses"');
    expect(h).toContain('25%');
    expect(h).toContain('Sai');
  });
});
