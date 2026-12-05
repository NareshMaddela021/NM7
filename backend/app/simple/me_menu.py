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
"""

from typing import Any, Literal

from pydantic import Field, field_validator

from app.core.schemas import CamelModel

# frontend/src/pages/me/MeLayout.jsx ME_NAV keys and meGroups names (keep in step when the menu gains an item)
KEYS = frozenset(
    {
        "home", "orders", "messages", "resumes", "templates", "profile", "roles", "learn", "practice", "playground",
        "offercheck", "feedback", "programs", "guidance", "progress", "ats", "covers", "certificates", "findjobs",
        "jobs", "auto", "integrations", "hire", "skills", "share", "groups", "launch", "payments", "upgrade",
        "settings", "help",
    }
)  # fmt: skip
GROUPS = frozenset({"Overview", "Jobs", "Resume tools", "Learning", "More"})
MAX_KEYS = 60  # per list (29 items today)
MAX_GROUPS = 10
MAX_TABS = 4  # Home + 3
KEEP = frozenset({"home", "settings", "help"})  # can't be hidden (lib/meMenu.js KEEP)
HOME_GROUP = "Overview"  # Home is always first, in Overview


def known_keys(v: list[str]) -> list[str]:
    bad = [k for k in v if k not in KEYS]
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
        bad = [g for g in names if g not in GROUPS]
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
