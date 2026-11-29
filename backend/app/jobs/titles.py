"""Batch B: human job titles and clean role names.

clean_title(): a careers-site title is often a code line ("Manager - SaT - National - CBS - MGT - Hyderabad",
"Senior Data Analyst | Payments Team | Bengaluru", "Software Engineer II (R-123456)"). The board shows the human part
("Manager", "Senior Data Analyst", "Software Engineer II"); the stored title is never changed, so search still finds
every word of it. Only the human words are kept, never invented: the answer is always a piece of the title.

role_names() / suggest_roles(): the quick start's "What job do you want?" and Auto Apply's "Your rules" suggest only
clean common role names (the role finder's list, the skill-check roles and a short list of common jobs), never raw
titles from the board.

SENIOR / is_senior_for(): the levels a junior person (fresher to 3 years) is not shown in the quick start's results.
"""

from __future__ import annotations

import re

from app.jobsearch.parse import CITY, NOT_A_CITY

# a part between dashes or pipes that is a code, a place or a team, not the job
_SEP = re.compile(r"\s+[-–—|/]\s+|\s*\|\s*")
_REQ = re.compile(
    r"\(?\s*(?:req(?:uisition)?\.?\s*(?:id|no\.?|#)?\s*:?\s*|job\s*(?:id|code)\s*:?\s*|#\s*|\b[A-Z]{1,4}-?)\d{3,}\s*\)?",
    re.I,
)
_PLACE_WORDS = re.compile(
    r"^(?:india|national|pan[\s-]?india|all\s+india|anywhere\s+in\s+india|remote|hybrid|on[\s-]?site|onsite|wfh|"
    r"work\s+from\s+(?:home|office)|multiple\s+locations|various\s+locations|apac|emea|global|gds|"
    r"[a-z]{2,3}-[a-z]{2}(?:-[a-z]+)?)$",
    re.I,
)
_TEAM = re.compile(
    r"\b(team|squad|pod|tribe|vertical|bu|business\s+unit|department|dept|division|practice|location|region|regional|"
    r"zone|zonal|circle|cluster|territory|branch|north|south|east|west|central|shift)\b",
    re.I,
)
_TRAIL_PLACE = re.compile(
    rf"(?:\s*[,(\[]\s*|\s+(?:in|at|-)\s+)(?:{CITY.pattern[3:-3]})(?:\s*,\s*[A-Za-z .]+)?\s*[)\]]?\s*$", re.I
)
_TRAIL_INDIA = re.compile(r"(?:\s*[,(\[]\s*|\s+-\s+)(?:india|remote|hybrid|wfh)\s*[)\]]?\s*$", re.I)
MAX_PARTS = 2  # "Associate - Business Consulting Risk": a rank and one human part at most


def _is_code(part: str) -> bool:
    """A short code such as "SaT", "CBS", "MGT", "TCF", "GDS-IN" (one word, few letters, several capitals)."""
    p = part.strip(" .")
    if " " in p or not p:
        return False
    if re.fullmatch(r"[A-Z0-9&/._-]{2,8}", p):
        return True
    return len(p) <= 5 and sum(c.isupper() for c in p) >= 2


def _is_place(part: str) -> bool:
    p = part.strip(" .,()")
    if not p:
        return True
    if p.lower() in NOT_A_CITY or _PLACE_WORDS.match(p):
        return True
    # every word is a city or a state/country word ("Hyderabad", "Bengaluru, Karnataka", "Pune / Mumbai")
    rest = CITY.sub("", p)
    rest = re.sub(
        r"\b(india|karnataka|maharashtra|telangana|tamil\s+nadu|andhra\s+pradesh|kerala|gujarat|west\s+bengal|"
        r"uttar\s+pradesh|haryana|delhi\s+ncr|ncr|ind|in)\b",
        "",
        rest,
        flags=re.I,
    )
    return CITY.search(p) is not None and not re.search(r"[A-Za-z]", rest)


