"""One place for each person's setup answers and progress, per role (P1 quick start; P2's checklist builds on it).

Stored on the account: users.setup[role] = {answers, step, skipped, started_at, done_at, updated_at, edu_pid}.
Additive: older accounts simply have no `setup`, nothing is rewritten at startup.

Answers are mapped onto the fields the site already has, never duplicating them and never overwriting what the
person already has there:
  job seeker   job → users.target_role and the job alert's roles; cities → users.cities and the job alert's cities
               (Remote → the alert's "remote" when the alert is new); experience → users.level and the job alert's
               experience; Fresher's college / course / passing year → the Job Profile's education
  student      college / course / year → the Job Profile's education
  expert       expertise → the expert application's domains (while it can be edited)
  job seeker's one screen (Batch P1a): roles → the same places as `job` (the first one) and Auto Apply's rules' roles;
               LinkedIn link → the Job Profile's LinkedIn link; expected pay → Ready to join's salary and Auto Apply's
               minimum salary (a year); notice period → Ready to join's notice days and Auto Apply's notice period;
               cities / remote → also Auto Apply's rules; work style and relocation → Ready to join (kept there,
               shown to nobody yet). The resume itself is read in the browser and merged into the Job Profile by the
               existing importer (lib/import), so nothing here stores a file.
The job alert stays as the person left it (off by default): turning email alerts on is always their own choice.
Ready to join is never switched on here, and Auto Apply is never turned on: its mode stays "Approve each" (the default)
and its consent is only ever given on the Auto Apply page.

Answers already found in existing data (the Job Profile, the job alert, a college group joined, the expert
application, the Trust age check) count as answered, so existing users are never asked again.
"""

import secrets
from typing import Any

from pymongo.errors import DuplicateKeyError

from app.core.db import EXPERT_PROFILES, HIRE_PROFILES, JOB_PROFILES, MEMBERSHIPS, ORGANIZATIONS, RESUMES, USERS
from app.core.resume_blank import is_blank_resume
from app.core.time import now
from app.me.service import ms
from app.setup import steps as S

# the Job Profile's experience levels (frontend pages/builder/schema.js EXP_LEVELS) → a quick-start band
LEVEL_BAND = {"fresher": "fresher", "junior": "1_3", "mid": "3_5", "senior": "5_8", "lead": "8_plus"}
MAX_RESUMES_SEEN = 20  # a person keeps at most 20 resumes (app/me/router.py MAX_RESUMES)
ALERT_BANDS = {"8_plus": ["8_12", "12_15", "15_plus"]}


def _first_word(v: str) -> str:
    return (v or "").strip().lower().split(" ")[0].split("/")[0]


def _band_from_text(v: str) -> str | None:
    v = (v or "").strip()
    if not v:
        return None
    for label, band in S.EXPERIENCE_LABEL.items():
        if v == band:
            return label
    return LEVEL_BAND.get(_first_word(v))


def _alert_band(levels: list[str]) -> str | None:
    if not levels:
        return None
    if set(levels) >= {"8_12"}:
        return "8_plus"
    return levels[0] if levels[0] in S.EXPERIENCE else None


def _year(to: str) -> int | None:
    t = str(to or "")[:4]
    return int(t) if t.isdigit() else None


async def _job_profile(db, uid: str) -> dict[str, Any]:
    doc = await db[JOB_PROFILES].find_one({"_id": uid}, {"data": 1})
    return (doc or {}).get("data") or {}


def _profile_has_work(p: dict[str, Any]) -> bool:
    """Something "Fill your profile faster" would have added: a job, internship, project, certificate or summary."""
    if any(p.get(k) for k in ("exp", "intern", "proj", "certs")):
        return True
    return any(len(str((s or {}).get("text", "")).strip()) > 40 for s in p.get("summaries") or [])


async def _college_joined(db, uid: str) -> str:
    m = await db[MEMBERSHIPS].find_one({"user_id": uid, "left_at": None}, {"org_id": 1}, sort=[("joined_at", -1)])
    if not m:
        return ""
    o = await db[ORGANIZATIONS].find_one({"_id": m["org_id"], "type": {"$in": ["college", "institute"]}}, {"name": 1})
    return (o or {}).get("name", "")


