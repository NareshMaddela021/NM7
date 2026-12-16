"""The /me dashboard menu in the person's own order (job seekers and students): what may be saved.

Saved on the account (users.simple.menu.<seeker|student>) through PUT /api/me/simple/prefs {menu: {role, saved}}, so
the menu is the same on phone and computer; `saved: null` goes back to the default. Admin's site default per role
(Admin > Setup > Dashboard menu, site settings `me_menu.<role>`, app/simple/menu_admin.py) has the same format and the
same checks. Which menu a person sees: their own saved menu > Admin's default > Nm7's built-in order.

Edit menu 2.0: an item may sit in another group than its default one (any known item in any known group, each item in
one group only). Only known items and groups are accepted and every list is capped, so a saved menu stays small. Home
stays in Overview, and Home, Profile & settings and Help & referral can't be hidden. The browser lays the saved menu
over the current defaults (frontend/src/lib/meMenu.js): items Nm7 adds later still appear in their default group,
and stale keys are ignored there too.

Dashboard menu upgrade (Admin's default only, AdminMenu): renamed items and sections, sections and shortcuts Admin
added, "Also use as the page heading" and a "New" tag with an end date. The same rules as frontend/src/lib/meMenu.js:
names are plain text (no < >, no links or bare domains; items 2-28 characters, sections 2-24, section names unique
ignoring case), Overview stays first and More stays last, and a shortcut opens either an nm7 page from TARGETS (the
allow-list, built from real routes) or, only with its "opens another website" tick, an https link. Names are stored
HTML-escaped (and rendered as text only). A person's own menu may list Admin's sections and shortcuts by id (s_xxxx,
x_xxxx); it never holds names or links of its own.

PR MS (menu sections: switches and drop-downs): Admin's default may also switch whole sections Off (`offGroups`;
Overview is always on, and so is a section that holds Profile & settings or Help & referral) and say which sections
start closed in the person's menu (`closed`; left out: nm7's default, More closed and the rest open). Admin's `hidden`
items are Off: the browser leaves them, and everything in an Off section, out for everyone, also for people with a
menu of their own (lib/meMenu.js mergeMenu). The person's own open / closed choice per section and device is a small
pref of its own (MenuOpenIn, users.simple.menu_open.<role>.<desk|phone>).
"""

import html
import re
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.schemas import CamelModel
from app.core.time import IST, now

