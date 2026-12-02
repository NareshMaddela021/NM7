"""Code Playground step B: Nm7's own code runner for C, C++, Java, Go and Node.

The programs never run on this API server. They go, signed, to Nm7's runner server (runner/ at the repo root: Piston
behind a small authenticating proxy, on a machine of its own; docs/playground/runner-setup.md).

  signing.py   signs each request (HMAC, timestamp, one-time nonce; the proxy checks them)
  client.py    talks to the runner and turns its answer into one plain result
  queue.py     a bounded in-process queue (a few programs at once, a few more waiting, then "busy")
  service.py   the switch (Admin, default OFF), "not set up yet", per-person rate limits, run records, Admin numbers
  router.py    POST /api/runner/run, GET /api/runner/status, /api/admin/runner
"""