async def existing(db, u: dict[str, Any], role: str, switches: dict[str, bool]) -> dict[str, Any]:
    """The answers the person's existing data already gives (shown pre-filled; those steps are skipped)."""
    out: dict[str, Any] = {}
    uid = u["_id"]
    if role in ("jobseeker", "student"):
        jp = await _job_profile(db, uid)
        personal = jp.get("personal") or {}
        edu = next((e for e in jp.get("edu") or [] if (e or {}).get("institution") or (e or {}).get("degree")), None)
        if edu:
            if edu.get("institution"):
                out["college"] = edu["institution"]
            if edu.get("degree"):
                out["course"] = edu["degree"]
            if y := _year(edu.get("to", "")):
                out["year"] = y
        if role == "student" and not out.get("college") and (name := await _college_joined(db, uid)):
            out["college"] = name
        if _profile_has_work(jp):
            out["faster"] = "used"
        if role == "jobseeker":
            alert = u.get("job_alert") or {}
            job = u.get("target_role") or next(iter(alert.get("roles") or []), "") or personal.get("headline", "")
            if job:
                out["job"] = job[:80]
            cities = alert.get("cities") or [c.strip() for c in (u.get("cities") or "").split(",") if c.strip()]
            if not cities and personal.get("location"):
                cities = [personal["location"]]
            if cities:
                out["cities"] = cities[: S.MAX_CITIES]
            band = _alert_band(alert.get("experience") or []) or _band_from_text(u.get("level", ""))
            band = band or _band_from_text(personal.get("level", ""))
            if band:
                out["experience"] = band
            out |= await _onboarding_found(db, u, jp)
        if role == "student" and switches.get("trust"):
            from app.trust import age

            st = await age.state(db, uid)
            if st["checked"]:
                parent = (st.get("parent") or {}).get("status")
                out["age"] = (
                    ("parent_ok" if st.get("parentOk") else "parent_asked" if parent == "pending" else "minor")
                    if st["minor"]
                    else "adult"
                )
    if role == "expert":
        doc = await db[EXPERT_PROFILES].find_one({"_id": uid}, {"profile": 1})
        prof = (doc or {}).get("profile") or {}
        domains = [d for d in (prof.get("expertise") or {}).get("domains") or [] if d in S.DOMAINS]
        if domains:
            out["expertise"] = domains[:5]
        proof = prof.get("proof") or {}
        if proof.get("experience") or proof.get("linkedin"):
            out["faster"] = "used"
    return out


async def _onboarding_found(db, u: dict[str, Any], jp: dict[str, Any]) -> dict[str, Any]:
    """The one screen's answers that existing data already gives: a resume, the LinkedIn link, roles, pay, notice
    period, work style and relocation."""
    out: dict[str, Any] = {}
    uid = u["_id"]
    # a blank resume (the builder's empty "My resume" from a first visit to the dashboard) is no resume
    async for r in db[RESUMES].find({"user_id": uid}, {"data": 1}).limit(MAX_RESUMES_SEEN):
        if not is_blank_resume(r.get("data")):
            out["resume"] = "uploaded"
            break
    if (link := str((jp.get("links") or {}).get("linkedin") or "")) and S.LINKEDIN.match(link):
        out["linkedin"] = link
    aa = u.get("auto_apply") or {}
    alert = u.get("job_alert") or {}
    roles = aa.get("roles") or alert.get("roles") or ([u["target_role"]] if u.get("target_role") else [])
    if roles:
        out["roles"] = [str(r)[:80] for r in roles][: S.MAX_ROLES]
    hp = await db[HIRE_PROFILES].find_one({"_id": uid}) or {}
    if (sal := hp.get("salary")) and sal.get("amount"):
        out["pay"] = {"amount": sal["amount"], "unit": sal.get("unit") or "month"}
    if aa.get("notice_period") in S.NOTICE_DAYS:
        out["notice"] = aa["notice_period"]
    elif days := hp.get("notice_days"):
        out["notice"] = next((k for k, d in S.NOTICE_DAYS.items() if d == days), None)
        if not out["notice"]:
            out.pop("notice")
    if hp.get("work_style") in S.STYLES:
        out["style"] = hp["work_style"]
    if hp.get("relocate") is not None:
        out["relocate"] = bool(hp["relocate"])
    return out


async def switches_for(db, uid: str) -> dict[str, bool]:
    """Hidden switches: steps and choices for features whose switch is off are left out for normal users (testers,
    demo people and an admin's personas see them, as the switches themselves decide)."""
    from app.hire.vetting import access as vetting
    from app.trust import access as trust

    return {"trust": await trust.for_user(db, uid), "vetting": await vetting.for_user(db, uid)}


