"""Dated corrections to the older articles (round G1): sentences about Nm7 itself that are no longer true.

In November 2026 a group of older articles about instant hiring and AI in hiring (Hygraph project "Team Nm7", read by
app/blog/legacy.py) said Nm7's hiring flow was "not live" and that nm7.si offered only "AI job matching, an AI resume
reviewer and a jobs page". AI search engines quoted that as the answer to "what is nm7.si?". The posts in Hygraph are
never changed from here (the token is read-only), so the fix is applied at read time, like the rebranding
(app/blog/rebrand.py): each outdated sentence is replaced with a true one, the article gets a dated "Updated" note at
the top, and its updatedAt moves to CORRECTED_AT (the page, its JSON-LD dateModified and the sitemap show it).

Only sentences that state something about Nm7 are touched: the articles' general advice and sources stay as written.
The new sentences name only what is open to everyone without a launch switch (the job board with a match score, the
free resume builder and ATS scan, skill checks, interview practice, Hire in 60 minutes for companies, college
drives) and send readers to nm7.si/about, which lists every open feature from the live site settings.

A paragraph with a corrected sentence is rebuilt as plain text (its other links are kept when their words are still
in it) with a link to nm7.si/about where the new sentence mentions it. docs/seo/legacy-corrections/ has the same new
text for a person to paste into Hygraph, after which the rules simply stop matching.
"""

import re
from collections.abc import Callable
from typing import Any

CORRECTED_AT = "2026-12-01T00:00:00+00:00"
CORRECTED_ON = "1 December 2026"
ABOUT = "https://nm7.si/about"
ABOUT_TEXT = "nm7.si/about"

_N = r"(?:NM7|Nm7|nm7\.si)"  # how the articles name Nm7 (after rebranding)
# Naresh's brand line, always with the hyphen (frontend/src/pages/newhome/content.js TAGLINE): the new sentences use it;
# the old ones they replace say "Blinkit", which is the patterns' business only
TAGLINE = "Blink-it for hiring"

TODAY = (
    f"As of {CORRECTED_ON}, Nm7 offers job seekers a free job board with a match score on every job, a free resume "
    "builder and ATS scan, skill checks and interview practice; companies can hire with Hire in 60 minutes, and "
    f"colleges run placement drives. The current list of features is on {ABOUT_TEXT}."
)
PARTLY_LIVE = (
    "Since this article was first written, parts of this flow have gone live on Nm7, including AI job matching, "
    "skill checks and Hire in 60 minutes for companies; a person still makes every hiring decision."
)
HIRE_NOW = (
    f"As of {CORRECTED_ON}, companies on Nm7 can use Hire in 60 minutes to get a shortlist of candidates who are "
    "ready to join; a person still makes every hiring decision."
)

