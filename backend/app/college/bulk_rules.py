"""College bulk invite, the rules (no database): checking an uploaded student list row by row.

The browser reads the .xlsx / .csv file and maps its columns (frontend/src/lib/bulkInvite); the server checks every
row here, both for the Check step and again when the invites are sent, so the browser is never trusted.

Problems (red: the row can't be invited until it is fixed or skipped):
  roll_missing, name_missing, email_missing, email_invalid, roll_duplicate, email_duplicate, department_missing,
  department_unknown, batch_invalid, id_number (an Aadhaar / PAN-like number in a field: Nm7 never stores those)
Fixes (orange: changed automatically, shown so the coordinator can see them):
  department aliases ("Electrical" is EEE, "Comp Sci" is CSE), a batch written as a range ("2022-2026" is 2026),
  a phone that isn't a 10-digit Indian number is left out.
"""

import re
from typing import Any

from app.orgs.service import holds_id_number

MAX_ROWS = 5000
FIELDS = ("roll_no", "name", "email", "department", "batch", "phone")
EMAIL = re.compile(r"^[^\s@,;<>\"']+@[^\s@,;<>\"']+\.[A-Za-z]{2,}$")

# Short department codes a group is named after, with the full name shown next to them
DEPARTMENTS: dict[str, str] = {
    "CSE": "Computer Science and Engineering",
    "IT": "Information Technology",
    "ECE": "Electronics and Communication",
    "EEE": "Electrical and Electronics",
    "MECH": "Mechanical",
    "CIVIL": "Civil",
    "CHEM": "Chemical",
    "BIOTECH": "Biotechnology",
    "AIML": "AI and Machine Learning",
    "AIDS": "AI and Data Science",
    "DS": "Data Science",
    "CYBER": "Cyber Security",
    "AERO": "Aeronautical",
    "AUTO": "Automobile",
    "MINING": "Mining",
    "AGRI": "Agricultural",
    "PHARMA": "Pharmacy",
    "BCA": "BCA",
    "MCA": "MCA",
    "BBA": "BBA",
    "MBA": "MBA",
    "BCOM": "B.Com",
    "BSC": "B.Sc",
}

# Other ways colleges write the same department (compared without case, spaces or punctuation)
ALIASES: dict[str, str] = {
    **{k: "CSE" for k in ("cs", "compsci", "computerscience", "computerscienceandengineering", "computers",
                           "computerengineering", "computerscienceengineering", "comp", "compscience")},
    **{k: "IT" for k in ("informationtechnology", "infotech")},
    **{k: "ECE" for k in ("ec", "electronics", "electronicsandcommunication", "electronicsandcommunicationengineering",
                           "electronicsandcommunications", "electronicscommunication")},
    **{k: "EEE" for k in ("ee", "electrical", "electricalengineering", "electricalandelectronics",
                           "electricalandelectronicsengineering", "electricalelectronics")},
    **{k: "MECH" for k in ("me", "mechanical", "mechanicalengineering", "mech")},
    **{k: "CIVIL" for k in ("ce", "civilengineering")},
    **{k: "CHEM" for k in ("chemical", "chemicalengineering")},
    **{k: "BIOTECH" for k in ("bt", "biotechnology")},
    **{k: "AIML" for k in ("csm", "aiandml", "aiml", "cseaiml", "artificialintelligenceandmachinelearning")},
    **{k: "AIDS" for k in ("aid", "aianddatascience", "artificialintelligenceanddatascience", "aids", "aiandds")},
    **{k: "DS" for k in ("csd", "datascience", "csds")},
    **{k: "CYBER" for k in ("csc", "cybersecurity", "csecybersecurity")},
    **{k: "AERO" for k in ("aeronautical", "aeronauticalengineering", "aerospace")},
    **{k: "AUTO" for k in ("automobile", "automobileengineering")},
    **{k: "AGRI" for k in ("agriculture", "agricultural", "agriculturalengineering")},
    **{k: "PHARMA" for k in ("pharmacy", "bpharm", "pharmd")},
    **{k: "BCOM" for k in ("bcom",)},
    **{k: "BSC" for k in ("bsc",)},
}  # fmt: skip

MESSAGES = {
    "roll_missing": "Roll number is missing.",
    "name_missing": "Name is missing.",
    "email_missing": "Email is missing.",
    "email_invalid": "This email address doesn’t look right.",
    "roll_duplicate": "The same roll number is on another row.",
    "email_duplicate": "The same email is on another row.",
    "department_missing": "Department is missing.",
    "department_unknown": "We don’t know this department. Pick one from the list, or add it as a department.",
    "batch_invalid": "Batch should be a year of passing, like 2026.",
    "id_number": "This looks like an ID number (Aadhaar, PAN…). Nm7 never stores those.",
    "not_your_group": "You can invite only into your own groups. Ask your Owner to add this group to your access.",
}


