"""Who may see which shared resumes. Every organization endpoint resolves a Scope on the server:

- the super-admin ("owner" role, two-step login) at /api/admin/… sees every organization;
- the same admin at /api/org/{org_id}/… sees that organization;
- a coordinator or viewer (an active org_staff row for this signed-in account) at /api/org/{org_id}/… sees only that
  organization and, when their access is limited to some groups, only those groups.

Anything outside the scope answers 404 (never 403), so a coordinator can't even learn that another organization's
group or member exists. Org and group ids from the browser are never trusted on their own: they are intersected with
the scope here. Staff access is read on every request, so removing someone takes effect at once.
"""

from dataclasses import dataclass
from typing import Annotated, Any, Literal

from fastapi import Depends, Path, Request

from app.admin.roles import can as admin_can
from app.auth.deps import Auth, get_auth
from app.billing.subscription import plan_features
from app.core.db import DB, ORG_GROUPS, ORG_STAFF, ORGANIZATIONS
from app.core.errors import ApiError

NOT_FOUND = ApiError(404, "not_found", "We couldn’t find that.")

# what each kind of user may do (inside their scope)
ACTIONS = {
    "admin": {
        "view",
        "print",
        "export",
        "manage",
        "approve",
        "remind",
        "review",
        "unprint",
        "audit",
        "billing",
        "team",
    },
    # Phase 4: the organization's Owner (one or more) also buys and renews the plan
    "owner": {
        "view",
        "print",
        "export",
        "manage",
        "approve",
        "remind",
        "review",
        "unprint",
        "audit",
        "billing",
        "team",
    },
    "coordinator": {"view", "print", "export", "manage", "approve", "remind", "review", "unprint", "audit"},
    "viewer": {"view", "print", "audit"},
}
ACTION_TEXT = {
    "export": "download exports",
    "manage": "change groups",
    "approve": "approve members",
    "remind": "send reminders",
    "review": "review resumes",
    "unprint": "change printed status",
    "billing": "manage billing (ask your organization’s Owner)",
    "team": "invite or remove coordinators (ask your organization’s Owner)",
}


# Per-organization features. Phase 4: the plan in effect decides them (app/billing/subscription.py); a switch the
# admin sets on the organization (True / False) overrides the plan, and an unset switch follows the plan.
FEATURES = (
    "kiosk",
    "branding",
    "recruiter_links",
    "members_download_free",
    "placement_insights",
    "template_rules",
    "recruiter_job_match",
    "drives",
    "eligibility",
    "offers",
    "wa_reminders",
    "alumni",
    "faculty_review",
    "multi_campus",
    "recruiter_accounts",
    "recruiter_compare",
    "interview_scheduling",
    "recruiter_feedback",
    "practice_insights",
    "college_contests",
)


def features_of(o: dict[str, Any] | None) -> dict[str, bool]:
    """What the organization may use today: the plan's features with the admin's overrides on top."""
    base = plan_features(o)
    overrides = (o or {}).get("features") or {}
    return {k: bool(overrides[k]) if overrides.get(k) is not None else base[k] for k in FEATURES}


def require_feature(o: dict[str, Any] | None, name: str) -> None:
    """A switched-off feature doesn't exist for that organization: 404, like anything outside a scope."""
    if not o or not features_of(o)[name]:
        raise NOT_FOUND