def split_title(title: str) -> str:
    """Batch B: the human part of a code-line title (the parts before the codes, team and city)."""
    raw = " ".join(str(title or "").split())
    if not raw:
        return ""
    t = _REQ.sub(" ", raw)
    t = " ".join(t.split()).strip(" -|,_")
    # "Premier Acquisition Manager_Sales-Sales_Theni": the role comes first
    if re.match(r"[^_]+\s[^_]+_+[A-Za-z0-9]", t):
        t = re.split(r"\s*_+\s*", t, maxsplit=1)[0]
    parts = [p.strip() for p in _SEP.split(t) if p and p.strip()]
    if len(parts) > 1:
        kept: list[str] = []
        piped = "|" in t
        for i, p in enumerate(parts):
            if _is_code(p) or _is_place(p) or (i and _TEAM.search(p)):
                if kept:
                    break  # the codes start: the rest is the team, office and city
                continue
            kept.append(p)
            if piped or len(kept) >= MAX_PARTS:
                break
        t = " - ".join(kept) if kept else parts[0]
    for _ in range(2):  # "Data Analyst (Hyderabad)", "Data Analyst, Pune, Maharashtra", "Sales Executive - India"
        t = _TRAIL_INDIA.sub("", _TRAIL_PLACE.sub("", t)).strip(" -|,")
    t = re.sub(r"\(\s*\)", "", t).strip(" -|,")
    return t or raw


# --- round Q: the finishing touches (codes and cities at the end, capitals, a doubled word) --------------------------

# a job code at the very end: "... Infra Ai 8912", "... (45123)", "... #7446"; never a year ("Trainee 2025") or a
# product number ("Dynamics 365", "Python 3")
_CODE_TAIL = re.compile(r"(?:\s+|\s*[-#(]\s*)(?!(?:19|20)\d{2}\b)\d{4,8}\s*\)?\s*$")
# "... Location: Chennai", "... Location..." (the rest is where, not what)
_LOCATION_TAIL = re.compile(r"\s*[-|,(]?\s*\b(?:job\s+|work\s+)?locations?\s*(?:[:\-–]|\.{2,}|…).*$", re.I)
_STATES = (
    r"india|karnataka|maharashtra|telangana|tamil\s+nadu|andhra\s+pradesh|kerala|gujarat|west\s+bengal|uttar\s+pradesh|"
    r"haryana|rajasthan|madhya\s+pradesh|punjab|odisha|bihar|assam|delhi\s+ncr|ncr"
)
# a city at the end with no dash or comma before it: "Data Engineer Bengaluru", "Analyst Bengaluru, Karnataka"
_BARE_CITY_TAIL = re.compile(
    r"\s+(?:" + "|".join(sorted(CITY.pattern[3:-3].split("|"), key=len, reverse=True)) + r")"
    rf"(?:\s*,?\s*(?:{_STATES}))*\s*$",
    re.I,
)
_LED_TO_CITY = re.compile(r"\s+(?:based(?:\s+(?:in|at|out\s+of))?|located\s+(?:in|at)|in|at)\s*$", re.I)
ACRONYMS = frozenset(
    "ai ml kyc aml sql hr hrbp bpo kpo sap aws gcp it qa qc ui ux api erp crm bi etl sde sdet sre rpa cfo ceo cto "
    "coo cio vp avp svp evp gm agm dgm mis noc soc gst tds mba seo sem ppc mep hvac ehs hse qhse plc scada cad cae "
    "vlsi rtl asic fpga iot nlp llm pmo lms gis bfsi tpm fico abap hana mm sd hcm bw ar vr ca cs pm pr nbfc fmcg r&d "
    "ii iii iv vi l1 l2 l3 3d 2d b2b b2c".split()
)
SPECIAL = {"devops": "DevOps", "ios": "iOS", ".net": ".NET", "sharepoint": "SharePoint", "javascript": "JavaScript",
           "typescript": "TypeScript", "github": "GitHub", "mysql": "MySQL", "postgresql": "PostgreSQL",
           "mongodb": "MongoDB", "saas": "SaaS", "genai": "GenAI", "powerbi": "PowerBI", "nodejs": "NodeJS",
           "fp&a": "FP&A", "s/4hana": "S/4HANA", "e-commerce": "E-commerce", "ecommerce": "E-commerce"}  # fmt: skip
_AMBIGUOUS = frozenset("pm it ar ca cs pr sd mm vi am".split())  # also everyday words or times when written small
# short words that are words, not short forms (title case in a title written in capitals)
_SHORT_WORDS = frozenset(
    "sr jr sr. jr. key web app tax law new lab ops pay end art car bus hub top big day net gas oil air sea fix bar "
    "spa tea guy man men job hr. cum all one two own pre non sub co sap".split()
)
_SMALL = frozenset("a an and or of the in on at to for with by from via".split())
# the levels a job family prefix repeats around: "Specialist Senior Specialist" is a Senior Specialist
_LEVEL = frozenset("senior sr sr. junior jr jr. lead principal staff associate assistant deputy chief head".split())
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9.&+#']*")


