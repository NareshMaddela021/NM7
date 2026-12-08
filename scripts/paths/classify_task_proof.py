#!/usr/bin/env python3
"""Hands-on task proof: gives every learning-path task the kind of proof it asks for, from its wording.

Each task in frontend/src/content/quizzes/<role>.json becomes {"text": ..., "proof": ...} where proof is one of
github | file | link | text. Already-classified tasks are classified again from their text, so the script is safe to
run any number of times (run it after a scripts/paths/<role>.py generator, which writes plain-string tasks).
The proof is only a suggestion: the learner can pick another kind of proof on the task.

The text is lower-cased, and codes that are not programming (fault, OBD-II, DTC, T-, HS, ICD, CPT, GST, HSN, SAC,
dress and similar codes, code books) and job titles that name a language ("Java developer") are taken out first.
Words match on word boundaries, so "app" never matches "apply" and "list" never matches "checklist". The rules run
in this order and the first one that matches wins:

   1. file    "on paper" or "by hand", then a check ("solve on paper, then check in Excel")
   2. github  "code" or "codes" next to program, script, function, repo or a language name, or "write code",
              "your code", "in code" (never fault codes, T-codes, HS codes and the like)
   3. github  a script that does something ("a Python script", "a script that", "with a script")
   4. github  coding words: SQL, URDF, ROS, RViz, notebook, Python, unit tests, Docker, frameworks and languages,
              JSON, webhooks, RAG, agents, training a model, game engines, firmware words and similar
   5. file    "on paper" or "by hand" anywhere
   6. text    tasks that start with write, draft or "make a table of"
   7. link    Figma, Canva, Excel, Sheets, spreadsheet, a table, register, tracker, BOM, dashboard, deck, slides,
              Power BI, pivots and Excel formulas (made in a tool and shared by link)
   8. file    drawing and calculating: draw, sketch, diagram, calculate, derive, work out, size a part, simulate,
              3D modelling and sculpting, ladder logic, PLC
   9. text    written answers: list, explain, describe, compare, write, note, summarise, "in N sentences"
  10. github  building, testing or deploying an app, an API or a bot
  11. file    a capture or a photo of physical work (logic analyser, multimeter, vernier, before and after photos)
  12. file    a lab or admin setup shown by a screenshot (Packet Tracer, VLANs, firewall, SELinux, MFA, Salesforce
              setup, TallyPrime, a certificate)
  13. link    a site, website or blog
  14. file    any other setup task (install, configure, set up, SSH, static IP), shown by a screenshot
  15. link    everything else

The same rules live in frontend/src/lib/taskProof.js (classifyTask); a frontend test checks both give the same answer
for every task.

python3 scripts/paths/classify_task_proof.py            rewrite the content files and print the counts
python3 scripts/paths/classify_task_proof.py --check    exit 1 if a content file is not classified as the rules say
"""

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUIZZES = ROOT / "frontend" / "src" / "content" / "quizzes"
PROOFS = ("github", "file", "link", "text")


def words(*ws: str) -> str:
    return r"\b(?:" + "|".join(ws) + r")\b"