# frontend/src/pages/me/MeLayout.jsx ME_NAV keys and meGroups names (keep in step when the menu gains an item). PR D1:
# some keys are no longer menu items (tabs or cards of another page now, MeLayout.jsx OFF_MENU); they stay valid here,
# so a menu saved before D1 (and Admin's Off for them) is still accepted and read as the new layout in the browser.
KEYS = frozenset(
    {
        "home", "orders", "messages", "resumes", "templates", "profile", "roles", "courses", "learn", "practice",
        "contests", "promptchallenges", "prep", "playground",
        "offercheck", "feedback", "programs", "guidance", "progress", "ats", "covers", "certificates", "findjobs",
        "jobs", "auto", "integrations", "hire", "skills", "share", "groups", "launch", "payments", "upgrade",
        "settings", "help", "matches", "savedjobs", "autoresults", "alerts",
    }
)  # fmt: skip
# the keys that left the menu in PR D1 (frontend lib/meMenu.js D1_GONE): never "moved" in the audit
D1_GONE = frozenset(
    {
        "matches", "savedjobs", "autoresults", "payments", "upgrade", "certificates", "contests", "promptchallenges",
        "programs", "skills", "launch", "guidance", "offercheck", "feedback",
    }
)  # fmt: skip
GROUPS = frozenset({"Overview", "Manual apply", "Jobs automation", "Resume tools", "Learning", "More"})
# PR J split the Jobs section into Manual apply and Jobs automation. A menu saved before the split still names "Jobs";
# it stays valid (an older open tab may still save it) and the browser lays it over the two new sections
# (lib/meMenu.js upgradeSaved). Admin can no longer rename it (it is not shown any more).
LEGACY_JOBS = "Jobs"
# nm7's sections per role (frontend/src/pages/me/MeLayout.jsx meGroups; meMenu.test.js compares the two), so the audit
# can say where an item was before Admin's first save moved it
# fmt: off
DEFAULT_GROUPS: dict[str, dict[str, str]] = {
    role: {k: g for g, keys in groups for k in keys}
    for role, groups in {
        "seeker": [
            ("Overview", ("home", "profile", "messages")),
            ("Manual apply", ("findjobs", "jobs", "hire")),
            ("Jobs automation", ("auto", "integrations", "alerts")),
            ("Resume tools", ("templates", "resumes", "ats", "covers", "share")),
            ("Learning", ("courses", "learn", "practice", "prep", "playground")),
        ],
        "student": [
            ("Overview", ("home", "profile", "messages")),
            ("Manual apply", ("findjobs", "jobs", "hire")),
            ("Jobs automation", ("auto", "integrations", "alerts")),
            ("Resume tools", ("templates", "resumes", "ats", "covers", "share")),
            ("Learning", ("courses", "learn", "practice", "prep", "playground")),
        ],
    }.items()
}  # every other item (More) is in More
# fmt: on
AUTOMATION = frozenset({"auto", "integrations", "alerts"})  # the Jobs automation items
MAX_KEYS = 60  # per list (33 items today)
MAX_GROUPS = 10
MAX_TABS = 4  # Home + 3
KEEP = frozenset({"home", "settings", "help"})  # can't be hidden (lib/meMenu.js KEEP)
HOME_GROUP = "Overview"  # Home is always first, in Overview
FIRST_GROUP, LAST_GROUP = "Overview", "More"

# Admin's names, sections and shortcuts (lib/meMenu.js: the same numbers and patterns)
SECTION_NAME = (2, 24)
ITEM_NAME = (2, 28)
MAX_SECTIONS = 5
MAX_ITEMS = 12
MAX_URL = 300
SECTION_ID = re.compile(r"^s_[a-z0-9]{4,12}$")
ITEM_ID = re.compile(r"^x_[a-z0-9]{4,12}$")
MENU_ICONS = frozenset(
    {
        "link", "book", "edit", "play", "search", "briefcase", "cap", "chart", "target", "star", "bolt", "file", "grid",
        "flag", "trend", "users", "mail", "message", "help", "info", "calendar", "clock", "globe", "spark", "heart",
        "building", "wallet",
    }
)  # fmt: skip
# Where a shortcut may open inside nm7: real routes only (lib/meMenu.js TARGETS; tests compare the two lists)
TARGETS = frozenset(
    {
        "/me", "/me/orders", "/me/messages", "/me/resumes", "/me/templates", "/me/profile", "/me/roles", "/me/courses",
        "/me/learn",
        "/me/learn/data-analyst", "/me/learn/full-stack-developer", "/me/learn/software-tester",
        "/me/learn/ai-engineer", "/me/learn/cloud-engineer", "/me/learn/accountant", "/me/practice",
        "/me/prep#mock-tests", "/me/practice/daily", "/me/practice/aptitude/essay", "/me/practice/aptitude",
        "/me/practice/tests", "/me/practice/coding", "/me/practice/basics", "/me/practice/sql",
        "/me/practice/leaderboard",
        "/me/practice/contests", "/me/practice/prompts", "/me/practice/prompts?tab=challenges", "/me/prep",
        "/me/playground", "/me/offer-check",
        "/me/feedback", "/me/programs", "/me/guidance", "/me/progress", "/me/ats", "/me/covers",
        "/me/progress?tab=certificates", "/me/interviews",
        "/me/find-jobs", "/me/find-jobs?experience=fresher", "/me/find-jobs?jobType=internship",
        "/me/find-jobs?workType=remote", "/me/find-jobs?experience=fresher&workType=remote",
        "/me/find-jobs?sort=match", "/me/find-jobs?saved=1", "/me/jobs", "/me/jobs?by=me", "/me/jobs?by=auto",
        "/me/auto-apply/v2", "/me/integrations", "/me/settings#job-alerts", "/me/hire",
        "/me/skill-checks", "/me/share", "/me/groups", "/me/launch", "/me/orders?tab=payments",
        "/me/orders?tab=upgrade", "/me/settings",
        "/me/help",
    }
)  # fmt: skip
# PR G: the job search moved inside the dashboard (/me/find-jobs). A shortcut Admin saved with the public address still
# counts and is stored as its dashboard address on the next save (lib/meMenu.js LEGACY_TARGETS: the same list).
LEGACY_TARGETS: dict[str, str] = {
    "/jobs": "/me/find-jobs",
    "/jobs?experience=fresher": "/me/find-jobs?experience=fresher",
    "/jobs?jobType=internship": "/me/find-jobs?jobType=internship",
    "/jobs?workType=remote": "/me/find-jobs?workType=remote",
    "/jobs?experience=fresher&workType=remote": "/me/find-jobs?experience=fresher&workType=remote",
    "/jobs?sort=match": "/me/find-jobs?sort=match",
    "/jobs?saved=1": "/me/find-jobs?saved=1",
    # PR D1: pages that became a tab of another page (frontend/src/lib/movedPages.js)
    "/me/certificates": "/me/progress?tab=certificates",
    "/me/payments": "/me/orders?tab=payments",
    "/me/upgrade": "/me/orders?tab=upgrade",
    "/me/practice/mock": "/me/prep#mock-tests",
    "/me/practice/prompt-challenges": "/me/practice/prompts?tab=challenges",
}
# an outside link: https only, a plain host name (no user name or port), no spaces, quotes or < >
HTTPS_LINK = re.compile(r"^https://[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:[/?#][^\s\\<>\"'`]*)?$")
_LINKISH = re.compile(
    r"(://|www\.|\b[a-z0-9-]+\.[a-z]{2,}\b|\b(?:https?|ftp|javascript|data|mailto|vbscript|file):)", re.I | re.A
)
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def clean_name(s: str) -> str:
    """Spaces tidied: none at the ends, one between words."""
    return " ".join(s.split()) if isinstance(s, str) else ""


