"""Dated corrections to the older articles' outdated sentences about Nm7 (app/blog/corrections.py, round G1).

The sentences below are copied from the live articles on nm7.si/blog (read on 1 December 2026), e.g.
the-future-of-instant-hiring, what-is-on-demand-hiring, how-ai-can-reduce-hiring-time.
"""

import re

from app.blog import corrections as C
from app.blog.legacy import build

OUTDATED = re.compile(
    r"not (?:yet )?live|not a live|long-term vision|offers AI job matching|claim no hiring speed|instant hiring exists"
    r"|not a shipped|claim to have delivered",
    re.IGNORECASE,
)

LIVE_SENTENCES = [
    "Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page.",
    "Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page , and we do not claim the full flow "
    "is live.",
    "Today, nm7.si offers AI job matching, an AI resume reviewer and a jobs page, and we do not claim the full flow "
    "exists.",
    "nm7.si offers AI job matching, an AI resume reviewer and a jobs page, while AI Screening and AI Interview are "
    "vision steps and not live features.",
    "nm7.si offers AI job matching and an AI resume reviewer today.",
    "We do not claim this flow is live, or that NM7 has achieved instant hiring.",
    "We do not claim this flow is live or that it has delivered instant hiring.",
    "Instant hiring is part of NM7's long-term vision, not a live feature, and we claim no hiring speed for the "
    "platform.",
    "The full flow from job discovery to hiring is not live.",
    "NM7's full flow from Job Discovery to Hiring is a long-term vision and is not live.",
    "The flow from Job Discovery to Hiring is NM7's long-term vision, with a human interview before any hire, and it "
    "is not live.",
    "NM7's Blinkit for hiring flow is a long-term vision, not a claim that instant hiring exists.",
    "NM7's Blinkit for hiring flow is a long-term vision and not a live instant hiring feature.",
    "NM7's AI Screening and AI Interview steps are part of a long-term vision, not live features.",
    "AI Screening and AI Interview are steps in NM7's long-term vision and are not live features.",
    "For NM7 it is a long-term vision, not a finished product.",
    "For NM7 it is a long-term vision to make hiring simple, fast and accessible.",
    "NM7 describes a flow from job discovery to hiring as a long-term vision, not a shipped feature.",
    "nm7.si does not offer an on-demand shift marketplace, and its long-term vision of a faster path from job "
    "discovery to hiring is not yet live.",
    "nm7.si does not offer an on-demand shift marketplace, and the full flow is not live.",
    "On-demand hiring is not the same as NM7's Blinkit for hiring vision, which is a long-term idea and not a live "
    "feature.",
    "Instant hiring is part of NM7's long-term vision, not a live feature, and we claim no hiring speed.",
    "NM7's long-term vision includes an AI interview step between AI screening and a human interview, but that is a "
    "vision and not a shipped feature.",
    "NM7's long-term vision includes AI screening and AI interviews as steps between matching and a human interview, "
    "and that is a vision, not a shipped feature.",
    "NM7's Blinkit for hiring flow, from Job Discovery to Hiring, is a long-term vision and not something we claim to "
    "have delivered.",
    "These sources are dated or mostly non-Indian, and NM7's Blinkit for hiring idea is a long-term vision, not a "
    "solution we claim to have delivered.",
    "NM7's Blinkit for hiring idea is a long-term vision, and fairness checks and human interviews stay in it.",
]


def test_every_outdated_sentence_seen_live_is_corrected():
    for s in LIVE_SENTENCES:
        new = C.correct_text(s)
        assert new != s, s
        assert not OUTDATED.search(new), (s, new)


def test_new_sentences_are_dated_or_point_to_about():
    new = C.correct_text(LIVE_SENTENCES[0])
    assert "1 December 2026" in new and "nm7.si/about" in new
    # only features with no launch switch (or ON by default) are named: never Auto Apply 2.0 or the Chrome helper
    for s in LIVE_SENTENCES:
        assert not re.search(r"Auto Apply|Chrome|helper|apply kit|Verified", C.correct_text(s))


def test_general_advice_is_left_alone():
    for s in [
        "Instant apply does not mean instant hiring.",
        "You cannot fully stop candidates using ChatGPT in remote tests.",
        "Check your resume against a live DXC posting with the NM7 resume reviewer before applying.",
        "Blinkit for hiring is NM7's long-term vision of making hiring simple, fast and accessible.",
    ]:
        assert C.correct_text(s) == s


