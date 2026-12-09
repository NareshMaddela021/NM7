"""nm7 practice API: a small pretend web API for the course "How the web works and APIs" (frontend content/courses/web).

Pure functions, no database: `handle(state, method, url, headers, body)` answers one HTTP request against one student's
sandbox (a plain dict of fake jobs, students and applications) and returns the response and the new sandbox. The router
(router.py) loads the signed-in student's own sandbox, calls this and saves it back. Nothing here ever reads or writes a
real nm7 collection: every job, student and application below is made up.

The lessons show the address as https://practice.nm7.si/api/... . No such domain is needed: the request tester sends the
request to the nm7 API (POST /api/practice-api/send) and this module reads the host name only to check it is
practice.nm7.si (DISPLAY_HOST), then answers the path. The same request may also be written as practice.nm7.si/api/...
or just /api/... .

What it can do (only GET, POST, PUT and DELETE; anything else is 405):
  GET    /api                          the list of resources
  GET    /api/{jobs|students|applications}        all of them; filters: any field (?city=Pune), q (search in the
                                       title or name), skill, sort (field or -field), limit (1 to 50) and page;
                                       the X-Total-Count header says how many matched
  GET    /api/v2/jobs (any resource)   the same list wrapped as {data, page, limit, total} (the versions lesson);
                                       /api/v1/... is the same as /api/...
  GET    /api/{resource}/{id}          one item, or 404
  POST   /api/{resource}               create (JSON body, Content-Type: application/json): 201 with a Location header
  PUT    /api/{resource}/{id}          replace the whole item: 200, or 404
  DELETE /api/{resource}/{id}          204 with no body, or 404
  GET    /api/students/{id}/applications       one student's applications
  POST   /api/login {email, password}  200 {token} for a practice student (password "practice-pass"), else 401
  GET    /api/me                       needs "Authorization: Bearer <token>": 200 the student, else 401
  GET    /api/broken                   always 500 (to see a server fault next to a 404)
Every GET answer has an ETag; sending it back in If-None-Match gives 304 Not Modified with no body (the caching lesson).
Limits: a body of at most BODY_LIMIT bytes (413), at most ITEM_CAP items of a kind in a sandbox (409, press Reset).
"""

import hashlib
import json
from copy import deepcopy
from typing import Any
from urllib.parse import parse_qsl, urlsplit

DISPLAY_HOST = "practice.nm7.si"
BODY_LIMIT = 4096  # bytes of request body
URL_LIMIT = 500
ITEM_CAP = 50  # items of one kind in a sandbox
HEADER_LIMIT = 20  # request headers
PASSWORD = "practice-pass"  # the practice students' pretend password (shown in the lessons; not a real account)
METHODS = ("GET", "POST", "PUT", "DELETE")
REASONS = {
    200: "OK", 201: "Created", 204: "No Content", 304: "Not Modified", 400: "Bad Request", 401: "Unauthorized",
    404: "Not Found", 405: "Method Not Allowed", 409: "Conflict", 413: "Payload Too Large",
    415: "Unsupported Media Type", 422: "Unprocessable Entity", 500: "Internal Server Error",
}  # fmt: skip