def name_issue(name: str, limits: tuple[int, int] = ITEM_NAME) -> str:
    """Why a name can't be used ("" when it can): plain text only, within the length limits, no links or domains."""
    s = clean_name(name)
    lo, hi = limits
    if len(s) < lo:
        return f"Use at least {lo} characters."
    if len(s) > hi:
        return f"Use at most {hi} characters."
    if "<" in s or ">" in s or any(ord(c) < 32 or ord(c) == 127 for c in s):
        return "Plain text only: no < or > signs."
    if _LINKISH.search(s):
        return "No links or website names in a name."
    return ""


def link_issue(url: str) -> str:
    """Why an outside link can't be used: https only (no javascript:, data:, http: or //host links)."""
    s = url.strip() if isinstance(url, str) else ""
    if not s:
        return "Add the website address (it starts with https://)."
    if len(s) > MAX_URL:
        return f"Use at most {MAX_URL} characters."
    if any(ord(c) < 32 or ord(c) == 127 for c in s) or not HTTPS_LINK.fullmatch(s):
        return "Only https:// website addresses are allowed."
    return ""


def target_issue(to: str, external: bool) -> str:
    """A shortcut opens an nm7 page from TARGETS, or (only with the outside-link tick) an https link."""
    if external:
        return link_issue(to)
    return "" if to in TARGETS or to in LEGACY_TARGETS else "Pick an nm7 page from the list."


def _name(v: str, limits: tuple[int, int]) -> str:
    issue = name_issue(v, limits)
    if issue:
        raise ValueError(issue)
    return clean_name(v)


def _escaped(s: str) -> str:
    return html.escape(s, quote=True)


def is_key(k: str) -> bool:
    return k in KEYS or bool(ITEM_ID.fullmatch(k))


def is_group(g: str) -> bool:
    return g in GROUPS or g == LEGACY_JOBS or bool(SECTION_ID.fullmatch(g))


