"""nm7 Courses: what Admin -> Practice -> Courses lays over the lesson files, by lesson id. The lessons stay plain
files (frontend/src/content/courses/<course>/lessons/<id>.json); MongoDB lesson_overrides (_id = lesson id) holds:

  hidden   the lesson disappears for students (course page, links, Daily practice, a "done" for it is refused), and
           everyone's progress on it is kept: un-hiding brings it back as it was
  text     edited words, as {path: words}: only the paths in TEXT_PATHS (title, goal, recap lines, key points, step
           titles and narration, a Guess's question and its right / wrong lines, Try it's task and hints). Never the
           SQL, the tables, a Guess's options or answer, Try it's starter, solution or expected rows: those are what
           lessons.test.js runs in sql.js, so the checked results stay true whatever an admin types. The browser
           applies a path only where the lesson already has words there (lib/lessons applyText), so an edit can
           never add a step, a line or a field.

Every change is audit logged (lesson.override, with the paths changed, not the words). Not personal data: lesson
words and a flag, with no student in them (updated_by is the admin's id, as in the audit log), so no retention, erase
or "Download my data" line is needed.
"""

import re
from typing import Any

from app.core.db import LESSON_OVERRIDES

TEXT_PATHS = re.compile(
    r"^(title|goal|recap\.\d{1,2}|keyPoints\.\d{1,2}|steps\.\d{1,2}\.(title|text)|steps\.\d{1,2}\.guess\.(question|right|wrong)"
    r"|tryIt\.(task|hint)|tryIt\.hints\.\d{1,2}\.text)$"
)
MAX_WORDS = 2000  # characters in one field
MAX_PATHS = 80
NO_LINKS = re.compile(r"https?:|www\.|\.com\b", re.I)  # lessons keep all learning inside nm7 (as lessons.test.js)
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class TextError(ValueError):
    pass


def clean_text(patch: dict[str, Any]) -> dict[str, str]:
    """The edited words, checked: every path is a text path, every value words with no link (an empty value puts the
    file's words back). Raises TextError with a line for the admin."""
    if len(patch) > MAX_PATHS:
        raise TextError(f"At most {MAX_PATHS} fields at once.")
    out: dict[str, str] = {}
    for path, value in patch.items():
        if not isinstance(path, str) or not TEXT_PATHS.match(path):
            raise TextError(f"{path} can't be edited here: only the lesson's words can, never its SQL or rows.")
        if not isinstance(value, str):
            raise TextError(f"{path}: words only.")
        words = CONTROL.sub("", value).strip()
        if len(words) > MAX_WORDS:
            raise TextError(f"{path}: at most {MAX_WORDS} characters.")
        if NO_LINKS.search(words):
            raise TextError(f"{path}: no links. All learning stays inside nm7.")
        out[path] = words
    return out


def merged(old: dict[str, str] | None, patch: dict[str, str]) -> dict[str, str]:
    """The text after a patch: a value replaces, an empty value removes (back to the file's words)."""
    out = dict(old or {})
    for k, v in patch.items():
        if v:
            out[k] = v
        else:
            out.pop(k, None)
    return dict(sorted(out.items()))


async def all_overrides(db) -> dict[str, dict[str, Any]]:
    """{lesson: {hidden, text}} for every lesson with an override."""
    from app.lessons.catalog import public_id  # PR L6-SQL: saved under the stored id, read as today's id

    return {
        public_id(d["_id"]): {"hidden": bool(d.get("hidden")), "text": d.get("text") or {}}
        async for d in db[LESSON_OVERRIDES].find({})
    }  # fmt: skip


async def hidden_ids(db) -> set[str]:
    return {k for k, v in (await all_overrides(db)).items() if v["hidden"]}


def public(ov: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """What students' browsers get: the hidden ids and the edited words of the lessons not hidden."""
    return {
        "hidden": sorted(k for k, v in ov.items() if v["hidden"]),
        "text": {k: v["text"] for k, v in sorted(ov.items()) if v["text"] and not v["hidden"]},
    }


def lesson_stats(ids: tuple[str, ...], counts: dict[str, dict[str, float]],
                 ov: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:  # fmt: skip
    """Per live lesson in course order: done (students who finished it), avgTries (Try it runs before the right one),
    dropOff (of the students who finished the lesson before it, the share who have not finished this one; counts,
    so 0 when more finished this one), hidden and edited (fields with edited words)."""
    out: list[dict[str, Any]] = []
    prev: int | None = None
    for lid in ids:
        c = counts.get(lid) or {}
        done = int(c.get("done") or 0)
        drop = round(100 * max(0, prev - done) / prev) if prev else None
        o = ov.get(lid) or {}
        out.append({"id": lid, "done": done, "avgTries": round(float(c.get("tries") or 0), 1) if done else None,
                    "dropOff": drop, "hidden": bool(o.get("hidden")), "edited": len(o.get("text") or {})})  # fmt: skip
        prev = done
    return out