def state_out(role: str, saved: dict[str, Any], found: dict[str, Any], switches: dict[str, bool]) -> dict[str, Any]:
    stored = saved.get("answers") or {}
    answers = {**found, **stored}
    steps = S.steps_for(role, answers, switches)
    skipped = [s for s in saved.get("skipped") or [] if s in S.ALL_STEPS[role]]
    done = bool(saved.get("done_at"))
    at = S.resume(steps, answers, skipped, saved.get("step"), done)
    pending = [s for s in steps if not S.answered(s, answers) and s not in skipped]
    return {
        "role": role,
        "steps": steps,
        "answers": answers,
        "prefilled": sorted(k for k in found if k not in stored),
        "skipped": skipped,
        "step": at,
        "savedStep": saved.get("step"),
        "pending": len(pending),
        "done": done,
        "startedAt": ms(saved.get("started_at")),
        "doneAt": ms(saved.get("done_at")),
        "switches": switches,
    }


# ---------- mapping answers onto existing fields (never overwriting) ----------


async def _map_jobseeker(db, u: dict[str, Any], a: dict[str, Any], ours: bool) -> dict[str, Any]:
    """ours: the job alert was made by the quick start (and is still off), so its "remote" may follow the answer."""
    from app.jobs.alerts import DEFAULT

    sets: dict[str, Any] = {}
    if a.get("job") and not u.get("target_role"):
        sets["target_role"] = a["job"]
    if a.get("cities") and not u.get("cities"):
        sets["cities"] = ", ".join(a["cities"])
    if a.get("experience") and not u.get("level"):
        sets["level"] = S.EXPERIENCE_LABEL[a["experience"]]
    had = u.get("job_alert")
    alert = {**DEFAULT, **(had or {})}
    changed = False
    if a.get("job") and not alert.get("roles"):
        alert["roles"], changed = list(a.get("roles") or [a["job"]]), True
    if a.get("cities") and not alert.get("cities"):
        alert["cities"], changed = list(a["cities"]), True
    if a.get("experience") and not alert.get("experience"):
        alert["experience"], changed = ALERT_BANDS.get(a["experience"], [a["experience"]]), True
    if (
        a.get("remote") is not None
        and (had is None or (ours and not alert.get("on")))
        and alert["remote"] != a["remote"]
    ):
        alert["remote"], changed = bool(a["remote"]), True
    if changed:
        sets["job_alert"] = alert  # "on" stays as it was: email alerts are turned on only by the person
    return sets


# the Job Profile's "Experience level" choices (frontend pages/builder/schema.js EXP_LEVELS)
PROFILE_LEVEL = {"fresher": "Fresher (0–1 yr)", "0_1": "Fresher (0–1 yr)", "1_3": "Junior (1–3 yrs)",
                 "3_5": "Mid (3–6 yrs)", "5_8": "Senior (6–10 yrs)", "8_plus": "Senior (6–10 yrs)"}  # fmt: skip


async def _map_profile_and_hire(db, uid: str, a: dict[str, Any], role: str, cities: str, exp: str) -> None:
    """Batch C item 15: the quick start's role, cities and experience also fill the Job Profile (headline, city,
    experience level) and Ready to join (cities or remote), each only where it is still empty. Ready to join is never
    turned on here: a new one is saved switched off."""
    t = now()
    fill = {"headline": role, "location": cities.split(",")[0].strip() if cities else "",
            "level": PROFILE_LEVEL.get(exp, "")}  # fmt: skip
    fill = {k: v for k, v in fill.items() if v}
    if fill:
        doc = await db[JOB_PROFILES].find_one({"_id": uid}, {"data.personal": 1, "version": 1})
        personal = ((doc or {}).get("data") or {}).get("personal") or {}
        add = {k: v for k, v in fill.items() if not personal.get(k)}
        if add and doc is None:
            from app.profile.service import privacy_of

            try:
                await db[JOB_PROFILES].insert_one(
                    {"_id": uid, "data": {"personal": add}, "privacy": privacy_of(None), "version": 1, "updated_at": t}
                )
            except DuplicateKeyError:  # their first save at the same moment: theirs wins
                pass
        elif add:  # the version moves on, so an open Job Profile tab reloads instead of saving over it
            await db[JOB_PROFILES].update_one(
                {"_id": uid, "version": doc.get("version", 0)},
                {
                    "$set": {**{f"data.personal.{k}": v for k, v in add.items()}, "updated_at": t},
                    "$inc": {"version": 1},
                },
            )
    places = list(a.get("cities") or [])
    if places or a.get("remote"):
        hp = await db[HIRE_PROFILES].find_one({"_id": uid}, {"cities": 1, "remote": 1, "on": 1})
        if not hp:
            await db[HIRE_PROFILES].update_one(
                {"_id": uid},
                {
                    "$setOnInsert": {
                        "on": False,
                        "cities": places,
                        "remote": bool(a.get("remote")),
                        "created_at": t,
                        "updated_at": t,
                    }
                },  # fmt: skip
                upsert=True,
            )
        elif not hp.get("on") and not hp.get("cities") and not hp.get("remote"):
            await db[HIRE_PROFILES].update_one(
                {"_id": uid}, {"$set": {"cities": places, "remote": bool(a.get("remote")), "updated_at": t}}
            )