def known_keys(v: list[str]) -> list[str]:
    bad = [k for k in v if not is_key(k)]
    if bad:
        raise ValueError(f"Unknown menu item: {bad[0][:40]}")
    if len(set(v)) != len(v):
        raise ValueError("A menu item is listed twice.")
    return v


class SavedMenu(CamelModel):
    groups: list[tuple[str, list[str]]] = Field(default_factory=list, max_length=MAX_GROUPS)
    hidden: list[str] = Field(default_factory=list, max_length=MAX_KEYS)
    tabs: list[str] = Field(default_factory=list, max_length=MAX_TABS)

    @field_validator("groups")
    @classmethod
    def _groups(cls, v: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
        names = [g for g, _ in v]
        bad = [g for g in names if not is_group(g)]
        if bad:
            raise ValueError(f"Unknown menu group: {bad[0][:40]}")
        if len(set(names)) != len(names):
            raise ValueError("A menu group is listed twice.")
        for _, keys in v:
            if len(keys) > MAX_KEYS:
                raise ValueError("Too many menu items.")
            known_keys(keys)
        known_keys([k for _, keys in v for k in keys])  # an item sits in one group only (any group: 2.0)
        if any("home" in keys for g, keys in v if g != HOME_GROUP):
            raise ValueError("Home stays in Overview.")
        return v

    @field_validator("hidden")
    @classmethod
    def _hidden(cls, v: list[str]) -> list[str]:
        known_keys(v)
        if KEEP.intersection(v):
            raise ValueError("Home, Profile & settings and Help & referral can't be hidden.")
        return v

    @field_validator("tabs")
    @classmethod
    def _keys(cls, v: list[str]) -> list[str]:
        return known_keys(v)

    def stored(self) -> dict[str, Any]:
        return {"groups": [[g, list(keys)] for g, keys in self.groups], "hidden": self.hidden, "tabs": self.tabs}


class MenuIn(CamelModel):
    role: Literal["seeker", "student"]
    saved: SavedMenu | None = None  # None: back to the default order


MAX_OPEN = MAX_GROUPS + 10  # sections a person's open / closed choice may name (nm7's, a legacy one and Admin's)


class MenuOpenIn(CamelModel):
    """PR MS: which drop-down sections a person opened (true) or closed (false), per role and device."""

    role: Literal["seeker", "student"]
    device: Literal["desk", "phone"]
    open: dict[str, bool] = Field(default_factory=dict, max_length=MAX_OPEN)

    @field_validator("open")
    @classmethod
    def _open(cls, v: dict[str, bool]) -> dict[str, bool]:
        if any(not is_group(g) for g in v):
            raise ValueError("Unknown menu group.")
        return v


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CustomSection(_Strict):
    id: str = Field(pattern=SECTION_ID.pattern)
    name: str = Field(max_length=200)

    @field_validator("name")
    @classmethod
    def _n(cls, v: str) -> str:
        return _name(v, SECTION_NAME)


class CustomItem(_Strict):
    key: str = Field(pattern=ITEM_ID.pattern)
    name: str = Field(max_length=200)
    icon: str = Field(max_length=20)
    to: str = Field(max_length=MAX_URL + 50)
    external: bool = False
    section: str = Field(max_length=20)

    @field_validator("name")
    @classmethod
    def _n(cls, v: str) -> str:
        return _name(v, ITEM_NAME)

    @field_validator("icon")
    @classmethod
    def _i(cls, v: str) -> str:
        if v not in MENU_ICONS:
            raise ValueError("Pick an icon from the list.")
        return v

    @model_validator(mode="after")
    def _where(self) -> "CustomItem":
        self.to = self.to.strip()
        if not self.external:
            self.to = LEGACY_TARGETS.get(self.to, self.to)  # an old public jobs address: its dashboard copy (PR G)
        issue = target_issue(self.to, self.external)
        if issue:
            raise ValueError(issue)
        return self


class AdminMenu(SavedMenu):
    """Admin's default for a role: the layout plus names, sections, shortcuts, page headings and "New" tags."""

    names: dict[str, str] = Field(default_factory=dict, max_length=len(KEYS))
    group_names: dict[str, str] = Field(default_factory=dict, max_length=len(GROUPS))
    sections: list[CustomSection] = Field(default_factory=list, max_length=MAX_SECTIONS)
    items: list[CustomItem] = Field(default_factory=list, max_length=MAX_ITEMS)
    heading: list[str] = Field(default_factory=list, max_length=len(KEYS))
    new_until: dict[str, str] = Field(default_factory=dict, max_length=MAX_KEYS)
    off_groups: list[str] = Field(default_factory=list, max_length=MAX_GROUPS)  # PR MS: sections switched Off
    closed: list[str] | None = Field(None, max_length=MAX_GROUPS)  # PR MS: start closed (None: nm7's default)

    @field_validator("off_groups", "closed")
    @classmethod
    def _section_list(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if any(not is_group(g) or g == LEGACY_JOBS for g in v) or len(set(v)) != len(v):
            raise ValueError("Unknown menu group.")
        if FIRST_GROUP in v:
            raise ValueError("Overview is always on and open.")
        return v

    @field_validator("names")
    @classmethod
    def _names(cls, v: dict[str, str]) -> dict[str, str]:
        if any(k not in KEYS for k in v):
            raise ValueError("Unknown menu item.")
        return {k: _name(n, ITEM_NAME) for k, n in v.items()}

    @field_validator("group_names")
    @classmethod
    def _group_names(cls, v: dict[str, str]) -> dict[str, str]:
        if any(g not in GROUPS for g in v):
            raise ValueError("Unknown menu group.")
        return {g: _name(n, SECTION_NAME) for g, n in v.items()}

    @field_validator("heading")
    @classmethod
    def _heading(cls, v: list[str]) -> list[str]:
        if any(k not in KEYS for k in v) or len(set(v)) != len(v):
            raise ValueError("Unknown menu item.")
        return v

    @field_validator("new_until")
    @classmethod
    def _new_until(cls, v: dict[str, str]) -> dict[str, str]:
        for k, d in v.items():
            if not is_key(k) or not isinstance(d, str) or not _DATE.fullmatch(d):
                raise ValueError("A New tag needs an item and a date (YYYY-MM-DD).")
            try:
                date.fromisoformat(d)
            except ValueError:
                raise ValueError("A New tag needs a real date.") from None
        return v

    @model_validator(mode="after")
    def _whole(self) -> "AdminMenu":
        section_ids = [s.id for s in self.sections]
        item_keys = [i.key for i in self.items]
        if len(set(section_ids)) != len(section_ids) or len(set(item_keys)) != len(item_keys):
            raise ValueError("A new section or item is listed twice.")
        ids = [g for g, _ in self.groups]
        if any(SECTION_ID.fullmatch(g) and g not in section_ids for g in ids):
            raise ValueError("Unknown menu group.")
        listed = [k for _, keys in self.groups for k in keys] + self.hidden + self.tabs + list(self.new_until)
        if any(ITEM_ID.fullmatch(k) and k not in item_keys for k in listed):
            raise ValueError("Unknown menu item.")
        if any(
            not is_group(i.section) or (SECTION_ID.fullmatch(i.section) and i.section not in section_ids)
            for i in self.items
        ):
            raise ValueError("A new item needs a section of this menu.")
        if FIRST_GROUP in ids and ids[0] != FIRST_GROUP:
            raise ValueError("Overview stays first.")
        if LAST_GROUP in ids and ids[-1] != LAST_GROUP:
            raise ValueError("More stays last.")
        for g in [*self.off_groups, *(self.closed or [])]:
            if SECTION_ID.fullmatch(g) and g not in section_ids:
                raise ValueError("Unknown menu group.")
        # Profile & settings and Help & referral are always on: the section that holds them can't be switched Off
        # (an item not listed in the groups is in its nm7 section: More for both)
        where = {k: g for g, keys in self.groups for k in keys}
        if any(where.get(k, LAST_GROUP) in self.off_groups for k in KEEP - {"home"}):
            raise ValueError("A section that holds Profile & settings or Help & referral stays on.")
        # section names: each one its own, ignoring case (nm7's names count for the sections not renamed)
        labels = [self.group_names.get(g, g) for g in sorted(GROUPS)] + [s.name for s in self.sections]
        lower = [n.casefold() for n in labels]
        if len(set(lower)) != len(lower):
            raise ValueError("Two sections have the same name. Each section needs its own name.")
        return self

    def stored(self) -> dict[str, Any]:
        out = super().stored()
        if self.names:
            out["names"] = {k: _escaped(n) for k, n in self.names.items()}
        if self.group_names:
            out["groupNames"] = {g: _escaped(n) for g, n in self.group_names.items()}
        if self.sections:
            out["sections"] = [{"id": s.id, "name": _escaped(s.name)} for s in self.sections]
        if self.items:
            out["items"] = [{**i.model_dump(), "name": _escaped(i.name)} for i in self.items]
        heading = [k for k in self.heading if k in self.names]  # the tick only counts for a renamed item
        if heading:
            out["heading"] = heading
        if self.new_until:
            out["newUntil"] = dict(self.new_until)
        if self.off_groups:
            out["offGroups"] = list(self.off_groups)
        if self.closed is not None:
            out["closed"] = list(self.closed)
        return out


class AdminMenuIn(CamelModel):
    role: Literal["seeker", "student"]
    saved: AdminMenu | None = None  # None: back to Nm7's original
    code: str = Field("", max_length=12)  # the Owner's two-step code


def new_tag_on(until: str | None, today: date) -> bool:
    """The "New" tag shows up to and including its end date (the server's date)."""
    if not isinstance(until, str) or not _DATE.fullmatch(until):
        return False
    try:
        return today <= date.fromisoformat(until)
    except ValueError:
        return False


def menu_today(t: datetime | None = None) -> date:
    """The day the "New" tags count by: the server's clock, in India time."""
    return (t or now()).astimezone(IST).date()


def live_default(menu: dict[str, Any] | None, today: date) -> dict[str, Any] | None:
    """Admin's default as people get it: "New" tags past their end date are already gone."""
    if not isinstance(menu, dict):
        return None
    tags = menu.get("newUntil")
    if not isinstance(tags, dict):
        return menu
    return {**menu, "newUntil": {k: d for k, d in tags.items() if new_tag_on(d, today)}}


UNDO_DAYS = 7  # "Undo last save" stays open this long after a save


def undo_open(saved_at: datetime | None, at: datetime | None = None) -> bool:
    """Admin's "Undo last save" (the previous version is kept): open for UNDO_DAYS after the save."""
    if not isinstance(saved_at, datetime):
        return False
    if saved_at.tzinfo is None:
        saved_at = saved_at.replace(tzinfo=UTC)
    gap = (at or now()) - saved_at
    return timedelta(0) <= gap <= timedelta(days=UNDO_DAYS)


def _plain(v: Any) -> Any:
    return html.unescape(v) if isinstance(v, str) else v


def _dict(m: dict[str, Any], k: str) -> dict[str, Any]:
    v = m.get(k)
    return v if isinstance(v, dict) else {}


def _by(m: dict[str, Any], field: str, key: str) -> dict[str, dict[str, Any]]:
    return {x[key]: x for x in m.get(field) or [] if isinstance(x, dict) and isinstance(x.get(key), str)}


def sections_of(menu: dict[str, Any] | None, role: str | None = None) -> dict[str, str]:
    """{item: section} of a saved default; items it doesn't list are in nm7's section for the role (More when the role
    is not given or the item is not in nm7's sections). A menu saved before PR J reads its old Jobs section as nm7's
    new sections, the way the browser lays it over them."""
    base = DEFAULT_GROUPS.get(role or "", {})
    out = {k: base.get(k, LAST_GROUP) for k in KEYS - {"roles"}} if role else {}
    m = menu if isinstance(menu, dict) else {}
    for g in m.get("groups") or []:
        if not (isinstance(g, (list, tuple)) and len(g) == 2 and isinstance(g[0], str) and isinstance(g[1], list)):
            continue
        for k in g[1]:
            if isinstance(k, str):
                out[k] = g[0] if g[0] != LEGACY_JOBS else "Jobs automation" if k in AUTOMATION else "Manual apply"
    return out


def menu_changes(
    old: dict[str, Any] | None, new: dict[str, Any] | None, role: str | None = None
) -> list[dict[str, Any]]:
    """Every rename, add and remove between two saved defaults (and items and sections switched Off or On, where a
    section starts, links, page headings, New tags and "Move to section"), each with its old and new value (None:
    nm7's original or not there). Names come back as plain text. `role` gives nm7's own sections, so a move in Admin's
    first save (or back to nm7's original) is logged too."""
    o = old if isinstance(old, dict) else {}
    n = new if isinstance(new, dict) else {}
    out: list[dict[str, Any]] = []

    def add(kind: str, key: str, before: Any, after: Any) -> None:
        out.append({"kind": kind, "key": key, "from": _plain(before), "to": _plain(after)})

    for kind, field in (("rename_item", "names"), ("rename_section", "groupNames")):
        a, b = _dict(o, field), _dict(n, field)
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                add(kind, k, a.get(k), b.get(k))
    a, b = _by(o, "sections", "id"), _by(n, "sections", "id")
    for k in sorted(set(a) | set(b)):
        if k not in a:
            add("add_section", k, None, b[k].get("name"))
        elif k not in b:
            add("remove_section", k, a[k].get("name"), None)
        elif a[k].get("name") != b[k].get("name"):
            add("rename_section", k, a[k].get("name"), b[k].get("name"))
    a, b = _by(o, "items", "key"), _by(n, "items", "key")
    for k in sorted(set(a) | set(b)):
        if k not in a:
            add("add_item", k, None, f"{b[k].get('name')} ({b[k].get('to')})")
        elif k not in b:
            add("remove_item", k, f"{a[k].get('name')} ({a[k].get('to')})", None)
        else:
            if a[k].get("name") != b[k].get("name"):
                add("rename_item", k, a[k].get("name"), b[k].get("name"))
            if (a[k].get("to"), bool(a[k].get("external"))) != (b[k].get("to"), bool(b[k].get("external"))):
                add("change_link", k, a[k].get("to"), b[k].get("to"))
    ho, hn = set(o.get("hidden") or []), set(n.get("hidden") or [])
    for k in sorted(hn - ho):
        add("hide_item", k, "shown", "hidden")
    for k in sorted(ho - hn):
        add("show_item", k, "hidden", "shown")
    a, b = _dict(o, "newUntil"), _dict(n, "newUntil")
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            add("new_tag", k, a.get(k), b.get(k))
    fo, fn = set(o.get("offGroups") or []), set(n.get("offGroups") or [])
    for k in sorted(fn - fo):
        add("section_off", k, "on", "off")
    for k in sorted(fo - fn):
        add("section_on", k, "off", "on")
    co = set(o["closed"]) if isinstance(o.get("closed"), list) else {LAST_GROUP}
    cn = set(n["closed"]) if isinstance(n.get("closed"), list) else {LAST_GROUP}
    for k in sorted(co ^ cn):
        add("section_start", k, "closed" if k in co else "open", "closed" if k in cn else "open")
    po, pn = set(o.get("heading") or []), set(n.get("heading") or [])
    for k in sorted(po ^ pn):
        add("page_heading", k, k in po, k in pn)
    so, sn = sections_of(old, role), sections_of(new, role)
    added, removed = (
        set(_by(n, "items", "key")) - set(_by(o, "items", "key")),
        set(_by(o, "items", "key")) - set(_by(n, "items", "key")),
    )
    for k in sorted(set(so) & set(sn) - added - removed - D1_GONE):
        if so[k] != sn[k]:  # "Move to section": the section's id (an added section's s_xxxx id)
            add("move_item", k, so[k], sn[k])
    return out