def _case_word(w: str, first: bool, all_caps: bool) -> str:
    low = w.lower()
    if low in SPECIAL:
        return SPECIAL[low]
    plain = w[1:].islower() or w.islower()  # "Ai", "kyc": not "IoT" or "SoC", already written on purpose
    if low.strip(".") in ACRONYMS and (all_caps or (plain and (w[:1].isupper() or low not in _AMBIGUOUS))):
        return w.upper()  # "Ai" -> "AI"; a small "pm" in "7:00pm" stays
    if not all_caps:
        return w
    if low in _SMALL and not first:
        return low
    if len(low.strip(".")) <= 3 and low.strip(".") not in _SHORT_WORDS:
        return w  # "EA", "PLM": an unknown short form stays in capitals
    return w[:1].upper() + w[1:].lower()


def fix_case(title: str) -> str:
    """A title in capitals in title case, and the short forms written right ("Ai" -> "AI", "Kyc" -> "KYC"), in any
    title. Other words keep the case they were written in; spaces and punctuation stay as they are."""
    letters = [c for c in title if c.isalpha()]
    long_words = [w for w in re.findall(r"[A-Za-z]{4,}", title) if w.lower() not in ACRONYMS]
    words = re.findall(r"[A-Za-z]+", title)
    all_caps = len(letters) >= 4 and all(c.isupper() for c in letters) and bool(long_words) and len(words) >= 2
    first = _WORD.search(title)
    at = first.start() if first else -1
    for word, nice in SPECIAL.items():  # "E-COMMERCE", "FP&A", "S/4HANA" as one piece
        title = re.sub(rf"(?<![\w]){re.escape(word)}(?![\w])", nice, title, flags=re.I)
    return _WORD.sub(lambda m: _case_word(m.group(0), m.start() == at, all_caps), title)


def _undouble(title: str) -> str:
    """A word written twice: "Manager Manager" -> "Manager"; a job family prefix before its level, "Specialist Senior
    Specialist" -> "Senior Specialist"."""
    words = title.split()
    out: list[str] = []
    for w in words:
        if out and out[-1].lower().strip(",") == w.lower().strip(","):
            continue
        out.append(w)
    if len(out) >= 3 and out[0].lower().strip(",") not in _LEVEL:
        head = out[0].lower().strip(",")
        for k in (2, 3):  # the first word again after one or two level words
            if (
                k < len(out)
                and out[k].lower().strip(",") == head
                and all(x.lower().strip(",") in _LEVEL for x in out[1:k])
            ):
                out = out[1:]
                break
    return " ".join(out)


def polish(title: str) -> str:
    """Round Q: the finishing touches after split_title (each step only when something is left after it)."""
    t = " ".join(str(title or "").split())
    for rx in (_LOCATION_TAIL, _CODE_TAIL):
        cut = rx.sub("", t).strip(" -|,:")
        if len(cut) >= 2:
            t = cut
    for _ in range(3):  # "Data Engineer Bengaluru", "Safety Data Analyst Bengaluru, Karnataka", "... 8912 Pune"
        cut = _CODE_TAIL.sub("", _BARE_CITY_TAIL.sub("", t)).strip(" -|,:")
        if cut != t:  # "Senior Sales Manager - Based Mumbai": the words that led to the city go with it
            cut = _LED_TO_CITY.sub("", cut).strip(" -|,:")
        if cut == t or len(cut) < 2:
            break
        t = cut
    t = _balance(re.sub(r"\(\s*\)", "", t)).strip(" -|,:")
    return fix_case(_undouble(t)) or t


def _balance(t: str) -> str:
    """No ")" without its "(" ("Engineer )"), and no "(" left open at the end ("Engineer (Python, Go")."""
    out, depth = [], 0
    for ch in t:
        if ch == ")" and depth == 0:
            continue
        depth += (ch == "(") - (ch == ")")
        out.append(ch)
    t = "".join(out)
    while depth > 0 and "(" in t:
        cut = t[: t.rindex("(")].rstrip()
        if len(cut) < 2:
            break
        t, depth = cut, depth - 1
    return " ".join(t.split())


def clean_title(title: str) -> str:
    """The title a page shows for a careers-site job: the human part (split_title), without a job code or city at the
    end, capitals in title case, a doubled word once. The stored title is never changed (search uses all of it)."""
    raw = " ".join(str(title or "").split())
    if not raw:
        return ""
    # "(6+ years' experience in DevOps, AWS)": the years are on the job's own line, not its name
    t = re.sub(r"\s*\([^()]*\b(?:years?|yrs?|experience|exp)\b[^()]*\)", " ", raw, flags=re.I).strip() or raw
    return polish(split_title(t)) or raw