# (pattern on the sentence's plain text, replacement). Patterns allow the spacing a link leaves (" .") and the
# article's own wording variants seen on the live site on 1 December 2026.
RULES: list[tuple[re.Pattern[str], str]] = [
    # "Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page[, and we do not claim ...]."
    (
        re.compile(
            rf"(?:Today,\s*)?{_N} offers AI job matching(?:,| and) an AI resume reviewer"
            r"(?: and a jobs page)?(?: today)?\s*"
            r"(?:,\s*(?:and we do not claim the full flow (?:is live|exists)|while AI Screening and AI Interview are "
            r"vision steps and not live features))?\s*\.",
            re.IGNORECASE,
        ),
        TODAY,
    ),
    (
        re.compile(
            rf"We do not claim (?:this|the full) flow (?:is live|exists)(?:,)? or that (?:{_N} has achieved instant "
            r"hiring|it has delivered instant hiring)\s*\.",
            re.IGNORECASE,
        ),
        PARTLY_LIVE,
    ),
    (
        re.compile(
            rf"Instant hiring is part of {_N}'s long-term vision, not a live feature, and we claim no hiring speed"
            r"(?: for the platform)?\s*\.",
            re.IGNORECASE,
        ),
        HIRE_NOW,
    ),
    (
        re.compile(r"The full flow from job discovery to hiring is not live\s*\.", re.IGNORECASE),
        f"Parts of the flow from job discovery to hiring are live on Nm7 today; see {ABOUT_TEXT}.",
    ),
    (
        re.compile(rf"{_N}'s full flow from Job Discovery to Hiring is a long-term vision and is not live\s*\.", re.I),
        f"Parts of Nm7's flow from Job Discovery to Hiring are live today (see {ABOUT_TEXT}); the rest is still being "
        "built.",
    ),
    (
        re.compile(
            rf"The flow from Job Discovery to Hiring is {_N}'s long-term vision, with a human interview before any "
            r"hire, and it is not live\s*\.",
            re.IGNORECASE,
        ),
        "The flow from Job Discovery to Hiring keeps a human interview before any hire, and parts of it are live on "
        "Nm7 today.",
    ),
    (
        re.compile(
            rf"{_N}'s Blinkit for hiring flow is a long-term vision(?:, not a claim that instant hiring exists"
            r"| and not a live instant hiring feature)\s*\.",
            re.IGNORECASE,
        ),
        f"Nm7's {TAGLINE} flow is partly live: companies can use Hire in 60 minutes, and a person still makes "
        "every hiring decision.",
    ),
    (
        re.compile(
            rf"(?:{_N}'s AI Screening and AI Interview steps are part of a long-term vision, not live features|AI "
            rf"Screening and AI Interview are steps in {_N}'s long-term vision and are not live features)\s*\.",
            re.IGNORECASE,
        ),
        f"Nm7 now runs skill checks before applying; which screening steps are open to everyone is listed on "
        f"{ABOUT_TEXT}.",
    ),
    (
        re.compile(rf"For {_N} it is a long-term vision, not a finished product\s*\.", re.IGNORECASE),
        "For Nm7 it is the goal behind Hire in 60 minutes, which is live for companies today.",
    ),
    (
        re.compile(rf"For {_N} it is a long-term vision to make hiring simple, fast and accessible\s*\.", re.I),
        "For Nm7 it is the goal behind Hire in 60 minutes, which is live for companies today; a person still makes "
        "every hiring decision.",
    ),
    (
        re.compile(
            rf"{_N} describes a flow from job discovery to hiring as a long-term vision, not a shipped feature"
            r"\s*\.",
            re.IGNORECASE,
        ),  # fmt: skip
        "Nm7 describes a flow from job discovery to hiring; parts of it, like Hire in 60 minutes for companies, are "
        "live today.",
    ),
    (
        re.compile(
            rf"{_N} does not offer an on-demand shift marketplace, and (?:its long-term vision of a faster path "
            r"from job discovery to hiring is not yet live|the full flow is not live)\s*\.",
            re.IGNORECASE,
        ),
        "nm7.si does not offer an on-demand shift marketplace. Its faster path from job discovery to hiring is partly "
        "live: companies can use Hire in 60 minutes.",
    ),
    (
        re.compile(
            rf"On-demand hiring is not the same as {_N}'s Blinkit for hiring vision, which is a long-term idea and "
            r"not a live feature\s*\.",
            re.IGNORECASE,
        ),
        f"On-demand hiring is not the same as Nm7's {TAGLINE}, which is about hiring for real jobs faster, "
        "not filling shifts, and is partly live today.",
    ),
    (
        re.compile(
            rf"{_N}'s long-term vision includes (?:an AI interview step between AI screening and a human interview, "
            r"but that is a vision and not a shipped feature|AI screening and AI interviews as steps between matching "
            r"and a human interview, and that is a vision, not a shipped feature)\s*\.",
            re.IGNORECASE,
        ),
        "Nm7's flow has AI screening and an AI interview step before a human interview; which of these steps are open "
        f"to everyone is listed on {ABOUT_TEXT}.",
    ),
    (
        re.compile(
            rf"{_N}'s Blinkit for hiring flow, from Job Discovery to Hiring, is a long-term vision and not something "
            r"we claim to have delivered\s*\.",
            re.IGNORECASE,
        ),
        f"Nm7's {TAGLINE} flow, from Job Discovery to Hiring, is partly live: companies can use Hire in 60 minutes, "
        "and a person still makes every hiring decision.",
    ),
    (
        re.compile(
            rf"These sources are dated or mostly non-Indian, and {_N}'s Blinkit for hiring idea is a long-term vision, "
            r"not a solution we claim to have delivered\s*\.",
            re.IGNORECASE,
        ),
        f"These sources are dated or mostly non-Indian. Nm7's {TAGLINE} is partly live today, with Hire in 60 "
        "minutes for companies.",
    ),
    (
        re.compile(
            rf"{_N}'s Blinkit for hiring idea is a long-term vision, and fairness checks and human interviews "
            r"stay in it\s*\.",
            re.IGNORECASE,
        ),
        f"Nm7's {TAGLINE} is partly live today, and fairness checks and human interviews stay in it.",
    ),
]

