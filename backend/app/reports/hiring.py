"""G3: the monthly "Nm7 Fresher Hiring Report", made only from Nm7's own job posts (the jobs collection).

What counts (the methodology section of the public page says the same, in plain words):
  - The month: jobs whose posting date (posted_at, else when Nm7 added it) falls in that calendar month in India (IST).
  - A fresher job: open to people with 0 to 2 years of experience. It is an internship, or the fewest years it asks for
    (experience_min, else the low end of its experience band) is 2 or less, and its title is not a senior one (Senior,
    Lead, Manager, Head, ...). A job that states no experience at all is not counted. With PR #343 merged the same
    rules come from app/jobs/levelfit.py (hidden("fresher", job), need(), is_intern()); before that a small copy of
    the year limits below is used. `RULES` in the snapshot says which one made it.
  - Left out: demo jobs, test jobs (made by test users, "(demo)"/"test" companies, example.com or .invalid apply
    addresses, titles such as "Test job"), jobs waiting for Admin review, jobs Admin did not approve, jobs closed after
    reports or removed on request, and duplicates (the same company, title and cities posted twice, from two sources
    or with two apply links: counted once).
  - Small groups are hidden: a city, role or title row needs MIN_ROW fresher jobs; a salary range needs MIN_SALARY
    jobs that stated a salary. Salaries are never estimated: only jobs that state one count, and the report says how
    many did. A range is the middle half (25th to 75th percentile) of each job's own mid-point, in rupees a month.
  - Month over month: against the previous month's frozen snapshot when there is one, else the previous month worked
    out the same way at the time this snapshot is made.

build() is pure (a list of job documents in, the report's data out) so it can be tested on fixture jobs; csv_text()
writes the same tables the page shows, so the download always matches them.
"""

from __future__ import annotations

import csv
import io
import math
import re
import unicodedata
from datetime import date, datetime, time
from typing import Any

from app.core.time import IST
from app.jobs.model import BAND_YEARS

try:  # PR #343 (levelfit): the one place for a job's level. Until it is merged, the small fallback below.
    from app.jobs import levelfit  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - depends on which PRs are merged
    levelfit = None

KIND = "fresher-hiring"
VERSION = 1  # bump when the rules change; each snapshot keeps the version that made it
MAX_YEARS = 2  # "fresher": open to 0-2 years
MIN_ROW = 5  # fewest fresher jobs for a city / role / title row
MIN_SALARY = 10  # fewest jobs with a stated salary for a range
MIN_PUBLISH = 30  # fewest fresher jobs in a month for the report to be published (no thin pages)
TOP = 10  # rows per table
AUTHOR = "Nm7 Research"
MONTH_RE = re.compile(r"^(20\d\d)-(0[1-9]|1[0-2])$")

# fields read from each job (nothing personal: jobs only)
FIELDS = {
    "title": 1, "display_title": 1, "company.name": 1, "locations": 1, "remote": 1, "work_type": 1, "job_type": 1,
    "experience": 1, "experience_min": 1, "experience_max": 1, "salary": 1, "status": 1, "closed_reason": 1,
    "demo": 1, "created_by": 1, "apply": 1, "posted_at": 1, "created_at": 1, "source": 1,
}  # fmt: skip

# --- the fresher rule (fallback until #343) -------------------------------------------------------------------------

_SENIOR = re.compile(
    r"\b(?:senior(?!\s+(?:living|care|citizens?))|sr|lead(?!\s*-?\s*gen)|manager|head|principal|director|architect|"
    r"vp|vice\s+president|chief)\b",
    re.I,
)
_INTERN = re.compile(r"\b(?:intern|interns|internship|trainee|apprentice|apprenticeship|fresher|freshers)\b", re.I)


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, int | float) and not isinstance(v, bool) else None


def need(j: dict[str, Any]) -> float | None:
    """The fewest years the job asks for, when it says (experience_min, else its band)."""
    if levelfit is not None:
        return levelfit.need(j)
    lo = _num(j.get("experience_min"))
    if lo is not None:
        return lo
    b = BAND_YEARS.get(str(j.get("experience") or ""))
    return float(b[0]) if b else None


def is_intern(j: dict[str, Any]) -> bool:
    if levelfit is not None:
        return levelfit.is_intern(j)
    if j.get("job_type") == "internship" or j.get("experience") == "internship":
        return True
    return need(j) is None and _INTERN.search(str(j.get("title") or "")) is not None


