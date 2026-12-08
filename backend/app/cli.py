"""Command-line tools for the server.

    python -m app.cli create-admin --email admin@nm7.si --name "Naresh" --role owner
    python -m app.cli reset-admin-password --email admin@nm7.si
    python -m app.cli reset-admin-2fa --email admin@nm7.si
    python -m app.cli expire-orders        # unpaid orders older than 24 h → expired (run hourly as a cron job)
    python -m app.cli demo-org [--remove]  # the demo organization "Demo Engineering College" (made-up students)
    python -m app.cli job-search-index     # PR C: every job's search tokens again (also done at start-up)
    python -m app.cli job-search-atlas     # PR C: Atlas Search index + synonyms (then JOBS_SEARCH_ENGINE=atlas)
    python -m app.cli jobs-quality --dry-run | --apply   # round Q: tidy careers-site jobs (titles, cities, work
                                                          # type, experience); the dry run writes nothing
    python -m app.cli points-backfill --dry-run | --apply [--user ID]   # practice points from practice history
                                                          # (idempotent, never on deploy: app/seek/points_backfill.py)
    python -m app.cli nm7-id-backfill --dry-run | --apply   # PR U1: the permanent nm7 ID for accounts without one
                                                          # (by created year, in sign-up order; idempotent)

Passwords are asked for on the terminal (or read from NM7_ADMIN_PASSWORD for scripts).
"""

import argparse
import asyncio
import getpass
import os
import sys

from app.audit import audit
from app.auth.admin_service import create_admin, find_admin, provisioning_uri, set_up_two_step
from app.auth.sessions import revoke_all
from app.core.db import USERS, close_client, ensure_indexes, get_database, transaction
from app.core.security import hash_password, password_issue
from app.core.time import now
from app.orders.service import expire_unpaid
from app.orgs.demo import create_demo, remove_demo


def _password() -> str:
    if pw := os.environ.get("NM7_ADMIN_PASSWORD"):
        return pw
    first = getpass.getpass("Password: ")
    if first != getpass.getpass("Type it again: "):
        sys.exit("The two passwords don't match.")
    return first


def _print_two_step(user, secret: str, codes: list[str]) -> None:
    print("\nAdd this to the authenticator app (Google Authenticator, Authy, 1Password…):")
    print(f"  Link (or turn into a QR code): {provisioning_uri(user, secret)}")
    print(f"  Or type the key by hand:       {secret}")
    print("\nRecovery codes — each works once if the phone is lost. Store them somewhere safe:")
    for c in codes:
        print(f"  {c}")


async def _admin(db, email: str):
    user = await find_admin(db, email)  # also a sign-in made from a Team and access invite (PR U2)
    if not user:
        sys.exit(f"No admin account with email {email}.")
    return user


