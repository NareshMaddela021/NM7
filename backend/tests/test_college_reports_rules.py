"""College Dashboard reports (Plan C, C5), pure parts: the student CSV rows (formula-safe), the NAAC / NIRF-friendly
stats (counts only, labelled as nm7 activity data), top performers, the weekly email's timing, numbers and wording
(counts and names only), and the readiness report PDF. No database; made-up people only."""

import csv
import io
from datetime import datetime

from pypdf import PdfReader

from app.college import dashboard_rules as D
from app.college import reports_pdf
from app.college import reports_rules as RR
from app.core.time import IST
from app.orgs import emails

TODAY = "2026-12-09"


def fact(name, branch, overall, active=True, week=10, total=100, scores=None, batch=2027, last=TODAY):
    snap = {"day": TODAY, "scores": scores or {}, "overall": overall, "points": {"total": total, "week": week}}
    person = {"user_id": f"u-{name}", "name": name, "branch": branch, "batch": batch, "group": "B.Tech 2027"}
    return {
        "person": person, "user_id": person["user_id"], "name": name, "branch": branch, "snap": snap,
        "overall": overall, "weekAgo": None, "lastActive": last if active else None, "active": active,
        "weekPoints": week, "atRisk": not active or (overall is not None and overall < 40),
    }  # fmt: skip


def view_of(fs, seats=100):
    return {"fs": fs, "seats": seats, "numbers": D.numbers(fs, seats), "bar": D.bar(fs), "grid": D.grid(fs),
            "trend": [{"day": f"2026-{10 + i // 5:02d}-{1 + (i * 7) % 28:02d}", "avg": 40 + i, "n": len(fs)}
                      for i in range(8)], "small": False}  # fmt: skip


def test_student_row_is_formula_safe_and_complete():
    f = fact('=HYPERLINK("x")', "+CSE", 35, scores={"aptitude": 30, "coding": 41, "sql": None}, week=7, total=250)
    plan = ({"days": [1] * 14}, {"pct": 45, "day": 6, "status": "active"})
    sprint = ({"company": "@TCS", "drive_date": "2027-01-10"}, {"pct": 40, "behind": True})
    chips = [{"key": "weak", "label": "Aptitude 30"}, {"key": "no_resume", "label": "No resume"}]
    row = RR.student_row(f, chips, "-NM7X", plan, [sprint])
    assert len(row) == len(RR.CSV_HEAD) == 18
    assert row[0] == '\'=HYPERLINK("x")' and row[1] == "'+CSE" and row[4] == "'-NM7X"
    assert row[5:10] == [30, 41, "", "", ""]  # aptitude, coding, sql (none), resume, interview
    assert row[10] == 35 and row[11] == "Getting started" and row[12] == 250 and row[13] == 7
    assert row[14] == TODAY and row[15] == "Aptitude 30; No resume"
    assert row[16] == "45% done, day 6 of 14"
    assert row[17] == "'@TCS, drive 2027-01-10: 40% done, behind"
    # every text cell that could start a formula is quoted, after writing too
    buf = io.StringIO()
    csv.writer(buf).writerows([list(RR.CSV_HEAD), row])
    for cell_ in list(csv.reader(io.StringIO(buf.getvalue())))[1]:
        assert cell_[:1] not in ("=", "+", "-", "@", "\t", "\r")
    never = RR.student_row(fact("Asha", "", None, active=False), [{"label": "No activity yet"}], None, None, [])
    assert never[10] == "" and never[11] == "Not enough data yet" and never[14] == "Never" and never[16:] == ["", ""]


def test_plan_text_finished_and_sort_rows():
    assert RR.plan_text(({"days": []}, {"pct": 100, "day": 15, "status": "finished"})) == "100% done, finished"
    fs = [fact("Zoya", "ECE", 50), fact("anil", "CSE", 60), fact("Bala", "", 70), fact("Chitra", "cse", 80)]
    assert [f["name"] for f in RR.sort_rows(fs)] == ["anil", "Chitra", "Zoya", "Bala"]


