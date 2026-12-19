"""Plan SQL-COURSE-FIX (A1) on the real database (MongoDB, like CI): GET /api/me/lessons reads each record's summary
with one aggregation (steps.SUMMARY: the course questions' solved flags without their submissions, the quiz best and
scores without the answers) and shows only the parts really done. Fake people only."""

from app.core.db import LESSON_STEPS
from app.lessons import sqlcourse as Q
from app.lessons import steps as S

UID = "u-fake-parts-db"


async def test_the_lesson_list_reads_a_summary_and_shows_only_real_parts(db):
    k = Q.lesson_keys("sql-3-2")
    qs = {i: {"solved": True, "submissions": [{"sql": "SELECT 1;"}]} for i in k["practice"]}
    await db[LESSON_STEPS].insert_many([
        {"_id": f"{UID}:sql-3-2", "user_id": UID, "course": "sql", "lesson": "sql-3-2",
         "steps": {"quiz": 1, "practise": 1, "assignment": 1, "cheatsheet": 1},
         "quiz": {"best": 5, "tries": 1, "attempts": [{"right": 5, "total": 5, "results": [True] * 5}]},
         "course_questions": qs},
        {"_id": f"{UID}:sql-3-3", "user_id": UID, "course": "sql", "lesson": "sql-3-3",
         "steps": {"quiz": 1, "practise": 1, "watch": 1}, "quiz": {"best": 4, "tries": 3}},
    ])  # fmt: skip
    rows = await db[LESSON_STEPS].aggregate([{"$match": {"user_id": UID}}, {"$project": S.SUMMARY}])
    got = {d["_id"]: d async for d in rows}
    assert "submissions" not in str(got) and got[f"{UID}:sql-3-3"]["course_questions"] == {}
    assert got[f"{UID}:sql-3-2"]["course_questions"][k["practice"][0]] == {"solved": True}
    assert await S.steps_map(db, UID) == {"sql-3-2": ["cheatsheet", "quiz", "practise"], "sql-3-3": []}
