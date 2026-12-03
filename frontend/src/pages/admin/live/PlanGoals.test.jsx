// Admin -> Daily report -> "Plan goals": values with their units, "Not enough data", "Collecting since", the definition
// behind the "?" button, and the empty state.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import PlanGoals, { dayText, goalValue } from './PlanGoals';

const g = (over) => ({ key: 'replyRate', label: 'Reply rate', definition: 'Of the applications sent through Nm7 or by email.', unit: '%', value: 12.5, enough: true, base: 40, note: '5 of 40 applications', collectingSince: null, ...over });

describe('plan goals on the Daily report', () => {
  it('formats each unit', () => {
    expect(goalValue(g())).toBe('12.5%');
    expect(goalValue(g({ unit: 'minutes', value: 42 }))).toBe('42 min');
    expect(goalValue(g({ unit: '₹', value: 0.5 }))).toBe('₹0.5');
    expect(goalValue(g({ unit: 'per person', value: 1.25 }))).toBe('1.25');
    expect(goalValue(g({ unit: 'people', value: 1200 }))).toBe('1,200');
    expect(goalValue(g({ value: null, enough: false }))).toBeNull();
    expect(dayText('2026-11-29')).toBe('29 Nov 2026');
  });
  it('shows numbers, not enough data, collecting since and the definitions', () => {
    const out = renderToStaticMarkup(<PlanGoals p={{ goals: [
      g(),
      g({ key: 'onboardingDone', label: 'Onboarding finished', value: null, enough: false, base: 3, note: '1 of 3 sign-ups' }),
      g({ key: 'active3Days', label: 'Active 3+ days a week', unit: 'people', value: 4, collectingSince: '2026-11-29', definition: 'People who used the site on 3 or more different days.' }),
    ] }} />);
    expect(out).toContain('12.5%');
    expect(out).toContain('Not enough data');
    expect(out).toContain('Collecting since 29 Nov 2026');
    expect(out).toContain('People who used the site on 3 or more different days.');
    expect(out).toContain('aria-expanded="false"');
    expect(out).toContain('What &quot;Reply rate&quot; means');
  });
  it('shows the squad invite funnel under Invites per active user', () => {
    const parts = { invited: 12, senders: 2, joined: 4, purchased: 4, rewardGiven: 2, checking: 1, takenBack: 1 };
    const out = renderToStaticMarkup(<PlanGoals p={{ goals: [g({ key: 'invitesPerActive', label: 'Invites per active user', unit: 'per person', value: 2, note: '12 invites sent, 6 active people', parts })] }} />);
    expect(out).toContain('Invited: 12 (by 2 people)');
    expect(out).toContain('Joined: 4');
    expect(out).toContain('Bought a plan: 4 (2 reward given, 1 waiting for a check)');
    expect(out).toContain('Taken back after a refund: 1');
    expect(renderToStaticMarkup(<PlanGoals p={{ goals: [g()] }} />)).not.toContain('pg-parts');
  });
  it('says when the snapshot has no plan goals yet', () => {
    expect(renderToStaticMarkup(<PlanGoals p={null} />)).toContain('No numbers yet');
  });
});
