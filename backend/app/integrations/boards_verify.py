# ruff: noqa: E501
"""PR CJ: check a list of candidate company boards, politely, and write what each one answered (run by hand in GitHub
Actions: .github/workflows/career-boards-verify.yml; never by the site, never in tests with the network).

python -m app.integrations.boards_verify check --candidates FILE --out result.json
    For every candidate: robots.txt of its host (once per host; what it said for the list's path is recorded with the
    date), then the company's public JSON job list, read by the same readers the site uses (boards.PARSERS) and the
    same India check (boards.in_india). Each answer is one of:
      verified   the list answers with JSON and has India jobs
      no_india   the list answers but has no job in India today
      robots     robots.txt disallows the list for our User-Agent (or robots.txt itself is forbidden / unreadable)
      sign_in    the list answers 401 / 403 (a sign-in is needed, or the site refused us)
      captcha    the answer is a web page (a CAPTCHA or a sign-in page), not JSON
      not_found  404 / 410 / 422 or an empty / wrong payload: no public board under this name
      error      timeout, 5xx or anything else
    3 s between two requests to one host, a clear User-Agent with no personal data, a host that answers 403 / 429 is
    left alone for the rest of the run, and a company whose first address verified is not tried at its other
    addresses. Hosts are read side by side (each host on its own, in order).

python -m app.integrations.boards_verify build --candidates FILE --result result.json --out boards_companies.json
    The company list the site reads: only verified candidates (the first verified address per company), seeded
    "approved" (the owner approved the whole list), with sector, robots note and the dates.

Candidates file: one per line, "system | token | name | sector" (Workday: "workday | tenant | name | sector | host |
site"); "#" starts a comment. The same name on several lines = other addresses to try for that company.
"""

import argparse
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any

from app.integrations import boards as B

DELAY = 3.0
WD_DELAY = 6.0  # Workday tenants are one company's servers: slower than one host, and
WD_PAUSE = 180.0  # after a 429 there, a long pause before the next tenant (that tenant is left alone in this run)
TIMEOUT = 30
WORKERS = 12
SECTORS = ("it", "finance", "consulting", "product", "manufacturing", "retail", "healthcare", "logistics")


def today() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def read_candidates(text: str) -> list[dict[str, Any]]:
    out = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 4:
            continue
        system, token, name, sector = parts[:4]
        c: dict[str, Any] = {"system": system, "token": token, "name": name, "sector": sector}
        if system == "workday":
            if len(parts) < 6:
                continue
            c["host"], c["site"] = parts[4], parts[5]
        c["id"] = f"{system}-{slug(token)}" + (f"-{slug(c['site'])}" if system == "workday" else "")
        if B.valid(c) and sector in SECTORS and c["id"] not in {x["id"] for x in out}:
            out.append(c)
    return out


def careers_url(c: dict[str, Any]) -> str:
    t = c["token"]
    match c["system"]:
        case "greenhouse":
            return f"https://job-boards.greenhouse.io/{t}"
        case "lever":
            return f"https://jobs.lever.co/{t}"
        case "ashby":
            return f"https://jobs.ashbyhq.com/{t}"
        case "smartrecruiters":
            return f"https://careers.smartrecruiters.com/{t}"
        case _:
            return B.workday_page(c)