async def run(argv: list[str]) -> None:
    p = argparse.ArgumentParser(prog="python -m app.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create-admin", help="create an admin with two-step login")
    c.add_argument("--email", required=True)
    c.add_argument("--name", required=True)
    c.add_argument("--role", default="owner", help="a role in app/admin/roles.py (not custom)")
    for name in ("reset-admin-password", "reset-admin-2fa"):
        sub.add_parser(name).add_argument("--email", required=True)
    sub.add_parser("expire-orders", help="mark orders unpaid for 24 hours as expired")
    sub.add_parser("job-search-index", help="index every job for the job search again")
    sub.add_parser("job-search-atlas", help="create the Atlas Search index and synonyms for the job search")
    d = sub.add_parser("demo-org", help="create or reset the demo organization (Demo Engineering College)")
    d.add_argument("--remove", action="store_true", help="delete it and every demo student instead")
    q = sub.add_parser("jobs-quality", help="tidy careers-site jobs: a dry run (nothing written) or apply")
    how = q.add_mutually_exclusive_group(required=True)
    how.add_argument("--dry-run", action="store_true", help="report what would change; write nothing")
    how.add_argument("--apply", action="store_true", help="write the changes (batched, resumable, idempotent)")
    q.add_argument("--batch", type=int, default=200, help="jobs read at a time")
    q.add_argument("--safe", action="store_true", help="with --apply: titles, cities and work types only")
    b = sub.add_parser("points-backfill", help="practice points from practice history: a dry run or apply")
    how = b.add_mutually_exclusive_group(required=True)
    how.add_argument("--dry-run", action="store_true", help="report what would be awarded; write nothing")
    how.add_argument("--apply", action="store_true", help="award it (idempotent: safe to run again)")
    b.add_argument("--user", help="one person's user id only")
    n = sub.add_parser("nm7-id-backfill", help="the permanent nm7 ID for accounts without one: a dry run or apply")
    how = n.add_mutually_exclusive_group(required=True)
    how.add_argument("--dry-run", action="store_true", help="count the accounts per year; write nothing")
    how.add_argument("--apply", action="store_true", help="number them (idempotent: safe to run again)")
    args = p.parse_args(argv)

    db = get_database()
    await ensure_indexes(db)
    if args.cmd == "create-admin":
        try:
            user, secret, codes = await create_admin(db, args.email, args.name, args.role, _password())
        except ValueError as e:
            sys.exit(f"Could not create the admin: {e}")
        await audit(db, None, "admin.created", target=user.id, data={"email": user.email, "role": args.role})
        print(f"Admin {user.email} ({args.role}) created.")
        _print_two_step(user, secret, codes)
    elif args.cmd == "demo-org":
        if args.remove:
            print(f"Demo organization removed ({await remove_demo(db)} demo students).")
        else:
            made = await create_demo(db)
            print(
                f"{made['name']} ready: {made['students']} demo students in {made['groups']} groups "
                f"(id {made['orgId']})."
            )
    elif args.cmd == "job-search-index":
        from app.jobs import search as job_search

        await db["jobs"].update_many({}, {"$unset": {"search": ""}})
        print(f"Indexed {await job_search.reindex(db, limit=1_000_000)} jobs.")
    elif args.cmd == "job-search-atlas":
        from app.jobs import search as job_search

        print(await job_search.atlas_setup(db))
    elif args.cmd == "jobs-quality":
        from app.jobs import quality

        parts = "safe" if args.safe else "all"
        st = await quality.run(db, "apply" if args.apply else "dry", batch=max(10, min(args.batch, 1000)), parts=parts)
        if args.apply:
            await audit(db, None, "job.quality_apply", data={"scanned": st["scanned"], "changed": st["changed"],
                                                             "parts": parts, **st["counts"]})  # fmt: skip
        print(quality.report_text(st))
    elif args.cmd == "points-backfill":
        from app.seek import points_backfill

        st = await points_backfill.run(db, "apply" if args.apply else "dry", user=args.user)
        if args.apply:
            await audit(db, None, "points.backfill_apply", data=st)
        word = "Awarded" if args.apply else "Would award"
        print(f"{word} {st['awards']} award(s), {st['points']} points, for {st['people']} people.")
    elif args.cmd == "nm7-id-backfill":
        from app.auth import nm7id

        st = await nm7id.backfill(db, apply=args.apply)
        if args.apply:
            await audit(db, None, "nm7_id.backfill_apply", data=st)
        years = ", ".join(f"{y}: {n}" for y, n in st["years"].items()) or "none"
        word = f"Numbered {st['assigned']}" if args.apply else f"Would number {st['accounts']}"
        print(f"{word} account(s) without an nm7 ID (by year: {years}).")
    elif args.cmd == "expire-orders":
        n = await expire_unpaid(db)
        print(f"{n} unpaid order(s) marked expired.")
    elif args.cmd == "reset-admin-password":
        user = await _admin(db, args.email)
        pw = _password()
        if issue := password_issue(pw):
            sys.exit(f"Password: {issue}")
        await db[USERS].update_one(
            {"_id": user.id}, {"$set": {"password_hash": await hash_password(pw), "updated_at": now()}}
        )
        await revoke_all(db, user.id)
        await audit(db, None, "admin.password_reset", target=user.id)
        print(f"Password changed for {user.email}; they are signed out everywhere.")
    elif args.cmd == "reset-admin-2fa":
        user = await _admin(db, args.email)
        secret, codes = await transaction(lambda s: set_up_two_step(db, user, session=s))
        await audit(db, None, "admin.two_step_reset", target=user.id)
        print(f"Two-step login reset for {user.email}; old codes, devices and sessions stopped working.")
        _print_two_step(user, secret, codes)


async def main(argv: list[str]) -> None:
    try:
        await run(argv)
    finally:
        await close_client()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
