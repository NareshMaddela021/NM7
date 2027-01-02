"""Role programs: the rules, with no database (app/roleprograms/router.py reads the records and calls these).

A role program (programs.json, a copy of frontend/src/content/programs/programs.json; tests compare the two) bundles
the courses a role needs, in order, and ends with a capstone. A step is a built nm7 course (app/lessons/catalog.py
LESSONS), a placeholder for a course not built yet, or the capstone: those two are Coming soon.

The path (path()), for one student:
  done    the course is finished: every planned lesson done (catalog.progress finished) or its course certificate
          earned. Finished anywhere counts in every program that has the course: progress is per course, never per
          program, so nothing is repeated.
  now     Continue: the first built, required course not finished; an optional course not finished whose required
          courses before it are all finished is open too (it never blocks the next one).
  next    Opens after <the current course>: the first built course not finished after the current one.
  locked  every later built course not finished.
  soon    Coming soon: a placeholder or the capstone, always, whatever the order. It never blocks the courses after it.
A student who started a later course still sees its own progress bar (lessons done of total), whatever its status.

Overall progress: lessons done / lessons total across the built, required courses. Courses finished: finished steps
of all steps (N, the "N courses in one").

The role certificate (certificate_ready()): every built, required course has its course certificate (its course exam
passed, or the old rule for a course without an exam) and the capstone is done. No capstone exists yet, so nobody can
earn one; the check and the storage are in place for when capstones are built.
"""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

CAPSTONE = "capstone"
PLAN_PREFIX = "program:"
ID = re.compile(r"^[a-z0-9-]{2,40}$")


@lru_cache(maxsize=1)
def data() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("programs.json").read_text(encoding="utf-8"))


def programs() -> list[dict[str, Any]]:
    return data()["programs"]


def program(pid: str) -> dict[str, Any] | None:
    return next((p for p in programs() if p["id"] == pid), None)


def ids() -> list[str]:
    return [p["id"] for p in programs()]


def plan_of(pid: str) -> str:
    return f"{PLAN_PREFIX}{pid}"


def is_program_plan(plan: str | None) -> bool:
    return bool(plan) and str(plan).startswith(PLAN_PREFIX)


def program_of_plan(plan: str) -> str | None:
    """The program id of a plan "program:<id>" (None when it is not a real program)."""
    if not is_program_plan(plan):
        return None
    pid = plan[len(PLAN_PREFIX) :]
    return pid if program(pid) else None


def built_courses() -> set[str]:
    """The courses with live lessons (catalog LESSONS), less the placeholders: a course listed while it is still being
    written (its first parts live as drafts) stays Coming soon in every program until it leaves the placeholders."""
    from app.lessons import catalog as C

    return set(C.LESSONS) - set(data()["placeholders"])


def title_of(step_id: str, p: dict[str, Any]) -> str:
    if step_id == CAPSTONE:
        return f"Final project: {p['name']} capstone"
    return data()["courses"].get(step_id, {}).get("title", step_id)


def about_of(step_id: str) -> str:
    if step_id == CAPSTONE:
        return data()["capstone"]["about"]
    return data()["courses"].get(step_id, {}).get("about", "")


def first_course(p: dict[str, Any], built: set[str] | None = None) -> str | None:
    """The first built course of the program ("Try lesson 1 free" opens its lesson 1)."""
    built = built_courses() if built is None else built
    return next((s["id"] for s in p["courses"] if s["id"] in built), None)


def path(p: dict[str, Any], progress: dict[str, dict[str, Any]], certs: dict[str, dict[str, Any]] | None = None,
         built: set[str] | None = None) -> dict[str, Any]:  # fmt: skip
    """The student's path through one program. progress: catalog.progress() ({course: {done, total, finished}});
    certs: {course: {earned}} (router.certificates_of). -> {steps, done, total, percent, finished, courses, lessons,
    started}."""
    built = built_courses() if built is None else built
    certs = certs or {}
    steps: list[dict[str, Any]] = []
    for s in p["courses"]:
        sid, optional = s["id"], bool(s.get("optional"))
        is_built = sid in built and sid != CAPSTONE
        pr = progress.get(sid, {}) if is_built else {}
        total = int(pr.get("total") or 0)
        done_n = int(pr.get("done") or 0)
        finished = is_built and (bool(pr.get("finished")) or bool(certs.get(sid, {}).get("earned")))
        if finished:
            done_n = total  # a certificate earned the old way may count fewer lessons than are planned now
        steps.append({"id": sid, "title": title_of(sid, p), "about": about_of(sid), "optional": optional,
                      "built": is_built, "done": done_n, "total": total, "finished": finished,
                      "status": "done" if finished else ("soon" if not is_built else ""), "after": None})  # fmt: skip
    open_ = [i for i, s in enumerate(steps) if s["status"] == ""]
    cur = next((i for i in open_ if not steps[i]["optional"]), None)
    for i in open_:
        st = steps[i]
        if st["optional"]:
            # open once every required built course before it is finished (cur is past it, or there is none)
            if cur is None or cur > i:
                st["status"] = "now"
                continue
        if i == cur:
            st["status"] = "now"
    nxt = next((i for i in open_ if cur is not None and i > cur and steps[i]["status"] == ""), None)
    for i in open_:
        st = steps[i]
        if st["status"]:
            continue
        if i == nxt:
            st["status"], st["after"] = "next", steps[cur]["title"]
        else:
            st["status"] = "locked"
    req = [s for s in steps if s["built"] and not s["optional"]]
    done_l = sum(s["done"] for s in req)
    total_l = sum(s["total"] for s in req)
    return {
        "steps": steps,
        "lessonsDone": done_l,
        "lessonsTotal": total_l,
        "percent": round(done_l * 100 / total_l) if total_l else 0,
        "finished": sum(1 for s in steps if s["finished"]),
        "courses": len(steps),
        "lessons": sum(s["total"] for s in steps if s["built"]),
        "started": any(s["done"] for s in steps),
    }


def certificate_ready(p: dict[str, Any], certs: dict[str, dict[str, Any]], capstone_done: bool,
                      built: set[str] | None = None) -> bool:  # fmt: skip
    """Every built, required course has its course certificate (exam passed, or the old rule where a course has no
    exam) and the capstone is done."""
    built = built_courses() if built is None else built
    req = [s["id"] for s in p["courses"] if not s.get("optional") and s["id"] in built and s["id"] != CAPSTONE]
    return bool(capstone_done) and bool(req) and all(certs.get(c, {}).get("earned") for c in req)


def requirement(p: dict[str, Any], certs: dict[str, dict[str, Any]], built: set[str] | None = None) -> dict[str, Any]:
    """Progress toward the certificate: {exams: passed of needed, capstone: False}."""
    built = built_courses() if built is None else built
    req = [s["id"] for s in p["courses"] if not s.get("optional") and s["id"] in built and s["id"] != CAPSTONE]
    return {"coursesWithCertificate": sum(1 for c in req if certs.get(c, {}).get("earned")), "coursesNeeded": len(req)}