# (status, body, content type); raises urllib.error.HTTPError / OSError like urlopen
def _open(req: urllib.request.Request, timeout: float) -> tuple[int, bytes, str]:
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310  (https, the five systems' hosts only)
        return r.status, r.read(B.MAX_BYTES + 1), r.headers.get("Content-Type", "")


class Host:
    """One host's requests, in order: robots.txt once, DELAY between two requests, 403 / 429 stops the host."""

    def __init__(self, host: str, opener=_open, sleep=time.sleep, clock=time.monotonic, gate: dict | None = None,
                 delay: float = DELAY):  # fmt: skip
        self.host, self.opener, self.sleep, self.clock, self.delay = host, opener, sleep, clock, delay
        self.gate = (
            gate if gate is not None else {"last": -1e9}
        )  # Workday tenants share one gate (one company's servers)
        self.refused = False
        self.rp: urllib.robotparser.RobotFileParser | None = None
        self.robots: dict[str, Any] | None = None
        self.requests = 0

    def _req(self, url: str, body: Any = None) -> tuple[int | None, bytes, str, str]:
        wait = self.delay - (self.clock() - self.gate["last"])
        if wait > 0:
            self.sleep(wait)
        self.gate["last"] = self.clock()
        self.requests += 1
        headers = {"User-Agent": B.UA, "Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
        try:
            code, raw, ctype = self.opener(req, TIMEOUT)
            return code, raw, ctype, ""
        except urllib.error.HTTPError as e:
            return e.code, b"", "", ""
        except TimeoutError:
            return None, b"", "", "timeout"
        except (OSError, ValueError) as e:
            return None, b"", "", type(e).__name__

    def robots_check(self) -> dict[str, Any]:
        if self.robots is None:
            code, raw, _ctype, err = self._req(f"https://{self.host}/robots.txt")
            rp = urllib.robotparser.RobotFileParser()
            if code == 200:
                rp.parse(raw.decode("utf-8", "replace").splitlines()[:5000])
                note = "robots.txt 200, rules read"
            elif code in (401, 403):
                rp, note = None, f"robots.txt {code}: site off limits"
            elif code is not None and 400 <= code < 500:
                rp.parse([])
                note = f"robots.txt {code}: no rules (everything allowed)"
            else:
                rp, note = None, f"robots.txt unreachable ({err or code})"
            self.rp = rp
            self.robots = {"status": code, "note": note, "checkedAt": today()}
        return self.robots

    def check(self, c: dict[str, Any]) -> dict[str, Any]:
        robots = self.robots_check()
        method, url, body = B.list_request(c)
        url = url.replace("?content=true", "")  # Greenhouse: the list without the long descriptions is enough here
        path = re.sub(r"^https://[^/]+", "", url)
        allowed = bool(self.rp) and self.rp.can_fetch(B.UA, url)
        note = f"{robots['checkedAt']}: {robots['note']}; {path.split('?')[0]} {'allowed' if allowed else 'disallowed'} for {B.UA.split('/')[0]}"
        out: dict[str, Any] = {"id": c["id"], "robots": note, "robotsStatus": robots["status"], "checkedAt": today()}
        if not allowed:
            return {**out, "result": "robots"}
        if self.refused:
            return {**out, "result": "sign_in", "detail": "host refused earlier in this run"}
        code, raw, ctype, err = self._req(url, body)
        out["status"] = code
        if code in (403, 429):
            self.refused = True  # the site said no / slow down: left alone for the rest of the run
            if code == 429 and c["system"] == "workday":
                self.sleep(WD_PAUSE)  # and the other Workday tenants wait too
        if code in (401, 403):
            return {**out, "result": "sign_in"}
        if code == 429:
            return {**out, "result": "error", "detail": "429"}
        if code in (404, 410, 422):
            return {**out, "result": "not_found"}
        if code != 200:
            return {**out, "result": "error", "detail": err or f"http_{code}"}
        if "html" in ctype.lower() or raw[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
            return {
                **out,
                "result": "captcha" if b"captcha" in raw.lower() else "not_found",
                "detail": "web page, not JSON",
            }
        try:
            data = json.loads(raw or b"null")
        except ValueError:
            return {**out, "result": "error", "detail": "bad_json"}
        ok_shape = {"greenhouse": lambda d: isinstance(d, dict) and isinstance(d.get("jobs"), list),
                    "lever": lambda d: isinstance(d, list),
                    "ashby": lambda d: isinstance(d, dict) and isinstance(d.get("jobs"), list),
                    "smartrecruiters": lambda d: isinstance(d, dict) and isinstance(d.get("content"), list),
                    "workday": lambda d: isinstance(d, dict) and isinstance(d.get("jobPostings"), list)}[c["system"]]  # fmt: skip
        if not ok_shape(data):
            return {**out, "result": "not_found", "detail": "not a job list"}
        jobs = B.PARSERS[c["system"]](c, data)
        if c["system"] == "workday":
            n = india_by_filter(data)
            if n is not None:  # the list's own India filter says how many (the reader uses the same filter)
                total = int(data.get("total") or len(jobs))
                out.update({"jobs": total, "india": n, "places": ["India (the list's own filter)"]})
                return {**out, "result": "verified" if n else "no_india"}
        india = [j for j in jobs if B.in_india(j["location"])]
        maybe = [j for j in jobs if j.get("_maybe")]
        if not india and maybe and maybe[0].get("_detail"):  # Workday "2 Locations": the first one's page says where
            code2, raw2, _c, _e = self._req(maybe[0]["_detail"])
            if code2 == 200:
                try:
                    B.DETAILS_OF[c["system"]](maybe[0], json.loads(raw2))
                except ValueError:
                    pass
                india = [maybe[0]] if B.in_india(maybe[0]["location"]) else []
        total = (
            int(data.get("total") or len(jobs)) if isinstance(data, dict) and c["system"] == "workday" else len(jobs)
        )
        out.update({"jobs": total, "india": len(india), "places": sorted({j["location"] for j in india})[:3]})
        return {**out, "result": "verified" if india else "no_india"}


def india_by_filter(data: dict[str, Any]) -> int | None:
    """Jobs under a Workday list's India filter (country = India, else the location values naming India)."""
    from app.jobs.sources.adapters import _facets

    n = B.workday_india_count(data)
    if n is not None:
        return n
    fac = B.workday_india_facet(data)
    if not fac:
        return None
    (param, ids), *_ = fac.items()
    return sum(int(v.get("count") or 0) for p, v in _facets(data) if p == param and v.get("id") in ids)


def group_of(host: str) -> str:
    """Hosts read one after the other: every Workday tenant is on Workday's own servers, so they are one group."""
    return "workday" if re.search(r"\.myworkday(jobs|site)\.com$", host) else host


def check_all(cands: list[dict[str, Any]], opener=_open, sleep=time.sleep, workers: int = WORKERS) -> dict[str, Any]:
    by_host: dict[str, list[dict[str, Any]]] = {}
    for c in cands:
        by_host.setdefault(group_of(B.host_of(B.list_request(c)[1])), []).append(c)
    done: set[str] = set()  # company names already verified at one address
    lock = threading.Lock()
    results: dict[str, dict[str, Any]] = {}
    hosts: dict[str, Host] = {}

    def run_host(group: str) -> None:
        gate = {"last": -1e9}
        for c in by_host[group]:
            host = B.host_of(B.list_request(c)[1])
            if host not in hosts:
                hosts[host] = Host(host, opener, sleep, gate=gate, delay=WD_DELAY if group == "workday" else DELAY)
            h = hosts[host]
            with lock:
                if c["name"] in done:
                    results[c["id"]] = {"id": c["id"], "result": "skipped", "detail": "another address verified"}
                    continue
            try:
                r = h.check(c)
            except Exception as e:  # noqa: BLE001  (one odd answer never stops the run)
                r = {"id": c["id"], "result": "error", "detail": type(e).__name__}
            with lock:
                results[c["id"]] = r
                if r["result"] == "verified":
                    done.add(c["name"])
            print(
                f"{c['id']}: {r['result']} {r.get('india', '')} {r.get('status', '')} {r.get('detail', '')}", flush=True
            )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(run_host, sorted(by_host, key=lambda h: -len(by_host[h]))))
    return {"checkedAt": today(), "ua": B.UA, "requests": sum(h.requests for h in hosts.values()),
            "robots": {k: h.robots for k, h in hosts.items()}, "results": [results[c["id"]] for c in cands if c["id"] in results]}  # fmt: skip


def build(cands: list[dict[str, Any]], result: dict[str, Any]) -> dict[str, Any]:
    """The verified list (first verified address per company) and a count of what was left out, by reason."""
    res = {r["id"]: r for r in result["results"]}
    keep: list[dict[str, Any]] = []
    names: dict[str, str] = {}  # company -> its best result
    order = ("verified", "no_india", "robots", "sign_in", "captcha", "not_found", "error", "skipped")
    for c in cands:
        r = res.get(c["id"]) or {"result": "error"}
        best = names.get(c["name"])
        if best is None or order.index(r["result"]) < order.index(best):
            names[c["name"]] = r["result"]
        if r["result"] != "verified" or any(k["name"] == c["name"] for k in keep):
            continue
        row = {"id": c["id"], "name": c["name"], "system": c["system"], "token": c["token"]}
        if c["system"] == "workday":
            row.update({"host": c["host"], "site": c["site"]})
        row.update({"sector": c["sector"], "careersUrl": careers_url(c), "status": "approved", "verified": True,
                    "verifiedAt": r["checkedAt"], "robots": r["robots"], "indiaJobsAtVerify": r.get("india", 0)})  # fmt: skip
        keep.append(row)
    # A Workday tenant that only answered 429 (Workday's rate limit while it was checked): on the list, but Off with
    # the reason, never Approved, until someone checks it again (owner's decision, 15 Dec)
    for c in cands:
        r = res.get(c["id"]) or {}
        if c["system"] != "workday" or r.get("result") != "error" or r.get("status") != 429:
            continue
        if names.get(c["name"]) == "verified" or any(k["name"] == c["name"] for k in keep):
            continue
        why = f"rate limited during verify, {r['checkedAt']}; re-check later"
        keep.append({"id": c["id"], "name": c["name"], "system": "workday", "token": c["token"], "host": c["host"],
                     "site": c["site"], "sector": c["sector"], "careersUrl": careers_url(c), "status": "off",
                     "offReason": why, "verified": False, "verifiedAt": "", "robots": r["robots"], "indiaJobsAtVerify": 0})  # fmt: skip
        names[c["name"]] = "rate_limited"
    skipped: dict[str, int] = {}
    for _name, why in names.items():
        if why not in ("verified", "rate_limited"):
            skipped[why] = skipped.get(why, 0) + 1
    off = sum(1 for k in keep if k["status"] == "off")
    by_system: dict[str, int] = {}
    for k in keep:
        by_system[k["system"]] = by_system.get(k["system"], 0) + 1
    note = (f"PR CJ: company career-site boards checked on {result['checkedAt']} (GitHub Actions, career-boards-verify "
            f"workflow): robots.txt read for each host, the public JSON list read, India jobs found. Only those are "
            f"here, Approved by the owner all at once; Workday tenants that only answered 429 are here Off, with the reason. "
            f"Any company can be switched on or off in Admin, Integrations.")  # fmt: skip
    return {"note": note, "checkedAt": result["checkedAt"], "candidates": len(names), "bySystem": by_system,
            "approved": len(keep) - off, "offRateLimited": off,
            "skippedCompanies": skipped, "companies": keep}  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.integrations.boards_verify")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("check")
    a1.add_argument("--candidates", required=True)
    a1.add_argument("--out", required=True)
    a1.add_argument("--only", default="", help="systems, comma separated")
    a1.add_argument("--ids", default="", help="a file of candidate ids to check (one a line), the others are left out")
    a2 = sub.add_parser("build")
    a2.add_argument("--candidates", required=True)
    a2.add_argument("--result", required=True, nargs="+")
    a2.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    with open(a.candidates, encoding="utf-8") as f:
        cands = read_candidates(f.read())
    if a.cmd == "check":
        only = {s for s in a.only.split(",") if s}
        cands = [c for c in cands if not only or c["system"] in only]
        if a.ids:
            with open(a.ids, encoding="utf-8") as f:
                ids = {x.split("#", 1)[0].strip() for x in f} - {""}
            cands = [c for c in cands if c["id"] in ids]
        got = check_all(cands)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(got, f, indent=1)
        counts: dict[str, int] = {}
        for r in got["results"]:
            counts[r["result"]] = counts.get(r["result"], 0) + 1
        print(json.dumps({"candidates": len(cands), "requests": got["requests"], **counts}))
        return 0
    merged: dict[str, Any] = {"results": [], "checkedAt": ""}
    for path in a.result:  # several runs: the later answer for an address wins
        with open(path, encoding="utf-8") as f:
            r = json.load(f)
        seen = {x["id"] for x in r["results"]}
        merged["results"] = [x for x in merged["results"] if x["id"] not in seen] + r["results"]
        merged["checkedAt"] = max(merged["checkedAt"], r["checkedAt"])
    out = build(cands, merged)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in out.items() if k != "companies"}, indent=1)[:-2])
        f.write(',\n "companies": [\n')
        f.write(",\n".join("  " + json.dumps(c, ensure_ascii=False) for c in out["companies"]))
        f.write("\n ]\n}\n")
    print(json.dumps({k: v for k, v in out.items() if k != "companies"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
