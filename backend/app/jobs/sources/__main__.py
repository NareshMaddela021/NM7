"""The non-IT source pack, from the command line (the morning collector, or the job-sources workflow).

python -m app.jobs.sources report  [--json out.json] [--samples DIR] [--only key,key] [--candidates]
    robots.txt for each source, then its public list: India jobs today by role family and city. Sends nothing.
python -m app.jobs.sources collect --out jobs.csv [--details 40] [--only key,key]
    the India jobs of every source that is on, as a CSV post_to_nm7.py reads (--source jobs.csv). The sources
    switched off in Admin -> Settings -> Job collector are skipped (read from nm7.si with NM7_INGEST_KEY when it is
    set; nm7.si refuses their jobs anyway).
"""

import argparse
import csv
import json
import os
import pathlib
import sys
import urllib.request

from app.jobs.sources import CANDIDATES, SOURCES, Source
from app.jobs.sources.adapters import fetch
from app.jobs.sources.polite import UA, Polite
from app.jobs.sources.report import summarise

FIELDS = ["company", "title", "url", "location", "posted", "exp_min", "exp_max", "exp_text", "system", "source_key",
          "page_text"]  # fmt: skip


def switched_off() -> set[str]:
    key = os.environ.get("NM7_INGEST_KEY", "").strip()
    if not key:
        return set()
    api = os.environ.get("NM7_API", "https://nm7-api.onrender.com").rstrip("/")
    req = urllib.request.Request(f"{api}/api/jobs/collector/sources",
                                 headers={"Authorization": f"Bearer {key}", "User-Agent": UA})  # fmt: skip
    try:
        with urllib.request.urlopen(req, timeout=120) as r:  # noqa: S310
            return set(json.loads(r.read() or b"{}").get("off") or [])
    except (OSError, ValueError) as e:
        print(f"sources: couldn't read the on/off list ({type(e).__name__}); nm7.si still refuses switched-off ones")
        return set()


def trim(data, n: int = 3):
    """A sample small enough to keep in the repo: every list cut to its first n items."""
    if isinstance(data, list):
        return [trim(x, n) for x in data[:n]]
    if isinstance(data, dict):
        return {k: trim(v, n) for k, v in data.items()}
    return data


def pick(only: str | None, candidates: bool) -> list[Source]:
    pool = [*SOURCES, *(CANDIDATES if candidates else [])]
    keys = {k.strip() for k in (only or "").split(",") if k.strip()}
    return [s for s in pool if not keys or s.key in keys]


def run_one(s: Source, http: Polite, details: int) -> tuple[list[dict], dict]:
    check = http.robots_check(s.list_url)
    out = {"key": s.key, "employer": s.employer, "sector": s.sector, "kind": s.kind, "board": s.board,
           "robots": check.as_dict(), "robotsAllowsList": http.allowed(s.list_url)}  # fmt: skip
    if not out["robotsAllowsList"]:
        out["error"] = "robots.txt does not allow the list"
        return [], out
    rows, info = fetch(s.kind, s.board, s.employer, http, details=details)
    for r in rows:
        r["source_key"] = s.key
    out.update(info)
    out.update(summarise(rows))
    return rows, out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.jobs.sources")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report")
    r.add_argument("--json")
    r.add_argument("--samples")
    r.add_argument("--raw", help="save each source's first answers, trimmed to 3 items a list (test samples)")
    r.add_argument("--only")
    r.add_argument("--candidates", action="store_true")
    r.add_argument("--details", type=int, default=2)
    c = sub.add_parser("collect")
    c.add_argument("--out", required=True)
    c.add_argument("--only")
    c.add_argument("--details", type=int, default=40)
    a = ap.parse_args(argv)
    http = Polite(keep=bool(getattr(a, "raw", None)))
    results, all_rows = [], []
    off = switched_off() if a.cmd == "collect" else set()
    for s in pick(a.only, getattr(a, "candidates", False)):
        if s.key in off:
            results.append({"key": s.key, "skipped": "switched off in Admin"})
            continue
        http.kept.clear()
        rows, out = run_one(s, http, a.details)
        if getattr(a, "raw", None) and http.kept:
            d = pathlib.Path(a.raw)
            d.mkdir(parents=True, exist_ok=True)
            raw = [{"url": u, "json": trim(j)} for u, j in http.kept[:4]]
            (d / f"{s.key}.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
        results.append(out)
        all_rows += rows
        print(f"{s.key}: robots {out['robots']['status']} {out['robots']['note']}; India {out.get('india', 0)} "
              f"(non-IT {out.get('nonIt', 0)}, IT {out.get('it', 0)}, other {out.get('other', 0)})"
              f"{' - ' + out['error'] if out.get('error') else ''}")  # fmt: skip
        if out.get("india"):
            print(f"  families {json.dumps(out['families'])}\n  cities {json.dumps(out['cities'])}")
            if a.cmd == "report":
                from app.jobs.sources.report import family_of

                print("  titles " + json.dumps(sorted({f"{family_of(r['title'])}: {r['title']}" for r in rows})[:400]))
        if a.cmd == "report" and a.samples and rows:
            d = pathlib.Path(a.samples)
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{s.key}.json").write_text(json.dumps(rows[:3], indent=1, ensure_ascii=False), encoding="utf-8")
    if a.cmd == "report":
        text = json.dumps({"sources": results, "requests": http.requests}, indent=1, ensure_ascii=False)
        if a.json:
            pathlib.Path(a.json).write_text(text, encoding="utf-8")
        else:
            print(text)
    else:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(all_rows)
        print(f"sources: {len(all_rows)} India jobs written to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
