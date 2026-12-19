"""nm7 Courses test helper (PR L1): do a lesson's Cheat sheet, Quiz and Assignment steps through the real endpoints
(app/lessons/steps.py), so a test about something else (points, hiding) can finish a lesson that has extras. SCF-3: a
SQL course lesson also needs its step-through read (Understand) and every course practice question solved."""

from app.core.db import LESSON_STEPS
from app.lessons import catalog as C
from app.lessons import sqlcourse as Q
from app.lessons import steps as S


async def do_checked_steps(db, auth, lesson: str) -> None:
    x = S.extras_of(lesson)
    for k in S.applicable(lesson):
        if k == "cheatsheet":
            await S.save_step(lesson, k, S.StepIn(), auth, db)
        elif k == "quiz":
            await S.save_step(lesson, k, S.StepIn(answers=x["quiz"]), auth, db)
        elif k == "assignment" and x.get("checks"):
            await S.save_step(lesson, k, S.StepIn(results=[True] * x["checks"]), auth, db)
        elif k == "assignment":
            # Plan SQLP: the lesson's one assignment is a course question; app/lessons/sqlcourse.py records the step
            # the first time it passes (as here)
            await db[LESSON_STEPS].update_one(
                {"_id": f"{auth.user.id}:{C.stored_id(lesson)}"},
                {
                    "$set": {
                        "steps.assignment": 1,
                        f"course_questions.{Q.lesson_keys(lesson)['assignment']}.solved": True,
                    },
                    "$setOnInsert": {"user_id": auth.user.id, "course": "sql", "lesson": C.stored_id(lesson)},
                },
                upsert=True,
            )
    if C.course_of(lesson) == "sql":  # SCF-3: every part really done (app/lessons/finished.py)
        await S.save_step(lesson, "understand", S.StepIn(), auth, db)
        k = Q.lesson_keys(lesson)
        if k:
            solved = {f"course_questions.{q}.solved": True for q in k["practice"]}
            await db[LESSON_STEPS].update_one({"_id": f"{auth.user.id}:{C.stored_id(lesson)}"},
                                              {"$set": {"steps.practise": 1, **solved}})  # fmt: skip
