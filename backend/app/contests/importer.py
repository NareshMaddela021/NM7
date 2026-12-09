"""Import contest problems from a file the admin supplies. Contest problems live only in the database.

The repository is public, so no contest statement, hidden test or reference solution is ever committed: problems are
entered in Admin -> Contests, or imported here from a JSON file the admin keeps outside the repository.

    python -m app.contests.importer --contest coding-2026-12-19 --file /path/outside/the/repo/problems.json

The file holds {"problems": [{"key": "...", "source": "coding", "title": ..., ...}, ...]} in the shape the problem's
source expects (sources.get(source).check(p) must return no issues). Rules:
  - the contest must exist and still be a draft (never a published, live or ended contest);
  - a file inside the repository is refused, so contest content cannot be committed by accident;
  - imported problems are stored NOT validated: Admin still runs Validate and the publish gate before publishing;
  - an existing problem with the same key is left alone unless --replace is given.
"""

import argparse
import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.contests import sources as SR
from app.core.db import CONTEST_PROBLEMS, CONTESTS

REPO = Path(__file__).resolve().parents[3]
MAX_PROBLEMS = 40


class ImportRefused(ValueError):
    pass


def inside_repo(path: Path, repo: Path = REPO) -> bool:
    try:
        path.resolve().relative_to(repo.resolve())
    except ValueError:
        return False
    return True


def read_file(path: str | Path, repo: Path = REPO) -> list[dict[str, Any]]:
    """The problems in an admin-supplied file, each checked by its source. Raises ImportRefused with every issue."""
    p = Path(path)
    if inside_repo(p, repo):
        raise ImportRefused("Keep contest problem files outside the repository: it is public.")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ImportRefused(f"Could not read the file: {e}") from e
    problems = data.get("problems") if isinstance(data, dict) else None
    if not isinstance(problems, list) or not problems:
        raise ImportRefused('The file needs {"problems": [...]} with at least one problem.')
    if len(problems) > MAX_PROBLEMS:
        raise ImportRefused(f"At most {MAX_PROBLEMS} problems in one file.")
    issues: list[str] = []
    keys: set[str] = set()
    for i, q in enumerate(problems):
        if not isinstance(q, dict):
            issues.append(f"Problem {i + 1}: not an object")
            continue
        key = str(q.get("key") or "").strip()
        if not key or key in keys:
            issues.append(f"Problem {i + 1}: needs a unique key")
        keys.add(key)
        src = q.get("source") or "coding"
        try:
            source = SR.get(src)
        except KeyError:
            issues.append(f"Problem {i + 1}: unknown source {src!r}")
            continue
        issues += [f"Problem {i + 1} ({key}): {m}" for m in source.check(q)]
    if issues:
        raise ImportRefused("; ".join(issues))
    return problems


async def import_problems(db, cid: str, problems: list[dict[str, Any]], replace: bool = False,
                          at: datetime | None = None) -> dict[str, int]:  # fmt: skip
    """Store already-read problems on a draft contest, not validated. Returns {"added", "replaced", "kept"}."""
    c = await db[CONTESTS].find_one({"_id": cid})
    if not c:
        raise ImportRefused(f"No contest {cid!r}.")
    if c.get("status") != "draft":
        raise ImportRefused("Problems can only be imported into a draft contest.")
    t = at or datetime.now(UTC)
    out = {"added": 0, "replaced": 0, "kept": 0}
    base = await db[CONTEST_PROBLEMS].count_documents({"contest_id": cid})
    for i, q in enumerate(problems):
        q = dict(q)
        key = str(q.pop("key")).strip()
        _id = f"{cid}:{key}"
        doc = {**q, "_id": _id, "contest_id": cid, "source": q.get("source") or "coding", "imported": True,
               "validated": None, "updated_at": t}  # fmt: skip
        old = await db[CONTEST_PROBLEMS].find_one({"_id": _id}, {"order": 1, "created_at": 1})
        if old and not replace:
            out["kept"] += 1
            continue
        if old:
            doc.update(order=old.get("order", i), created_at=old.get("created_at", t))
            await db[CONTEST_PROBLEMS].replace_one({"_id": _id}, doc)
            out["replaced"] += 1
        else:
            doc.update(order=base + i, created_at=t)
            await db[CONTEST_PROBLEMS].insert_one(doc)
            out["added"] += 1
    return out


async def _main(args: argparse.Namespace) -> int:
    from app.core.db import close_client, get_database

    try:
        problems = read_file(args.file)
        out = await import_problems(get_database(), args.contest, problems, replace=args.replace)
    except ImportRefused as e:
        print(f"Refused: {e}")
        return 1
    finally:
        await close_client()
    print(f"Imported into {args.contest}: {out}. Run Validate in Admin -> Contests before publishing.")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--contest", required=True, help="the draft contest's id")
    ap.add_argument("--file", required=True, help="a JSON file kept OUTSIDE the repository")
    ap.add_argument("--replace", action="store_true", help="replace problems that already have the same key")
    raise SystemExit(asyncio.run(_main(ap.parse_args())))


if __name__ == "__main__":
    main()
