// Admin -> Settings -> Test users: the count ("100 of 200 test users"), "Add 100 more" once the first 100 exist,
// and the on-page check before creating, adding or removing.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { TestUsersPanel, askText, countText, toAdd } from './TestUsers';

const row = (n) => ({ n, id: `id${n}`, name: `P${n} (test)`, kind: 'student', years: 0, resume: 'full', role: 'Data Analyst', city: 'Pune', opened: false });
const data = (count, more) => ({ count, total: 200, batch: 100, more, users: Array.from({ length: count }, (_, i) => row(i + 1)) });
const noop = () => {};
const panel = (d, ask = null) => renderToStaticMarkup(<TestUsersPanel d={d} busy={false} ask={ask} setAsk={noop} onCreate={noop} onMore={noop} onRemove={noop} onOpen={noop} onRepair={noop} />);

describe('Admin: test users', () => {
  it('shows the count out of 200', () => {
    expect(countText(data(0, false))).toBe('No test users yet');
    expect(countText(data(100, true))).toBe('100 of 200 test users');
    expect(countText(data(200, false))).toBe('200 of 200 test users');
    expect(panel(data(100, true))).toContain('100 of 200 test users');
  });
  it('shows "Add 100 more" only once the first 100 exist and there is room', () => {
    expect(panel(data(0, false))).not.toContain('test-users-more');
    expect(panel(data(0, false))).toContain('Create 100 test users');
    const h = panel(data(100, true));
    expect(h).toContain('Add 100 more');
    expect(h).toContain('Start fresh (create again)');
    expect(panel(data(200, false))).not.toContain('test-users-more');
    expect(toAdd(data(150, true))).toBe(50);
    expect(panel(data(150, true))).toContain('Add 50 more');
    expect(toAdd(data(200, false))).toBe(0);
  });
  it('asks on the page before creating or adding, with the count', () => {
    const h = panel(data(100, true), 'more');
    expect(h).toContain('This adds 100 more test users. You will have 200 of 200.');
    expect(h).toContain('test-users-more-confirm');
    expect(h).toContain('Cancel');
    expect(h).not.toContain('data-testid="test-users-more"'); // the button hides while asking: no double press
    expect(askText(data(0, false), 'create')).toBe('This creates 100 test users. You will have 100 of 200.');
    expect(askText(data(200, false), 'create')).toContain('removes all 200 test users and everything they made, then creates 100 fresh ones');
    expect(askText(data(200, false), 'remove')).toContain('removes all 200 test users');
    expect(panel(data(0, false), 'create')).toContain('test-users-create-confirm');
  });
  it('offers to clear empty resumes of No resume users once there are test users', () => {
    expect(panel(data(0, false))).not.toContain('test-users-repair');
    expect(panel(data(100, true))).toContain('Clear empty resumes of No resume users');
  });
  it('lists every test user', () => {
    expect(panel(data(200, false)).match(/data-testid="test-user-row"/g)).toHaveLength(200);
  });
});
