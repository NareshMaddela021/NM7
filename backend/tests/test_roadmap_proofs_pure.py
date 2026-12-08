"""Hands-on task proof (app/seek/roadmap_proofs.py and scripts/paths/classify_task_proof.py): the checks that need no
database. Every link, name and file here is made up."""

import importlib.util
import io
import json
from pathlib import Path

import pytest
from PIL import Image

from app.core.errors import ApiError
from app.seek import roadmap_proofs as P

ROOT = Path(__file__).resolve().parents[2]
WORDS40 = " ".join(["word"] * 40)


def _classifier():
    spec = importlib.util.spec_from_file_location("classify_task_proof", ROOT / "scripts/paths/classify_task_proof.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def jpeg(w=40, h=30, exif=False) -> bytes:
    img = Image.new("RGB", (w, h), (10, 120, 200))
    out = io.BytesIO()
    if exif:
        e = Image.Exif()
        e[0x010F] = "PhoneMaker"
        e[0x8825] = {2: (12.0, 58.0, 0.0), 4: (77.0, 35.0, 0.0)}
        img.save(out, "JPEG", exif=e)
    else:
        img.save(out, "JPEG")
    return out.getvalue()


def png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (20, 20), (0, 0, 0)).save(out, "PNG")
    return out.getvalue()


PDF = b"%PDF-1.4\n1 0 obj << >> endobj\ntrailer << >>\n%%EOF\n"


def bad(fn, *a):
    with pytest.raises(ApiError) as e:
        fn(*a)
    return e.value


def test_github_pattern():
    ok = [
        "https://github.com/asha-rao/sales-tracker",
        "https://github.com/a/b",
        "https://github.com/x1/r.js/tree/main/src",
    ]
    for v in ok:
        assert P.check_link(v, github=True) == v
    for v in ["http://github.com/a/b", "https://github.com/a", "https://github.com/", "https://gitlab.com/a/b",
              "https://github.com/-bad/repo", "github.com/a/b", "https://github.com/a/b c",
              "https://evil.com/github.com/a/b"]:  # fmt: skip
        assert bad(P.check_link, v, True).code == "bad_proof", v


def test_any_link_must_be_https():
    assert P.check_link("https://www.figma.com/file/abc") == "https://www.figma.com/file/abc"
    for v in ["http://example.com", "ftp://example.com/x", "https://localhost", "https://user:pw@example.com/x",
              "javascript:alert(1)", "example.com", "", "https://example.com/" + "a" * 600]:  # fmt: skip
        assert bad(P.check_link, v).code == "bad_proof", v


def test_text_needs_40_words_and_a_sensible_length():
    assert P.check_text(WORDS40) == WORDS40
    assert bad(P.check_text, " ".join(["word"] * 39)).code == "bad_proof"
    assert bad(P.check_text, "word " * 700).code == "bad_proof"  # over 3000 characters
    assert P.clean_proof("text", "  " + WORDS40 + "\x00 ")["text"] == WORDS40  # control characters dropped
    assert P.clean_proof("github", "https://github.com/a/b") == {"type": "github", "url": "https://github.com/a/b"}


def test_file_type_comes_from_the_bytes():
    assert P.sniff(jpeg()[:8]) == "jpeg" and P.sniff(png()[:8]) == "png" and P.sniff(PDF[:8]) == "pdf"
    assert P.sniff(b"GIF89a..") is None and P.sniff(b"<html>..") is None
    kind, data = P.clean_file(jpeg(exif=True))
    assert kind == "jpeg" and not Image.open(io.BytesIO(data)).getexif()  # camera and location details gone
    assert P.clean_file(png())[0] == "png" and P.clean_file(PDF) == ("pdf", PDF)
    gif = io.BytesIO()
    Image.new("RGB", (5, 5)).save(gif, "GIF")
    for raw in [gif.getvalue(), b"<svg onload=alert(1)>", b"\xff\xd8\xff" + b"0" * 50, b"%PDF-1.4 no end", b""]:
        assert bad(P.clean_file, raw).code == "bad_file"
    assert bad(P.clean_file, PDF + b"0" * (5 * 1024 * 1024)).status == 413  # over 5 MB


def test_old_records_read_safely():
    gh = {"type": "github", "url": "https://github.com/a/b"}
    assert P.task_view({"done": True, "github": gh["url"]}) == {
        "done": True,
        "proof": gh,
        "show": False,
        "needsProof": False,
    }
    old = P.task_view({"done": True, "github": "http://old.example.com/x", "show": True})
    assert old["proof"] is None and old["needsProof"] and old["show"] is False and old["github"]
    assert P.task_view({"done": True})["needsProof"] is True
    assert P.task_view(None) == {"done": False, "proof": None, "show": False, "needsProof": False}
    shown = P.task_view({"done": True, "show": True, "proof": {"type": "text", "text": WORDS40}})
    assert shown["show"] is True and shown["proof"]["text"] == WORDS40
    assert P.task_view({"done": False, "show": True, "proof": {"type": "link", "url": "https://x.io"}})["show"] is False


