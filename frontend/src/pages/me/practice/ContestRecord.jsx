// My contest record: the rating card, the badges, and the past contests (/me/practice/contests/past) with my own
// rank, rating change and badges, and links to each contest's final leaderboard and solutions. The rating card and
// badges are also used on the Contests page and in the profile area (pages/me/ContestRatingCard.jsx). Live only:
// the preview build has no API (lib/contestRecord.js).
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcCalendar, IcChart, IcFlame, IcStar, IcTrophy } from '../../../components/icons';
import { BADGES, BADGE_HELP, CONTESTS_PATH, boardLink, day, deltaText, earned, getRecord, rankText, ratingLine, solutionsLink, useContestRecord } from '../../../lib/contestRecord';
import '../../../styles/practice.css';

const ICON = { top10: IcStar, top100: IcTrophy, streak4: IcFlame };

/** One badge chip; `count` above 1 adds "x 3". */
export function BadgeChip({ k, count = 1 }) {
  const Icon = ICON[k] || IcStar;
  return (
    <span className="px-tag row g4" title={BADGE_HELP[k] || ''} data-testid={`cr-badge-${k}`}>
      <Icon size={14} />{BADGES[k] || k}{count > 1 ? ` x ${count}` : ''}
    </span>
  );
}

/** The rating and the badges earned so far (record: the GET /api/me/contest-record response). */
export function RatingSummary({ record, compact = false }) {
  if (!record) return null;
  const r = record.rating || {};
  const got = earned(record.counts);
  return (
    <section className="px-card stack g8" aria-label="Contest rating" data-testid="cr-summary">
      <span className="row g8 small muted"><IcChart size={16} />Contest rating</span>
      <strong className="px-big" data-testid="cr-rating">{r.rated ? r.rating : 'Not rated'}</strong>
      <span className="xs muted" data-testid="cr-rating-line">{ratingLine(r)}</span>
      {got.length > 0 && (
        <span className="row g8" style={{ flexWrap: 'wrap' }} data-testid="cr-badges">
          {got.map(([k, , n]) => <BadgeChip key={k} k={k} count={n} />)}
        </span>
      )}
      {!compact && got.length === 0 && <span className="xs muted">Badges: Top 10%, Top 100 and a 4-week contest streak. None yet.</span>}
    </section>
  );
}

/** One past contest: title, date, my rank, my rating change and badges, links to the final board and solutions. */
export function PastRow({ row }) {
  const m = row.mine;
  const delta = deltaText(m?.delta);
  return (
    <li className="px-card stack g8" data-testid="cr-past-row">
      <span className="row g8 small muted"><IcCalendar size={14} />{day(row.startAt)} · {row.label}{row.rated ? '' : ' · Unrated'}</span>
      <strong>{row.title}</strong>
      {m ? (
        <span className="row g8" style={{ flexWrap: 'wrap' }}>
          <span data-testid="cr-rank">{rankText(m)}</span>
          {!m.disqualified && <span className="small muted">{m.score} points · {m.solved} solved</span>}
          {delta && <span className="small" data-testid="cr-delta" data-up={Number(m.delta) > 0 || undefined}>Rating {delta}{m.after ? ` (now ${m.after})` : ''}</span>}
          {(m.badges || []).map((k) => <BadgeChip key={k} k={k} />)}
        </span>
      ) : <span className="small muted">You didn’t take part.</span>}
      <span className="row g8" style={{ flexWrap: 'wrap' }}>
        <Link className="btn btn-outline" to={boardLink(row.id, row.kind)} data-testid="cr-board-link">Final leaderboard</Link>
        <Link className="btn btn-outline" to={solutionsLink(row.id, row.kind)} data-testid="cr-solutions-link">Problems and solutions</Link>
      </span>
    </li>
  );
}

/** The past contests list with "Show older contests". */
export function PastContests({ rows, more, onMore, busy = false }) {
  if (!rows?.length) return <p className="small muted" data-testid="cr-past-empty">No past contests yet. The first results appear here about 15 minutes after a contest ends.</p>;
  return (
    <>
      <ul className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }} data-testid="cr-past">
        {rows.map((r) => <PastRow key={r.id} row={r} />)}
      </ul>
      {more && <button type="button" className="btn btn-outline" disabled={busy} onClick={onMore} data-testid="cr-more">{busy ? 'Loading…' : 'Show older contests'}</button>}
    </>
  );
}

export default function ContestRecordPage() {
  const [st, setSt] = useContestRecord();
  const [busy, setBusy] = useState(false);
  const d = st.data;
  const older = async () => {
    const last = d?.past?.[d.past.length - 1];
    if (!last) return;
    setBusy(true);
    try {
      const next = await getRecord({ before: last.startAt });
      setSt((s) => ({ ...s, data: { ...s.data, past: [...s.data.past, ...(next.past || [])], more: next.more } }));
    } catch (e) {
      setSt((s) => ({ ...s, error: e.message }));
    } finally { setBusy(false); }
  };
  return (
    <>
      <MeHead title="Past contests" sub="Your rank, rating change and badges in every contest, with the final leaderboards and solutions." />
      <div className="stack g12" data-testid="cr-page">
        <Link to={CONTESTS_PATH} className="small">Back to Contests</Link>
        {st.preview && <p className="small muted">Your contest record appears here on the live site.</p>}
        {st.loading && <p className="small muted">Loading…</p>}
        {st.error && <p className="small" role="alert">{st.error}</p>}
        {d && <RatingSummary record={d} />}
        {d && <PastContests rows={d.past} more={d.more} onMore={older} busy={busy} />}
      </div>
    </>
  );
}
