"""Admin roles — the same table as ROLES in frontend/src/pages/admin/roles.js (tests/test_admin_team_rules.py checks
that the two agree). The screens only hide sections; these rules are what actually protects the data."""

from collections.abc import Iterable

ROLES: dict[str, set[str]] = {
    "owner": {
        "dashboard",
        "orders",
        "experts",
        "refunds",
        "payments",
        "customers",
        "quality",
        "reports",
        "settings",
        "automation",
        "team",
        "organizations",
        "jobs",
        "companies",
        "seo",
    },
    "ops": {"dashboard", "orders", "experts", "quality", "automation", "jobs", "companies"},
    "finance": {"dashboard", "payments", "refunds", "reports"},
    "support": {"orders", "customers", "refunds"},
    "quality": {"orders", "quality"},
    # PR U2: the new roles, each on the existing admin sections that hold its work
    "jobs_companies": {"dashboard", "jobs", "companies"},  # Jobs, Companies, Auto Apply, skill checks, programs
    "colleges": {"dashboard", "organizations"},  # Organizations, College groups, Shared resumes, Organization plans
    "content": {"dashboard", "seo"},  # SEO: the blog questions and AI-referral log
    "practice": {"dashboard", "jobs"},  # practice rounds, coding tests, skill checks and the code runner sit under Jobs
    "custom": set(),  # per person: the sections ticked when they were added (User.admin_sections)
}

ROLE_LABELS: dict[str, str] = {
    "owner": "Owner",
    "ops": "Operations",
    "finance": "Finance",
    "support": "Support",
    "quality": "Quality reviewer",
    "jobs_companies": "Jobs and companies",
    "colleges": "Colleges",
    "content": "Content",
    "practice": "Practice",
    "custom": "Custom",
}

# Every section there is (the Owner has them all). Custom may tick any of them except Team and access: adding people
# and changing roles stays with Owners only.
ALL_SECTIONS: tuple[str, ...] = tuple(sorted(ROLES["owner"]))
CUSTOM_SECTIONS: tuple[str, ...] = tuple(s for s in ALL_SECTIONS if s != "team")


def clean_sections(sections: Iterable[str] | None) -> list[str]:
    """The Custom ticks that are allowed, sorted and without repeats (anything unknown or "team" is dropped)."""
    return sorted({s for s in sections or () if s in CUSTOM_SECTIONS})


def sections_of(admin_role: str | None, sections: Iterable[str] | None = None) -> set[str]:
    """The sections a role opens. Custom: only its ticks; every other role ignores `sections`."""
    if admin_role == "custom":
        return set(clean_sections(sections))
    return set(ROLES.get(admin_role or "", set()))


def can(admin_role: str | None, perm: str, sections: Iterable[str] | None = None) -> bool:
    return perm in sections_of(admin_role, sections)


# Admin → Users, the user page (PR U1). Which tabs and actions each role gets; the server refuses the rest (403).
# The page itself needs "customers" (Owner and Support; Custom when it is ticked). A role with no row sees no user
# page. The PR U2 roles (Jobs and companies, Colleges, Content, Practice) don't have the Users section, so they have
# no row: giving one the user page would mean giving it the whole Users section (list, tickets, stories).
USER_TABS_ALL = ("overview", "profile", "resumes", "practice", "jobs", "money", "learning", "support", "activity")
USER_TABS: dict[str, tuple[str, ...]] = {
    "owner": USER_TABS_ALL,
    "support": ("overview", "money", "support"),
}
USER_ACTIONS_ALL = ("resend_verification", "pause", "unpause", "sign_out", "open_ticket", "export", "delete")
USER_ACTIONS: dict[str, tuple[str, ...]] = {
    "owner": USER_ACTIONS_ALL,
    "support": ("resend_verification", "pause", "unpause", "sign_out", "open_ticket", "export"),  # deletion: Owner
}
# Custom with the Users section ticked: the same as Support (the smallest set that makes the page useful)
CUSTOM_USER_ROLE = "support"


def _user_row(admin_role: str | None) -> str:
    return CUSTOM_USER_ROLE if admin_role == "custom" else admin_role or ""


def user_tabs(admin_role: str | None, sections: Iterable[str] | None = None) -> tuple[str, ...]:
    return USER_TABS.get(_user_row(admin_role), ()) if can(admin_role, "customers", sections) else ()


def user_actions(admin_role: str | None, sections: Iterable[str] | None = None) -> tuple[str, ...]:
    return USER_ACTIONS.get(_user_row(admin_role), ()) if can(admin_role, "customers", sections) else ()
