"""Mock company tests: writes the server's copy of the question bank (backend/app/seek/mock/bank.json).

The aptitude questions and the coding problems are frontend data (frontend/src/content/). A mock test is timed and
marked by the server, which must not send a right answer to the browser before its section ends, so the server needs
the questions itself. The API is deployed from backend/ alone, so this script copies what it needs:

  aptitude  every question's id, topic, level, text, options, answer, passage, data and code (no hints, solutions or
            explanations: the report reads those from the frontend once the section is over), the reading passages,
            and the topics with their group and live flag;
  coding    every problem's id, topic and level (the problems and their tests stay frontend data: the coding section
            runs them in the browser, like coding practice);
  sql       every SQL practice problem's id, topic and level (the problems, datasets and model answers stay frontend
            data: an SQL question runs in the browser with the SQL practice judge, SQLite only);
  basics    every Programming basics problem's id, topic and level (for points and Daily practice; never in a mock
            test) and each topic's checkpoint answers per language (the server marks a checkpoint again before it
            gives the badge and points: app/seek/basics.py).

Run it after a content change (backend/tests/test_mock_bank.py fails while the copy is out of date):

  python3 scripts/mock/build_bank.py            # write
  python3 scripts/mock/build_bank.py --check    # exit 1 if the copy is out of date
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "frontend" / "src" / "content"
OUT = ROOT / "backend" / "app" / "seek" / "mock" / "bank.json"
KEEP = ("id", "topic", "level", "text", "options", "answer", "passage", "data", "code")
LEVEL_ORDER = {"easy": 0, "medium": 1, "hard": 2}


def _num(qid: str) -> int:
    tail = qid.rsplit("-", 1)[-1]
    return int(tail[1:]) if tail[1:].isdigit() else 0


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def build(content: Path = CONTENT) -> str:
    apt = _load(content / "aptitude" / "topics.json")
    topics = [{"id": t["id"], "group": t["group"], "live": bool(t.get("live"))} for t in apt["topics"]]
    questions = []
    for t in topics:
        f = content / "aptitude" / "questions" / f"{t['id']}.json"
        if not f.exists():
            continue
        rows = sorted(_load(f), key=lambda q: (LEVEL_ORDER.get(q["level"], 9), _num(q["id"])))
        questions += [{k: q[k] for k in KEEP if k in q} for q in rows]
    passages = {}
    for f in sorted((content / "aptitude" / "passages").glob("*.json")):
        for pid, p in sorted(_load(f).items()):
            passages[pid] = {"title": p.get("title", ""), "text": p.get("text", "")}
    cod = _load(content / "coding" / "topics.json")
    problems = []
    for t in cod["topics"]:
        f = content / "coding" / "problems" / f"{t['id']}.json"
        if not f.exists():
            continue
        rows = sorted(_load(f), key=lambda p: (LEVEL_ORDER.get(p["level"], 9), _num(p["id"])))
        problems += [{"id": p["id"], "topic": t["id"], "level": p["level"]} for p in rows]
    sqt = _load(content / "sql" / "topics.json")
    sql = []
    for t in sqt["topics"]:
        f = content / "sql" / "problems" / f"{t['id']}.json"
        if not f.exists():
            continue
        rows = sorted(_load(f), key=lambda p: (LEVEL_ORDER.get(p["level"], 9), _num(p["id"])))
        sql += [{"id": p["id"], "topic": t["id"], "level": p["level"]} for p in rows]
    bas = _load(content / "basics" / "topics.json") if (content / "basics" / "topics.json").exists() else {"topics": []}
    basics, checkpoints = [], {}
    for t in bas["topics"]:
        f = content / "basics" / "topics" / f"{t['id']}.json"
        if not f.exists():
            continue
        d = _load(f)
        basics += [{"id": p["id"], "topic": t["id"], "level": p["level"]} for p in d["problems"]]
        cps = dict(d.get("checkpoint", {}))
        lf = content / "basics" / "langs" / f"{t['id']}.json"  # C, C++, Java and JavaScript (scripts/basics/build.py)
        if lf.exists():
            cps.update(_load(lf).get("checkpoint", {}))
        checkpoints[t["id"]] = {lang: [q["answer"] for q in qs] for lang, qs in sorted(cps.items())}
    lines = ["{"]
    lines.append(f'"groups":{dump([g["id"] for g in apt["groups"]])},')
    lines.append(f'"topics":{dump(topics)},')
    lines.append(f'"codingTopics":{dump([t["id"] for t in cod["topics"]])},')
    lines.append('"passages":{')
    lines.append(",\n".join(f"{dump(k)}:{dump(v)}" for k, v in passages.items()))
    lines.append("},")
    lines.append('"codingProblems":[')
    lines.append(",\n".join(dump(p) for p in problems))
    lines.append("],")
    lines.append(f'"sqlTopics":{dump([t["id"] for t in sqt["topics"]])},')
    lines.append('"sqlProblems":[')
    lines.append(",\n".join(dump(p) for p in sql))
    lines.append("],")
    lines.append(f'"basicsTopics":{dump([t["id"] for t in bas["topics"]])},')
    lines.append('"basicsProblems":[')
    lines.append(",\n".join(dump(p) for p in basics))
    lines.append("],")
    lines.append(f'"basicsCheckpoints":{dump(checkpoints)},')
    lines.append('"questions":[')
    lines.append(",\n".join(dump(q) for q in questions))
    lines.append("]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    text = build()
    json.loads(text)  # always valid JSON
    if "--check" in argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("bank.json is up to date" if same else "bank.json is out of date: run python3 scripts/mock/build_bank.py")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8")
    d = json.loads(text)
    n = {k: len(d[k]) for k in ("questions", "codingProblems", "sqlProblems")}
    counts = f"{n['questions']} questions, {n['codingProblems']} problems, {n['sqlProblems']} SQL problems"
    print(f"wrote {OUT.relative_to(ROOT)}: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
