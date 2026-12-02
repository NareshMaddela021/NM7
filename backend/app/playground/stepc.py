"""Code playground STEP C (learn and prove): every router, so app/main.py includes them with one line.

projects.py   projects with a file tree, their own tests, publishing on the profile
checks.py     hidden tests with a score, on the T14 sandbox (never in the browser), and the practice problems
problems.py   the practice problems (visible samples, hidden tests server-side)
"""

from app.playground import checks, projects

ROUTERS = [projects.me, projects.public, checks.me, checks.public]