@dataclass
class Scope:
    actor_id: str
    role: Literal["admin", "owner", "coordinator", "viewer"]
    org_id: str | None = None  # None: every organization (the admin console)
    group_ids: list[str] | None = None  # None: every group of the organization
    staff_id: str | None = None
    # PR D (department coordinators, app/orgs/coord.py): None = every department; else only students whose
    # department (branch) is one of these. perms: a coordinator's switches (None for everyone else).
    departments: list[str] | None = None
    perms: dict[str, bool] | None = None

    @property
    def is_staff(self) -> bool:
        return self.role != "admin"

    def match(self) -> dict[str, Any]:
        """The membership filter every query in this scope starts from."""
        m: dict[str, Any] = {}
        if self.org_id:
            m["org_id"] = self.org_id
        if self.group_ids is not None:
            m["group_id"] = {"$in": self.group_ids}
        return m

    def allows_group(self, g: dict[str, Any] | None) -> bool:
        return bool(
            g
            and (self.org_id is None or g["org_id"] == self.org_id)
            and (self.group_ids is None or g["_id"] in self.group_ids)
        )

    def require(self, action: str) -> None:
        if action not in ACTIONS[self.role]:
            raise ApiError(403, "viewer_only", f"Your access is view and print only — you can’t {ACTION_TEXT[action]}.")

    def audit_data(self, orgs: list[str] | None = None, **extra: Any) -> dict[str, Any]:
        """What every organization audit entry carries: which organizations it touched and who (staff or admin)."""
        out: dict[str, Any] = {"orgs": orgs if orgs is not None else ([self.org_id] if self.org_id else [])}
        if self.is_staff:
            out.update(by="staff", role=self.role)
        return {**out, **extra}

    def can(self, perm: str) -> bool:
        """A coordinator permission switch (readiness, plans, tests, drives, billing); app/orgs/coord.py."""
        from app.orgs import coord

        return coord.can(self, perm)

    async def group(self, db, group_id: str) -> dict[str, Any]:
        """A group inside the scope, or 404."""
        g = await db[ORG_GROUPS].find_one({"_id": group_id})
        if not self.allows_group(g):
            raise NOT_FOUND
        return g


def _is_org_admin(auth: Auth) -> bool:
    u = auth.user
    return u.role == "admin" and auth.session.two_step and admin_can(u.admin_role, "organizations", u.admin_sections)


async def admin_scope(auth: Annotated[Auth, Depends(get_auth)]) -> Scope:
    """/api/admin/…: the super-admin, every organization."""
    if auth.user.role != "admin" or not auth.session.two_step:
        raise ApiError(403, "admin_only", "This needs an admin account with two-step login.")
    if not admin_can(auth.user.admin_role, "organizations", auth.user.admin_sections):
        raise ApiError(403, "no_permission", "Your admin role can’t open this.")
    return Scope(actor_id=auth.user.id, role="admin")


async def active_staff(db, user_id: str, org_id: str) -> dict[str, Any] | None:
    return await db[ORG_STAFF].find_one({"org_id": org_id, "user_id": user_id, "status": "active"})


def staff_scope(st: dict[str, Any], actor_id: str | None = None) -> Scope:
    """The Scope of one active org_staff row (the portal, and the coordinator's own Monday email)."""
    from app.orgs import coord

    return Scope(
        actor_id=actor_id or st.get("user_id") or "",
        role=st["role"],
        org_id=st["org_id"],
        group_ids=st.get("group_ids"),
        staff_id=st["_id"],
        departments=coord.departments_of(st),
        perms=coord.perms_of(st),
    )


async def org_scope(
    db: DB, request: Request, auth: Annotated[Auth, Depends(get_auth)], org_id: str = Path(max_length=64)
) -> Scope:
    """/api/org/{org_id}/…: this organization's staff (or the super-admin). Everyone else: 404."""
    org = await db[ORGANIZATIONS].find_one({"_id": org_id}, {"status": 1})
    if not org:
        raise NOT_FOUND
    if _is_org_admin(auth):
        return Scope(actor_id=auth.user.id, role="admin", org_id=org_id)
    st = await active_staff(db, auth.user.id, org_id)
    if not st or org.get("status") == "archived" or st["role"] == "reviewer":
        raise NOT_FOUND  # reviewers use /api/review/{org_id} only: their assigned students, nothing else
    scope = staff_scope(st, auth.user.id)
    from app.orgs import coord

    coord.check_request(scope, request.method, request.url.path)  # PR D: switches and department-limited areas
    return scope


AdminScope = Annotated[Scope, Depends(admin_scope)]
OrgScope = Annotated[Scope, Depends(org_scope)]
