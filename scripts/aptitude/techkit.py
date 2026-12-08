"""Helpers for writing the Technical topic sources (scripts/aptitude/topics/<topic>.py).

Each source makes a Topic, adds questions with `add(...)` and ends with `QUESTIONS = t.done()`:

    t = Topic(seconds={"easy": 30, "medium": 45, "hard": 60})
    t.add("easy", "word", "Which key ...?", "Ctrl + H",
          [("Ctrl + F", "Ctrl + F only finds; it does not replace."), ("...", "..."), ("...", "...")],
          ["gentle hint", "closer hint", "nearly the answer"],
          "The solution: why the answer is right.", "The faster way to remember it.")

The right option is written first and the three wrong ones after it, each with the mistake that leads to it; the
first wrong one is the common mistake. The builder's --balance then spreads the answers over A to D. `done()` gives
ids in order per level (e1.., m1.., h1..) and two or three similar questions from the same subtopic. Extra keyword
arguments (code=..., excel=..., sql=..., ip=..., complexity=..., seconds=...) go into the question as they are.
"""

LEVELS = ("easy", "medium", "hard")


class Topic:
    def __init__(self, seconds=None):
        self.qs = []
        self.seconds = seconds or {"easy": 30, "medium": 45, "hard": 60}

    def add(self, level, sub, text, right, wrong, hints, solution, shortcut, **extra):
        if level not in LEVELS:
            raise ValueError(f"level {level}")
        if len(wrong) != 3 or len(hints) != 3:
            raise ValueError(f"{text[:40]}: needs 3 wrong options and 3 hints")
        options = [right] + [w for w, _ in wrong]
        q = {
            "level": level,
            "subtopic": sub,
            "text": text,
            "options": options,
            "answer": 0,
            "hints": list(hints),
            "solution": solution,
            "shortcut": shortcut,
            "mistake": {"option": 1, "text": wrong[0][1]},
            "distractors": {k + 1: why for k, (_, why) in enumerate(wrong)},
            "seconds": self.seconds[level],
        }
        for k, v in extra.items():
            if k == "extra_seconds":
                q["seconds"] += v
            else:
                q[k] = v
        self.qs.append(q)
        return q

    def done(self):
        count = {lv: 0 for lv in LEVELS}
        for q in self.qs:
            count[q["level"]] += 1
            q["id"] = f"{q['level'][0]}{count[q['level']]}"
        by_sub = {}
        for q in self.qs:
            by_sub.setdefault(q["subtopic"], []).append(q)
        for q in self.qs:
            group = by_sub[q["subtopic"]]
            if len(group) < 3:
                group = self.qs
            at = group.index(q)
            near = sorted((x for x in group if x is not q), key=lambda x: (abs(group.index(x) - at), group.index(x)))
            q["similar"] = [x["id"] for x in near[:2]]
        return self.qs


def cells_text(cells):
    """'A1 = 12, A2 = 7, A3 = Pune' for a few cells (text in quotes only when it looks like a number)."""

    def show(v):
        if isinstance(v, bool):
            return "TRUE" if v else "FALSE"
        if isinstance(v, str) and v.startswith("="):
            return v
        if isinstance(v, float) and v == int(v):
            return str(int(v))
        return str(v)

    return ", ".join(f"{k} = {show(v)}" for k, v in cells.items())