# The fake data every sandbox starts with (and goes back to on Reset). Names, companies, colleges and emails are made up
# (example.test is a reserved test domain).
SEED: dict[str, list[dict[str, Any]]] = {
    "jobs": [
        {"id": 1, "title": "Data analyst", "company": "Brightleaf Analytics", "city": "Hyderabad", "type": "full-time",
         "salaryLpa": 6, "skills": ["SQL", "Excel"]},
        {"id": 2, "title": "Frontend developer", "company": "Pixelnest Labs", "city": "Bengaluru", "type": "full-time",
         "salaryLpa": 8, "skills": ["JavaScript", "React"]},
        {"id": 3, "title": "Backend developer", "company": "Cloudkettle", "city": "Pune", "type": "full-time",
         "salaryLpa": 9, "skills": ["Python", "SQL"]},
        {"id": 4, "title": "QA intern", "company": "Testwise", "city": "Chennai", "type": "internship",
         "salaryLpa": 3, "skills": ["Testing"]},
        {"id": 5, "title": "Support engineer", "company": "Helpdeskly", "city": "Hyderabad", "type": "full-time",
         "salaryLpa": 5, "skills": ["Networking", "Linux"]},
        {"id": 6, "title": "Data science intern", "company": "Numera", "city": "Remote", "type": "internship",
         "salaryLpa": 4, "skills": ["Python", "Statistics"]},
    ],
    "students": [
        {"id": 1, "name": "Asha Rao", "email": "asha@example.test", "college": "Lakeview Engineering College",
         "year": 3, "skills": ["SQL", "Python"]},
        {"id": 2, "name": "Ravi Kumar", "email": "ravi@example.test", "college": "Hillside Institute of Technology",
         "year": 4, "skills": ["JavaScript", "React"]},
        {"id": 3, "name": "Meena Iyer", "email": "meena@example.test", "college": "Lakeview Engineering College",
         "year": 2, "skills": ["Excel"]},
        {"id": 4, "name": "Imran Shaikh", "email": "imran@example.test", "college": "Riverbend College",
         "year": 4, "skills": ["Python", "Linux"]},
    ],
    "applications": [
        {"id": 1, "studentId": 1, "jobId": 1, "status": "shortlisted", "appliedOn": "2026-11-02"},
        {"id": 2, "studentId": 1, "jobId": 3, "status": "applied", "appliedOn": "2026-11-05"},
        {"id": 3, "studentId": 2, "jobId": 2, "status": "applied", "appliedOn": "2026-11-06"},
        {"id": 4, "studentId": 4, "jobId": 5, "status": "rejected", "appliedOn": "2026-11-08"},
        {"id": 5, "studentId": 3, "jobId": 1, "status": "applied", "appliedOn": "2026-11-09"},
    ],
}  # fmt: skip

STATUSES = ("applied", "shortlisted", "rejected", "hired")
# per resource: field -> (type, required); type "str" | "int" | "num" | "list" (of text) | "status"
FIELDS: dict[str, dict[str, tuple[str, bool]]] = {
    "jobs": {"title": ("str", True), "company": ("str", True), "city": ("str", True), "type": ("str", False),
             "salaryLpa": ("num", False), "skills": ("list", False)},
    "students": {"name": ("str", True), "email": ("str", True), "college": ("str", False), "year": ("int", False),
                 "skills": ("list", False)},
    "applications": {"studentId": ("int", True), "jobId": ("int", True), "status": ("status", False),
                     "appliedOn": ("str", False)},
}  # fmt: skip
DEFAULTS: dict[str, dict[str, Any]] = {
    "jobs": {"type": "full-time", "skills": []},
    "students": {"skills": []},
    "applications": {"status": "applied", "appliedOn": "2026-12-01"},
}
SINGULAR = {"jobs": "Job", "students": "Student", "applications": "Application"}
SEARCH = {"jobs": "title", "students": "name", "applications": "status"}


def seed() -> dict[str, Any]:
    """A fresh sandbox: the fake data and the next id of each kind."""
    data = deepcopy(SEED)
    return {**data, "next": {k: max(x["id"] for x in v) + 1 for k, v in data.items()}}


def _lower(headers: dict[str, str] | None) -> dict[str, str]:
    return {str(k).strip().lower(): str(v).strip() for k, v in (headers or {}).items() if str(k).strip()}


def _etag(text: str) -> str:
    return f'W/"{hashlib.sha256(text.encode()).hexdigest()[:16]}"'


class Resp:
    def __init__(self, status: int, body: Any = None, headers: dict[str, str] | None = None):
        self.status, self.body, self.headers = status, body, dict(headers or {})


def _err(status: int, message: str, **extra: Any) -> Resp:
    return Resp(status, {"error": message, **extra})


def parse_url(url: str) -> dict[str, Any] | None:
    """{secure, host, path, query: [(k, v)]} for a practice API address, or None when it isn't one (another host, too
    long, not a URL). Accepts https://practice.nm7.si/api/..., practice.nm7.si/api/... and /api/... ."""
    text = str(url or "").strip()
    if not text or len(text) > URL_LIMIT or any(c.isspace() for c in text):
        return None
    secure = True
    low = text.lower()
    if low.startswith("https://"):
        rest = text[8:]
    elif low.startswith("http://"):
        rest, secure = text[7:], False
    elif text.startswith("/"):
        rest = DISPLAY_HOST + text
    elif "://" in text:
        return None
    else:
        rest = text
    parts = urlsplit("//" + rest)
    if (parts.hostname or "").lower() != DISPLAY_HOST or parts.port not in (None, 443, 80):
        return None
    path = parts.path or "/"
    return {
        "secure": secure,
        "host": DISPLAY_HOST,
        "path": path,
        "query": parse_qsl(parts.query, keep_blank_values=True),
    }