def is_fresher(j: dict[str, Any]) -> bool:
    """Open to 0-2 years: an internship, or asks for 2 years or less; never a senior title."""
    if levelfit is not None:
        if levelfit.hidden("fresher", j):
            return False
    elif _SENIOR.search(str(j.get("title") or "")):
        return False
    n = need(j)
    if n is not None and n > MAX_YEARS:
        return False
    return is_intern(j) or n is not None


RULES = "levelfit (#343)" if levelfit is not None else "fallback"

# --- the bands ------------------------------------------------------------------------------------------------------

BANDS = (
    ("internship", "Internship"),
    ("fresher", "Fresher (0 years)"),
    ("0_1", "0–1 years"),
    ("0_2", "0–2 years or more"),
    ("1_2", "1–2 years"),
    ("2_3", "2–3 years"),
)
BAND_LABEL = dict(BANDS)


def band_of(j: dict[str, Any]) -> str:
    """The band of a fresher job, by the fewest years it asks for (and the most, for jobs from 0)."""
    if is_intern(j):
        return "internship"
    n = need(j) or 0.0
    if n >= 2:
        return "2_3"
    if n >= 1:
        return "1_2"
    hi = _num(j.get("experience_max"))
    if hi is None:
        b = BAND_YEARS.get(str(j.get("experience") or ""))
        hi = float(b[1]) if b and b[1] is not None else None
    if not hi:
        return "fresher"
    return "0_1" if hi <= 1 else "0_2"


# --- what is left out -----------------------------------------------------------------------------------------------

_TEST_COMPANY = re.compile(
    r"(?:^|\()\s*(?:test|testing|demo|dummy|sample|example|fake)\s*(?:\)|$)|"
    r"^(?:test|demo|dummy|sample|example|fake)\s+(?:company|co|corp|org|ltd|pvt|inc|employer|business)\b|"
    r"\((?:demo|test)\)",
    re.I,
)
_TEST_TITLE = re.compile(
    r"^\s*(?:test|testing|dummy|sample|demo|fake)(?:\s+(?:job|post|posting|role|opening|listing))?\s*\d*\s*$|"
    r"\b(?:do\s+not\s+apply|ignore\s+this|test\s+job|dummy\s+job|test\s+posting)\b",
    re.I,
)
_TEST_HOST = re.compile(r"^https?://(?:[^/]*\.)?(?:example\.(?:com|org|net)|localhost|[^/]*\.(?:test|invalid))(?:[:/]|$)",
                        re.I)  # fmt: skip
_REMOVED = re.compile(r"^(?:not approved|closed after reports|removed)", re.I)


def is_test(j: dict[str, Any]) -> bool:
    from app.core.testusers import is_test_address, is_test_user

    if j.get("demo"):
        return True
    if is_test_user(j.get("created_by")):
        return True
    company = str((j.get("company") or {}).get("name") or "")
    if _TEST_COMPANY.search(company.strip()):
        return True
    if _TEST_TITLE.search(str(j.get("title") or "")):
        return True
    a = j.get("apply") or {}
    if _TEST_HOST.search(str(a.get("url") or "")) or is_test_address(str(a.get("email") or "")):
        return True
    return False


def is_removed(j: dict[str, Any]) -> bool:
    """Waiting for Admin review, not approved, closed after reports or removed on request."""
    return j.get("status") == "review" or bool(_REMOVED.search(str(j.get("closed_reason") or "")))


def _fold(text: Any) -> str:
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def title_of(j: dict[str, Any]) -> str:
    from app.jobs.searchtext import shown_title

    try:
        return " ".join(str(shown_title(j) or j.get("title") or "").split())
    except Exception:  # noqa: BLE001  (a strange title never stops the report)
        return " ".join(str(j.get("title") or "").split())


def cities_of(j: dict[str, Any]) -> list[str]:
    """The job's cities in their one spelling ("India" alone is not a city); "Remote" for a remote job with none."""
    from app.jobsearch.parse import canonical_cities

    out = [c for c in canonical_cities(j.get("locations") or []) if c.lower() != "india"]
    if not out and (j.get("remote") or j.get("work_type") == "remote"):
        return ["Remote"]
    return out


def dup_key(j: dict[str, Any]) -> str:
    """Two posts of the same job: the same company, the same title and the same cities (any source, any apply link)."""
    company = _fold((j.get("company") or {}).get("name"))
    places = "|".join(sorted(_fold(c) for c in cities_of(j))) or "-"
    return f"{company}\x1f{_fold(title_of(j))}\x1f{places}"


