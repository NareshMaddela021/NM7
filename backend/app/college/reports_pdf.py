"""The printable readiness report (Plan C, C5): one A4 PDF of the Dashboard view the TPO picked (group, batch,
department). Drawn on the server with the same PDF helper as invoices and the placement report (app/billing/pdf.py,
fpdf2), so nothing is added to the web app. Key numbers, the department x skill grid, the ready bar, the 8-week trend,
the at-risk count and the top performers. Colours always come with the number and a legend."""

from datetime import date
from typing import Any

from fpdf.enums import XPos, YPos

from app.billing.pdf import _Doc
from app.college import dashboard_rules as D
from app.college import reports_rules as RR

W = 182  # usable width (A4 minus 14 mm margins)
BAND_FILL = {"ready": (200, 230, 201), "on_track": (225, 240, 205), "building": (255, 236, 179),
             "starting": (255, 205, 210), "no_data": (238, 238, 238)}  # fmt: skip
STATUS_FILL = {"at_risk": (229, 115, 115), "needs_work": (255, 202, 40), "almost": (156, 204, 101),
               "ready": (67, 160, 71), "no_data": (189, 189, 189)}  # fmt: skip
STATUS_ORDER = ("at_risk", "ready", "almost", "needs_work", "no_data")
LINE = (60, 90, 160)


def _day(day: str) -> str:
    return date.fromisoformat(day).strftime("%d %b %Y")


def _short(day: str) -> str:
    return date.fromisoformat(day).strftime("%d %b")


def _num(v: Any) -> str:
    return "–" if v is None else f"{v:,}" if isinstance(v, int) else str(v)


def _h(pdf: _Doc, title: str) -> None:
    pdf.ln(2)
    pdf.line_text(title, 11, bold=True, h=6)


