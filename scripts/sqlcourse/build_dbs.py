#!/usr/bin/env python3
"""Build the 7 sample databases of the SQL course (course mode, PR CM2).

Writes, for each database id (college, hospital, company, shop, bank, food,
cricket):

  frontend/src/content/sqlcourse/db/<id>.sql        CREATE TABLE + INSERT (SQLite)
  frontend/src/content/sqlcourse/db/<id>.meta.json  {id, title, description, rules,
                                                     tables:[{name, columns:[{name,
                                                     type, pk?, fk?}]}], links}

The CREATE statements and the meta file come from the same table spec, and
every file is loaded into sqlite3 here (foreign keys on) before it is written,
so the meta always matches the real schema.

All names (people, colleges, hospitals, companies, shops, restaurants, teams)
are fictional. Standard library only and fully deterministic: one
random.Random(seed) per database, no current-date calls.

Usage:  python3 scripts/sqlcourse/build_dbs.py
"""

import datetime as dtm
import json
import os
import random
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "frontend", "src", "content", "sqlcourse", "db")

FIRST = [
    "Aarav",
    "Ananya",
    "Rahul",
    "Sneha",
    "Kiran",
    "Divya",
    "Arjun",
    "Priya",
    "Vikram",
    "Lakshmi",
    "Ravi",
    "Meera",
    "Suresh",
    "Kavya",
    "Naveen",
    "Pooja",
    "Sai",
    "Harini",
    "Manoj",
    "Swathi",
    "Rohit",
    "Bhavana",
    "Ajay",
    "Sravani",
    "Teja",
    "Nikhil",
    "Keerthi",
    "Varun",
    "Anjali",
    "Deepak",
    "Sahithi",
    "Gopi",
    "Ishita",
    "Karthik",
    "Mounika",
    "Pranav",
    "Ramya",
    "Siddharth",
    "Tanvi",
    "Yash",
    "Charan",
    "Gayatri",
    "Hemanth",
    "Jyothi",
    "Lokesh",
    "Neha",
    "Omkar",
    "Pavani",
    "Rakesh",
    "Sindhu",
]
LAST = [
    "Reddy",
    "Sharma",
    "Rao",
    "Naidu",
    "Verma",
    "Iyer",
    "Kumar",
    "Patel",
    "Varma",
    "Gupta",
    "Menon",
    "Joshi",
    "Chowdary",
    "Pillai",
    "Das",
    "Nair",
    "Singh",
    "Kulkarni",
    "Shetty",
    "Mehta",
]
CITIES = ["Hyderabad", "Vijayawada", "Warangal", "Bengaluru", "Chennai", "Pune", "Visakhapatnam", "Guntur"]


def q(v):
    """A SQLite literal."""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def day(d0, n):
    return (d0 + dtm.timedelta(days=n)).isoformat()


class Db:
    def __init__(self, dbid, title, description, rules, seed):
        self.id = dbid
        self.title = title
        self.description = description
        self.rules = rules
        self.r = random.Random(seed)
        self.tables = []  # [(name, [(col, type, pk, fk)])]
        self.rows = {}

    def table(self, name, cols):
        self.tables.append((name, cols))
        self.rows[name] = []

    def add(self, name, *row):
        self.rows[name].append(row)

    def names(self, n):
        """n distinct fictional full names."""
        out = []
        seen = set()
        while len(out) < n:
            nm = f"{self.r.choice(FIRST)} {self.r.choice(LAST)}"
            if nm not in seen:
                seen.add(nm)
                out.append(nm)
        return out

    def sql(self):
        lines = [f"-- {self.title} sample database (SQL course). Fictional data."]
        for name, cols in self.tables:
            parts = []
            for c, t, pk, fk in cols:
                s = f"{c} {t}"
                if pk:
                    s += " PRIMARY KEY"
                if fk:
                    ft, fc = fk.split(".")
                    s += f" REFERENCES {ft}({fc})"
                parts.append(s)
            lines.append(f"CREATE TABLE {name} (\n  " + ",\n  ".join(parts) + "\n);")
        for name, _ in self.tables:
            rows = self.rows[name]
            for k in range(0, len(rows), 20):
                chunk = rows[k : k + 20]
                vals = ",\n  ".join("(" + ", ".join(q(v) for v in row) + ")" for row in chunk)
                lines.append(f"INSERT INTO {name} VALUES\n  {vals};")
        return "\n".join(lines) + "\n"

    def meta(self):
        tables = []
        links = []
        for name, cols in self.tables:
            out = []
            for c, t, pk, fk in cols:
                col = {"name": c, "type": t}
                if pk:
                    col["pk"] = True
                if fk:
                    col["fk"] = fk
                    links.append({"from": f"{name}.{c}", "to": fk, "verb": DIAGRAM[self.id]["verbs"][f"{name}.{c}"]})
                out.append(col)
            tables.append({"name": name, "columns": out})
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "rules": self.rules,
            "tables": tables,
            "links": links,
            "layout": {t: list(at) for t, at in DIAGRAM[self.id]["layout"].items()},
        }


# The diagram in the Database box (DatabaseBox.jsx): where each table box sits ([column, row] on a small grid, so
# most links are straight across or straight down) and the short verb in the diamond on each link (by foreign key).
DIAGRAM = {
    "college": {
        "layout": {"departments": (0, 0), "students": (1, 0), "courses": (0, 1), "marks": (1, 1)},
        "verbs": {"students.dept": "has", "courses.dept": "runs", "marks.student_id": "gets", "marks.course_id": "for"},
    },
    "hospital": {
        "layout": {"patients": (0, 0), "appointments": (1, 0), "doctors": (2, 0), "admissions": (1, 1)},
        "verbs": {
            "appointments.patient_id": "books",
            "appointments.doctor_id": "sees",
            "admissions.patient_id": "stays",
            "admissions.doctor_id": "treats",
        },
    },
    "company": {
        "layout": {
            "salaries": (0, 0),
            "employees": (1, 0),
            "departments": (2, 0),
            "project_assignments": (1, 1),
            "projects": (2, 1),
        },
        "verbs": {
            "employees.dept_id": "has",
            "employees.manager_id": "manages",
            "salaries.emp_id": "earns",
            "projects.dept_id": "owns",
            "projects.lead_id": "leads",
            "project_assignments.project_id": "has",
            "project_assignments.emp_id": "on",
        },
    },
    "shop": {
        "layout": {"customers": (0, 0), "orders": (1, 0), "order_items": (1, 1), "products": (2, 1)},
        "verbs": {"orders.customer_id": "places", "order_items.order_id": "has", "order_items.product_id": "for"},
    },
    "bank": {
        "layout": {"loans": (0, 0), "customers": (1, 0), "accounts": (2, 0), "transactions": (2, 1)},
        "verbs": {"accounts.customer_id": "opens", "transactions.account_id": "has", "loans.customer_id": "takes"},
    },
    "food": {
        "layout": {"restaurants": (0, 0), "menu_items": (1, 0), "deliveries": (0, 1), "riders": (1, 1)},
        "verbs": {
            "menu_items.restaurant_id": "sells",
            "deliveries.restaurant_id": "gets",
            "deliveries.item_id": "in",
            "deliveries.rider_id": "rides",
        },
    },
    "cricket": {
        "layout": {"teams": (0, 0), "players": (1, 0), "matches": (0, 1), "scores": (1, 1)},
        "verbs": {
            "players.team_id": "has",
            "matches.team1_id": "plays",
            "matches.team2_id": "plays",
            "matches.winner_id": "plays",
            "scores.match_id": "has",
            "scores.player_id": "gets",
        },
    },
}