def family_of(j: dict[str, Any]) -> str:
    """The role family of the job's title (the job search's families: "Data analyst", "Software developer", ...), the
    first one named in the title; "" when none is."""
    from app.jobs import searchtext as st

    toks = st.tokens(title_of(j))
    idx, n = st.term_index(), st.max_term_len()
    for i in range(len(toks)):
        for k in range(min(n, len(toks) - i), 0, -1):
            fams = idx.get(tuple(toks[i : i + k]))
            if fams:
                return st.families()[fams[0]].label
    return ""


# --- the month ------------------------------------------------------------------------------------------------------


def month_ok(month: str) -> bool:
    return bool(MONTH_RE.match(str(month or "")))


def month_bounds(month: str) -> tuple[datetime, datetime]:
    """The first moment of the month and of the next one, in IST (as aware datetimes)."""
    y, m = int(month[:4]), int(month[5:7])
    start = datetime.combine(date(y, m, 1), time.min, IST)
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    return start, datetime.combine(date(ny, nm, 1), time.min, IST)


def shift(month: str, by: int) -> str:
    y, m = int(month[:4]), int(month[5:7]) - 1 + by
    return f"{y + m // 12:04d}-{m % 12 + 1:02d}"


def month_label(month: str) -> str:
    return date(int(month[:4]), int(month[5:7]), 1).strftime("%B %Y")


def last_day(month: str) -> str:
    start, end = month_bounds(month)
    return date.fromordinal(end.date().toordinal() - 1).isoformat()


# --- salary ---------------------------------------------------------------------------------------------------------


def monthly_mid(s: Any) -> float | None:
    from app.seek.salary import monthly_mid as mid

    if not isinstance(s, dict):
        return None
    try:
        v = mid(s)
    except (TypeError, ValueError):
        return None
    return v if v and v > 0 else None


def _round500(x: float) -> int:
    return int(math.floor(x / 500.0 + 0.5) * 500)


def salary_range(mids: list[float]) -> dict[str, int] | None:
    """The middle half and the median of the stated salaries (rupees a month), only with MIN_SALARY or more."""
    from app.seek.salary import percentile

    if len(mids) < MIN_SALARY:
        return None
    return {"p25": _round500(percentile(mids, 0.25)), "median": _round500(percentile(mids, 0.5)),
            "p75": _round500(percentile(mids, 0.75))}  # fmt: skip


# --- the report -----------------------------------------------------------------------------------------------------


def _pct(n: int, total: int) -> float | None:
    return round(100.0 * n / total, 1) if total else None


def _change(now_n: int, prev_n: int | None) -> float | None:
    """The change in percent against last month; None when last month had too few to compare."""
    if prev_n is None or prev_n < MIN_ROW:
        return None
    return round(100.0 * (now_n - prev_n) / prev_n, 1)


def count(jobs: list[dict[str, Any]]) -> dict[str, Any]:
    """The counts behind a month: what was left out and why, and the fresher jobs by city, family, title and band."""
    seen: set[str] = set()
    out: dict[str, Any] = {"posted": 0, "test": 0, "removed": 0, "duplicate": 0, "kept": 0, "fresher": 0,
                           "city": {}, "family": {}, "title": {}, "band": {}, "salary": {}}  # fmt: skip
    # the earliest post of a job wins (the others are its copies)
    ordered = sorted(jobs, key=lambda j: (str(j.get("posted_at") or j.get("created_at") or ""), str(j.get("_id"))))
    titles: dict[str, str] = {}
    for j in ordered:
        out["posted"] += 1
        if is_test(j):
            out["test"] += 1
            continue
        if is_removed(j):
            out["removed"] += 1
            continue
        k = dup_key(j)
        if k in seen:
            out["duplicate"] += 1
            continue
        seen.add(k)
        out["kept"] += 1
        if not is_fresher(j):
            continue
        out["fresher"] += 1
        for c in cities_of(j):
            out["city"][c] = out["city"].get(c, 0) + 1
        fam = family_of(j) or "Other roles"
        out["family"][fam] = out["family"].get(fam, 0) + 1
        t = title_of(j)
        tk = _fold(t)
        if tk:
            titles.setdefault(tk, t)
            out["title"][titles[tk]] = out["title"].get(titles[tk], 0) + 1
        b = band_of(j)
        out["band"][b] = out["band"].get(b, 0) + 1
        mid = monthly_mid(j.get("salary"))
        sal = out["salary"].setdefault(b, [])
        if mid is not None:
            sal.append(round(mid, 2))
    return out