def _post(paragraph_children, faq=None, **over):
    return {
        "slug": "the-future-of-instant-hiring",
        "title": "The Future of Instant Hiring: Evidence vs Prediction",
        "excerpt": "The future of instant hiring.",
        "seoDescription": "Evidence vs prediction.",
        "updatedAt": "2026-11-12T12:57:04.747147+00:00",
        "content": {"children": [{"type": "paragraph", "children": paragraph_children},
                                 {"type": "paragraph", "children": [{"text": "General advice stays."}]}]},
        "faq": faq or [],
        **over,
    }  # fmt: skip


def test_post_gets_a_dated_note_new_date_and_kept_links():
    kids = [
        {"text": "We do not claim this flow is live, or that NM7 has achieved instant hiring. Today, nm7.si offers AI "
                 "job matching, an "},
        {"type": "link", "href": "https://nm7.si/scan", "children": [{"text": "AI resume reviewer"}]},
        {"text": " and a "},
        {"type": "link", "href": "https://nm7.si/jobs", "children": [{"text": "jobs page"}]},
        {"text": " . Read the "},
        {"type": "link", "href": "https://nm7.si/blog/what-is-instant-hiring", "children": [{"text": "basics"}]},
        {"text": "."},
    ]  # fmt: skip
    faq = [{"question": "Is NM7 building Blinkit for hiring?",
            "answer": "The full flow from job discovery to hiring is not live. Today, nm7.si offers AI job "
                      "matching, an AI resume reviewer and a jobs page."}]  # fmt: skip
    out = C.apply(_post(kids, faq))
    first, fixed, general = out["content"]["children"]
    assert "Updated 1 December 2026" in C._plain(first["children"]) and first["children"][0]["italic"]
    text = C._plain(fixed["children"])
    assert not OUTDATED.search(text)
    hrefs = [n["href"] for n in fixed["children"] if n.get("type") == "link"]
    assert "https://nm7.si/about" in hrefs
    assert "https://nm7.si/blog/what-is-instant-hiring" in hrefs  # an unrelated link in the paragraph is kept
    assert general == {"type": "paragraph", "children": [{"text": "General advice stays."}]}
    assert not OUTDATED.search(out["faq"][0]["answer"]) and "nm7.si/about" in out["faq"][0]["answer"]
    assert out["updatedAt"] == C.CORRECTED_AT and out["corrected"] == "1 December 2026"


def test_post_without_outdated_sentences_is_untouched():
    p = _post([{"text": "Instant apply does not mean instant hiring."}])
    assert C.apply(p) is p


def test_correction_runs_in_the_legacy_pipeline():
    body = (
        "## Is NM7 offering instant hiring?\n\n"
        "Instant hiring is part of NM7's long-term vision, not a live feature, and we claim no hiring speed for the "
        "platform. Today, nm7.si offers AI job matching, an [AI resume reviewer](https://nm7.si/scan) and a "
        "[jobs page](https://nm7.si/jobs).\n"
    )
    raw = [{"id": "1", "slug": "can-hiring-become-as-fast-as-ordering-online", "title": "Can Hiring Become Fast?",
            "body": body, "publishedAt": "2026-11-12T12:57:03Z", "updatedAt": "2026-11-12T12:57:03Z"}]  # fmt: skip
    post = build(raw)["posts"][0]
    text = " ".join(C._plain(n.get("children") or []) for n in post["content"]["children"])
    assert not OUTDATED.search(text)
    assert "Hire in 60 minutes" in text and post["updatedAt"] == C.CORRECTED_AT


def test_brand_line_has_the_hyphen_never_blinkit():
    """Naresh's rule: "Blink-it for hiring". The new sentences and the note never say "Blinkit"."""
    from pathlib import Path

    for _, new in C.RULES:
        assert "blinkit" not in new.lower()
    assert "blinkit" not in C.NOTE.lower()
    for s in LIVE_SENTENCES:
        assert "blinkit" not in C.correct_text(s).lower(), s
    assert "Nm7's Blink-it for hiring flow is partly live" in C.correct_text(LIVE_SENTENCES[11])
    home = Path(__file__).resolve().parents[2] / "frontend/src/pages/newhome/tagline.js"  # content.js re-exports it
    if home.exists():  # the same spelling as the site's one constant
        assert f"export const TAGLINE = '{C.TAGLINE}';" in home.read_text(encoding="utf-8")
