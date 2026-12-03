// The squad invite bonus on the Auto Apply pages: "+5 a day until 7 Dec" while it runs (5 extra Auto Apply
// applications a day for 7 days, from a friend's first purchase; backend app/me/squad.py). Nothing when none runs.

/** "7 Dec" for a bonus end date (ms), in India time. */
export const shortDate = (at) => new Date(at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', timeZone: 'Asia/Kolkata' });

export const bonusText = (b) => `+${b.extra} a day until ${shortDate(b.until)}`;

export function AutoBonus({ bonus }) {
  if (!bonus) return null;
  return (
    <p className="mcard mcard-tight mcard-accent small" style={{ margin: 0 }} role="status" lang="en" data-testid="aa-bonus">
      <strong>Invite bonus: {bonusText(bonus)}</strong> extra Auto Apply applications, on top of your daily limit.
    </p>
  );
}