def _check_fields(kind: str, data: Any) -> tuple[dict[str, Any] | None, Resp | None]:
    if not isinstance(data, dict):
        return None, _err(422, 'The body must be a JSON object, like {"title": "..."}.')
    out: dict[str, Any] = {}
    for name, (typ, required) in FIELDS[kind].items():
        if name not in data or data[name] is None or data[name] == "":
            if required:
                return None, _err(422, f"The field {name} is missing.", field=name)
            continue
        v = data[name]
        ok = {
            "str": isinstance(v, str) and 0 < len(v) <= 120,
            "int": isinstance(v, int) and not isinstance(v, bool),
            "num": isinstance(v, (int, float)) and not isinstance(v, bool),
            "list": isinstance(v, list) and len(v) <= 20 and all(isinstance(x, str) and len(x) <= 40 for x in v),
            "status": v in STATUSES,
        }[typ]
        if not ok:
            want = {"str": "text", "int": "a whole number", "num": "a number", "list": "a list of text",
                    "status": "one of " + ", ".join(STATUSES)}[typ]  # fmt: skip
            return None, _err(422, f"The field {name} must be {want}.", field=name)
        out[name] = v
    return out, None


def _find(state: dict[str, Any], kind: str, item_id: int) -> dict[str, Any] | None:
    return next((x for x in state[kind] if x["id"] == item_id), None)


def _matches(item: dict[str, Any], key: str, value: str) -> bool:
    have = item.get(key)
    if isinstance(have, list):
        return any(str(x).lower() == value.lower() for x in have)
    return str(have).lower() == value.lower()


def _list(state: dict[str, Any], kind: str, query: list[tuple[str, str]], v2: bool) -> Resp:
    items = list(state[kind])
    q = dict(query)
    for key, value in query:
        if key in ("limit", "page", "sort"):
            continue
        if key == "q":
            items = [x for x in items if value.lower() in str(x.get(SEARCH[kind], "")).lower()]
        elif key == "skill":
            items = [x for x in items if _matches(x, "skills", value)]
        elif key == "id" or key in FIELDS[kind]:
            items = [x for x in items if _matches(x, key, value)]
        else:
            return _err(400, f"Unknown filter: {key}. You can filter by {', '.join(['q', *FIELDS[kind]])}.")
    if "sort" in q:
        field = q["sort"].lstrip("-")
        if field != "id" and field not in FIELDS[kind]:
            return _err(400, f"You can't sort by {field}.")
        items.sort(key=lambda x: (x.get(field) is None, str(x.get(field)).lower() if isinstance(x.get(field), str)
                                  else x.get(field) if not isinstance(x.get(field), list) else len(x.get(field))),
                   reverse=q["sort"].startswith("-"))  # fmt: skip
    total = len(items)
    limit, page = ITEM_CAP, 1
    try:
        if "limit" in q:
            limit = int(q["limit"])
        if "page" in q:
            page = int(q["page"])
    except ValueError:
        return _err(400, "limit and page must be whole numbers.")
    if not 1 <= limit <= ITEM_CAP or page < 1:
        return _err(400, f"limit must be from 1 to {ITEM_CAP} and page 1 or more.")
    shown = items[(page - 1) * limit : page * limit]
    headers = {"X-Total-Count": str(total)}
    if v2:
        return Resp(200, {"data": shown, "page": page, "limit": limit, "total": total}, headers)
    return Resp(200, shown, headers)


def _json_body(headers: dict[str, str], body: str) -> tuple[Any, Resp | None]:
    if not body.strip():
        return None, _err(400, "This request needs a JSON body.")
    ctype = headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype != "application/json":
        return None, _err(415, "Send the body as JSON with the header Content-Type: application/json.")
    try:
        return json.loads(body), None
    except ValueError:
        return None, _err(400, "The body is not valid JSON. Check the quotes, commas and brackets.")


