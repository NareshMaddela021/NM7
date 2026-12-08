"""Admin roles — the same table as ROLES in frontend/src/pages/admin/AdminContext.jsx.
The screens only hide sections; these rules are what actually protects the data."""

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
}


def can(admin_role: str | None, perm: str) -> bool:
    return perm in ROLES.get(admin_role or "", set())


# Admin → Users, the user page (PR U1). Which tabs and actions each role gets; the server refuses the rest (403).
# The page itself needs "customers" (Owner and Support today). A role with no row sees no user page. PR U2 adds its new
# roles (Jobs and companies, Colleges, Content, Practice) here and in frontend/src/pages/admin/roles.js together.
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


def user_tabs(admin_role: str | None) -> tuple[str, ...]:
    return USER_TABS.get(admin_role or "", ()) if can(admin_role, "customers") else ()


def user_actions(admin_role: str | None) -> tuple[str, ...]:
    return USER_ACTIONS.get(admin_role or "", ()) if can(admin_role, "customers") else ()