NUM = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
LANG = "|".join(
    ["python", "javascript", "typescript", "java", "kotlin", "swift", "dart", "php", "sql", "html", "css", "bash"]
    + ["shell", "powershell", "verilog", "vhdl", "systemverilog", "apex", r"c\+\+", "c#", "go", "rust", "ruby"]
    + ["matlab", "arduino", "react", "flutter", "node"]
)
NOT_CODE_KINDS = [
    "fault", "obd(?:-ii)?", "dtc", "error", "trouble", "diagnostic", "t", "hs", "icd(?:-10)?(?:-cm)?", "cpt", "gst",
    "hsn", "sac", "dress", "bar", "qr", "zip", "pin", "postal", "promo", "discount", "coupon", "colou?r", "status",
    "reason", "response", "ifsc", "swift", "sap",
]  # fmt: skip
NOT_CODE = "|".join(
    [
        r"\b(?:" + "|".join(NOT_CODE_KINDS) + r")[- ]codes?\b",
        r"\bcode ?books?\b",
        r"\brag status\b",
        r"\b(?:" + LANG + r"|qa automation)(?: \w+)? (?:developers?|engineers?|roles?|jobs?)\b",
    ]
)
CODE_NEAR = r"(?:programs?|scripts?|functions?|repo|repository|" + LANG + ")"
CODE_CTX = "|".join(
    [
        r"\bcodes?\b(?:\W+\w+){0,3}?\W+" + CODE_NEAR + r"\b",
        r"\b" + CODE_NEAR + r"\b(?:\W+\w+){0,3}?\W+codes?\b",
        r"\b(?:write|your|the|clean|working|sample|source|test|in) codes?\b",
    ]
)
SCRIPT = "|".join(
    [
        r"\b(?:python|bash|shell|small|tiny|numpy|node|powershell|test|flow|automation|a|the) scripts? "
        r"(?:that|which|to|into|with|for (?:it|each|this))\b",
        r"\b(?:python|bash|shell|numpy|powershell|test|flow|automation) scripts?\b",
        r"\b(?:with|from|using|in) (?:a|your) (?:small |tiny )?scripts?\b",
    ]
)
TRAIN = r"(?:^|and |, )train (?:a |your )?(?:[\w-]+ ){0,2}?(?:models?|classifiers?)"
CODING_WORDS = [
    "sql", "mysql", "postgres", "postgresql", "sqlite", "urdf", "ros", "ros 2", "ros2", "rviz", "gazebo",
    "notebooks?", "jupyter", "colab", "python", "in python", "pandas", "numpy", "scikit-learn", "sklearn", "pytorch",
    "tensorflow", "keras", "javascript", "typescript", "react", "angular", "vue", r"next\.js", r"node\.js", "nodejs",
    "express", "django", "flask", "fastapi", "spring boot", "kotlin", "swiftui", "jetpack compose", "flutter", "dart",
    "react native", "laravel", "html", "css", "java", r"asp\.net", "git", "github", "repo", "repos", "repository",
    "unit tests?", "integration tests?", "widget tests?", "ui tests?", "selenium", "playwright", "cypress", "pytest",
    "junit", "xunit", "dockerfile", "docker", "kubernetes", "k8s", "helm", "terraform", "ansible", "serverless",
    "opencv", "cv2", "contours", "flexbox", "arduino", "esp32", "stm32", "firmware", "verilog", "vhdl",
    "systemverilog", "testbench", "apex", "lwc", "programming", "firebase", "firestore", "json", "webhooks?",
    "middleware", r"(?:two|three|\d+) endpoints", "error handler", "background worker", "circuit breaker",
    "pagination", "paging 3", "workmanager", "riverpod", "image_picker", "serilog", "ef core", "mvc",
    "navigationstack", "tabview", "swift playground", "pydantic", "csv module",
    r"read (?:a|\d+ (?:[\w-]+ ){0,3}?)csvs?", "with classes", "sealed class", "data classes", "structs", "an enum",
    "async function", "small function", r"abstract \w+ class", "ci/cd", "airflow", "prefect", "dag", "dbt",
    "great expectations", "freertos", "mutex", "interrupt", "the adc", "with pwm", "over uart", "uart transmitter",
    "hpa", "k6", "rag", "chroma", "pgvector", "embeddings", "agent with", "your agent", "small agent", "step limit",
    "fine-tune", "transfer learning", "resnet", TRAIN,
    "platformer", "game scene", "roll-a-ball", "unity game", "unreal engine", "blueprints", "cinemachine", "netcode",
    "prefabs", "scriptableobjects", "gamemanager", "object pooling", "tilemap", "merge conflict", "alv", "cds view",
    "debugger", "breakpoint", "hardfault", "mlflow", "mqtt (?:readings|broker)", "influxdb", "grep", "custom event",
    "undistort", "reprojection", "run a detector", "your detector", "moveit 2", "two pointers", "hash maps",
    "linked lists?", "analysis queries", "dev and prod",
]  # fmt: skip
CODING = words(*CODING_WORDS) + r"|^implement\b|(?<![\w.])php\b|(?<!\w)(?:c\+\+|c#)(?!\w)"
TOOLS = words(
    "figma", "canva", "excel", "google sheets?", "sheets?", "spreadsheets?", "power bi", "tableau", "looker",
    "registers?", "trackers?", "bom", "dashboards?", "decks?", "slides", "powerpoint", "pivots?", "sumifs",
    "countifs", "xlookup", "vlookup", "power query", "record a macro", "vba", "formulas?",
) + r"|\b(?:make|build|create|in|pivot) (?:[\w-]+ ){0,4}?tables?\b(?! of)"  # fmt: skip
DRAW_CALC = words(
    "draw", "draws", "sketch", "sketches", "sketched", "diagrams?", "handwritten", "drawings of", "redraw",
    "storyboard", "calculate", "calculates", "hand calculations?", "derive", "derives", "work out", "works out",
    "simulate", "simulated", "simulator", "method of joints", "thevenin", "rate analysis", "take off", "sculpt",
    r"retopologi[sz]e", "unwrap", "uv layout", "clean quads", "render a still", "bake", "ladder logic", "plc",
) + r"|^model\b|\bmodel a simple\b|^solve\b|^size\b|\bsize (?:a|an|the)\b|\byour (?:\w+ )?drawing\b"  # fmt: skip
WRITTEN = words(
    "list", "lists", "explain", "explains", "describe", "describes", "compare", "compares", "comparison", "write",
    "writes", "written", "rewrite", "note", "notes", "document", r"summari[sz]e", "in " + NUM + " sentences",
    "table of",
)  # fmt: skip
BUILD_APP = (
    r"\b(?:build|rebuild|recreate|refactor|profile|dockeri[sz]e|containeri[sz]e|deploy|publish|upload|call|fetch"
    r"|add|implement|test|expose|serve)\b(?:\W+[\w-]+){0,9}?\W+(?:apps?|apis?|bots?)\b"
    r"|\byour (?:\w+ )?(?:apps?|apis?|bots?)\b"
)
CAPTURE = words(
    "capture", "captures", "breadboard", "multimeter", "photograph", "vernier", "micrometer", "oscilloscope",
    "on a bench", "before and after photos",
)  # fmt: skip
LAB = words(
    "selinux", "packet tracer", "gns3", "vlans?", "ospf", "hsrp", "routers", "firewalld", "ufw", "fstab", "lvm",
    "sysmon", "audit logging", "mfa", "iam", "snapshot", "tallyprime", "certification", "record-triggered flow",
    "screen flow", "permission set", "custom object", "developer edition", "sign up for",
) + "|/etc/|/srv/"  # fmt: skip
RULES = [
    ("file", "on paper or by hand, then checked", r"\b(?:on paper|by hand)\b.*\bthen\b"),
    ("github", "code", CODE_CTX),
    ("github", "a script", SCRIPT),
    ("github", "coding words", CODING),
    ("file", "on paper or by hand", words("on paper", "by hand")),
    ("text", "a written task", r"^(?:write|draft|make a table of)\b"),
    ("link", "design tools and sheets", TOOLS),
    ("file", "drawing and calculating", DRAW_CALC),
    ("text", "written answers", WRITTEN),
    ("github", "building an app or API", BUILD_APP),
    ("file", "a capture or a photo of physical work", CAPTURE),
    ("file", "a lab or admin setup", LAB),
    ("link", "a site", words("site", "website", "blog", "woocommerce")),
    (
        "file",
        "a setup task",
        words("install", "installs", "configure", "configures", "set up", "sets up", "ssh", "static ip"),
    ),
]
COMPILED = [(proof, why, re.compile(p, re.ASCII)) for proof, why, p in RULES]
NOT_CODE_RX = re.compile(NOT_CODE, re.ASCII)
DEFAULT = "link"
SEED = 11
EXAMPLES = 30