def test_stats_counts_only_and_labelled():
    fs = [fact("A", "CSE", 80), fact("B", "CSE", 62, active=False), fact("C", "ECE", 45), fact("D", "ECE", None),
          fact("E", "", 30)]  # fmt: skip
    acts = {"recent": 40, "year": 300, "days": 90, "plans": 2, "sprints": 3}
    s = RR.stats(fs, 120, acts)
    assert (s["students"], s["seats"], s["active"], s["activePct"], s["ready"], s["readyPct"]) == (5, 120, 4, 80, 1, 20)
    assert [(b["key"], b["n"]) for b in s["bands"]] == [("ready", 1), ("on_track", 1), ("building", 1),
                                                       ("starting", 1), ("no_data", 1)]  # fmt: skip
    assert [d["dept"] for d in s["departments"]] == ["CSE", "ECE", "Not given"]
    cse = s["departments"][0]
    assert cse == {"dept": "CSE", "students": 2, "active": 1, "ready": 1, "readyPct": 50, "avg": 71}
    assert s["departments"][1]["avg"] == 45 and s["activities"] == acts
    assert "not official placement figures" in s["note"]
    text = repr(s)
    assert not any(name in text for name in ("'A'", "'B'", "u-A"))  # no names or ids in the stats
    rows = RR.stats_rows(s, "=Evil College · 2026-12-09")
    assert rows[0] == ["'=Evil College · 2026-12-09"] and "not official" in rows[1][0]
    assert ["Placement-ready %", 20] in rows and ["Licence seats", 120] in rows
    assert rows[-3:] == [["CSE", 2, 1, 1, 50, 71], ["ECE", 2, 2, 0, 0, 45], ["Not given", 1, 1, 0, 0, 30]]
    assert RR.stats([], None, acts)["readyPct"] == 0


def test_top_performers():
    fs = [fact("Ravi", "CSE", 80, total=10), fact("Asha", "ECE", 80, total=50), fact("Kiran", "CSE", 90),
          fact("None", "CSE", None), fact("Mo", "", 20)]  # fmt: skip
    top = RR.top_performers(fs, 3)
    assert [t["name"] for t in top] == ["Kiran", "Asha", "Ravi"]
    assert top[1] == {"name": "Asha", "dept": "ECE", "overall": 80, "points": 50}
    assert RR.top_performers(fs)[-1]["dept"] == "Not given"


def ist(y, m, d, h, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=IST)


def test_weekly_due_monday_9am_ist_to_wednesday_daytime():
    assert RR.weekly_due(ist(2026, 12, 7, 8, 59)) is None  # Monday before 9 AM
    assert RR.weekly_due(ist(2026, 12, 7, 9, 0)) == "2026-W50"
    assert RR.weekly_due(ist(2026, 12, 7, 20, 59)) == "2026-W50"
    assert RR.weekly_due(ist(2026, 12, 7, 21, 0)) is None  # never at night
    assert RR.weekly_due(ist(2026, 12, 8, 3, 0)) is None
    assert RR.weekly_due(ist(2026, 12, 9, 10, 0)) == "2026-W50"  # a missed Monday is caught up
    assert RR.weekly_due(ist(2026, 12, 10, 10, 0)) is None  # Thursday: not this week any more
    assert RR.weekly_due(ist(2026, 12, 13, 12, 0)) is None
    assert RR.last_week(ist(2026, 12, 7, 9, 0)) == "2026-W49"
    assert RR.weekly_due(datetime(2026, 12, 7, 3, 30, tzinfo=IST).astimezone(IST)) is None


