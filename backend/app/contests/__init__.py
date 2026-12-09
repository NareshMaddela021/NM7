"""Contests (C1: the Weekly Coding Contest). Built so later contest PRs plug in without changing the core:

  kinds.py     KINDS: a contest kind (key, label, its problem source, its scoring rule, its schedule, its length,
               who may enter). C1 registers "coding" (the Weekly Coding Contest). Later kinds ("aptitude", "sql",
               "college", "beginner") call kinds.register(Kind(...)) from their own module.
  schedule.py  IST date maths: a Weekly(weekday, hour, minute, minutes) slot in IST and its occurrences
               (start / end in UTC); a kind points at one, or has none (contests made by hand only).
  rules.py     the phase of a contest by the server's clock (draft, upcoming, live, ended, final), the timer lock
               (nothing is accepted outside the live window: no grace), and what of a problem may leave the server in
               each phase (hidden until start; reference solutions and explanations only once it has ended).
  scoring.py   SCORING: a scoring rule turns one person's judged submissions into a Result (score, solved, time);
               C1's "solved_time" rule: the problem's points when solved (no partial credit), time = from the start to
               the accepted submit + 5 minutes per wrong submit, counted only on problems eventually solved. Then the
               ranking (score, then time; full ties share a rank), the activity points and the board rows.
  sources.py   SOURCES: a problem source checks, shows and judges one kind of problem. C1 registers "coding"
               (stdin / stdout programs judged through the T14 code sandbox, app/trust/code/providers.py, with the
               hidden tests kept server-side). Later: "sql", "aptitude", "basics".
  board.py     the contest Scope and Source in #515's leaderboard registries (app/social/leaderboards.py SCOPES /
               SOURCES), and the contest board (rank, name, college, score, solved, time; own row pinned, blocks and
               "Show as Anonymous" respected).

The stored shapes (collections in app/core/db.py):
  contests               {_id, kind, title, start_at, end_at, status: draft | published | final, problems: [pid],
                          scoring, created_by, ...}
  contest_problems       the server-only copy: {_id, contest_id, order, source, title, level, points, statement,
                          samples, hidden, reference {lang: code}, explanation, validated}
  contest_registrations  {_id = contest:user, anonymous, at}
  contest_submissions    one per submit {contest_id, user_id, pid, language, code, verdict, passed, total, at, practice}
  contest_entries        the final row per person {_id = contest:user, rank, score, solved, time, disqualified, ...}
  contest_flags          copy-check flags for admin review {contest_id, users, pid, similarity, tabs, state, reason}
"""

# Every problem source and kind is registered as soon as app.contests is imported, so the importer and Admin's upload
# (which read sources.get(p["source"])), the automation pass (ensure_weekly over kinds.weekly(), finalise through
# Kind.points_for) and the publish gate (kind.extra["publish_check"]) see "basics" and "beginner" wherever they run.
from app.contests import basics_source, beginner  # noqa: E402, F401

# C2's kinds and sources ("aptitude", "sql") register on import of the package, so anything that looks a source up
# (the importer CLI, the Admin publish gate) finds them without importing their modules itself.
from app.contests import sprint as _sprint  # noqa: E402, F401
from app.contests import sqlchallenge as _sqlchallenge  # noqa: E402, F401
