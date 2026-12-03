"""Code playground STEP C (learn and prove): every router, so app/main.py includes them with one line.

projects.py   projects with a file tree, their own tests, publishing on the profile
checks.py     hidden tests with a score, on the T14 sandbox (never in the browser), and the practice problems
problems.py   the practice problems (visible samples, hidden tests server-side)
daily_challenges.py the daily challenge by role, and the streak
tutor.py      the AI tutor (explain an error, a hint, a review) within the AI limits
(the notebook, the SQL lab and the debugger run only in the browser: nothing here)
"""

from app.playground import checks, daily_challenges, projects, tutor

ROUTERS = [
    projects.me,
    projects.public,
    checks.me,
    checks.public,
    daily_challenges.me,
    daily_challenges.public,
    tutor.me,
]