def squash(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def clean_text(v: Any, n: int = 120) -> str:
    """A cell as one tidy line (numbers from a spreadsheet lose a trailing ".0")."""
    s = "" if v is None else str(v)
    s = re.sub(r"^(\d+)\.0$", r"\1", s.strip())
    return " ".join(s.split())[:n]


def department_of(value: str, extra: list[str] | None = None) -> tuple[str | None, bool]:
    """(the department code, whether it was changed from what was written); (None, False) when unknown."""
    v = clean_text(value, 60)
    if not v:
        return None, False
    up = v.upper()
    if up in DEPARTMENTS:
        return up, up != v
    for e in extra or []:
        if squash(e) == squash(v):
            return clean_text(e, 60), clean_text(e, 60) != v
    sq = squash(v)
    if sq.upper() in DEPARTMENTS:  # "C.S.E", "cse "
        return sq.upper(), True
    for code, full in DEPARTMENTS.items():
        if squash(full) == sq:
            return code, True
    code = ALIASES.get(sq)
    if not code:  # "B.Tech CSE", "CSE - A section": a known code as one of the words
        words = {w.upper() for w in re.findall(r"[A-Za-z]+", v)}
        hits = sorted(c for c in DEPARTMENTS if c in words)
        code = hits[0] if len(hits) == 1 else None
    return (code, True) if code else (None, False)


def batch_of(value: Any) -> tuple[int | None, bool, bool]:
    """(year, changed, ok): "" is allowed (no batch), "2022-2026" is 2026, anything else must be a year."""
    v = clean_text(value, 20)
    if not v:
        return None, False, True
    years = re.findall(r"(?<!\d)(19[5-9]\d|20\d\d|21\d\d)(?!\d)", v)
    if not years:
        short = re.fullmatch(r"'?(\d{2})", v)  # "'26" or "26"
        if short:
            return 2000 + int(short.group(1)), True, True
        return None, False, False
    y = int(years[-1])
    return y, str(y) != v, True


def phone_of(value: Any) -> tuple[str, bool]:
    """(a 10-digit number or "", whether it was changed)."""
    v = clean_text(value, 30)
    if not v:
        return "", False
    d = re.sub(r"\D", "", v)
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    if len(d) == 10 and d[0] in "6789":
        return d, d != v
    return "", True


def group_name(department: str, batch: int | None) -> str:
    return f"{department} {batch}" if batch else department


def group_key(department: str, batch: int | None) -> str:
    return f"{squash(department)}|{batch or ''}"


def check_rows(
    rows: list[dict[str, Any]],
    *,
    extra_departments: list[str] | None = None,
    allowed_keys: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Every row with its cleaned values, problems (red) and fixes (orange). `allowed_keys`: the group keys a
    coordinator limited to some groups may invite into (None: any)."""
    out: list[dict[str, Any]] = []
    for i, raw in enumerate(rows):
        r = {k: raw.get(k) for k in FIELDS}
        problems: list[str] = []
        fixes: list[dict[str, str]] = []
        roll = clean_text(r["roll_no"], 40)
        name = clean_text(r["name"], 100)
        email = clean_text(r["email"], 200).strip("<>").lower()
        dept_raw = clean_text(r["department"], 60)
        if not roll:
            problems.append("roll_missing")
        if not name:
            problems.append("name_missing")
        if not email:
            problems.append("email_missing")
        elif not EMAIL.match(email):
            problems.append("email_invalid")
        dept, changed = department_of(dept_raw, extra_departments)
        if not dept_raw:
            problems.append("department_missing")
        elif not dept:
            problems.append("department_unknown")
        elif changed:
            fixes.append({"field": "department", "from": dept_raw, "to": dept})
        batch, b_changed, b_ok = batch_of(r["batch"])
        if not b_ok:
            problems.append("batch_invalid")
        elif b_changed:
            fixes.append({"field": "batch", "from": clean_text(r["batch"], 20), "to": str(batch)})
        phone, p_changed = phone_of(r["phone"])
        if p_changed and not phone:
            fixes.append({"field": "phone", "from": clean_text(r["phone"], 30), "to": ""})
        if any(holds_id_number(x) for x in (roll, name, dept_raw)):
            problems.append("id_number")
        key = group_key(dept, batch) if dept else None
        if key and allowed_keys is not None and key not in allowed_keys:
            problems.append("not_your_group")
        out.append(
            {
                "i": i,
                "roll_no": roll,
                "name": name,
                "email": email,
                "department": dept or dept_raw,
                "batch": batch,
                "phone": phone,
                "group": group_name(dept, batch) if dept else "",
                "key": key,
                "problems": problems,
                "fixes": fixes,
            }
        )
    _mark_duplicates(out, "roll_no", "roll_duplicate", squash)
    _mark_duplicates(out, "email", "email_duplicate", str.lower)
    return out


def _mark_duplicates(rows: list[dict[str, Any]], field: str, code: str, norm) -> None:
    seen: dict[str, list[int]] = {}
    for r in rows:
        v = norm(r[field] or "")
        if v:
            seen.setdefault(v, []).append(r["i"])
    for ids in seen.values():
        if len(ids) > 1:
            for i in ids:
                rows[i]["problems"].append(code)


def counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    bad = sum(1 for r in rows if r["problems"])
    fixed = sum(1 for r in rows if not r["problems"] and r["fixes"])
    return {"total": len(rows), "ok": len(rows) - bad, "problems": bad, "fixed": fixed}


def row_out(r: dict[str, Any]) -> dict[str, Any]:
    return {
        "i": r["i"],
        "rollNo": r["roll_no"],
        "name": r["name"],
        "email": r["email"],
        "department": r["department"],
        "batch": r["batch"],
        "phone": r["phone"],
        "group": r["group"],
        "problems": [{"code": p, "message": MESSAGES[p]} for p in r["problems"]],
        "fixes": r["fixes"],
        **({"notice": r["notice"]} if r.get("notice") else {}),
    }