def _route(state: dict[str, Any], method: str, path: str, query: list[tuple[str, str]], headers: dict[str, str],
           body: str) -> tuple[Resp, bool]:  # fmt: skip
    """(response, changed) for a request already known to be under /api."""
    parts = [p for p in path.split("/") if p]
    v2 = False
    if len(parts) >= 2 and parts[1] in ("v1", "v2"):
        v2 = parts[1] == "v2"
        parts = [parts[0], *parts[2:]]
    rest = parts[1:]
    if not rest:
        if method != "GET":
            return Resp(405, {"error": "Use GET here."}, {"Allow": "GET"}), False
        return Resp(200, {"resources": ["/api/jobs", "/api/students", "/api/applications"]}), False
    head = rest[0]
    if head == "broken" and len(rest) == 1:
        return _err(
            500, "Something broke on the server. This is not your fault: a 5xx code means a server fault."
        ), False
    if head == "login" and len(rest) == 1:
        if method != "POST":
            return Resp(405, {"error": "Use POST to log in."}, {"Allow": "POST"}), False
        data, bad = _json_body(headers, body)
        if bad:
            return bad, False
        email = str((data or {}).get("email", "")).lower() if isinstance(data, dict) else ""
        who = next((s for s in state["students"] if s["email"].lower() == email), None)
        if not who or not isinstance(data, dict) or data.get("password") != PASSWORD:
            return _err(401, "Wrong email or password."), False
        return Resp(200, {"token": f"practice-token-{who['id']}", "student": who["id"]}), False
    if head == "me" and len(rest) == 1:
        if method != "GET":
            return Resp(405, {"error": "Use GET here."}, {"Allow": "GET"}), False
        auth = headers.get("authorization", "")
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        sid = token.removeprefix("practice-token-") if token.startswith("practice-token-") else ""
        who = _find(state, "students", int(sid)) if sid.isdigit() else None
        if not who:
            msg = "Send your token: Authorization: Bearer <token>." if not auth else "That token is not valid."
            return Resp(401, {"error": msg}, {"WWW-Authenticate": "Bearer"}), False
        return Resp(200, who), False
    if head not in FIELDS:
        return _err(404, f"No such endpoint: {path}. Try /api/jobs, /api/students or /api/applications."), False
    kind, name = head, SINGULAR[head]
    if len(rest) == 1:
        if method == "GET":
            return _list(state, kind, query, v2), False
        if method == "POST":
            data, bad = _json_body(headers, body)
            if bad:
                return bad, False
            fields, bad = _check_fields(kind, data)
            if bad:
                return bad, False
            assert fields is not None
            if kind == "applications":
                if not _find(state, "students", fields["studentId"]):
                    return _err(422, f"Student {fields['studentId']} does not exist.", field="studentId"), False
                if not _find(state, "jobs", fields["jobId"]):
                    return _err(422, f"Job {fields['jobId']} does not exist.", field="jobId"), False
            if len(state[kind]) >= ITEM_CAP:
                return _err(409, f"Your sandbox holds at most {ITEM_CAP} {kind}. Press Reset to start again."), False
            new_id = state["next"][kind]
            item = {"id": new_id, **DEFAULTS[kind], **fields}
            state[kind].append(item)
            state["next"][kind] = new_id + 1
            return Resp(201, item, {"Location": f"/api/{kind}/{new_id}"}), True
        allow = "GET, POST"
        return Resp(405, {"error": f"{method} is not allowed on /api/{kind}. Add an id: /api/{kind}/1."},
                    {"Allow": allow}), False  # fmt: skip
    if not rest[1].isdigit():
        return _err(400, f"The id must be a number, like /api/{kind}/1."), False
    item_id = int(rest[1])
    item = _find(state, kind, item_id)
    if len(rest) == 3 and kind == "students" and rest[2] == "applications":
        if method != "GET":
            return Resp(405, {"error": "Use GET here."}, {"Allow": "GET"}), False
        if not item:
            return _err(404, f"{name} {item_id} not found."), False
        return Resp(200, [a for a in state["applications"] if a["studentId"] == item_id]), False
    if len(rest) != 2:
        return _err(404, f"No such endpoint: {path}."), False
    if method == "POST":
        return Resp(405, {"error": f"POST creates a new item: send it to /api/{kind} without an id."},
                    {"Allow": "GET, PUT, DELETE"}), False  # fmt: skip
    if not item:
        return _err(404, f"{name} {item_id} not found."), False
    if method == "GET":
        return Resp(200, item), False
    if method == "DELETE":
        state[kind] = [x for x in state[kind] if x["id"] != item_id]
        return Resp(204), True
    # PUT: replace the whole item (fields left out go back to their defaults)
    data, bad = _json_body(headers, body)
    if bad:
        return bad, False
    fields, bad = _check_fields(kind, data)
    if bad:
        return bad, False
    assert fields is not None
    new = {"id": item_id, **DEFAULTS[kind], **fields}
    state[kind] = [new if x["id"] == item_id else x for x in state[kind]]
    return Resp(200, new), True