def C(name, typ, pk=False, fk=None):
    return (name, typ, pk, fk)


# --------------------------------------------------------------------------
# College
# --------------------------------------------------------------------------


def college():
    db = Db(
        "college",
        "College",
        "A college: its departments, the students in each department, the courses they take and their exam marks.",
        [
            "A department has many students.",
            "A department runs many courses.",
            "A student gets many marks, one per course and exam.",
            "A course has many marks.",
        ],
        101,
    )
    db.table(
        "departments",
        [
            C("dept", "TEXT", pk=True),
            C("name", "TEXT"),
            C("building", "TEXT"),
            C("head", "TEXT"),
            C("started_year", "INTEGER"),
        ],
    )
    db.table(
        "students",
        [
            C("student_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("dept", "TEXT", fk="departments.dept"),
            C("year", "INTEGER"),
            C("city", "TEXT"),
            C("gender", "TEXT"),
            C("cgpa", "REAL"),
            C("email", "TEXT"),
            C("joined_on", "TEXT"),
        ],
    )
    db.table(
        "courses",
        [
            C("course_id", "INTEGER", pk=True),
            C("title", "TEXT"),
            C("dept", "TEXT", fk="departments.dept"),
            C("credits", "INTEGER"),
            C("semester", "INTEGER"),
        ],
    )
    db.table(
        "marks",
        [
            C("mark_id", "INTEGER", pk=True),
            C("student_id", "INTEGER", fk="students.student_id"),
            C("course_id", "INTEGER", fk="courses.course_id"),
            C("exam", "TEXT"),
            C("score", "INTEGER"),
            C("exam_date", "TEXT"),
        ],
    )
    depts = [
        ("CSE", "Computer Science", "Block A", "Dr. Padma Rao", 1998),
        ("ECE", "Electronics and Communication", "Block B", "Dr. Venkat Iyer", 1998),
        ("MECH", "Mechanical", "Block C", "Dr. Sunil Naidu", 2001),
        ("CIVIL", "Civil", "Block C", "Dr. Asha Menon", 2003),
        ("EEE", "Electrical", "Block B", "Dr. Ramesh Varma", 2005),
        ("IT", "Information Technology", "Block A", "Dr. Kavitha Shetty", 2010),
        ("AIML", "AI and Machine Learning", "Block D", "Dr. Farhan Ali", 2021),
    ]
    for d in depts:
        db.add("departments", *d)
    # AIML has no students yet (a department with no students, for LEFT JOIN)
    weights = ["CSE"] * 4 + ["ECE"] * 3 + ["MECH"] * 2 + ["CIVIL"] * 2 + ["EEE"] * 2 + ["IT"] * 3
    names = db.names(42)
    students = []
    for i, nm in enumerate(names, start=1):
        dept = db.r.choice(weights)
        year = db.r.choice([1, 2, 3, 4])
        city = db.r.choice(CITIES)
        gender = db.r.choice(["F", "M"])
        cgpa = round(db.r.uniform(5.6, 9.8), 2)
        email = None if db.r.random() < 0.12 else nm.lower().replace(" ", ".") + "@college.example"
        joined = dtm.date(2025 - year, 8, 1) + dtm.timedelta(days=db.r.randint(0, 25))
        db.add("students", i, nm, dept, year, city, gender, cgpa, email, joined.isoformat())
        students.append((i, dept, year))
    courses = [
        ("Programming in C", "CSE", 4, 1),
        ("Data Structures", "CSE", 4, 3),
        ("Database Systems", "CSE", 3, 5),
        ("Operating Systems", "CSE", 3, 5),
        ("Digital Electronics", "ECE", 4, 3),
        ("Signals and Systems", "ECE", 3, 4),
        ("Thermodynamics", "MECH", 4, 3),
        ("Machine Drawing", "MECH", 2, 2),
        ("Surveying", "CIVIL", 3, 3),
        ("Structural Analysis", "CIVIL", 4, 5),
        ("Electrical Machines", "EEE", 4, 4),
        ("Power Systems", "EEE", 3, 6),
        ("Web Technologies", "IT", 3, 4),
        ("Computer Networks", "IT", 3, 5),
        ("Engineering Mathematics", "CSE", 4, 1),
        ("Deep Learning", "AIML", 3, 7),
    ]
    for k, c in enumerate(courses, start=1):
        db.add("courses", k, *c)
    by_dept = {}
    for k, c in enumerate(courses, start=1):
        by_dept.setdefault(c[1], []).append(k)
    mid = 0
    for sid, dept, _year in students:
        own = by_dept[dept]
        picks = sorted(set(db.r.sample(own, min(2, len(own))) + [15]))  # everyone takes maths
        for cid in picks:
            for exam, date in (("Mid", "2025-09-22"), ("Final", "2025-12-08")):
                mid += 1
                base = db.r.randint(38, 96)
                score = None if db.r.random() < 0.04 else base  # absent: no score
                d = dtm.date.fromisoformat(date) + dtm.timedelta(days=cid % 5)
                db.add("marks", mid, sid, cid, exam, score, d.isoformat())
    return db


# --------------------------------------------------------------------------
# Hospital
# --------------------------------------------------------------------------


def hospital():
    db = Db(
        "hospital",
        "Hospital",
        "A city hospital: its doctors, patients, appointments and ward admissions"
        " (a patient still in the ward has no discharge date).",
        [
            "A patient books many appointments.",
            "A doctor sees many appointments.",
            "A patient can be admitted many times; each admission has one doctor in charge.",
            "An admission with no discharged_on (NULL) means the patient is still in the ward.",
        ],
        202,
    )
    db.table(
        "doctors",
        [
            C("doctor_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("specialty", "TEXT"),
            C("fee", "REAL"),
            C("phone", "TEXT"),
            C("joined_on", "TEXT"),
        ],
    )
    db.table(
        "patients",
        [
            C("patient_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("gender", "TEXT"),
            C("birth_date", "TEXT"),
            C("city", "TEXT"),
            C("phone", "TEXT"),
            C("blood_group", "TEXT"),
            C("insurance", "TEXT"),
        ],
    )
    db.table(
        "appointments",
        [
            C("appointment_id", "INTEGER", pk=True),
            C("patient_id", "INTEGER", fk="patients.patient_id"),
            C("doctor_id", "INTEGER", fk="doctors.doctor_id"),
            C("appt_date", "TEXT"),
            C("appt_time", "TEXT"),
            C("status", "TEXT"),
            C("reason", "TEXT"),
        ],
    )
    db.table(
        "admissions",
        [
            C("admission_id", "INTEGER", pk=True),
            C("patient_id", "INTEGER", fk="patients.patient_id"),
            C("doctor_id", "INTEGER", fk="doctors.doctor_id"),
            C("ward", "TEXT"),
            C("admitted_on", "TEXT"),
            C("discharged_on", "TEXT"),
            C("bill_amount", "REAL"),
        ],
    )
    specs = [
        ("Cardiology", 800.0),
        ("Orthopaedics", 700.0),
        ("Paediatrics", 500.0),
        ("General Medicine", 400.0),
        ("Dermatology", 600.0),
        ("Neurology", 900.0),
        ("ENT", 450.0),
        ("Gynaecology", 650.0),
        ("General Medicine", 400.0),
        ("Cardiology", 1000.0),
        ("Orthopaedics", 750.0),
        ("Psychiatry", 850.0),
    ]
    dnames = db.names(len(specs))
    for i, (sp, fee) in enumerate(specs, start=1):
        phone = None if i in (4, 9) else f"98{db.r.randint(10000000, 99999999)}"
        db.add("doctors", i, "Dr. " + dnames[i - 1], sp, fee, phone, day(dtm.date(2012, 1, 1), db.r.randint(0, 4000)))
    pnames = db.names(45)
    groups = ["A+", "B+", "O+", "AB+", "A-", "O-", "B-"]
    for i, nm in enumerate(pnames, start=1):
        bd = day(dtm.date(1948, 1, 1), db.r.randint(0, 27000))
        phone = None if db.r.random() < 0.15 else f"9{db.r.randint(100000000, 999999999)}"
        blood = None if db.r.random() < 0.2 else db.r.choice(groups)
        ins = None if db.r.random() < 0.35 else db.r.choice(["Star Cover", "Arogya Plus", "Govt Scheme"])
        db.add("patients", i, nm, db.r.choice(["F", "M"]), bd, db.r.choice(CITIES[:5]), phone, blood, ins)
    reasons = [
        "Fever",
        "Chest pain",
        "Back pain",
        "Follow-up",
        "Skin rash",
        "Headache",
        "Check-up",
        "Knee pain",
        "Cough",
        None,
    ]
    times = ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "14:00", "14:30", "15:00", "16:00", "17:30"]
    d0 = dtm.date(2025, 6, 2)
    for i in range(1, 91):
        st = db.r.choices(["Completed", "Cancelled", "No-show", "Booked"], [70, 12, 8, 10])[0]
        n = db.r.randint(0, 150) if st != "Booked" else db.r.randint(160, 185)
        db.add(
            "appointments",
            i,
            db.r.randint(1, 45),
            db.r.randint(1, 12),
            day(d0, n),
            db.r.choice(times),
            st,
            db.r.choice(reasons),
        )
    wards = ["General", "ICU", "Private", "Children", "Maternity"]
    a0 = dtm.date(2025, 5, 10)
    adm = 0
    for _ in range(24):
        adm += 1
        start = db.r.randint(0, 200)
        stay = db.r.randint(1, 12)
        admitted = day(a0, start)
        still = adm in (5, 11, 17, 21, 23, 24)
        discharged = None if still else day(a0, start + stay)
        bill = None if still else round(stay * db.r.choice([3500, 4200, 9000, 15000]) + db.r.randint(0, 5000), 2)
        db.add(
            "admissions", adm, db.r.randint(1, 45), db.r.randint(1, 12), db.r.choice(wards), admitted, discharged, bill
        )
    return db


# --------------------------------------------------------------------------
# Company
# --------------------------------------------------------------------------


def company():
    db = Db(
        "company",
        "Company",
        "A software company: its departments, employees (each with a manager), salary history and projects.",
        [
            "A department has many employees.",
            "An employee has one manager, who is also an employee (manager_id points back to employees)."
            " The CEO has no manager.",
            "An employee has many salary rows over time; the current one has no to_date (NULL).",
            "A department owns many projects; a project has one lead.",
            "An employee works on many projects and a project has many employees (through project_assignments).",
        ],
        303,
    )
    db.table(
        "departments",
        [C("dept_id", "INTEGER", pk=True), C("name", "TEXT"), C("location", "TEXT"), C("budget", "REAL")],
    )
    db.table(
        "employees",
        [
            C("emp_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("email", "TEXT"),
            C("job_title", "TEXT"),
            C("dept_id", "INTEGER", fk="departments.dept_id"),
            C("manager_id", "INTEGER", fk="employees.emp_id"),
            C("hire_date", "TEXT"),
            C("city", "TEXT"),
        ],
    )
    db.table(
        "salaries",
        [
            C("salary_id", "INTEGER", pk=True),
            C("emp_id", "INTEGER", fk="employees.emp_id"),
            C("amount", "INTEGER"),
            C("from_date", "TEXT"),
            C("to_date", "TEXT"),
        ],
    )
    db.table(
        "projects",
        [
            C("project_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("dept_id", "INTEGER", fk="departments.dept_id"),
            C("lead_id", "INTEGER", fk="employees.emp_id"),
            C("start_date", "TEXT"),
            C("end_date", "TEXT"),
            C("budget", "REAL"),
        ],
    )
    db.table(
        "project_assignments",
        [
            C("assignment_id", "INTEGER", pk=True),
            C("project_id", "INTEGER", fk="projects.project_id"),
            C("emp_id", "INTEGER", fk="employees.emp_id"),
            C("role", "TEXT"),
            C("hours_per_week", "INTEGER"),
        ],
    )
    depts = [
        (1, "Leadership", "Hyderabad", 9000000.0),
        (2, "Engineering", "Hyderabad", 42000000.0),
        (3, "Sales", "Bengaluru", 15000000.0),
        (4, "Finance", "Hyderabad", 6000000.0),
        (5, "Human Resources", "Pune", 4000000.0),
        (6, "Design", "Bengaluru", 7000000.0),
        (7, "Research", "Chennai", 5000000.0),  # no employees yet
    ]
    for d in depts:
        db.add("departments", *d)
    # (title, dept, manager index in this list or None); index = emp_id - 1
    org = [
        ("Chief Executive Officer", 1, None),  # 1  level 1
        ("VP Engineering", 2, 1),  # 2  level 2
        ("VP Sales", 3, 1),  # 3
        ("Chief Financial Officer", 4, 1),  # 4
        ("HR Head", 5, 1),  # 5
        ("Engineering Manager", 2, 2),  # 6  level 3
        ("Engineering Manager", 2, 2),  # 7
        ("Design Manager", 6, 2),  # 8
        ("Sales Manager", 3, 3),  # 9
        ("Sales Manager", 3, 3),  # 10
        ("Accountant", 4, 4),  # 11
        ("HR Executive", 5, 5),  # 12
        ("Tech Lead", 2, 6),  # 13 level 4
        ("Tech Lead", 2, 6),  # 14
        ("Tech Lead", 2, 7),  # 15
        ("Senior Designer", 6, 8),  # 16
        ("Account Executive", 3, 9),  # 17
        ("Account Executive", 3, 9),  # 18
        ("Account Executive", 3, 10),  # 19
        ("Accountant", 4, 4),  # 20
        ("Software Engineer", 2, 13),  # 21 level 5
        ("Software Engineer", 2, 13),  # 22
        ("Software Engineer", 2, 13),  # 23
        ("Software Engineer", 2, 14),  # 24
        ("Software Engineer", 2, 14),  # 25
        ("QA Engineer", 2, 15),  # 26
        ("Software Engineer", 2, 15),  # 27
        ("Designer", 6, 16),  # 28
        ("Designer", 6, 16),  # 29
        ("Sales Trainee", 3, 17),  # 30
        ("Intern", 2, 21),  # 31 level 6
        ("Intern", 2, 24),  # 32
    ]
    pay = {
        "Chief Executive Officer": 450000,
        "VP Engineering": 320000,
        "VP Sales": 280000,
        "Chief Financial Officer": 300000,
        "HR Head": 190000,
        "Engineering Manager": 210000,
        "Design Manager": 170000,
        "Sales Manager": 150000,
        "Accountant": 70000,
        "HR Executive": 55000,
        "Tech Lead": 160000,
        "Senior Designer": 110000,
        "Account Executive": 65000,
        "Software Engineer": 95000,
        "QA Engineer": 75000,
        "Designer": 70000,
        "Sales Trainee": 32000,
        "Intern": 25000,
    }
    names = db.names(len(org))
    hire0 = dtm.date(2014, 4, 1)
    sid = 0
    for i, (title, dept, mgr) in enumerate(org, start=1):
        nm = names[i - 1]
        level_gap = 0 if mgr is None else 200 * i
        hired = dtm.date.fromisoformat(day(hire0, level_gap + db.r.randint(0, 300)))
        if hired > dtm.date(2025, 6, 1):
            hired = dtm.date(2025, 6, 1) - dtm.timedelta(days=db.r.randint(0, 200))
        email = nm.split()[0].lower() + str(i) + "@company.example"
        db.add("employees", i, nm, email, title, dept, mgr, hired.isoformat(), db.r.choice(CITIES[:6]))
        # salary history: a raise every year or two, current row has to_date NULL
        amount = int(pay[title] * db.r.uniform(0.7, 0.8)) // 1000 * 1000
        start = hired
        while True:
            nxt = start + dtm.timedelta(days=db.r.choice([365, 540, 730]))
            sid += 1
            if nxt >= dtm.date(2025, 9, 1):
                final = max(amount, pay[title] + db.r.choice([-5000, 0, 0, 5000, 10000]))
                db.add("salaries", sid, i, final, start.isoformat(), None)
                break
            db.add("salaries", sid, i, amount, start.isoformat(), (nxt - dtm.timedelta(days=1)).isoformat())
            amount = int(amount * db.r.uniform(1.06, 1.15)) // 1000 * 1000
            start = nxt
    projects = [
        (1, "Payments Gateway", 2, 13, "2024-01-15", "2024-11-30", 6500000.0),
        (2, "Mobile App 2.0", 2, 14, "2024-06-01", None, 8200000.0),
        (3, "Data Platform", 2, 15, "2025-02-10", None, 5400000.0),
        (4, "Brand Refresh", 6, 16, "2024-09-01", "2025-03-31", 1800000.0),
        (5, "South Region Push", 3, 9, "2025-01-05", None, 2500000.0),
        (6, "Payroll Revamp", 4, 11, "2025-04-01", None, 900000.0),
        (7, "Hiring Portal", 5, 12, "2023-07-01", "2024-02-28", 700000.0),
        (8, "AI Pilot", 2, 6, "2025-08-01", None, 3000000.0),  # assignments below; sales has none
    ]
    for p in projects:
        db.add("projects", *p)
    team = {
        1: [13, 21, 22, 23, 26],
        2: [14, 24, 25, 28, 32, 16],
        3: [15, 27, 26, 22, 31],
        4: [16, 28, 29, 8],
        5: [9, 17, 18, 30],
        6: [11, 20, 4],
        7: [12, 5, 23],
        8: [6, 21, 24],
    }
    aid = 0
    for pid, members in team.items():
        lead = projects[pid - 1][3]
        for e in members:
            aid += 1
            role = "Lead" if e == lead else db.r.choice(["Developer", "Reviewer", "Member"]) if pid <= 3 else "Member"
            db.add("project_assignments", aid, pid, e, role, db.r.choice([8, 10, 16, 20, 30, 40]))
    return db


# --------------------------------------------------------------------------
# Online shop
# --------------------------------------------------------------------------


def shop():
    db = Db(
        "shop",
        "Online shop",
        "An online shop: its customers, the products it sells, the orders customers place and the items in each order.",
        [
            "A customer places many orders.",
            "An order has many order items (one row per product in the order).",
            "A product appears in many order items.",
            "Some customers have never ordered and some products have never been sold.",
        ],
        404,
    )
    db.table(
        "customers",
        [
            C("customer_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("email", "TEXT"),
            C("city", "TEXT"),
            C("state", "TEXT"),
            C("joined_on", "TEXT"),
            C("phone", "TEXT"),
        ],
    )
    db.table(
        "products",
        [
            C("product_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("category", "TEXT"),
            C("brand", "TEXT"),
            C("price", "REAL"),
            C("stock", "INTEGER"),
        ],
    )
    db.table(
        "orders",
        [
            C("order_id", "INTEGER", pk=True),
            C("customer_id", "INTEGER", fk="customers.customer_id"),
            C("order_date", "TEXT"),
            C("status", "TEXT"),
            C("payment_method", "TEXT"),
            C("shipping_fee", "REAL"),
        ],
    )
    db.table(
        "order_items",
        [
            C("order_item_id", "INTEGER", pk=True),
            C("order_id", "INTEGER", fk="orders.order_id"),
            C("product_id", "INTEGER", fk="products.product_id"),
            C("quantity", "INTEGER"),
            C("unit_price", "REAL"),
        ],
    )
    state = {
        "Hyderabad": "Telangana",
        "Warangal": "Telangana",
        "Vijayawada": "Andhra Pradesh",
        "Visakhapatnam": "Andhra Pradesh",
        "Guntur": "Andhra Pradesh",
        "Bengaluru": "Karnataka",
        "Chennai": "Tamil Nadu",
        "Pune": "Maharashtra",
    }
    names = db.names(34)
    for i, nm in enumerate(names, start=1):
        city = db.r.choice(CITIES)
        phone = None if db.r.random() < 0.18 else f"9{db.r.randint(100000000, 999999999)}"
        email = nm.split()[0].lower() + str(i) + "@mail.example"
        db.add("customers", i, nm, email, city, state[city], day(dtm.date(2023, 1, 1), db.r.randint(0, 900)), phone)
    products = [
        ("Wireless Earbuds", "Electronics", "Sonix", 1999.0),
        ("Smart Watch", "Electronics", "Pulse", 3499.0),
        ("Power Bank 10000mAh", "Electronics", "Voltix", 1299.0),
        ("Bluetooth Speaker", "Electronics", "Sonix", 2499.0),
        ("USB-C Cable", "Electronics", "Voltix", 299.0),
        ("Laptop Stand", "Electronics", "Deskly", 1499.0),
        ("Cotton Kurta", "Clothing", "Weavers", 899.0),
        ("Denim Jeans", "Clothing", "Bluefit", 1599.0),
        ("Running Shoes", "Footwear", "Stride", 2799.0),
        ("Sandals", "Footwear", "Stride", 699.0),
        ("Steel Water Bottle", "Home", "Kitchenly", 449.0),
        ("Non-stick Pan", "Home", "Kitchenly", 1199.0),
        ("Pressure Cooker 5L", "Home", "Kitchenly", 2299.0),
        ("Bedsheet Set", "Home", "Weavers", 1099.0),
        ("Desk Lamp", "Home", "Deskly", 799.0),
        ("Notebook Pack", "Books", "Paperwise", 249.0),
        ("SQL for Beginners", "Books", "Paperwise", 499.0),
        ("Telugu Novel", "Books", "Paperwise", 350.0),
        ("Yoga Mat", "Sports", "Fitzone", 999.0),
        ("Cricket Bat", "Sports", "Fitzone", 3299.0),
        ("Badminton Racket", "Sports", "Fitzone", 1499.0),
        ("Face Wash", "Beauty", "Glow", 199.0),
        ("Sunscreen", "Beauty", "Glow", 399.0),
        ("Hair Dryer", "Beauty", "Glow", 1899.0),
        ("Gaming Mouse", "Electronics", "Pulse", 1799.0),
        ("Instant Camera", "Electronics", "Snapo", 6999.0),
    ]
    never = {24, 26}  # never sold
    for i, (nm, cat, brand, price) in enumerate(products, start=1):
        db.add("products", i, nm, cat, brand, price, db.r.choice([0, 5, 12, 25, 40, 60, 120]))
    no_orders = {7, 19, 28, 33}
    buyers = [c for c in range(1, 35) if c not in no_orders]
    sellable = [p for p in range(1, len(products) + 1) if p not in never]
    d0 = dtm.date(2024, 7, 1)
    iid = 0
    for oid in range(1, 96):
        status = db.r.choices(["Delivered", "Shipped", "Pending", "Cancelled", "Returned"], [62, 10, 8, 12, 8])[0]
        n = db.r.randint(0, 520)
        if status in ("Pending", "Shipped"):
            n = db.r.randint(500, 530)
        pay = db.r.choice(["UPI", "UPI", "Card", "Cash on Delivery", "Net Banking"])
        fee = db.r.choice([0.0, 0.0, 40.0, 60.0])
        db.add("orders", oid, db.r.choice(buyers), day(d0, n), status, pay, fee)
        for pid in db.r.sample(sellable, db.r.choice([1, 1, 2, 2, 3, 4])):
            iid += 1
            price = products[pid - 1][3]
            unit = price if db.r.random() > 0.2 else round(price * 0.9, 2)  # some sold at a discount
            db.add("order_items", iid, oid, pid, db.r.choice([1, 1, 1, 2, 3]), unit)
    return db


# --------------------------------------------------------------------------
# Bank
# --------------------------------------------------------------------------


def bank():
    db = Db(
        "bank",
        "Bank",
        "A bank: its customers, their accounts, the money moving in and out of each account, and loans.",
        [
            "A customer can open many accounts.",
            "An account has many transactions (Credit adds money, Debit takes it out).",
            "A customer can take many loans; some customers have none.",
        ],
        505,
    )
    db.table(
        "customers",
        [
            C("customer_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("city", "TEXT"),
            C("birth_date", "TEXT"),
            C("joined_on", "TEXT"),
            C("email", "TEXT"),
            C("kyc_status", "TEXT"),
        ],
    )
    db.table(
        "accounts",
        [
            C("account_id", "INTEGER", pk=True),
            C("customer_id", "INTEGER", fk="customers.customer_id"),
            C("type", "TEXT"),
            C("branch", "TEXT"),
            C("opened_on", "TEXT"),
            C("balance", "REAL"),
            C("status", "TEXT"),
        ],
    )
    db.table(
        "transactions",
        [
            C("txn_id", "INTEGER", pk=True),
            C("account_id", "INTEGER", fk="accounts.account_id"),
            C("txn_date", "TEXT"),
            C("type", "TEXT"),
            C("amount", "REAL"),
            C("channel", "TEXT"),
            C("description", "TEXT"),
        ],
    )
    db.table(
        "loans",
        [
            C("loan_id", "INTEGER", pk=True),
            C("customer_id", "INTEGER", fk="customers.customer_id"),
            C("type", "TEXT"),
            C("amount", "REAL"),
            C("interest_rate", "REAL"),
            C("start_date", "TEXT"),
            C("tenure_months", "INTEGER"),
            C("status", "TEXT"),
        ],
    )
    names = db.names(28)
    for i, nm in enumerate(names, start=1):
        email = None if db.r.random() < 0.15 else nm.split()[0].lower() + str(i) + "@mail.example"
        kyc = db.r.choices(["Verified", "Pending", "Rejected"], [85, 12, 3])[0]
        db.add(
            "customers",
            i,
            nm,
            db.r.choice(CITIES),
            day(dtm.date(1960, 1, 1), db.r.randint(0, 15000)),
            day(dtm.date(2015, 1, 1), db.r.randint(0, 3500)),
            email,
            kyc,
        )
    branches = ["Ameerpet", "Banjara Hills", "MG Road", "Benz Circle", "Anna Nagar", "Kothrud"]
    accounts = []
    aid = 0
    for cid in range(1, 29):
        n = db.r.choices([0, 1, 2, 3], [6, 50, 34, 10])[0] if cid > 2 else 2
        for _ in range(n):
            aid += 1
            typ = db.r.choices(["Savings", "Current", "Fixed Deposit"], [65, 20, 15])[0]
            status = "Closed" if db.r.random() < 0.08 else "Active"
            accounts.append(
                [aid, cid, typ, db.r.choice(branches), day(dtm.date(2016, 1, 1), db.r.randint(0, 3000)), 0.0, status]
            )
    descs = {
        "Credit": ["Salary", "Refund", "Interest", "Transfer from friend", "Cash deposit"],
        "Debit": [
            "Rent",
            "Groceries",
            "Electricity bill",
            "Mobile recharge",
            "EMI",
            "Online shopping",
            "ATM withdrawal",
        ],
    }
    tid = 0
    txns = []
    d0 = dtm.date(2025, 1, 1)
    for acc in accounts:
        bal = (
            round(db.r.uniform(2000, 60000), 2)
            if acc[2] != "Fixed Deposit"
            else float(db.r.choice([100000, 200000, 500000]))
        )
        if acc[2] == "Fixed Deposit" or acc[6] == "Closed":
            count = db.r.randint(0, 1)
        else:
            count = db.r.randint(2, 9)
        dates = sorted(db.r.randint(0, 330) for _ in range(count))
        for n in dates:
            typ = "Credit" if db.r.random() < 0.45 else "Debit"
            if typ == "Credit":
                amt = float(db.r.choice([500, 1200, 2500, 5000, 15000, 42000, 65000]))
            else:
                amt = float(min(db.r.choice([199, 450, 999, 1800, 3500, 8000, 12000]), max(bal - 100, 0)))
                if amt <= 0:
                    typ, amt = "Credit", 5000.0
            desc = db.r.choice(descs[typ])
            channel = (
                "ATM"
                if desc in ("ATM withdrawal", "Cash deposit")
                else db.r.choice(["UPI", "UPI", "NEFT", "Card", "Cheque"])
            )
            bal = round(bal + amt if typ == "Credit" else bal - amt, 2)
            tid += 1
            txns.append((tid, acc[0], day(d0, n), typ, amt, channel, desc))
        acc[5] = 0.0 if acc[6] == "Closed" else bal
    # transactions numbered by date, like a real ledger
    txns.sort(key=lambda t: (t[2], t[1]))
    for k, t in enumerate(txns, start=1):
        db.add("transactions", k, *t[1:])
    for acc in accounts:
        db.add("accounts", *acc)
    loan_types = [
        ("Home", 8.4, 240, 2500000),
        ("Car", 9.1, 60, 700000),
        ("Personal", 12.5, 36, 300000),
        ("Education", 9.8, 84, 800000),
    ]
    lid = 0
    for cid in db.r.sample(range(1, 29), 14):
        for _ in range(db.r.choice([1, 1, 1, 2])):
            lid += 1
            typ, rate, tenure, top = db.r.choice(loan_types)
            amt = float(db.r.randint(top // 5, top) // 10000 * 10000)
            status = db.r.choices(["Active", "Closed", "Defaulted"], [70, 22, 8])[0]
            db.add("loans", lid, cid, typ, amt, rate, day(dtm.date(2019, 1, 1), db.r.randint(0, 2300)), tenure, status)
    return db


# --------------------------------------------------------------------------
# Food delivery
# --------------------------------------------------------------------------


def food():
    db = Db(
        "food",
        "Food delivery",
        "A food delivery app: restaurants, their menu items, delivery riders and every delivery"
        " with the time it was placed and delivered.",
        [
            "A restaurant has many menu items.",
            "A delivery is one order of one menu item from one restaurant.",
            "A rider makes many deliveries; a cancelled delivery has no rider and no delivered_at (NULL).",
            "Times are text like 2025-03-14 19:42:10, so date functions can read them.",
        ],
        606,
    )
    db.table(
        "restaurants",
        [
            C("restaurant_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("cuisine", "TEXT"),
            C("city", "TEXT"),
            C("area", "TEXT"),
            C("rating", "REAL"),
            C("opened_on", "TEXT"),
        ],
    )
    db.table(
        "menu_items",
        [
            C("item_id", "INTEGER", pk=True),
            C("restaurant_id", "INTEGER", fk="restaurants.restaurant_id"),
            C("name", "TEXT"),
            C("category", "TEXT"),
            C("price", "REAL"),
            C("is_veg", "INTEGER"),
        ],
    )
    db.table(
        "riders",
        [
            C("rider_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("phone", "TEXT"),
            C("city", "TEXT"),
            C("vehicle", "TEXT"),
            C("joined_on", "TEXT"),
        ],
    )
    db.table(
        "deliveries",
        [
            C("delivery_id", "INTEGER", pk=True),
            C("restaurant_id", "INTEGER", fk="restaurants.restaurant_id"),
            C("item_id", "INTEGER", fk="menu_items.item_id"),
            C("rider_id", "INTEGER", fk="riders.rider_id"),
            C("customer_name", "TEXT"),
            C("customer_area", "TEXT"),
            C("quantity", "INTEGER"),
            C("amount", "REAL"),
            C("status", "TEXT"),
            C("placed_at", "TEXT"),
            C("delivered_at", "TEXT"),
        ],
    )
    rests = [
        ("Paradise Biryani House", "Biryani", "Hyderabad", "Ameerpet", 4.3, "2012-03-01"),
        ("Udupi Tiffins", "South Indian", "Hyderabad", "Kukatpally", 4.1, "2016-07-15"),
        ("Punjab Dhaba", "North Indian", "Hyderabad", "Madhapur", 3.9, "2018-11-20"),
        ("Dragon Wok", "Chinese", "Hyderabad", "Gachibowli", 3.7, "2019-02-10"),
        ("Pizza Corner", "Italian", "Hyderabad", "Kondapur", 4.0, "2020-06-01"),
        ("Andhra Meals", "Andhra", "Vijayawada", "Benz Circle", 4.5, "2014-01-05"),
        ("Cake Studio", "Desserts", "Vijayawada", "Patamata", 4.6, "2021-09-09"),
        ("Grill Point", "Fast Food", "Hyderabad", "Ameerpet", None, "2025-01-20"),  # new, no rating yet
        ("Chai Adda", "Cafe", "Vijayawada", "Governorpet", 4.2, "2017-04-12"),
        ("Coastal Curry", "Seafood", "Vijayawada", "Benz Circle", 3.8, "2019-12-01"),
    ]
    for i, r in enumerate(rests, start=1):
        db.add("restaurants", i, *r)
    menu = {
        1: [
            ("Chicken Biryani", "Main", 320, 0),
            ("Mutton Biryani", "Main", 420, 0),
            ("Veg Biryani", "Main", 240, 1),
            ("Double Ka Meetha", "Dessert", 120, 1),
        ],
        2: [
            ("Masala Dosa", "Main", 90, 1),
            ("Idli Vada", "Starter", 70, 1),
            ("Filter Coffee", "Drink", 40, 1),
            ("Pesarattu", "Main", 85, 1),
        ],
        3: [
            ("Butter Chicken", "Main", 340, 0),
            ("Paneer Tikka", "Starter", 260, 1),
            ("Dal Makhani", "Main", 220, 1),
            ("Lassi", "Drink", 80, 1),
        ],
        4: [
            ("Veg Fried Rice", "Main", 180, 1),
            ("Chilli Chicken", "Starter", 240, 0),
            ("Hakka Noodles", "Main", 190, 1),
            ("Spring Rolls", "Starter", 150, 1),
        ],
        5: [
            ("Margherita Pizza", "Main", 299, 1),
            ("Farmhouse Pizza", "Main", 399, 1),
            ("Garlic Bread", "Starter", 149, 1),
            ("Cold Coffee", "Drink", 129, 1),
        ],
        6: [
            ("Andhra Veg Meals", "Main", 180, 1),
            ("Gongura Chicken", "Main", 290, 0),
            ("Natu Kodi Pulusu", "Main", 330, 0),
            ("Curd Rice", "Main", 110, 1),
        ],
        7: [
            ("Chocolate Truffle Cake", "Dessert", 550, 1),
            ("Red Velvet Pastry", "Dessert", 120, 1),
            ("Brownie", "Dessert", 90, 1),
        ],
        8: [("Chicken Burger", "Main", 199, 0), ("French Fries", "Starter", 99, 1), ("Veg Wrap", "Main", 149, 1)],
        9: [("Irani Chai", "Drink", 30, 1), ("Osmania Biscuits", "Starter", 50, 1), ("Bun Maska", "Starter", 45, 1)],
        10: [
            ("Apollo Fish", "Starter", 320, 0),
            ("Prawn Curry", "Main", 380, 0),
            ("Fish Fry", "Starter", 300, 0),
            ("Veg Thali", "Main", 200, 1),
        ],
    }
    items = []
    iid = 0
    for rid, lst in menu.items():
        for nm, cat, price, veg in lst:
            iid += 1
            db.add("menu_items", iid, rid, nm, cat, float(price), veg)
            items.append((iid, rid, float(price)))
    rnames = db.names(12)
    phones = []
    for i, nm in enumerate(rnames, start=1):
        digits = f"9{db.r.randint(100000000, 999999999)}"
        style = i % 4  # messy phone formats, for the cleaning text lesson
        phone = (
            digits
            if style == 0
            else f"+91 {digits[:5]} {digits[5:]}"
            if style == 1
            else f"0{digits[:5]}-{digits[5:]}"
            if style == 2
            else f" {digits} "
        )
        phones.append(phone)
        city = "Hyderabad" if i <= 8 else "Vijayawada"
        db.add(
            "riders",
            i,
            nm,
            phone,
            city,
            db.r.choice(["Bike", "Bike", "Scooter", "Cycle"]),
            day(dtm.date(2022, 1, 1), db.r.randint(0, 1000)),
        )
    areas = {
        "Hyderabad": [
            "Ameerpet",
            "ameerpet ",
            "Kukatpally",
            "KUKATPALLY",
            "Madhapur",
            " Madhapur",
            "Gachibowli",
            "Kondapur",
        ],
        "Vijayawada": ["Benz Circle", "benz circle", "Patamata", "Governorpet ", "Labbipet"],
    }
    custs = [n for n in db.names(30)]
    messy = {3: "  ravi teja", 8: "PRIYA SHARMA", 12: "kiran  rao", 17: "Meera nair ", 22: "SAI  KUMAR"}
    d0 = dtm.datetime(2025, 3, 1, 0, 0, 0)
    skip_days = {6, 13, 20, 27, 33, 41}  # days with no deliveries (gaps)
    did = 0
    plan = []
    for dd in range(0, 61):
        if dd in skip_days:
            continue
        for _ in range(db.r.choice([1, 2, 2, 3, 3, 4])):
            hour = db.r.choices([8, 9, 12, 13, 14, 19, 20, 21, 22], [4, 4, 10, 12, 6, 14, 16, 10, 4])[0]
            plan.append(
                d0 + dtm.timedelta(days=dd, hours=hour, minutes=db.r.randint(0, 59), seconds=db.r.randint(0, 59))
            )
    plan.sort()
    for placed in plan:
        did += 1
        item, rid, price = db.r.choice(items)
        city = rests[rid - 1][2]
        qty = db.r.choice([1, 1, 1, 2, 2, 3])
        status = db.r.choices(["Delivered", "Cancelled"], [90, 10])[0]
        city_riders = [k for k in range(1, 13) if (k <= 8) == (city == "Hyderabad")]
        if status == "Delivered":
            rider = db.r.choice(city_riders)
            mins = db.r.randint(18, 40) if db.r.random() > 0.12 else db.r.randint(55, 95)  # some late ones
            delivered = (placed + dtm.timedelta(minutes=mins, seconds=db.r.randint(0, 59))).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        else:
            rider = None
            delivered = None
        k = db.r.randrange(len(custs))
        cname = messy.get(k, custs[k])
        db.add(
            "deliveries",
            did,
            rid,
            item,
            rider,
            cname,
            db.r.choice(areas[city]),
            qty,
            round(price * qty, 2),
            status,
            placed.strftime("%Y-%m-%d %H:%M:%S"),
            delivered,
        )
    return db


# --------------------------------------------------------------------------
# Cricket league
# --------------------------------------------------------------------------


def cricket():
    db = Db(
        "cricket",
        "Cricket league",
        "A city T20 cricket league: six teams, their players, the matches of one season"
        " and each player's score in each match.",
        [
            "A team has many players.",
            "A match is played between two teams (team1_id and team2_id);"
            " winner_id is the team that won, NULL if no result.",
            "A player has one score row for each match they played: runs, balls, fours, sixes and wickets.",
        ],
        707,
    )
    db.table(
        "teams",
        [
            C("team_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("city", "TEXT"),
            C("coach", "TEXT"),
            C("founded", "INTEGER"),
        ],
    )
    db.table(
        "players",
        [
            C("player_id", "INTEGER", pk=True),
            C("name", "TEXT"),
            C("team_id", "INTEGER", fk="teams.team_id"),
            C("role", "TEXT"),
            C("batting_hand", "TEXT"),
            C("born_on", "TEXT"),
        ],
    )
    db.table(
        "matches",
        [
            C("match_id", "INTEGER", pk=True),
            C("match_date", "TEXT"),
            C("venue", "TEXT"),
            C("stage", "TEXT"),
            C("team1_id", "INTEGER", fk="teams.team_id"),
            C("team2_id", "INTEGER", fk="teams.team_id"),
            C("winner_id", "INTEGER", fk="teams.team_id"),
        ],
    )
    db.table(
        "scores",
        [
            C("score_id", "INTEGER", pk=True),
            C("match_id", "INTEGER", fk="matches.match_id"),
            C("player_id", "INTEGER", fk="players.player_id"),
            C("runs", "INTEGER"),
            C("balls", "INTEGER"),
            C("fours", "INTEGER"),
            C("sixes", "INTEGER"),
            C("wickets", "INTEGER"),
        ],
    )
    teams = [
        ("Hyderabad Hawks", "Hyderabad", 2015),
        ("Vizag Waves", "Visakhapatnam", 2015),
        ("Vijayawada Victors", "Vijayawada", 2016),
        ("Warangal Warriors", "Warangal", 2017),
        ("Guntur Gladiators", "Guntur", 2018),
        ("Tirupati Titans", "Tirupati", 2019),
    ]
    coaches = db.names(6)
    for i, (nm, city, yr) in enumerate(teams, start=1):
        db.add("teams", i, nm, city, coaches[i - 1], yr)
    roles = ["Batter", "Batter", "Batter", "Wicketkeeper", "All-rounder", "All-rounder", "Bowler", "Bowler", "Bowler"]
    pnames = db.names(54)
    squad = {}
    pid = 0
    for t in range(1, 7):
        squad[t] = []
        for role in roles:
            pid += 1
            hand = "Left" if db.r.random() < 0.3 else "Right"
            db.add("players", pid, pnames[pid - 1], t, role, hand, day(dtm.date(1992, 1, 1), db.r.randint(0, 4500)))
            squad[t].append((pid, role))
    venues = {
        1: "Uppal Stadium",
        2: "ACA-VDCA Ground",
        3: "Indira Gandhi Stadium",
        4: "JNS Ground",
        5: "Guntur Oval",
        6: "Tirupati Park",
    }
    fixtures = []
    for a in range(1, 7):
        for b in range(a + 1, 7):
            fixtures.append((a, b))
    db.r.shuffle(fixtures)
    d0 = dtm.date(2025, 4, 5)
    matches = []
    for k, (a, b) in enumerate(fixtures):
        matches.append((day(d0, k * 2), venues[a], "League", a, b))
    matches.append((day(d0, 32), "Uppal Stadium", "Qualifier", 1, 3))
    matches.append((day(d0, 33), "ACA-VDCA Ground", "Qualifier", 2, 4))
    matches.append((day(d0, 36), "Uppal Stadium", "Final", None, None))
    sid = 0
    winners = []
    for mid, (date, venue, stage, a, b) in enumerate(matches, start=1):
        if stage == "Final":
            a, b = winners[-2], winners[-1]
        rain = mid == 9  # washed out: no result, no scores
        totals = {}
        if not rain:
            for t in (a, b):
                tot = 0
                strength = 1.0 + 0.08 * (6 - t)
                for p, role in squad[t]:
                    if role in ("Batter", "Wicketkeeper"):
                        balls = db.r.randint(4, 48)
                    elif role == "All-rounder":
                        balls = db.r.randint(2, 30)
                    else:
                        balls = db.r.randint(0, 8)
                    sr = db.r.uniform(0.7, 1.9) * strength
                    runs = int(balls * sr)
                    fours = min(runs // 4, db.r.randint(0, max(0, balls // 5)))
                    sixes = min((runs - fours * 4) // 6, db.r.randint(0, max(0, balls // 9)))
                    wk = db.r.choice([0, 0, 1, 1, 2, 3]) if role in ("Bowler", "All-rounder") else 0
                    tot += runs
                    sid += 1
                    db.add("scores", sid, mid, p, runs, balls, fours, sixes, wk)
                totals[t] = tot
            win = a if totals[a] >= totals[b] else b
        else:
            win = None
        winners.append(win if win else a)
        db.add("matches", mid, date, venue, stage, a, b, win)
    return db


BUILDERS = [college, hospital, company, shop, bank, food, cricket]


def check(db, text):
    con = sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(text)
    bad = con.execute("PRAGMA foreign_key_check").fetchall()
    if bad:
        raise SystemExit(f"{db.id}: foreign key problems {bad[:5]}")
    for name, _ in db.tables:
        n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        if n == 0:
            raise SystemExit(f"{db.id}.{name} has no rows")
    con.close()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for build in BUILDERS:
        db = build()
        text = db.sql()
        check(db, text)
        with open(os.path.join(OUT_DIR, f"{db.id}.sql"), "w", encoding="utf-8") as f:
            f.write(text)
        with open(os.path.join(OUT_DIR, f"{db.id}.meta.json"), "w", encoding="utf-8") as f:
            json.dump(db.meta(), f, indent=2, ensure_ascii=False)
            f.write("\n")
        counts = ", ".join(f"{n} {len(db.rows[n])}" for n, _ in db.tables)
        print(f"{db.id}: {counts} ({len(text)} bytes)")


if __name__ == "__main__":
    main()