async def _map_onboarding(db, u: dict[str, Any], a: dict[str, Any]) -> None:
    """The one screen's answers into the Job Profile (LinkedIn link), Ready to join (pay, notice, work style,
    relocation) and Auto Apply's rules (roles, cities, remote, minimum salary, notice), each only where still empty.
    Never switches Ready to join or Auto Apply on, never changes Auto Apply's mode or consent."""
    uid, t = u["_id"], now()
    if link := a.get("linkedin"):
        doc = await db[JOB_PROFILES].find_one({"_id": uid}, {"data.links": 1, "version": 1})
        if doc is None:
            from app.profile.service import privacy_of

            try:
                await db[JOB_PROFILES].insert_one(
                    {
                        "_id": uid,
                        "data": {"links": {"linkedin": link}},
                        "privacy": privacy_of(None),
                        "version": 1,
                        "updated_at": t,
                    }  # fmt: skip
                )
            except DuplicateKeyError:  # their first save at the same moment: theirs wins
                pass
        elif not ((doc.get("data") or {}).get("links") or {}).get("linkedin"):
            await db[JOB_PROFILES].update_one(
                {"_id": uid, "version": doc.get("version", 0)},
                {"$set": {"data.links.linkedin": link, "updated_at": t}, "$inc": {"version": 1}},
            )
    pay, notice = a.get("pay"), a.get("notice")
    hire: dict[str, Any] = {}
    if pay:
        hire["salary"] = {"amount": float(pay["amount"]), "unit": pay.get("unit") or "month"}
    if notice:
        hire["notice_days"] = S.NOTICE_DAYS[notice]
    if a.get("style"):
        hire["work_style"] = a["style"]
    if a.get("relocate") is not None:
        hire["relocate"] = bool(a["relocate"])
    if hire:
        hp = await db[HIRE_PROFILES].find_one({"_id": uid}) or {}
        empty = {k: v for k, v in hire.items() if hp.get(k) in (None, "", 0, {})}
        if empty or not hp:
            await db[HIRE_PROFILES].update_one(
                {"_id": uid},
                {
                    "$set": {**empty, "updated_at": t},
                    "$setOnInsert": {"on": False, "cities": [], "remote": False, "created_at": t},
                },  # fmt: skip
                upsert=True,
            )
    aa = u.get("auto_apply") or {}
    rules: dict[str, Any] = {}
    roles = a.get("roles") or ([a["job"]] if a.get("job") else [])
    if roles and not aa.get("roles"):
        rules["roles"] = list(roles)
    if a.get("cities") and not aa.get("cities"):
        rules["cities"] = list(a["cities"])
    if a.get("remote") is not None and "remote" not in aa:
        rules["remote"] = bool(a["remote"])
    if pay and not aa.get("min_salary"):
        rules["min_salary"] = int(pay["amount"] * (12 if pay.get("unit", "month") == "month" else 100_000))
    if notice and not aa.get("notice_period"):
        rules["notice_period"] = notice
    if rules:  # rules only: "on", the mode ("Approve each" when unset) and the consent stay as they are
        await db[USERS].update_one({"_id": uid}, {"$set": {f"auto_apply.{k}": v for k, v in rules.items()}})