def classify(text: str, why: bool = False):
    """The proof a task asks for; with why=True, (proof, the name of the rule that chose it)."""
    t = NOT_CODE_RX.sub(" ", (text or "").lower())
    for proof, name, rx in COMPILED:
        if rx.search(t):
            return (proof, name) if why else proof
    return (DEFAULT, "default") if why else DEFAULT


def task_text(t) -> str:
    return t if isinstance(t, str) else (t or {}).get("text", "")


def dump_like(data, raw: str) -> str:
    """JSON in the file's own layout (its indent and whether it ends with a newline), so only the tasks change."""
    m = re.search(r"\n( +)\S", raw)
    out = json.dumps(data, indent=len(m.group(1)) if m else 2, ensure_ascii=False)
    return out + ("\n" if raw.endswith("\n") else "")


def files():
    return sorted(QUIZZES.glob("*.json"))


def run(check: bool = False) -> int:
    counts: Counter = Counter()
    rows = []
    wrong = []
    for f in files():
        raw = f.read_text()
        data = json.loads(raw)
        changed = False
        for sid, step in data.get("steps", {}).items():
            tasks = step.get("tasks") or []
            out = []
            for t in tasks:
                text = task_text(t)
                want = {"text": text, "proof": classify(text)}
                if t != want:
                    changed = True
                    wrong.append(f"{f.stem} {sid}: {text[:60]}")
                out.append(want)
                counts[want["proof"]] += 1
                rows.append((f.stem, sid, want["proof"], text))
            if tasks:
                step["tasks"] = out
        if changed and not check:
            f.write_text(dump_like(data, raw))
    if check:
        for w in wrong[:20]:
            print("not classified:", w)
        return 1 if wrong else 0
    total = sum(counts.values())
    print(f"{total} tasks in {len(files())} roles")
    for p in PROOFS:
        print(f"  {p:<6} {counts[p]}")
    print(f"\n{EXAMPLES} random examples (seed {SEED}):")
    for role, sid, proof, text in random.Random(SEED).sample(rows, min(EXAMPLES, len(rows))):
        print(f"  [{proof}] {role} {sid}: {text}")
    return 0


if __name__ == "__main__":
    sys.exit(run("--check" in sys.argv[1:]))
