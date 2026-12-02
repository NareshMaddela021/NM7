"""Checks a freshly set-up runner from inside the proxy container (signs with RUNNER_SECRET like nm7-api does):

  docker compose exec -T proxy python -I selftest.py

Each language prints "hello"; then the sandbox limits are tried: no network, a 10 s time limit, a 256 MB memory limit
and a fork bomb. Every line should say PASS. Nothing here is kept on the server.
"""

import json
import os
import sys
import urllib.error
import urllib.request

from signing import sign

URL = "http://127.0.0.1:" + os.environ.get("PORT", "8080")
SECRET = os.environ.get("RUNNER_SECRET", "")

HELLO = {
    "c": '#include <stdio.h>\nint main(void){puts("hello");return 0;}',
    "cpp": '#include <iostream>\nint main(){std::cout<<"hello"<<std::endl;}',
    "java": 'public class Main{public static void main(String[] a){System.out.println("hello");}}',
    "go": 'package main\nimport "fmt"\nfunc main(){fmt.Println("hello")}',
    "javascript": 'console.log("hello")',
    "python": 'print("hello")',
}
NO_NETWORK = (
    "javascript",
    "const s=require('net').connect(443,'1.1.1.1');s.setTimeout(3000);"
    "s.on('connect',()=>{console.log('OPEN');process.exit(0)});"
    "s.on('error',()=>console.log('blocked'));s.on('timeout',()=>{console.log('blocked');process.exit(0)});",
)
FOREVER = ("c", "int main(void){for(;;){}}")
BIG_MEMORY = (
    "c",
    "#include <stdlib.h>\n#include <string.h>\n#include <stdio.h>\n"
    'int main(void){size_t n=512u*1024*1024;char*p=malloc(n);if(!p){puts("refused");return 1;}'
    'memset(p,1,n);puts("GOT 512MB");return 0;}',
)
FORK_BOMB = ("c", "#include <unistd.h>\nint main(void){for(int i=0;i<100000;i++)fork();return 0;}")


def run(language: str, source: str) -> tuple[int, dict]:
    body = json.dumps({"language": language, "source": source, "stdin": ""}).encode()
    headers = {"Content-Type": "application/json", **sign(SECRET, "POST", "/run", body)}
    req = urllib.request.Request(URL + "/run", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (localhost)
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def main() -> int:
    if len(SECRET) < 32:
        print("RUNNER_SECRET is not set in runner.env")
        return 1
    bad = 0

    def check(name: str, ok: bool, detail: str) -> None:
        nonlocal bad
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")

    for lang, src in HELLO.items():
        code, out = run(lang, src)
        got = ((out.get("run") or {}).get("stdout") or "").strip()
        detail = got or json.dumps(out.get("compile") or out)[:300]
        check(f"{lang} hello", code == 200 and got == "hello", f"{out.get('version', '')} {detail}")
    code, out = run(*NO_NETWORK)
    got = ((out.get("run") or {}).get("stdout") or "").strip()
    check("no network", "OPEN" not in got, got or json.dumps(out)[:200])
    code, out = run(*FOREVER)
    r = out.get("run") or {}
    check("10 s time limit", r.get("status") == "TO" or r.get("signal") == "SIGKILL", json.dumps(r)[:200])
    code, out = run(*BIG_MEMORY)
    r = out.get("run") or {}
    check("256 MB memory limit", "GOT 512MB" not in (r.get("stdout") or ""), json.dumps(r)[:200])
    code, out = run(*FORK_BOMB)
    check("fork bomb contained", code in (200, 429), f"answered {code}, status {(out.get('run') or {}).get('status')}")
    unsigned = urllib.request.Request(URL + "/run", data=b"{}", method="POST")
    try:
        urllib.request.urlopen(unsigned, timeout=10)  # noqa: S310
        check("unsigned request refused", False, "it was accepted")
    except urllib.error.HTTPError as e:
        check("unsigned request refused", e.code == 401, f"answered {e.code}")
    print("All good." if not bad else f"{bad} check(s) failed: see docs/playground/runner-setup.md, Troubleshooting.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