def test_weekly_summary_changes_and_email_has_no_individual_scores():
    fs = [fact("Kiran Kumar", "CSE", 91), fact("Asha", "ECE", 78), fact("Ravi", "CSE", 33, week=0),
          fact("Mo", "MECH", 55), fact("Lata", "", 60), fact("Neha", "CSE", 50), fact("Om", "ECE", 52),
          fact("Pooja", "ECE", 54)]  # fmt: skip
    v = view_of(fs)
    before = {"joined": 4, "active": 5, "ready": 1, "atRisk": 2, "weekPoints": 20}
    s = RR.weekly_summary(v, before, RR.top_performers(fs))
    assert s["numbers"]["joined"] == 8 and s["changes"]["joined"] == 4 and s["changes"]["atRisk"] == -1
    # MECH has one student (its average would be Mo's score) and "Not given" is never a top department
    assert s["departments"] == [{"dept": "ECE", "avg": 61, "n": 3}, {"dept": "CSE", "avg": 58, "n": 3}]
    assert s["names"] == ["Kiran Kumar", "Asha", "Lata"]
    lines = RR.email_lines(s)
    text = "\n".join(lines)
    assert "Students sharing with the college: 8 of 100 seats (up 4 from last week)" in text
    assert "Top departments by average readiness: ECE (61), CSE (58)" in text
    assert "At risk (below 40, or inactive 7+ days): 1 (down 1 from last week)" in text
    assert "Top performers: Kiran Kumar, Asha, Lata" in text
    for name in ("Kiran Kumar", "Asha", "Lata"):  # names only: no student's own score next to a name
        line = next(x for x in lines if x.startswith("Top performers"))
        assert f"{name} (" not in line
    assert "91" not in text and "78" not in text and "55" not in text
    first = RR.weekly_summary(v, None, [])
    assert first["changes"]["joined"] is None and "from last week" not in RR.email_lines(first)[0]
    m = emails.readiness_weekly(
        "tpo@example.com", "Lakshmi Rao", "Sri Venkateswara College", lines, "https://nm7.si/org/o1/dashboard"
    )
    assert m.subject == "Sri Venkateswara College: placement readiness this week"
    assert "Hi Lakshmi" in m.text and "https://nm7.si/org/o1/dashboard" in m.text and "not official" in m.text
    assert "Turn it off on the Dashboard" in m.text and "<li>" in m.html and "WhatsApp" not in m.text


def test_reports_module_never_touches_whatsapp_or_sms():
    import inspect

    from app.college import reports

    src = inspect.getsource(reports) + inspect.getsource(RR)
    for word in ("college.reminders", "GATEWAY", "wa_link", "sms_link", "whatsapp"):
        assert word not in src.replace("never WhatsApp or SMS", "")


def text_of(pdf):
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


def test_report_pdf_has_every_part_and_fits_one_page():
    fs = [
        fact(
            f"Student {i}",
            ["CSE", "ECE", "MECH", "IT"][i % 4],
            30 + i * 3,
            scores={"aptitude": 40 + i, "coding": 50, "sql": None, "resume": 70, "interview": 80},
        )
        for i in range(20)
    ]
    top = RR.top_performers(fs)
    pdf = reports_pdf.render("Sri Venkateswara College · All groups · Batch 2027", TODAY, view_of(fs), top)
    assert pdf[:4] == b"%PDF"
    reader = PdfReader(io.BytesIO(pdf))
    assert len(reader.pages) == 1  # a laptop / A4 friendly single page for a normal college view
    t = text_of(pdf)
    for part in ("Placement readiness report", "Students sharing", "Departments and skills", "How ready they are",
                 "at risk", "Readiness over 8 weeks", "Top performers", "not official placement figures",
                 "Student 19", "09 Dec 2026", "Batch 2027"):  # fmt: skip
        assert part in t, part
    assert "Student 0" not in t.split("Top performers")[1]  # only the top 5 are named
    empty = text_of(reports_pdf.render("X", TODAY, {**view_of([]), "trend": [{"day": TODAY, "avg": None, "n": 0}]}, []))
    assert "No snapshots in these 8 weeks yet." in empty and "No student has an Overall score yet." in empty
