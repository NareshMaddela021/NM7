"""Helpers for writing a Programming basics topic (scripts/basics/topics/NN-<topic>.py). See build.py for the rules.

    P("type" | "fix" | "change" | "write", title, text, solution, tests=[input texts], hints=[2], mistake="...",
      starter="broken or old code" (fix / change: required), files={"name.txt": "text"}, notes="")
    predict(question, code, [4 options], answer index, why)   # what does this print? (checked by running it)
    bug(question, code, [4 options], answer index, why)       # spot the bug
"""

TYPES = ("type", "fix", "change", "write")


def P(kind, title, text, solution, tests=None, hints=(), mistake="", starter=None, files=None, notes=""):
    assert kind in TYPES, kind
    return {
        "type": kind,
        "title": title,
        "text": text.strip("\n"),
        "solution": solution.strip("\n") + "\n",
        "tests": list(tests) if tests is not None else [""],
        "hints": list(hints),
        "mistake": mistake,
        "starter": None if starter is None else starter.strip("\n") + "\n",
        "files": files,
        "notes": notes,
    }


def predict(q, code, options, answer, why):
    return {"kind": "predict", "q": q, "code": code.strip("\n"), "options": list(options), "answer": answer, "why": why}


def bug(q, code, options, answer, why):
    return {"kind": "bug", "q": q, "code": code.strip("\n"), "options": list(options), "answer": answer, "why": why}
