import json, pathlib, sys


def short(o, n=600):
    if isinstance(o, dict):
        return {k: short(v, n) for k, v in o.items()}
    if isinstance(o, list):
        return [short(v, n) for v in o]
    if isinstance(o, str):
        return o[:n]
    return o


for name in sys.argv[1:]:
    p = pathlib.Path("out/raw") / f"{name}.json"
    if not p.exists():
        print("== missing", name)
        continue
    raw = json.loads(p.read_text())
    print("== RAW", name)
    print(json.dumps(short(raw), ensure_ascii=False))