async def _map_education(db, uid: str, a: dict[str, Any], pid: str | None) -> str | None:
    """College / course / passing year into the Job Profile's education: a new entry only when it has none; later
    answers fill only the empty fields of that same entry. Returns the entry's pid."""
    fields = {"institution": a.get("college") or "", "degree": a.get("course") or "",
              "to": f"{a['year']}-05" if a.get("year") else ""}  # fmt: skip
    if not any(fields.values()):
        return pid
    doc = await db[JOB_PROFILES].find_one({"_id": uid}, {"data": 1, "version": 1, "privacy": 1})
    data = (doc or {}).get("data") or {}
    edu = list(data.get("edu") or [])
    t = now()
    if edu:
        i = next((n for n, e in enumerate(edu) if pid and (e or {}).get("pid") == pid), None)
        if i is None:
            return pid  # they have their own education: never touched
        e = dict(edu[i])
        fill = {k: v for k, v in fields.items() if v and not e.get(k)}
        if not fill:
            return pid
        edu[i] = {**e, **fill, "pu": ms(t)}
    else:
        pid = f"p{secrets.token_hex(6)}"
        edu = [{"institution": fields["institution"], "degree": fields["degree"], "field": "", "from": "",
                "to": fields["to"], "current": False, "grade": "", "links": [], "pid": pid, "pu": ms(t)}]  # fmt: skip
    if doc is None:
        from app.profile.service import privacy_of

        try:
            await db[JOB_PROFILES].insert_one(
                {"_id": uid, "data": {"edu": edu}, "privacy": privacy_of(None), "version": 1, "updated_at": t}
            )
        except DuplicateKeyError:  # their first save at the same moment: theirs wins
            return None
    else:  # the version moves on, so an open Job Profile tab reloads instead of saving over it
        await db[JOB_PROFILES].update_one(
            {"_id": uid, "version": doc.get("version", 0)},
            {"$set": {"data.edu": edu, "updated_at": t}, "$inc": {"version": 1}},
        )
    return pid


async def _map_expert(db, uid: str, a: dict[str, Any]) -> None:
    from app.experts.service import EDITABLE, seal_payout

    if not a.get("expertise"):
        return
    doc = await db[EXPERT_PROFILES].find_one({"_id": uid}, {"status": 1, "profile.expertise": 1})
    if doc and doc.get("status") not in EDITABLE:
        return
    if ((doc or {}).get("profile") or {}).get("expertise", {}).get("domains"):
        return
    t = now()
    await db[EXPERT_PROFILES].update_one(
        {"_id": uid},
        {
            "$set": {"profile.expertise.domains": list(a["expertise"]), "updated_at": t},
            "$setOnInsert": {
                "status": "draft",
                "note": "",
                "test": None,
                "created_at": t,
                "payout_enc": seal_payout({}),
            },
        },
        upsert=True,
    )


async def save(db, u: dict[str, Any], role: str, new: dict[str, Any], skip: list[str], step: str | None,
               done: bool) -> dict[str, Any]:  # fmt: skip
    """Saves one change of a role's quick start and maps the answers onto the existing fields."""
    uid = u["_id"]
    saved = dict((u.get("setup") or {}).get(role) or {})
    answers = dict(saved.get("answers") or {})
    for k, v in new.items():
        if v is None or v == []:
            answers.pop(k, None)
        else:
            answers[k] = v
    skipped = [s for s in saved.get("skipped") or [] if not S.answered(s, answers)]
    skipped += [s for s in skip if s not in skipped and not S.answered(s, answers)]
    t = now()
    rec: dict[str, Any] = {**saved, "answers": answers, "skipped": skipped, "updated_at": t}
    rec.setdefault("started_at", t)
    if step:
        rec["step"] = step
    if done and not saved.get("done_at"):
        rec["done_at"] = t
    sets: dict[str, Any] = {f"setup.{role}": rec}
    if role == "jobseeker":
        if answers.get("roles") and not answers.get("job"):
            answers["job"] = answers["roles"][0]  # the first target role fills what `job` always filled
        sets |= await _map_jobseeker(db, u, answers, bool(saved.get("alert_made")))
        if "job_alert" in sets and not u.get("job_alert"):
            rec["alert_made"] = True
        if answers.get("experience") == "fresher":
            rec["edu_pid"] = await _map_education(db, uid, answers, saved.get("edu_pid"))
        # the account's own values (the answers fill them only when empty), so the three places say the same
        level = sets.get("level") or u.get("level") or ""
        exp = answers.get("experience") or ""
        await _map_profile_and_hire(
            db, uid, answers, sets.get("target_role") or u.get("target_role") or "",
            sets.get("cities") or u.get("cities") or "", exp if level == S.EXPERIENCE_LABEL.get(exp) else "",
        )  # fmt: skip
        await _map_onboarding(db, u, answers)
    elif role == "student":
        rec["edu_pid"] = await _map_education(db, uid, answers, saved.get("edu_pid"))
    else:
        await _map_expert(db, uid, answers)
    sets["updated_at"] = t
    await db[USERS].update_one({"_id": uid}, {"$set": sets})
    return rec
