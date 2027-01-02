import json, time, uuid, datetime, logging
from fastapi import Request
from app import app, box, Flat
log = open("predictions.jsonl", "a")
@app.middleware("http")
async def watch(req: Request, call_next):
    t = time.perf_counter(); rid = uuid.uuid4().hex[:8]
    r = await call_next(req)
    ms = round((time.perf_counter() - t) * 1000, 1)
    log.write(json.dumps({"time": datetime.datetime.now().isoformat(timespec="seconds"), "id": rid, "path": req.url.path, "code": r.status_code, "ms": ms}) + "\n"); log.flush()
    r.headers["x-request-id"] = rid
    return r
