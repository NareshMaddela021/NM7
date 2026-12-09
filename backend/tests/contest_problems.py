"""Small fake contest problems made inside the tests. Real contest problems never live in the repository (it is public):
Admin enters them, or imports a file kept outside the repo (app/contests/importer.py). Fake data only."""

from datetime import datetime
from typing import Any

from app.core.db import CONTEST_PROBLEMS
from app.core.time import now

LEVELS = (("easy", 3), ("medium", 4), ("medium", 5), ("hard", 7))


def fake_problem(key: str, level: str = "easy", points: int = 3) -> dict[str, Any]:
    """A problem in the file / database shape that passes the coding source checks."""
    tag = f"fake-{key}"
    return {
        "key": key,
        "source": "coding",
        "title": f"Fake problem {key.upper()}",
        "level": level,
        "points": points,
        "statement": f"Fake statement {key}: print the word {tag} once.",
        "input_format": "Nothing.",
        "output_format": "One word.",
        "constraints": "None.",
        "samples": [{"stdin": "", "expected": f"{tag}-sample-{i}"} for i in (1, 2)],
        "hidden": [{"stdin": f"{tag}-in-{i}", "expected": f"{tag}-hidden-{i}"} for i in (1, 2, 3)],
        "reference": {
            "python": f"print('{tag}-py')  # fake reference {key}\n",
            "javascript": f"console.log('{tag}-js');\n",
            "java": f'class Main {{ public static void main(String[] a) {{ System.out.println("{tag}-java"); }} }}\n',
            "cpp": f'#include <cstdio>\nint main() {{ puts("{tag}-cpp"); }}\n',
        },
        "explanation": f"Fake explanation for {key}: it prints a fixed word.",
    }


def fake_problems(n: int = 4) -> list[dict[str, Any]]:
    return [fake_problem("abcdefghij"[i], *LEVELS[i % len(LEVELS)]) for i in range(n)]


async def add_fake_problems(db, cid: str, at: datetime | None = None, validated: bool = True) -> int:
    """Store fake problems on a contest the way Admin would after pressing Validate."""
    t = at or now()
    for i, p in enumerate(fake_problems()):
        key = p.pop("key")
        v = {"ok": True, "by": "test", "at": t} if validated else None
        doc = {**p, "_id": f"{cid}:{key}", "contest_id": cid, "order": i, "validated": v}
        doc.update(created_at=t, updated_at=t)
        await db[CONTEST_PROBLEMS].insert_one(doc)
    return len(LEVELS)
