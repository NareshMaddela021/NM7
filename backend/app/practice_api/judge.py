"""nm7 practice API: is a request and its answer what a task asked for? Pure (no database).

A check (a lesson's tryIt.check, or a practice task's check in tasks/<level>.json) says what must be true, tested in
this order; the first one that fails is the reason given back (the page picks its hint from it):
  method          "GET" | "POST" | "PUT" | "DELETE"
  path            the exact path, like "/api/jobs/2" (a trailing / is ignored); or pathRe: a regular expression
  query           {name: value}: these query values (other ones may be there too); noQuery: true for none at all
  requestHeaders  {name: regex}: headers I sent (names in any case)
  status          the status code
  headers         {name: regex}: headers in the answer
  body            what the JSON answer holds: has {key: value} (an object with these values), keys [names],
                  length n (a list of n, or {data} of n), each {key: value} (every item), first {key: value},
                  none true (no body at all)
  after           {method, path, status, body?}: a second request run on the sandbox as it is afterwards, read only
                  (to see that a DELETE really deleted, a PUT really changed)
-> {"passed": bool, "failed": None | "method" | "path" | "query" | "requestHeaders" | "status" | "headers" | "body" |
    "after"}
"""

import re
from collections.abc import Callable
from typing import Any

ORDER = ("method", "path", "query", "requestHeaders", "status", "headers", "body", "after")


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().lower() == b.strip().lower()
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b, strict=True))
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    return a == b


def _has(obj: Any, want: dict[str, Any]) -> bool:
    return isinstance(obj, dict) and all(k in obj and _same(obj[k], v) for k, v in want.items())


def _items(body: Any) -> list[Any] | None:
    if isinstance(body, list):
        return body
    if isinstance(body, dict) and isinstance(body.get("data"), list):
        return body["data"]
    return None


def body_ok(want: dict[str, Any], body: Any) -> bool:
    if want.get("none"):
        return body is None
    if "has" in want and not _has(body, want["has"]):
        return False
    if "keys" in want and not (isinstance(body, dict) and all(k in body for k in want["keys"])):
        return False
    items = _items(body)
    if "length" in want and (items is None or len(items) != want["length"]):
        return False
    if "each" in want and (items is None or not all(_has(x, want["each"]) for x in items)):
        return False
    if "first" in want and (not items or not _has(items[0], want["first"])):
        return False
    return True


def _regex_map(want: dict[str, str], have: dict[str, str]) -> bool:
    low = {str(k).lower(): str(v) for k, v in (have or {}).items()}
    return all(k.lower() in low and re.search(v, low[k.lower()], re.I) for k, v in want.items())


def judge(check: dict[str, Any], request: dict[str, Any], response: dict[str, Any],
          again: Callable[[str, str], dict[str, Any]] | None = None) -> dict[str, Any]:  # fmt: skip
    """request: handle()'s request (method, path, query, headers); response: its response (status, headers, json).
    again(method, path): the response of a read-only request on the sandbox afterwards (for `after`)."""

    def fails(key: str) -> bool:
        want = check[key]
        if key == "method":
            return str(request.get("method", "")).upper() != str(want).upper()
        if key == "path":
            return (request.get("path") or "").rstrip("/") != str(want).rstrip("/")
        if key == "query":
            q = request.get("query") or {}
            return not all(k in q and _same(str(q[k]), str(v)) for k, v in want.items())
        if key == "requestHeaders":
            return not _regex_map(want, request.get("headers") or {})
        if key == "status":
            return response.get("status") != want
        if key == "headers":
            return not _regex_map(want, response.get("headers") or {})
        if key == "body":
            return not body_ok(want, response.get("json"))
        if key == "after":
            if again is None:
                return True
            r = again(want.get("method", "GET"), want["path"])
            return r.get("status") != want.get("status", 200) or (
                "body" in want and not body_ok(want["body"], r.get("json"))
            )
        return False

    path = (request.get("path") or "").rstrip("/") or "/"
    for key in ORDER:
        if key == "path" and "pathRe" in check and not re.fullmatch(check["pathRe"], path):
            return {"passed": False, "failed": "path"}
        if key == "query" and check.get("noQuery") and request.get("query"):
            return {"passed": False, "failed": "query"}
        if key in check and fails(key):
            return {"passed": False, "failed": key}
    return {"passed": True, "failed": None}
