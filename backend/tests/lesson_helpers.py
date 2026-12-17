"""nm7 Courses test helper (PR L1): do a lesson's Cheat sheet, Quiz and Assignment steps through the real endpoints
(app/lessons/steps.py), so a test about something else (points, hiding) can finish a lesson that has extras."""

from app.lessons import steps as S


async def do_checked_steps(db, auth, lesson: str) -> None:
    x = S.extras_of(lesson)
    for k in S.applicable(lesson):
        if k == "cheatsheet":
            await S.save_step(lesson, k, S.StepIn(), auth, db)
        elif k == "quiz":
            await S.save_step(lesson, k, S.StepIn(answers=x["quiz"]), auth, db)
        elif k == "assignment":
            await S.save_step(lesson, k, S.StepIn(results=[True] * x["checks"]), auth, db)