def test_the_chosen_kind_sets_the_check_and_is_stored():
    url = "https://example.com/my-work"
    assert bad(P.clean_proof, "github", url).status == 400  # the same value, checked by the kind chosen
    assert bad(P.clean_proof, "text", url).status == 400
    assert P.clean_proof("link", url) == {"type": "link", "url": url}
    assert P.clean_proof("text", WORDS40) == {"type": "text", "text": WORDS40}
    for proof in ({"type": "link", "url": url}, {"type": "text", "text": WORDS40}):
        assert P.task_view({"done": True, "proof": proof})["proof"]["type"] == proof["type"]


def test_an_old_proof_without_a_kind_still_reads():
    f = {"id": "f" * 24, "name": "plan.pdf", "type": "application/pdf", "size": 10}
    assert P.task_view({"done": True, "proof": {"file": f}})["proof"]["type"] == "file"
    assert P.task_view({"done": True, "proof": {"text": WORDS40}})["proof"]["type"] == "text"
    assert P.task_view({"proof": {"url": "https://github.com/a/b"}})["proof"]["type"] == "github"
    assert P.task_view({"proof": {"url": "https://example.com/x"}})["proof"]["type"] == "link"
    gone = P.task_view({"done": True, "proof": {"url": "http://old.example.com"}})
    assert gone["proof"] is None and gone["needsProof"] is True


# Fixed cases: tasks a reviewer found classified wrong, and how each must come out (a set where two kinds fit).
FIXED = [
    ("Recreate the home screen of a popular app pixel for pixel in Figma using only auto layout and components.",
     {"link"}),
    ("Make a table of 10 common OBD-II codes, their meaning and the first test for each.", {"text", "file"}),
    ("Make a one-page sheet of 20 common T-codes across FI, MM, SD and ABAP, with one line on what each does.",
     {"link", "file"}),
    ("Write 5 data quality checks in SQL (row counts, negatives, missing keys, duplicates, future dates) and run them "
     "on your data.", {"github"}),
    ("Write a URDF for a simple 2-wheel robot and show it in RViz with working joints.", {"github"}),
    ("Size a solid shaft for 7.5 kW at 960 rpm with a pulley load in the middle, using maximum shear stress theory "
     "and a factor of safety of 2.", {"file"}),
    ("Read a drawing with GD&T and list how each callout would be checked and with which instrument.", {"text"}),
    ("Ask a friend to act as a client, give feedback on one of your designs, and turn it into a written list of "
     "changes before you revise.", {"text"}),
    ("Write 15 unit tests with mocks and 5 integration tests for your API.", {"github"}),
    ("Pick one company you use (a bank app, a food-delivery app or a telecom operator) and write a one-page note: its "
     "customers, main teams, how it makes money and 3 problems a BA could help solve.", {"text"}),
    ("Install Ubuntu in a VM and configure a static IP", {"file"}),  # a setup task: a screenshot
    ("Set up SSH key login from your laptop", {"file"}),
    ("Install WordPress and build a 3-page site", {"link"}),
    ("Make a sheet of 20 HSN codes with their GST rates", {"link"}),  # HSN codes are not programming
    ("List 10 ICD-10 codes for diabetes", {"text"}),
    ("Clean up the code in your Python project", {"github"}),
    ("Apply for three jobs", {"link"}),  # "app" is a whole word only
    ("Draw the circuit on paper", {"file"}),
    ("Calculate by hand the EMI", {"file"}),
    ("Design a poster in Canva", {"link"}),
    ("Explain in 3 sentences", {"text"}),
    ("Build a REST API with tests", {"github"}),
    ("Write a Python script that cleans the sheet", {"github"}),  # the first rule wins
    ("Visit a shop", {"link"}),  # the default
]  # fmt: skip


@pytest.mark.parametrize(("text", "want"), FIXED)
def test_classifier_fixed_cases(text, want):
    assert _classifier().classify(text) in want


def test_classifier_is_deterministic_and_the_content_matches_it():
    c = _classifier()
    assert [c.classify(t) for t, _ in FIXED] == [c.classify(t) for t, _ in FIXED]
    assert c.classify("Size a solid shaft", why=True) == ("file", "drawing and calculating")
    n = 0
    for f in sorted((ROOT / "frontend/src/content/quizzes").glob("*.json")):
        for step in json.loads(f.read_text())["steps"].values():
            for t in step.get("tasks") or []:
                assert set(t) == {"text", "proof"} and t["proof"] == c.classify(t["text"]), (f.stem, t)
                n += 1
    assert n > 1000 and c.run(check=True) == 0