NOTE = (
    f"Updated {CORRECTED_ON}: this article first described Nm7's hiring flow only as a plan. Much of it is open now, "
    f"so the sentences about Nm7 below are corrected. The current list of features is on {ABOUT_TEXT}."
)


def correct_text(text: str) -> str:
    """The text with every outdated sentence about Nm7 replaced (unchanged when there is none)."""
    out = text
    for pattern, new in RULES:
        out = pattern.sub(new, out)
    return out


def _is_leaf(n: Any) -> bool:
    return isinstance(n, dict) and "text" in n and "type" not in n


def _is_inline(n: Any) -> bool:
    return _is_leaf(n) or (isinstance(n, dict) and n.get("type") == "link")


def _plain(nodes: list[Any]) -> str:
    return "".join(n["text"] if _is_leaf(n) else _plain(n.get("children") or []) for n in nodes)


def _rebuild(text: str, old: list[Any]) -> list[dict[str, Any]]:
    """Inline nodes for a corrected sentence group: the old links whose words are still there, and nm7.si/about as a
    link."""
    links = {_plain(n.get("children") or []): n for n in old if isinstance(n, dict) and n.get("type") == "link"}
    links = {k: v for k, v in links.items() if k.strip() and k != ABOUT_TEXT}
    keys = sorted(links, key=len, reverse=True)
    about = {"type": "link", "href": ABOUT, "children": [{"text": ABOUT_TEXT}]}
    splitter = re.compile("(" + "|".join(re.escape(k) for k in [ABOUT_TEXT, *keys]) + ")")
    out: list[dict[str, Any]] = []
    for part in splitter.split(text):
        if not part:
            continue
        if part == ABOUT_TEXT:
            out.append(about)
        elif part in links:
            out.append(links.pop(part))  # each old link once
        else:
            out.append({"text": part})
    return out


def _walk(node: Any, changed: list[bool]) -> Any:
    if isinstance(node, list):
        return [_walk(n, changed) for n in node]
    if not isinstance(node, dict):
        return node
    kids = node.get("children")
    if isinstance(kids, list) and kids and all(_is_inline(k) for k in kids):
        before = _plain(kids)
        after = correct_text(before)
        if after != before:
            changed.append(True)
            return {**node, "children": _rebuild(after, kids)}
        return node
    if isinstance(kids, list):
        return {**node, "children": _walk(kids, changed)}
    return node


def _text_fields(post: dict[str, Any], fix: Callable[[str], str], changed: list[bool]) -> dict[str, Any]:
    out = dict(post)
    for k in ("title", "excerpt", "seoTitle", "seoDescription"):
        if isinstance(out.get(k), str) and (new := fix(out[k])) != out[k]:
            out[k] = new
            changed.append(True)
    faq = []
    for q in out.get("faq") or []:
        a = fix(q["answer"])
        if a != q["answer"]:
            changed.append(True)
        faq.append({**q, "answer": a})
    out["faq"] = faq
    return out


def apply(post: dict[str, Any]) -> dict[str, Any]:
    """The post with its outdated sentences about Nm7 corrected, a dated note on top and updatedAt moved to the
    correction date. A post with nothing outdated comes back unchanged (the same object)."""
    changed: list[bool] = []
    content = _walk(post.get("content"), changed)
    out = _text_fields(post, correct_text, changed)
    if not changed:
        return post
    note = {"type": "paragraph", "children": _rebuild(NOTE, [])}
    note["children"][0] = {**note["children"][0], "italic": True}
    if isinstance(content, dict) and isinstance(content.get("children"), list):
        content = {**content, "children": [note, *content["children"]]}
    out["content"] = content
    if str(out.get("updatedAt") or "") < CORRECTED_AT:
        out["updatedAt"] = CORRECTED_AT
    out["corrected"] = CORRECTED_ON
    return out
