// The Python that checks a coding answer (run inside the coding engine, engine-coding.js). The tests come in as the
// raw JSON text and every value goes back to JavaScript as display text, so numbers bigger than 2^53 stay exact
// (JavaScript never parses them). Results: JSON text of
//   { error } (the code did not run, or has no function with that name), or
//   { tests: [{ ok, args, expected, got, error, out }], printed }   (out = what the code printed during that test;
//   printed = what it printed while loading, before the tests). The tests are [[args, expected], ...] or
//   [{"a": args, "e": expected}, ...]; a case without "e" (one the person typed) has ok = null and expected "".
// Lists and tuples count as the same; numbers with a decimal point match within 1e-6.
export const HARNESS = String.raw`
import json, copy, io, math, sys, traceback

def _nm7_norm(x):
    if isinstance(x, (list, tuple)):
        return [_nm7_norm(v) for v in x]
    if isinstance(x, dict):
        return {str(k): _nm7_norm(v) for k, v in x.items()}
    if isinstance(x, (set, frozenset)):
        try:
            return sorted(_nm7_norm(v) for v in x)
        except TypeError:
            return [_nm7_norm(v) for v in x]
    return x

def _nm7_same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if isinstance(a, float) or isinstance(b, float):
            if not (math.isfinite(a) and math.isfinite(b)):
                return a == b  # infinity only matches the same infinity (abs(inf - x) <= 1e-6 * inf was true)
            return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_nm7_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_nm7_same(a[k], b[k]) for k in a)
    return a == b

def _nm7_show(x, limit=600):
    try:
        s = json.dumps(x, ensure_ascii=False)
    except (TypeError, ValueError):
        s = repr(x)
    return s if len(s) <= limit else s[:limit] + " ..."

def _nm7_where(e):
    if isinstance(e, SyntaxError):
        return "Line " + str(e.lineno) + ": " + type(e).__name__ + ": " + str(e.msg)
    lines = traceback.format_exception(type(e), e, e.__traceback__)
    keep = [l for l in lines if '"<code>"' in l]
    tail = lines[-1].strip()
    return "\n".join([l.rstrip() for l in keep[-2:]] + [tail]) if keep else tail

def _nm7_check(code, fn, tests_json):
    ns = {"__name__": "__nm7__"}
    out = io.StringIO()
    printed = ""
    real = sys.stdout
    try:
        sys.stdout = out
        exec(compile(code, "<code>", "exec"), ns)
    except BaseException as e:
        return json.dumps({"error": _nm7_where(e), "printed": out.getvalue()[:2000]})
    finally:
        sys.stdout = real
    printed = out.getvalue()[:2000]
    f = ns.get(fn)
    if not callable(f):
        return json.dumps({"error": "Write a function named " + fn + " (keep the first line: def " + fn + "(...):)", "printed": printed})
    results = []
    for case in json.loads(tests_json):
        if isinstance(case, dict):
            args, known, expected = case.get("a", []), "e" in case, case.get("e")
        else:
            args, known, expected = case[0], True, case[1]
        row = {"args": ", ".join(_nm7_show(a, 200) for a in args), "expected": _nm7_show(expected) if known else "", "got": "", "error": "", "ok": False if known else None}
        buf = io.StringIO()
        try:
            sys.stdout = buf
            got = f(*copy.deepcopy(args))
            row["got"] = _nm7_show(_nm7_norm(got))
            if known:
                row["ok"] = _nm7_same(_nm7_norm(got), _nm7_norm(expected))
        except RecursionError:
            row["error"] = "RecursionError: too many calls inside calls (is there a base case?)"
        except BaseException as e:
            row["error"] = _nm7_where(e)
        finally:
            sys.stdout = real
        row["out"] = buf.getvalue()[:1000]
        results.append(row)
    return json.dumps({"tests": results, "printed": printed})
`;