# --- clean role names ----------------------------------------------------------------------------------------------

COMMON_ROLES = (
    "Software engineer", "Software developer", "Java developer", "Full stack developer", "Back-end developer",
    "Mobile app developer", "Android developer", "DevOps engineer", "Cloud engineer", "Data scientist",
    "Data engineer", "Machine learning engineer", "Business analyst", "Product manager", "UI/UX designer",
    "Graphic designer", "Network engineer", "System administrator", "Cyber security analyst",
    "Technical support engineer",
    "Digital marketing executive", "Content writer", "Social media executive", "Marketing executive",
    "Business development executive", "Telecaller", "Receptionist", "Front office executive", "Admin executive",
    "Accountant", "Financial analyst", "Bank clerk", "Insurance advisor", "Teacher", "Tutor", "Pharmacist",
    "Lab technician", "Medical coder", "Mechanical engineer", "Civil engineer", "Electrical engineer",
    "Site engineer", "Quality inspector", "Production supervisor", "Machine operator", "Welder", "Plumber",
    "Driver", "Security guard", "Cook", "Housekeeping staff", "Store keeper", "Logistics executive",
    "Operations executive", "Procurement executive",
)  # fmt: skip


def role_names() -> list[str]:
    """Every clean role name, once: the role finder's roles, the skill-check roles, then common jobs."""
    from app.hire.vetting.roles import ROLES as CHECKS
    from app.seek.catalogue import ROLES as FINDER

    out: list[str] = []
    seen: set[str] = set()
    for name in [*(r["title"] for r in FINDER), *(r["role"] for r in CHECKS), *COMMON_ROLES]:
        name = " ".join(str(name).split())
        if name and name.lower() not in seen:
            seen.add(name.lower())
            out.append(name)
    return out


def suggest_roles(q: str = "", n: int = 8) -> list[str]:
    """Role names for what was typed: names starting with it first, then a word starting with it, then any match."""
    names = role_names()
    q = " ".join(q.lower().split())
    if not q:
        return names[:n]
    starts = [x for x in names if x.lower().startswith(q)]
    words = [x for x in names if x not in starts and re.search(rf"\b{re.escape(q)}", x.lower())]
    inside = [x for x in names if x not in starts and x not in words and q in x.lower()]
    return [*starts, *words, *inside][:n]


def roles_for_resume(skills: set[str], text: str, n: int = 6) -> list[str]:
    """Clean role names that fit a resume: the role finder's roles by the skills they share, then any role name the
    resume's titles and summary use ("Data scientist")."""
    from app.seek.catalogue import ROLES as FINDER

    have = {s.lower() for s in skills}
    low = (text or "").lower()
    scored = []
    for r in FINDER:
        pts = sum(s.lower() in have for s in r["skills"]) * 2 + sum(w in low for w in r["words"]) * 3
        if pts:
            scored.append((-pts, r["title"]))
    out = [t for _, t in sorted(scored)]
    for name in role_names():
        if name not in out and re.search(rf"\b{re.escape(name.lower())}\b", low):
            out.insert(0, name)
    return out[:n]


# --- levels a junior person isn't shown -----------------------------------------------------------------------------

SENIOR = re.compile(
    r"\b(lead|senior|sr|manager|head|principal|director|architect|vp|vice\s+president|chief|avp|staff\s+engineer)\b",
    re.I,
)
TOP = re.compile(r"\b(head|principal|director|vp|vice\s+president|chief|avp)\b", re.I)
JUNIOR = ("internship", "fresher", "0_1", "1_3")


def level_filter(level: str) -> list[dict]:
    """Extra job board filters for a person at this level (the quick start's results): nothing for other levels."""
    if level in JUNIOR:
        return [{"title": {"$not": SENIOR}}, {"experience": {"$nin": ["5_8", "8_12", "12_15", "15_plus"]}}]
    if level == "3_5":
        return [{"title": {"$not": TOP}}, {"experience": {"$nin": ["8_12", "12_15", "15_plus"]}}]
    return []


def display_title(j: dict) -> str:
    """The title a page shows: a careers-site (collector) job's clean title; a company's own title as they typed it.
    Worked out from the stored title each time, so an edited title never shows an old clean one."""
    title = str(j.get("title") or "")
    return clean_title(title) if j.get("source") == "collector" else title