def _top(counts: dict[str, int], prev: dict[str, int] | None, total: int, skip: tuple[str, ...] = ()) -> list[list]:
    """The biggest rows with MIN_ROW or more: [name, jobs, share %, last month (None: no last month), change %]."""
    rows = sorted(((k, v) for k, v in counts.items() if v >= MIN_ROW and k not in skip), key=lambda x: (-x[1], x[0]))
    out = []
    for k, v in rows[:TOP]:
        pv = prev.get(k, 0) if prev is not None else None
        out.append([k, v, _pct(v, total), pv, _change(v, pv)])
    return out


def _rupees(n: int) -> str:
    s = str(int(n))
    if len(s) > 3:  # Indian grouping: 1,25,000
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2) : i] for i in range(len(head), 0, -2)][::-1])
        s = f"{head},{tail}"
    return f"₹{s}"


def findings(month: str, c: dict[str, Any], prev: dict[str, Any] | None, prev_month: str) -> list[str]:
    """Two or three plain sentences, each from the numbers in the tables (nothing else)."""
    out: list[str] = []
    n = c["fresher"]
    label = month_label(month)
    first = f"Nm7 listed {n:,} fresher jobs (internships and jobs asking 0–2 years) posted in {label}"
    ch = _change(n, prev.get("fresher") if prev else None)
    if ch is not None and prev:
        was = f"{prev['fresher']:,} in {month_label(prev_month)}"
        first += f", {'up' if ch > 0 else 'down'} {abs(ch):g}% from {was}" if ch else f", the same as {was}"
    out.append(first + ".")
    cities = [(k, v) for k, v in sorted(c["city"].items(), key=lambda x: (-x[1], x[0])) if v >= MIN_ROW]
    fams = [(k, v) for k, v in sorted(c["family"].items(), key=lambda x: (-x[1], x[0]))
            if v >= MIN_ROW and k != "Other roles"]  # fmt: skip
    if cities:
        k, v = cities[0]
        where = "Remote jobs were the largest group" if k == "Remote" else f"{k} had the most"
        s = f"{where}: {v:,} jobs ({_pct(v, n):g}% of fresher jobs)"
        if fams:
            s += f"; the most common role family was {fams[0][0]} ({fams[0][1]:,} jobs)"
        out.append(s + ".")
    mids = [x for xs in c["salary"].values() for x in xs]
    stated = len(mids)
    r = salary_range(mids)
    if r:
        paid = f"{_rupees(r['p25'])}–{_rupees(r['p75'])} a month (median {_rupees(r['median'])})"
        out.append(f"{stated:,} of {n:,} fresher jobs ({_pct(stated, n):g}%) stated a salary; for those, the middle "
                   f"half paid {paid}.")  # fmt: skip
    elif n:
        out.append(f"Only {stated:,} of {n:,} fresher jobs stated a salary, too few to show a salary range.")
    return out[:3]


def _range_cells(r: dict[str, int] | None) -> list[int | None]:
    return [r[x] if r else None for x in ("p25", "median", "p75")]


def tables(c: dict[str, Any], prev: dict[str, Any] | None) -> list[dict[str, Any]]:
    """The tables of the page and of the CSV, in order (raw values: numbers, or None for "not shown")."""
    n = c["fresher"]
    p = prev or None
    change_cols = ["Fresher jobs", "Share of fresher jobs (%)", "Last month", "Change (%)"]
    overview = [
        ["Jobs posted in the month (after exclusions)", c["kept"]],
        ["Fresher jobs (internship or 0–2 years)", n],
        ["Fresher share of jobs (%)", _pct(n, c["kept"])],
        ["Fresher jobs last month", p["fresher"] if p else None],
        ["Change from last month (%)", _change(n, p["fresher"] if p else None)],
        ["Left out: test and demo jobs", c["test"]],
        ["Left out: not approved, reported or removed", c["removed"]],
        ["Left out: duplicates", c["duplicate"]],
    ]
    bands = []
    salary = []
    for key, label in BANDS:
        v = c["band"].get(key, 0)
        pv = p.get("band", {}).get(key, 0) if p else None
        bands.append([label, v, _pct(v, n), pv, _change(v, pv)])
        mids = c["salary"].get(key, [])
        r = salary_range(mids)
        salary.append([label, v, len(mids), _pct(len(mids), v), *_range_cells(r)])
    all_mids = [x for xs in c["salary"].values() for x in xs]
    r = salary_range(all_mids)
    salary.append(["All fresher jobs", n, len(all_mids), _pct(len(all_mids), n),
                   *_range_cells(r)])  # fmt: skip
    sal_cols = ["Experience asked", "Fresher jobs", "Stated a salary", "Share that stated a salary (%)",
                "Lower quarter (₹ a month)", "Median (₹ a month)", "Upper quarter (₹ a month)"]  # fmt: skip
    return [
        {"id": "overview", "title": "Overview", "columns": ["Measure", "Value"], "rows": overview},
        {"id": "cities", "title": "Top cities", "columns": ["City", *change_cols],
         "rows": _top(c["city"], p["city"] if p else None, n),
         "note": f"A job in two cities counts in both. Cities with fewer than {MIN_ROW} fresher jobs are not shown."},
        {"id": "roles", "title": "Top role families", "columns": ["Role family", *change_cols],
         "rows": _top(c["family"], p["family"] if p else None, n, skip=("Other roles",)),
         "note": f"Role families with fewer than {MIN_ROW} fresher jobs are not shown."},
        {"id": "titles", "title": "Top job titles", "columns": ["Job title", *change_cols],
         "rows": _top(c["title"], p["title"] if p else None, n),
         "note": f"Titles with fewer than {MIN_ROW} fresher jobs are not shown."},
        {"id": "experience", "title": "Experience asked", "columns": ["Experience asked", *change_cols], "rows": bands,
         "note": "Each job is in the band of the fewest years it asks for."},
        {"id": "salary", "title": "Salary where stated", "columns": sal_cols, "rows": salary,
         "note": f"Only jobs that state a salary count. A range shows with at least {MIN_SALARY} of them; "
                 "each job counts once, at the middle of its own range."},
    ]  # fmt: skip