def _numbers(pdf: _Doc, n: dict[str, Any]) -> None:
    change = n["avgChange"]
    ch = "no score from a week ago" if change is None else "same as last week" if change == 0 else (
        f"{'up' if change > 0 else 'down'} {abs(change)} from last week")  # fmt: skip
    tiles = [
        ("Students sharing", _num(n["joined"]), f"of {n['seats']:,} seats" if n["seats"] else "no seat limit"),
        ("Active this week", _num(n["active"]), f"{RR.pct(n['active'], n['joined'])}% practised in 7 days"),
        ("Average readiness", "–" if n["avg"] is None else f"{n['avg']}/100", ch),
        ("Placement-ready", _num(n["ready"]), "Overall 75 or more"),
        ("At risk", _num(n["atRisk"]), "below 40, or inactive 7+ days"),
        ("Points this week", _num(n["weekPoints"]), "earned since Monday"),
    ]
    w, h, gap = (W - 2 * 4) / 3, 19, 4
    x0, y0 = pdf.l_margin, pdf.get_y()
    for i, (label, value, sub) in enumerate(tiles):
        x, y = x0 + (i % 3) * (w + gap), y0 + (i // 3) * (h + 3)
        pdf.set_draw_color(210, 210, 210)
        pdf.rect(x, y, w, h)
        pdf.set_xy(x + 3, y + 2)
        pdf.set_font("main", "", 8)
        pdf.cell(w - 6, 4, label)
        pdf.set_xy(x + 3, y + 6.5)
        pdf.set_font("main", "B", 14)
        pdf.cell(w - 6, 6.5, value)
        pdf.set_xy(x + 3, y + 13.5)
        pdf.set_font("main", "", 7)
        pdf.cell(w - 6, 4, sub)
    pdf.set_xy(x0, y0 + 2 * (h + 3) + 1)


def _grid(pdf: _Doc, grid: dict[str, Any]) -> None:
    cols = grid["columns"]
    widths = [44] + [17.5] * len(cols) + [W - 44 - 17.5 * len(cols)]
    pdf.set_font("main", "B", 8)
    pdf.set_fill_color(245, 245, 245)
    for head, w in zip(["Department", *[c["name"] for c in cols], "Avg points"], widths, strict=True):
        pdf.cell(w, 6, head, border=1, fill=True, align="C" if head != "Department" else "L")
    pdf.ln(6)
    rows = [*grid["rows"], *([grid["total"]] if grid["total"] and len(grid["rows"]) > 1 else [])]
    for r in rows:
        pdf.set_font("main", "B" if r["dept"] == D.ALL_DEPTS else "", 8)
        pdf.cell(widths[0], 5.6, f"{r['dept'][:28]} ({r['n']})", border=1)
        for c, w in zip(cols, widths[1:-1], strict=True):
            cell = r["cells"][c["key"]]
            pdf.set_fill_color(*BAND_FILL.get(cell["band"], BAND_FILL["no_data"]))
            pdf.cell(w, 5.6, "–" if cell["score"] is None else str(cell["score"]), border=1, fill=True, align="C")
        pdf.cell(widths[-1], 5.6, _num(r["points"]), border=1, align="C")
        pdf.ln(5.6)
    pdf.set_font("main", "", 7)
    legend = "Colours: below 40 red · 40–59 amber · 60–74 light green · 75+ green · grey and – = not enough data."
    pdf.multi_cell(0, 4, legend, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _bar(pdf: _Doc, bar: list[dict[str, Any]]) -> None:
    by = {b["key"]: b for b in bar}
    total = sum(b["n"] for b in bar)
    x, y = pdf.l_margin, pdf.get_y()
    if total:
        for k in STATUS_ORDER:
            n = by.get(k, {}).get("n", 0)
            if n:
                w = W * n / total
                pdf.set_fill_color(*STATUS_FILL[k])
                pdf.rect(x, y, w, 6, style="F")
                x += w
    else:
        pdf.set_draw_color(210, 210, 210)
        pdf.rect(x, y, W, 6)
    pdf.set_xy(pdf.l_margin, y + 8)
    pdf.set_font("main", "", 8)
    for k in STATUS_ORDER:
        b = by.get(k)
        if not b or (k == "no_data" and not b["n"]):
            continue
        cx = pdf.get_x()
        pdf.set_fill_color(*STATUS_FILL[k])
        pdf.rect(cx, pdf.get_y() + 1, 3, 3, style="F")
        pdf.set_x(cx + 4)
        pdf.cell(32, 5, f"{b['label']}: {b['n']}")
    pdf.ln(7)


def _trend(pdf: _Doc, trend: list[dict[str, Any]]) -> None:
    has = [p for p in trend if p["avg"] is not None]
    if not has:
        pdf.line_text("No snapshots in these 8 weeks yet.", 8.5)
        return
    x0, y0, w, h = pdf.l_margin + 10, pdf.get_y() + 2, W - 14, 38
    y = lambda v: y0 + h * (1 - v / 100)  # noqa: E731
    pdf.set_font("main", "", 7)
    pdf.set_draw_color(225, 225, 225)
    for v in (0, 40, 60, 75, 100):
        pdf.line(x0, y(v), x0 + w, y(v))
        pdf.set_xy(x0 - 9, y(v) - 2)
        pdf.cell(8, 4, str(v), align="R")
    step = w / max(1, len(trend) - 1)
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.6)
    prev = None
    for i, p in enumerate(trend):
        if p["avg"] is None:
            prev = None
            continue
        pt = (x0 + i * step, y(p["avg"]))
        if prev:
            pdf.line(*prev, *pt)
        pdf.circle(pt[0], pt[1], 0.9, style="D")  # a small ring on each week
        prev = pt
    pdf.set_line_width(0.2)
    for i, p in enumerate(trend):
        pdf.set_xy(x0 + i * step - 8, y0 + h + 1)
        pdf.cell(16, 4, _short(p["day"]), align="C")
    pdf.set_xy(pdf.l_margin, y0 + h + 6)
    vals = " · ".join(f"{_short(p['day'])}: {'–' if p['avg'] is None else p['avg']}" for p in trend)
    pdf.set_font("main", "", 7)
    pdf.multi_cell(0, 3.8, f"Average Overall each week: {vals}.", new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _top(pdf: _Doc, top: list[dict[str, Any]]) -> None:
    if not top:
        pdf.line_text("No student has an Overall score yet.", 8.5)
        return
    widths = [10, 80, 50, 20, W - 160]
    pdf.set_font("main", "B", 8)
    for head, w in zip(["#", "Name", "Department", "Overall", "Points"], widths, strict=True):
        pdf.cell(w, 6, head, border="B")
    pdf.ln(6)
    pdf.set_font("main", "", 8.5)
    for i, t in enumerate(top, 1):
        for v, w in zip([i, t["name"][:48], t["dept"][:30], t["overall"], _num(t["points"])], widths, strict=True):
            pdf.cell(w, 5.4, str(v))
        pdf.ln(5.4)


def render(label: str, today: str, v: dict[str, Any], top: list[dict[str, Any]]) -> bytes:
    """The report as PDF bytes. v: reports.view(); top: reports_rules.top_performers()."""
    pdf = _Doc()
    pdf.set_title("Placement readiness report")
    pdf.set_creator("Nm7")
    pdf.line_text("Placement readiness report", 15, bold=True, h=7)
    pdf.line_text(f"{label} · {_day(today)}", 9)
    pdf.set_font("main", "", 7.5)
    pdf.multi_cell(0, 4, "Only students who joined and agreed to share with the college. " + RR.NOTE,
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)  # fmt: skip
    pdf.ln(2)
    n = v["numbers"]
    _numbers(pdf, n)
    if v["small"]:
        small = f"Fewer than {D.SMALL_GROUP} students in this view, so these numbers describe very few people."
        pdf.line_text(small, 7.5)
    _h(pdf, "Departments and skills (average score)")
    _grid(pdf, v["grid"])
    _h(pdf, f"How ready they are · at risk: {n['atRisk']}")
    _bar(pdf, v["bar"])
    _h(pdf, "Readiness over 8 weeks")
    _trend(pdf, v["trend"])
    _h(pdf, "Top performers (highest Overall)")
    _top(pdf, top)
    pdf.ln(3)
    pdf.set_font("main", "", 7)
    pdf.multi_cell(0, 3.8, "Confidential: for the college's placement office. A score is never used to reject anyone.",
                   new_x=XPos.LMARGIN, new_y=YPos.NEXT)  # fmt: skip
    return bytes(pdf.output())
