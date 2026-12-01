# ruff: noqa: E501
"""TEMPORARY probe, removed before review: applies the corrections to the live older articles and prints the result."""

import re

import httpx

from app.blog import corrections as C

BROAD = re.compile(r"[^.?!]*\b(?:NM7|Nm7|nm7\.si)\b[^.?!]*(?:not (?:yet )?live|live feature|long-term vision|vision step"
                   r"|offers AI job matching|claim no|instant hiring exists|not a finished|not a shipped)[^.?!]*[.?!]",
                   re.IGNORECASE)  # fmt: skip


def text(n):
    if isinstance(n, list):
        return " ".join(text(x) for x in n)
    if isinstance(n, dict):
        return (n.get("text") or "") + text(n.get("children") or [])
    return ""


def test_probe():
    out = []
    with httpx.Client(timeout=120) as c:
        for pg in range(1, 9):
            d = c.get(
                "https://nm7-api.onrender.com/api/blog/legacy", params={"per_page": 100, "page": pg, "content": 1}
            ).json()
            for p in d["posts"]:
                full = " ".join([text(p["content"]), p.get("excerpt") or "", p.get("seoDescription") or "",
                                 " ".join(q["answer"] for q in p.get("faq") or [])])  # fmt: skip
                before = {m.group(0).strip() for m in BROAD.finditer(full)}
                fixed = C.apply(p)
                ff = " ".join([text(fixed["content"]), fixed.get("excerpt") or "", fixed.get("seoDescription") or "",
                               " ".join(q["answer"] for q in fixed.get("faq") or [])])  # fmt: skip
                after = {m.group(0).strip() for m in BROAD.finditer(ff)}
                if before or fixed is not p:
                    out.append(f"POST {p['slug']} changed={fixed is not p} before={len(before)} after={len(after)}")
                    for s in sorted(after):
                        out.append(f"  LEFT: {s[:400]}")
            if pg >= d["pages"]:
                break
    raise AssertionError("PROBESTART\n" + "\n".join(out) + "\nPROBEEND")