def _prev_counts(c: dict[str, Any]) -> dict[str, Any]:
    """What a later month compares against (kept in the snapshot, so later reports use frozen numbers)."""
    return {k: c[k] for k in ("fresher", "kept", "city", "family", "title", "band")}


def build(month: str, jobs: list[dict[str, Any]], prev: dict[str, Any] | None, prev_source: str = "") -> dict[str, Any]:
    """The report's data for one month from that month's job documents. prev: the previous month's compare counts
    (from its snapshot, or worked out now), or None."""
    c = count(jobs)
    start, end = month_bounds(month)
    prev_month = shift(month, -1)
    return {
        "kind": KIND,
        "month": month,
        "label": month_label(month),
        "title": f"Nm7 Fresher Hiring Report: {month_label(month)}",
        "period": {"start": start.date().isoformat(), "end": last_day(month)},
        "prevMonth": prev_month,
        "prevSource": prev_source if prev else "",
        "totals": {
            "posted": c["posted"],
            "kept": c["kept"],
            "fresher": c["fresher"],
            "test": c["test"],
            "removed": c["removed"],
            "duplicate": c["duplicate"],
            "salaryStated": sum(len(x) for x in c["salary"].values()),
        },  # fmt: skip
        "summary": findings(month, c, prev, prev_month),
        "tables": tables(c, prev),
        "compare": _prev_counts(c),
        "rules": {
            "version": VERSION,
            "level": RULES,
            "maxYears": MAX_YEARS,
            "minRow": MIN_ROW,
            "minSalary": MIN_SALARY,
            "minPublish": MIN_PUBLISH,
        },  # fmt: skip
        "author": AUTHOR,
    }


# --- the download ---------------------------------------------------------------------------------------------------


def _cell(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def csv_text(report: dict[str, Any]) -> str:
    """The tables as one CSV: for each table, a line with its title, its header, its rows and an empty line. The
    same values as the page (an empty cell where the page shows a dash)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow([report.get("title", ""), f"{report['period']['start']} to {report['period']['end']}", "nm7.si"])
    w.writerow([])
    for t in report.get("tables") or []:
        w.writerow([t["title"]])
        w.writerow(t["columns"])
        for row in t["rows"]:
            w.writerow([_safe(_cell(v)) for v in row])
        w.writerow([])
    return buf.getvalue()


def _safe(s: str) -> str:
    """A cell a spreadsheet would run as a formula (=, +, -, @ first) gets a leading apostrophe; numbers stay."""
    if s and s[0] in "=+-@\t\r" and not re.match(r"^-?\d+(\.\d+)?$", s):
        return "'" + s
    return s


def read_csv(text: str) -> list[dict[str, Any]]:
    """The tables back from csv_text() (for tests and checks): [{title, columns, rows (as strings)}]."""
    rows = list(csv.reader(io.StringIO(text)))
    out: list[dict[str, Any]] = []
    i = 2
    while i < len(rows):
        if not rows[i]:
            i += 1
            continue
        title, cols = rows[i][0], rows[i + 1]
        i += 2
        body = []
        while i < len(rows) and rows[i]:
            body.append(rows[i])
            i += 1
        out.append({"title": title, "columns": cols, "rows": body})
    return out