def pretty(body: Any) -> str:
    return "" if body is None else json.dumps(body, indent=2, ensure_ascii=False)


def handle(state: dict[str, Any], method: str, url: str, headers: dict[str, str] | None = None,
           body: str = "") -> dict[str, Any]:  # fmt: skip
    """Answer one request. -> {ok, error?, request: {method, path, query, secure, headers, raw}, response: {status,
    reason, headers, body, json, raw}, state, changed}. ok is False (and there is no response) when the address is not
    the practice API: a real browser would not find the computer either."""
    method = str(method or "").upper().strip()
    target = parse_url(url)
    if not target:
        return {"ok": False, "error": "unknown_host", "state": state, "changed": False}
    hdrs = _lower(headers)
    body = body or ""
    query = target["query"]
    qs = "&".join(f"{k}={v}" for k, v in query)
    path = target["path"]
    line_path = path + (f"?{qs}" if qs else "")
    raw_headers = {"Host": DISPLAY_HOST, **{k: v for k, v in (headers or {}).items() if str(k).strip()}}
    req = {"method": method, "path": path, "query": dict(query), "secure": target["secure"], "headers": hdrs,
           "raw": f"{method} {line_path} HTTP/1.1\n" + "".join(f"{k}: {v}\n" for k, v in raw_headers.items())
           + (f"\n{body}" if body else "")}  # fmt: skip
    work = deepcopy(state)
    changed = False
    if len(headers or {}) > HEADER_LIMIT:
        resp = _err(400, f"At most {HEADER_LIMIT} headers.")
    elif len(body.encode("utf-8")) > BODY_LIMIT:
        resp = _err(413, f"The body is too large. The practice API takes at most {BODY_LIMIT} bytes.")
    elif method not in METHODS:
        resp = Resp(405, {"error": f"The practice API takes {', '.join(METHODS)}."}, {"Allow": ", ".join(METHODS)})
    elif not (path == "/api" or path.startswith("/api/")):
        resp = _err(404, f"No such endpoint: {path}. Every path here starts with /api.")
    else:
        resp, changed = _route(work, method, path.rstrip("/") or "/", query, hdrs, body)
    text = pretty(resp.body)
    out_headers: dict[str, str] = {"Server": "nm7-practice"}
    if method == "GET" and resp.status == 200:
        tag = _etag(text)
        out_headers["ETag"] = tag
        out_headers["Cache-Control"] = "no-cache"
        if hdrs.get("if-none-match") == tag:
            resp, text = Resp(304, None, resp.headers), ""
    if text:
        out_headers["Content-Type"] = "application/json; charset=utf-8"
        out_headers["Content-Length"] = str(len(text.encode("utf-8")))
    out_headers.update(resp.headers)
    reason = REASONS.get(resp.status, "")
    raw = f"HTTP/1.1 {resp.status} {reason}\n" + "".join(f"{k}: {v}\n" for k, v in out_headers.items())
    raw += f"\n{text}" if text else ""
    response = {"status": resp.status, "reason": reason, "headers": out_headers, "body": text,
                "json": resp.body if text else None, "raw": raw}  # fmt: skip
    return {"ok": True, "request": req, "response": response, "state": work if changed else state, "changed": changed}
