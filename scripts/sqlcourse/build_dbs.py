#!/usr/bin/env python3
"""Build the 7 sample databases of the SQL course (course mode; Plan SQLP shared base).

Writes, for each database id (college, hospital, company, shop, bank, food, cricket):

  frontend/src/content/sqlcourse/db/<id>.sql        CREATE TABLE + INSERT (SQLite)
  frontend/src/content/sqlcourse/db/<id>.meta.json  {id, title, description, rules, edgeRows,
                                                     tables: [{name, description, columns: [{name,
                                                     type, description, pk?, fk?}]}], links, layout}

Every row is written here by hand: small tables (about 6 to 30 rows) that a student can read in Show tables, with
realistic Indian names, cities, rupees and YYYY-MM-DD dates. Ids start at 1, have no gaps and the rows are in id order.
The rows that exist only for a lesson (a NULL, a row with no match, a messy name) are listed in each database's
edgeRows, which the Database box shows and frontend/src/content/sqlcourse/WRITING.md repeats for the course writers.

The CREATE statements and the meta file come from the same table spec, and every file is loaded into sqlite3 here
(foreign keys on) before it is written, so the meta always matches the real schema. Every person and company here is
made up. Standard library only.

Usage:  python3 scripts/sqlcourse/build_dbs.py     (then: cd backend && uv run python scripts/sqlcourse_keys.py)
"""

import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "frontend", "src", "content", "sqlcourse", "db")


def q(v):
    """A SQLite literal."""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def C(name, typ, description, pk=False, fk=None):
    return {"name": name, "type": typ, "description": description, "pk": pk, "fk": fk}


class Db:
    def __init__(self, dbid, title, description, rules, edge_rows, layout, verbs):
        self.id = dbid
        self.title = title
        self.description = description
        self.rules = rules
        self.edge_rows = edge_rows
        self.layout = layout
        self.verbs = verbs
        self.tables = []  # [{name, description, columns, rows}]

    def table(self, name, description, columns, rows):
        self.tables.append({"name": name, "description": description, "columns": columns, "rows": rows})

    def sql(self):
        lines = [f"-- {self.title} sample database (SQL course). Made-up people and data."]
        for t in self.tables:
            parts = []
            for c in t["columns"]:
                s = f"{c['name']} {c['type']}"
                if c["pk"]:
                    s += " PRIMARY KEY"
                if c["fk"]:
                    ft, fc = c["fk"].split(".")
                    s += f" REFERENCES {ft}({fc})"
                parts.append(s)
            lines.append(f"CREATE TABLE {t['name']} (\n  " + ",\n  ".join(parts) + "\n);")
        for t in self.tables:
            rows = t["rows"]
            for k in range(0, len(rows), 20):
                chunk = rows[k : k + 20]
                vals = ",\n  ".join("(" + ", ".join(q(v) for v in row) + ")" for row in chunk)
                lines.append(f"INSERT INTO {t['name']} VALUES\n  {vals};")
        return "\n".join(lines) + "\n"

    def meta(self):
        tables = []
        links = []
        for t in self.tables:
            cols = []
            for c in t["columns"]:
                col = {"name": c["name"], "type": c["type"], "description": c["description"]}
                if c["pk"]:
                    col["pk"] = True
                if c["fk"]:
                    col["fk"] = c["fk"]
                    links.append({"from": f"{t['name']}.{c['name']}", "to": c["fk"], "verb": self.verbs[f"{t['name']}.{c['name']}"]})
                cols.append(col)
            tables.append({"name": t["name"], "description": t["description"], "columns": cols})
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "rules": self.rules,
            "edgeRows": self.edge_rows,
            "tables": tables,
            "links": links,
            "layout": {t: list(at) for t, at in self.layout.items()},
        }


# --------------------------------------------------------------------------
# College (chapter 1, chapter 3 up to 3.5, 10.1)
# --------------------------------------------------------------------------


def college():
    db = Db(
        "college",
        "College",
        "A college: its departments, the students in each department, the courses it runs and the students' exam marks.",
        [
            "A department has many students.",
            "A department runs many courses.",
            "A student gets many marks, one per course and exam.",
            "A course has many marks.",
        ],
        [
            "departments: AIML is new. It has no students and no courses yet (for LEFT JOIN and FULL JOIN).",
            "students: Naveen Gupta (6) and Kiran Rao (12) have no email (NULL).",
            "students: Suresh Babu (14) and Karthik Iyer (20) joined in 2025 and have no marks yet (for LEFT JOIN).",
            "courses: Communication Skills (8) is an open course with no department (dept is NULL) and no marks yet.",
            "marks: Kiran Rao (12) was absent for the Digital Electronics Final, so that score is NULL (mark 14).",
            "marks: Rahul Verma scored 49 in the Database Systems Final, the only score below 50 (mark 9).",
        ],
        {"departments": (0, 0), "students": (1, 0), "courses": (0, 1), "marks": (1, 1)},
        {"students.dept": "has", "courses.dept": "runs", "marks.student_id": "gets", "marks.course_id": "for"},
    )
    db.table(
        "departments",
        "One row per department of the college.",
        [
            C("dept", "TEXT", "Short code of the department, like CSE", pk=True),
            C("name", "TEXT", "Full name of the department"),
            C("building", "TEXT", "The building where the department sits"),
            C("head", "TEXT", "The professor who leads the department"),
            C("started_year", "INTEGER", "The year the department started"),
        ],
        [
            ("CSE", "Computer Science", "Block A", "Dr. Padma Rao", 1998),
            ("ECE", "Electronics and Communication", "Block B", "Dr. Venkat Iyer", 1998),
            ("MECH", "Mechanical", "Block C", "Dr. Sunil Naidu", 2001),
            ("CIVIL", "Civil", "Block C", "Dr. Ramesh Varma", 2003),
            ("AIML", "AI and Machine Learning", "Block D", "Dr. Farhan Ali", 2025),
        ],
    )
    # (student_id, name, dept, year, city, gender, cgpa, email, joined_on): year 1 joined in 2025, year 4 in 2022
    students = [
        (1, "Asha Reddy", "CSE", 2, "Hyderabad", "F", 8.7, "2024-08-01"),
        (2, "Ravi Kumar", "CSE", 3, "Vijayawada", "M", 7.9, "2023-08-01"),
        (3, "Priya Sharma", "ECE", 1, "Hyderabad", "F", 9.1, "2025-08-04"),
        (4, "Arjun Naidu", "MECH", 4, "Guntur", "M", 6.8, "2022-08-01"),
        (5, "Meena Iyer", "CSE", 1, "Chennai", "F", 8.2, "2025-08-04"),
        (6, "Naveen Gupta", "CSE", 2, "Hyderabad", "M", 8.0, "2024-08-01"),
        (7, "Divya Menon", "CIVIL", 3, "Bengaluru", "F", 8.9, "2023-08-01"),
        (8, "Rahul Verma", "CSE", 4, "Pune", "M", 6.5, "2022-08-01"),
        (9, "Sneha Patil", "MECH", 2, "Pune", "F", 7.7, "2024-08-01"),
        (10, "Vikram Singh", "CIVIL", 1, "Visakhapatnam", "M", 7.1, "2025-08-04"),
        (11, "Lakshmi Devi", "ECE", 3, "Vijayawada", "F", 9.4, "2023-08-01"),
        (12, "Kiran Rao", "ECE", 2, "Warangal", "M", 7.4, "2024-08-01"),
        (13, "Pooja Desai", "CIVIL", 2, "Mumbai", "F", 7.6, "2024-08-01"),
        (14, "Suresh Babu", "MECH", 1, "Guntur", "M", 6.2, "2025-08-04"),
        (15, "Anjali Nair", "CSE", 3, "Bengaluru", "F", 9.0, "2023-08-01"),
        (16, "Teja Varma", "ECE", 4, "Visakhapatnam", "M", 7.6, "2022-08-01"),
        (17, "Harini Krishnan", "MECH", 3, "Chennai", "F", 8.4, "2023-08-01"),
        (18, "Manoj Kumar", "CIVIL", 4, "Warangal", "M", 6.9, "2022-08-01"),
        (19, "Swathi Reddy", "ECE", 1, "Hyderabad", "F", 8.6, "2025-08-04"),
        (20, "Karthik Iyer", "CSE", 1, "Chennai", "M", 7.3, "2025-08-04"),
    ]
    no_email = {6, 12}
    rows = []
    for sid, name, dept, year, city, gender, cgpa, joined in students:
        email = None if sid in no_email else name.lower().replace(" ", ".") + "@college.example"
        rows.append((sid, name, dept, year, city, gender, cgpa, email, joined))
    db.table(
        "students",
        "One row per student.",
        [
            C("student_id", "INTEGER", "Number that names one student", pk=True),
            C("name", "TEXT", "The student's full name"),
            C("dept", "TEXT", "The student's department code", fk="departments.dept"),
            C("year", "INTEGER", "Year of study, 1 to 4"),
            C("city", "TEXT", "Home city"),
            C("gender", "TEXT", "F or M"),
            C("cgpa", "REAL", "Grade point average out of 10"),
            C("email", "TEXT", "College email address (NULL when not given)"),
            C("joined_on", "TEXT", "The day the student joined the college"),
        ],
        rows,
    )
    db.table(
        "courses",
        "One row per course the college runs.",
        [
            C("course_id", "INTEGER", "Number that names one course", pk=True),
            C("name", "TEXT", "Name of the course"),
            C("dept", "TEXT", "The department that runs it (NULL for an open course)", fk="departments.dept"),
            C("credits", "INTEGER", "Credits the course is worth"),
            C("semester", "INTEGER", "The semester it is taught in, 1 to 8"),
        ],
        [
            (1, "Programming in C", "CSE", 4, 1),
            (2, "Data Structures", "CSE", 4, 3),
            (3, "Database Systems", "CSE", 3, 5),
            (4, "Digital Electronics", "ECE", 4, 3),
            (5, "Signals and Systems", "ECE", 3, 4),
            (6, "Engineering Drawing", "MECH", 3, 1),
            (7, "Surveying", "CIVIL", 3, 3),
            (8, "Communication Skills", None, 2, 1),
        ],
    )
    db.table(
        "marks",
        "One row per exam a student wrote in a course.",
        [
            C("mark_id", "INTEGER", "Number that names one mark", pk=True),
            C("student_id", "INTEGER", "The student who wrote the exam", fk="students.student_id"),
            C("course_id", "INTEGER", "The course of the exam", fk="courses.course_id"),
            C("exam", "TEXT", "Mid or Final"),
            C("score", "INTEGER", "Marks out of 100 (NULL when absent)"),
            C("exam_on", "TEXT", "The day of the exam"),
        ],
        [
            (1, 1, 2, "Mid", 78, "2025-09-22"),
            (2, 1, 2, "Final", 85, "2025-12-08"),
            (3, 1, 3, "Mid", 72, "2025-09-23"),
            (4, 2, 2, "Mid", 64, "2025-09-22"),
            (5, 2, 2, "Final", 70, "2025-12-08"),
            (6, 2, 3, "Final", 58, "2025-12-09"),
            (7, 5, 1, "Mid", 81, "2025-09-24"),
            (8, 5, 1, "Final", 88, "2025-12-10"),
            (9, 8, 3, "Final", 49, "2025-12-09"),
            (10, 6, 2, "Mid", 66, "2025-09-22"),
            (11, 15, 3, "Final", 91, "2025-12-09"),
            (12, 3, 4, "Mid", 93, "2025-09-25"),
            (13, 3, 4, "Final", 95, "2025-12-11"),
            (14, 12, 4, "Final", None, "2025-12-11"),
            (15, 11, 5, "Mid", 87, "2025-09-26"),
            (16, 16, 5, "Final", 61, "2025-12-12"),
            (17, 19, 4, "Mid", 79, "2025-09-25"),
            (18, 4, 6, "Final", 55, "2025-12-13"),
            (19, 9, 6, "Mid", 74, "2025-09-27"),
            (20, 17, 6, "Final", 82, "2025-12-13"),
            (21, 7, 7, "Mid", 90, "2025-09-29"),
            (22, 7, 7, "Final", 86, "2025-12-15"),
            (23, 10, 7, "Final", 68, "2025-12-15"),
            (24, 13, 7, "Mid", 77, "2025-09-29"),
            (25, 18, 7, "Final", 63, "2025-12-15"),
        ],
    )
    return db


# --------------------------------------------------------------------------
# Hospital (chapter 2, 10.5)
# --------------------------------------------------------------------------


def hospital():
    db = Db(
        "hospital",
        "Hospital",
        "A city hospital: its doctors, its patients, their appointments and their stays in a ward.",
        [
            "A patient books many appointments.",
            "A doctor sees many appointments.",
            "A patient can be admitted to a ward many times.",
            "A doctor treats many admitted patients.",
        ],
        [
            "doctors: Dr. Deepa Nair (8) joined in 2025 and has no appointments or admissions yet.",
            "patients: Fatima Begum (4) and Sanjay Mishra (11) have no phone number (NULL).",
            "patients: Ravi Teja (13) has no blood group saved (NULL).",
            "patients: 7 patients have no insurance (NULL): 2, 5, 8, 11, 13, 17 and 20.",
            "patients: Anitha Kumari (20) matches LIKE '%Kumar%' as well as the three Kumars.",
            "appointments: the 3 Cancelled ones (5, 9, 16) have no reason (NULL).",
            "appointments: 22 to 25 are Booked for December 2025 and have not happened yet.",
            "admissions: 10, 11 and 12 are still in the ward: discharged_on and bill are NULL.",
        ],
        {"patients": (0, 0), "appointments": (1, 0), "doctors": (2, 0), "admissions": (1, 1)},
        {
            "appointments.patient_id": "books",
            "appointments.doctor_id": "sees",
            "admissions.patient_id": "stays",
            "admissions.doctor_id": "treats",
        },
    )
    db.table(
        "doctors",
        "One row per doctor of the hospital.",
        [
            C("doctor_id", "INTEGER", "Number that names one doctor", pk=True),
            C("name", "TEXT", "The doctor's full name"),
            C("specialty", "TEXT", "The kind of illness the doctor treats"),
            C("fee", "INTEGER", "Fee for one appointment in rupees"),
            C("phone", "TEXT", "The doctor's phone number"),
            C("joined_on", "TEXT", "The day the doctor joined the hospital"),
        ],
        [
            (1, "Dr. Ramesh Gupta", "Cardiology", 800, "9848030001", "2012-06-01"),
            (2, "Dr. Sunita Rao", "Paediatrics", 500, "9848030002", "2014-01-15"),
            (3, "Dr. Imran Khan", "Dermatology", 600, "9848030003", "2016-08-10"),
            (4, "Dr. Kavitha Reddy", "General Medicine", 400, "9848030004", "2010-03-22"),
            (5, "Dr. Anil Mehta", "Neurology", 1000, "9848030005", "2018-11-05"),
            (6, "Dr. Farah Siddiqui", "ENT", 500, "9848030006", "2019-07-01"),
            (7, "Dr. Prakash Joshi", "Cardiology", 900, "9848030007", "2021-02-12"),
            (8, "Dr. Deepa Nair", "General Medicine", 400, "9848030008", "2025-10-01"),
        ],
    )
    db.table(
        "patients",
        "One row per patient who has come to the hospital.",
        [
            C("patient_id", "INTEGER", "Number that names one patient", pk=True),
            C("name", "TEXT", "The patient's full name"),
            C("gender", "TEXT", "F or M"),
            C("born_on", "TEXT", "Date of birth"),
            C("city", "TEXT", "Home city"),
            C("phone", "TEXT", "Phone number (NULL when not given)"),
            C("blood_group", "TEXT", "Blood group, like O+ (NULL when not known)"),
            C("insurance", "TEXT", "The health insurance plan (NULL when the patient has none)"),
        ],
        [
            (1, "Anil Kumar", "M", "1968-04-12", "Hyderabad", "9848022001", "B+", "Star Health"),
            (2, "Sita Devi", "F", "1975-09-03", "Vijayawada", "9848022002", "O+", None),
            (3, "Rajesh Patel", "M", "1982-01-25", "Pune", "9822033003", "A+", "HDFC Ergo"),
            (4, "Fatima Begum", "F", "1990-07-14", "Hyderabad", None, "O-", "Ayushman Bharat"),
            (5, "Vijay Kumar", "M", "2015-03-30", "Guntur", "9848022005", "B+", None),
            (6, "Lakshmi Prasad", "F", "1958-11-08", "Visakhapatnam", "9848022006", "AB+", "Star Health"),
            (7, "Arun Joshi", "M", "1995-05-21", "Bengaluru", "9845044007", "O+", "HDFC Ergo"),
            (8, "Nisha Agarwal", "F", "2001-12-02", "Delhi", "9810055008", "A-", None),
            (9, "Mohan Das", "M", "1949-02-17", "Chennai", "9840066009", "B-", "Ayushman Bharat"),
            (10, "Kavya Reddy", "F", "2018-08-09", "Hyderabad", "9848022010", "O+", "Star Health"),
            (11, "Sanjay Mishra", "M", "1987-10-27", "Mumbai", None, "A+", None),
            (12, "Geeta Sharma", "F", "1972-06-19", "Pune", "9822033012", "B+", "HDFC Ergo"),
            (13, "Ravi Teja", "M", "1999-03-11", "Warangal", "9848022013", None, None),
            (14, "Padma Rao", "F", "1965-01-04", "Vijayawada", "9848022014", "O+", "Ayushman Bharat"),
            (15, "Harish Kumar", "M", "1979-09-23", "Hyderabad", "9848022015", "AB-", "Star Health"),
            (16, "Shreya Iyer", "F", "2010-04-15", "Chennai", "9840066016", "A+", "HDFC Ergo"),
            (17, "Abdul Rahman", "M", "1955-12-29", "Hyderabad", "9848022017", "O+", None),
            (18, "Neha Kapoor", "F", "1993-07-07", "Delhi", "9810055018", "B+", "Star Health"),
            (19, "Suresh Naidu", "M", "1970-08-16", "Guntur", "9848022019", "A+", "Ayushman Bharat"),
            (20, "Anitha Kumari", "F", "1984-02-28", "Visakhapatnam", "9848022020", "O-", None),
        ],
    )
    db.table(
        "appointments",
        "One row per appointment a patient booked with a doctor.",
        [
            C("appointment_id", "INTEGER", "Number that names one appointment", pk=True),
            C("patient_id", "INTEGER", "The patient who booked it", fk="patients.patient_id"),
            C("doctor_id", "INTEGER", "The doctor the patient sees", fk="doctors.doctor_id"),
            C("appointment_on", "TEXT", "The day of the appointment"),
            C("appointment_time", "TEXT", "The time of the appointment, like 09:30"),
            C("status", "TEXT", "Completed, Cancelled or Booked"),
            C("reason", "TEXT", "Why the patient came (NULL when cancelled)"),
        ],
        [
            (1, 1, 1, "2025-11-03", "09:30", "Completed", "Chest pain"),
            (2, 2, 4, "2025-11-03", "10:00", "Completed", "Fever"),
            (3, 3, 3, "2025-11-04", "11:00", "Completed", "Skin rash"),
            (4, 5, 2, "2025-11-04", "09:00", "Completed", "Cough and cold"),
            (5, 6, 7, "2025-11-05", "12:00", "Cancelled", None),
            (6, 7, 5, "2025-11-06", "10:30", "Completed", "Headache"),
            (7, 9, 1, "2025-11-07", "09:30", "Completed", "High blood pressure"),
            (8, 10, 2, "2025-11-07", "10:00", "Completed", "Fever"),
            (9, 4, 4, "2025-11-10", "11:30", "Cancelled", None),
            (10, 11, 6, "2025-11-10", "15:00", "Completed", "Ear pain"),
            (11, 12, 3, "2025-11-11", "16:00", "Completed", "Hair fall"),
            (12, 1, 1, "2025-11-12", "09:30", "Completed", "Follow-up"),
            (13, 14, 4, "2025-11-13", "10:00", "Completed", "Diabetes check"),
            (14, 15, 7, "2025-11-14", "11:00", "Completed", "Chest pain"),
            (15, 16, 2, "2025-11-17", "09:00", "Completed", "Vaccination"),
            (16, 8, 6, "2025-11-18", "17:00", "Cancelled", None),
            (17, 17, 5, "2025-11-19", "10:30", "Completed", "Dizziness"),
            (18, 18, 3, "2025-11-20", "12:30", "Completed", "Acne"),
            (19, 19, 1, "2025-11-21", "09:30", "Completed", "Follow-up"),
            (20, 2, 4, "2025-11-24", "10:00", "Completed", "Follow-up"),
            (21, 13, 6, "2025-11-25", "15:30", "Completed", "Sore throat"),
            (22, 20, 4, "2025-12-01", "11:00", "Booked", "Back pain"),
            (23, 3, 5, "2025-12-02", "10:30", "Booked", "Migraine"),
            (24, 6, 7, "2025-12-03", "12:00", "Booked", "Chest pain"),
            (25, 9, 1, "2025-12-04", "09:30", "Booked", "Follow-up"),
        ],
    )
    db.table(
        "admissions",
        "One row per stay of a patient in a hospital ward.",
        [
            C("admission_id", "INTEGER", "Number that names one stay", pk=True),
            C("patient_id", "INTEGER", "The patient who stayed", fk="patients.patient_id"),
            C("doctor_id", "INTEGER", "The doctor in charge", fk="doctors.doctor_id"),
            C("ward", "TEXT", "General, Cardiac, Children or ICU"),
            C("admitted_on", "TEXT", "The day the patient came in"),
            C("discharged_on", "TEXT", "The day the patient went home (NULL while still in the ward)"),
            C("bill", "INTEGER", "The bill in rupees (NULL until the patient goes home)"),
        ],
        [
            (1, 1, 1, "Cardiac", "2025-10-02", "2025-10-08", 185000),
            (2, 9, 1, "Cardiac", "2025-10-11", "2025-10-20", 240000),
            (3, 5, 2, "Children", "2025-10-15", "2025-10-18", 32000),
            (4, 17, 5, "General", "2025-10-21", "2025-10-29", 96000),
            (5, 6, 7, "Cardiac", "2025-10-27", "2025-11-04", 210000),
            (6, 14, 4, "General", "2025-11-02", "2025-11-06", 45000),
            (7, 10, 2, "Children", "2025-11-08", "2025-11-11", 28000),
            (8, 2, 4, "General", "2025-11-14", "2025-11-19", 52000),
            (9, 19, 1, "ICU", "2025-11-20", "2025-11-27", 310000),
            (10, 15, 7, "Cardiac", "2025-11-26", None, None),
            (11, 12, 4, "General", "2025-11-28", None, None),
            (12, 11, 5, "ICU", "2025-11-29", None, None),
        ],
    )
    return db


# --------------------------------------------------------------------------
# Company (3.6 self join, 5.8 recursive CTE, chapter 8, 10.4)
# --------------------------------------------------------------------------


def company():
    db = Db(
        "company",
        "Company",
        "A software company: its departments, its employees (each with a manager), their salary history and projects.",
        [
            "A department has many employees.",
            "An employee has one manager, who is also an employee.",
            "An employee has many salary rows over the years; the current one has no end date.",
            "A project belongs to a department and has one lead and many members.",
        ],
        [
            "departments: Legal (6) has no employees and no projects yet (for LEFT JOIN).",
            "employees: Rajesh Iyer (1), the CEO, has no manager (manager_id is NULL).",
            "employees: the chain Rajesh Iyer > Anita Desai > Sanjay Kulkarni > Arjun Menon > Farhan Qureshi > "
            "Tarun Bose is 6 levels deep (for self join and recursive CTE).",
            "salaries: every employee has exactly one current row (ends_on is NULL); employees 1, 5, 7 and 11 also have "
            "an older row.",
            "salaries: Tarun Bose (15) and Ishita Malhotra (16) earn the same, 40000 (a tie).",
            "projects: Payroll App (1) and Tax Filing Tool (4) have ended; the others have ends_on NULL.",
            "projects: Hiring Tracker (5) has no members yet.",
            "project_members: employees 1, 2, 6, 14 and 16 are on no project.",
        ],
        {"salaries": (0, 0), "employees": (1, 0), "departments": (2, 0), "project_members": (1, 1), "projects": (2, 1)},
        {
            "employees.dept_id": "has",
            "employees.manager_id": "manages",
            "salaries.employee_id": "earns",
            "projects.dept_id": "owns",
            "projects.lead_id": "leads",
            "project_members.project_id": "has",
            "project_members.employee_id": "on",
        },
    )
    db.table(
        "departments",
        "One row per department of the company.",
        [
            C("dept_id", "INTEGER", "Number that names one department", pk=True),
            C("name", "TEXT", "Name of the department"),
            C("city", "TEXT", "The city of its office"),
            C("budget", "INTEGER", "Money it can spend in a year, in rupees"),
        ],
        [
            (1, "Leadership", "Hyderabad", 20000000),
            (2, "Engineering", "Hyderabad", 12000000),
            (3, "Sales", "Bengaluru", 6000000),
            (4, "Finance", "Mumbai", 4000000),
            (5, "Human Resources", "Hyderabad", 2500000),
            (6, "Legal", "Delhi", 1500000),
        ],
    )
    people = [
        (1, "Rajesh Iyer", "Chief Executive Officer", 1, None, "2015-04-01", "Hyderabad"),
        (2, "Anita Desai", "Head of Engineering", 2, 1, "2016-06-15", "Hyderabad"),
        (3, "Vikram Rao", "Head of Sales", 3, 1, "2017-01-09", "Bengaluru"),
        (4, "Meera Pillai", "Finance Manager", 4, 1, "2016-11-21", "Mumbai"),
        (5, "Sanjay Kulkarni", "Engineering Manager", 2, 2, "2018-03-12", "Hyderabad"),
        (6, "Pooja Shetty", "HR Manager", 5, 1, "2019-07-01", "Hyderabad"),
        (7, "Arjun Menon", "Senior Developer", 2, 5, "2019-02-18", "Hyderabad"),
        (8, "Kavya Nair", "Senior Developer", 2, 5, "2020-08-03", "Bengaluru"),
        (9, "Rohit Bansal", "Sales Executive", 3, 3, "2021-05-10", "Bengaluru"),
        (10, "Neha Joshi", "Accountant", 4, 4, "2021-09-27", "Mumbai"),
        (11, "Farhan Qureshi", "Developer", 2, 7, "2022-01-17", "Hyderabad"),
        (12, "Divya Krishnan", "Developer", 2, 7, "2022-07-04", "Chennai"),
        (13, "Manish Agarwal", "Sales Executive", 3, 3, "2023-02-13", "Pune"),
        (14, "Shalini Das", "HR Executive", 5, 6, "2023-06-19", "Hyderabad"),
        (15, "Tarun Bose", "Junior Developer", 2, 11, "2024-07-15", "Hyderabad"),
        (16, "Ishita Malhotra", "Junior Developer", 2, 8, "2025-01-06", "Bengaluru"),
    ]
    rows = [(i, n, n.lower().replace(" ", ".") + "@company.example", job, d, m, j, c) for i, n, job, d, m, j, c in people]
    db.table(
        "employees",
        "One row per person who works at the company.",
        [
            C("employee_id", "INTEGER", "Number that names one employee", pk=True),
            C("name", "TEXT", "The employee's full name"),
            C("email", "TEXT", "Work email address"),
            C("job_title", "TEXT", "The employee's job"),
            C("dept_id", "INTEGER", "The department the employee works in", fk="departments.dept_id"),
            C("manager_id", "INTEGER", "The employee's manager (NULL for the CEO)", fk="employees.employee_id"),
            C("joined_on", "TEXT", "The day the employee joined"),
            C("city", "TEXT", "The city the employee works from"),
        ],
        rows,
    )
    db.table(
        "salaries",
        "One row per salary an employee was paid over a stretch of time.",
        [
            C("salary_id", "INTEGER", "Number that names one salary row", pk=True),
            C("employee_id", "INTEGER", "The employee paid", fk="employees.employee_id"),
            C("amount", "INTEGER", "Salary per month in rupees"),
            C("starts_on", "TEXT", "The first day of this salary"),
            C("ends_on", "TEXT", "The last day of this salary (NULL for the current salary)"),
        ],
        [
            (1, 1, 400000, "2015-04-01", "2022-03-31"),
            (2, 1, 550000, "2022-04-01", None),
            (3, 2, 300000, "2016-06-15", None),
            (4, 3, 250000, "2017-01-09", None),
            (5, 4, 180000, "2016-11-21", None),
            (6, 5, 150000, "2018-03-12", "2023-03-31"),
            (7, 5, 190000, "2023-04-01", None),
            (8, 6, 120000, "2019-07-01", None),
            (9, 7, 95000, "2019-02-18", "2024-03-31"),
            (10, 7, 130000, "2024-04-01", None),
            (11, 8, 125000, "2020-08-03", None),
            (12, 9, 60000, "2021-05-10", None),
            (13, 10, 70000, "2021-09-27", None),
            (14, 11, 65000, "2022-01-17", "2024-03-31"),
            (15, 11, 85000, "2024-04-01", None),
            (16, 12, 80000, "2022-07-04", None),
            (17, 13, 55000, "2023-02-13", None),
            (18, 14, 45000, "2023-06-19", None),
            (19, 15, 40000, "2024-07-15", None),
            (20, 16, 40000, "2025-01-06", None),
        ],
    )
    db.table(
        "projects",
        "One row per project the company runs.",
        [
            C("project_id", "INTEGER", "Number that names one project", pk=True),
            C("name", "TEXT", "Name of the project"),
            C("dept_id", "INTEGER", "The department that owns it", fk="departments.dept_id"),
            C("lead_id", "INTEGER", "The employee who leads it", fk="employees.employee_id"),
            C("starts_on", "TEXT", "The day it started"),
            C("ends_on", "TEXT", "The day it ended (NULL while it is still running)"),
            C("budget", "INTEGER", "Money it can spend, in rupees"),
        ],
        [
            (1, "Payroll App", 2, 5, "2024-01-15", "2024-09-30", 2500000),
            (2, "Customer Portal", 2, 7, "2024-06-01", None, 4000000),
            (3, "Sales Dashboard", 3, 3, "2025-02-01", None, 1500000),
            (4, "Tax Filing Tool", 4, 4, "2025-04-01", "2025-08-31", 800000),
            (5, "Hiring Tracker", 5, 6, "2025-10-01", None, 600000),
        ],
    )
    db.table(
        "project_members",
        "One row per employee working on a project.",
        [
            C("member_id", "INTEGER", "Number that names one membership", pk=True),
            C("project_id", "INTEGER", "The project", fk="projects.project_id"),
            C("employee_id", "INTEGER", "The employee on it", fk="employees.employee_id"),
            C("role", "TEXT", "Lead, Developer, Tester or Analyst"),
            C("hours_per_week", "INTEGER", "Hours a week the employee gives to it"),
        ],
        [
            (1, 1, 5, "Lead", 10),
            (2, 1, 7, "Developer", 30),
            (3, 1, 11, "Developer", 40),
            (4, 2, 7, "Lead", 20),
            (5, 2, 8, "Developer", 40),
            (6, 2, 12, "Developer", 40),
            (7, 2, 15, "Tester", 20),
            (8, 3, 3, "Lead", 10),
            (9, 3, 9, "Analyst", 20),
            (10, 3, 13, "Analyst", 20),
            (11, 3, 12, "Developer", 15),
            (12, 4, 4, "Lead", 15),
            (13, 4, 10, "Analyst", 30),
        ],
    )
    return db


# --------------------------------------------------------------------------
# Online shop (chapter 4, chapter 9, 10.2)
# --------------------------------------------------------------------------


def shop():
    db = Db(
        "shop",
        "Online shop",
        "An online shop: its customers, the products it sells, the orders customers place and the items in each order.",
        [
            "A customer places many orders.",
            "An order has many items.",
            "A product can be in many order items.",
        ],
        [
            "customers: Kiran Shetty (11) and Ritu Chawla (12) have placed no orders (for LEFT JOIN and COUNT).",
            "customers: Fatima Shaikh (4) has no phone number (NULL).",
            "products: Yoga Mat (11) and Smart Watch (12) have never been ordered.",
            "products: Ball Pen Box (10) is out of stock (stock is 0).",
            "orders: 5 and 12 were Cancelled; 15, 16 and 18 are still Shipped.",
            "orders: Rohan Mehta (1) placed 3 orders, the most.",
        ],
        {"customers": (0, 0), "orders": (1, 0), "order_items": (1, 1), "products": (2, 1)},
        {"orders.customer_id": "places", "order_items.order_id": "has", "order_items.product_id": "for"},
    )
    db.table(
        "customers",
        "One row per customer with an account at the shop.",
        [
            C("customer_id", "INTEGER", "Number that names one customer", pk=True),
            C("name", "TEXT", "The customer's full name"),
            C("email", "TEXT", "Email address"),
            C("city", "TEXT", "The city orders go to"),
            C("state", "TEXT", "The state of that city"),
            C("joined_on", "TEXT", "The day the customer made an account"),
            C("phone", "TEXT", "Phone number (NULL when not given)"),
        ],
        [
            (1, "Rohan Mehta", "rohan.mehta@mail.example", "Mumbai", "Maharashtra", "2023-01-14", "9820011001"),
            (2, "Sneha Kulkarni", "sneha.kulkarni@mail.example", "Pune", "Maharashtra", "2023-03-02", "9822011002"),
            (3, "Aditya Rao", "aditya.rao@mail.example", "Bengaluru", "Karnataka", "2023-04-18", "9845011003"),
            (4, "Fatima Shaikh", "fatima.shaikh@mail.example", "Hyderabad", "Telangana", "2023-06-25", None),
            (5, "Gaurav Singh", "gaurav.singh@mail.example", "Delhi", "Delhi", "2023-08-09", "9810011005"),
            (6, "Lavanya Reddy", "lavanya.reddy@mail.example", "Hyderabad", "Telangana", "2023-10-30", "9848011006"),
            (7, "Prakash Yadav", "prakash.yadav@mail.example", "Lucknow", "Uttar Pradesh", "2024-01-05", "9839011007"),
            (8, "Deepika Menon", "deepika.menon@mail.example", "Kochi", "Kerala", "2024-02-20", "9847011008"),
            (9, "Imran Sheikh", "imran.sheikh@mail.example", "Mumbai", "Maharashtra", "2024-05-11", "9820011009"),
            (10, "Bhavna Patel", "bhavna.patel@mail.example", "Ahmedabad", "Gujarat", "2024-07-22", "9825011010"),
            (11, "Kiran Shetty", "kiran.shetty@mail.example", "Bengaluru", "Karnataka", "2024-11-03", "9845011011"),
            (12, "Ritu Chawla", "ritu.chawla@mail.example", "Delhi", "Delhi", "2025-01-19", "9810011012"),
        ],
    )
    db.table(
        "products",
        "One row per product the shop sells.",
        [
            C("product_id", "INTEGER", "Number that names one product", pk=True),
            C("name", "TEXT", "Name of the product"),
            C("category", "TEXT", "The kind of product, like Electronics"),
            C("brand", "TEXT", "The company that makes it"),
            C("price", "INTEGER", "Price today in rupees"),
            C("stock", "INTEGER", "How many are in the store room now"),
        ],
        [
            (1, "Wireless Mouse", "Electronics", "Orbit", 699, 120),
            (2, "USB-C Charger", "Electronics", "Orbit", 1299, 80),
            (3, "Bluetooth Speaker", "Electronics", "Zenith", 2499, 45),
            (4, "Cotton Kurta", "Clothing", "Kaveri", 899, 60),
            (5, "Denim Jeans", "Clothing", "Kaveri", 1599, 40),
            (6, "Running Shoes", "Footwear", "Stride", 2999, 25),
            (7, "Steel Water Bottle", "Home", "Nilgiri", 449, 150),
            (8, "Pressure Cooker", "Home", "Nilgiri", 2199, 30),
            (9, "Notebook Pack", "Stationery", "Saffron", 250, 200),
            (10, "Ball Pen Box", "Stationery", "Saffron", 120, 0),
            (11, "Yoga Mat", "Sports", "Stride", 799, 35),
            (12, "Smart Watch", "Electronics", "Zenith", 4999, 15),
        ],
    )
    db.table(
        "orders",
        "One row per order a customer placed.",
        [
            C("order_id", "INTEGER", "Number that names one order", pk=True),
            C("customer_id", "INTEGER", "The customer who placed it", fk="customers.customer_id"),
            C("ordered_on", "TEXT", "The day the order was placed"),
            C("status", "TEXT", "Delivered, Shipped or Cancelled"),
            C("payment_method", "TEXT", "UPI, Card, Net Banking or Cash on Delivery"),
            C("shipping_fee", "INTEGER", "Delivery charge in rupees (0 when free)"),
        ],
        [
            (1, 1, "2025-01-05", "Delivered", "UPI", 0),
            (2, 2, "2025-01-12", "Delivered", "Card", 40),
            (3, 1, "2025-01-20", "Delivered", "UPI", 0),
            (4, 3, "2025-02-03", "Delivered", "Cash on Delivery", 60),
            (5, 4, "2025-02-14", "Cancelled", "UPI", 0),
            (6, 5, "2025-02-25", "Delivered", "Net Banking", 40),
            (7, 6, "2025-03-08", "Delivered", "UPI", 0),
            (8, 2, "2025-03-19", "Delivered", "UPI", 0),
            (9, 7, "2025-04-02", "Delivered", "Cash on Delivery", 60),
            (10, 8, "2025-04-15", "Delivered", "Card", 0),
            (11, 1, "2025-05-01", "Delivered", "Card", 0),
            (12, 9, "2025-05-18", "Cancelled", "Cash on Delivery", 60),
            (13, 10, "2025-06-07", "Delivered", "UPI", 40),
            (14, 3, "2025-06-21", "Delivered", "UPI", 0),
            (15, 5, "2025-07-09", "Shipped", "Card", 40),
            (16, 6, "2025-07-26", "Shipped", "UPI", 0),
            (17, 4, "2025-08-04", "Delivered", "Net Banking", 40),
            (18, 8, "2025-08-17", "Shipped", "Cash on Delivery", 60),
        ],
    )
    db.table(
        "order_items",
        "One row per product in an order.",
        [
            C("order_item_id", "INTEGER", "Number that names one order item", pk=True),
            C("order_id", "INTEGER", "The order it belongs to", fk="orders.order_id"),
            C("product_id", "INTEGER", "The product bought", fk="products.product_id"),
            C("quantity", "INTEGER", "How many were bought"),
            C("unit_price", "INTEGER", "Price of one, in rupees, on the day of the order"),
        ],
        [
            (1, 1, 1, 1, 699),
            (2, 1, 9, 2, 250),
            (3, 2, 4, 1, 899),
            (4, 3, 3, 1, 2499),
            (5, 4, 6, 1, 2999),
            (6, 4, 7, 2, 449),
            (7, 5, 5, 1, 1599),
            (8, 6, 2, 1, 1299),
            (9, 6, 1, 1, 699),
            (10, 7, 8, 1, 2199),
            (11, 8, 9, 3, 250),
            (12, 8, 10, 2, 120),
            (13, 9, 4, 2, 899),
            (14, 10, 3, 1, 2499),
            (15, 11, 7, 4, 449),
            (16, 12, 6, 1, 2999),
            (17, 13, 5, 1, 1599),
            (18, 13, 4, 1, 899),
            (19, 14, 2, 1, 1299),
            (20, 15, 1, 2, 699),
            (21, 16, 9, 5, 250),
            (22, 17, 8, 1, 2199),
            (23, 17, 7, 1, 449),
            (24, 18, 3, 1, 2499),
            (25, 18, 10, 3, 120),
        ],
    )
    return db


# --------------------------------------------------------------------------
# Bank (chapter 5 except 5.8)
# --------------------------------------------------------------------------


def bank():
    db = Db(
        "bank",
        "Bank",
        "A bank: its customers, their accounts, the money moving in and out of each account, and their loans.",
        [
            "A customer opens many accounts.",
            "An account has many transactions.",
            "A customer can take many loans.",
        ],
        [
            "customers: Shruti Bhatt (9) has a loan but no account (for NOT EXISTS and EXCEPT).",
            "customers: Asif Khan (6) and Gopal Krishna (10) have no loan.",
            "customers: Asif Khan (6) has no email (NULL); Nitin Saxena (8) and Shruti Bhatt (9) are still Pending KYC.",
            "accounts: 8 and 13 are Closed with balance 0.",
            "accounts: the Fixed Deposits (2, 11) and the closed accounts (8, 13) have no transactions.",
            "transactions: Salary comes in every month for accounts 1, 6 and 9, so the same amount repeats.",
            "loans: 5, 8 and 9 are Closed; the rest are Active.",
            "loans: Ramesh Choudhary (1) has 2 loans and 2 accounts, so a join of the two repeats his rows (for row explosion in 5.5).",
        ],
        {"loans": (0, 0), "customers": (1, 0), "accounts": (2, 0), "transactions": (2, 1)},
        {"accounts.customer_id": "opens", "transactions.account_id": "has", "loans.customer_id": "takes"},
    )
    custs = [
        (1, "Ramesh Choudhary", "Jaipur", "1972-03-15", "2010-05-20", "Verified"),
        (2, "Sunita Agarwal", "Kolkata", "1980-07-08", "2012-11-02", "Verified"),
        (3, "Mahesh Pandey", "Lucknow", "1965-12-01", "2008-02-14", "Verified"),
        (4, "Priyanka Joshi", "Pune", "1992-04-22", "2018-06-30", "Verified"),
        (5, "Venkatesh Subramanian", "Chennai", "1985-09-10", "2015-01-12", "Verified"),
        (6, "Asif Khan", "Hyderabad", "1990-01-28", "2019-08-05", "Verified"),
        (7, "Kavitha Raman", "Coimbatore", "1978-06-17", "2011-03-09", "Verified"),
        (8, "Nitin Saxena", "Delhi", "1995-10-05", "2021-07-19", "Pending"),
        (9, "Shruti Bhatt", "Ahmedabad", "2000-02-11", "2024-09-01", "Pending"),
        (10, "Gopal Krishna", "Mysuru", "1960-05-30", "2005-10-25", "Verified"),
    ]
    rows = [
        (i, n, c, b, j, None if i == 6 else n.lower().replace(" ", ".") + "@mail.example", k)
        for i, n, c, b, j, k in custs
    ]
    db.table(
        "customers",
        "One row per customer of the bank.",
        [
            C("customer_id", "INTEGER", "Number that names one customer", pk=True),
            C("name", "TEXT", "The customer's full name"),
            C("city", "TEXT", "Home city"),
            C("born_on", "TEXT", "Date of birth"),
            C("joined_on", "TEXT", "The day the customer joined the bank"),
            C("email", "TEXT", "Email address (NULL when not given)"),
            C("kyc_status", "TEXT", "Verified when the bank has checked the ID papers, else Pending"),
        ],
        rows,
    )
    db.table(
        "accounts",
        "One row per bank account.",
        [
            C("account_id", "INTEGER", "Number that names one account", pk=True),
            C("customer_id", "INTEGER", "The customer who owns it", fk="customers.customer_id"),
            C("type", "TEXT", "Savings, Current or Fixed Deposit"),
            C("branch", "TEXT", "The branch where it was opened"),
            C("opened_on", "TEXT", "The day it was opened"),
            C("balance", "INTEGER", "Money in the account today, in rupees"),
            C("status", "TEXT", "Active or Closed"),
        ],
        [
            (1, 1, "Savings", "Jaipur Main", "2010-05-20", 245000, "Active"),
            (2, 1, "Fixed Deposit", "Jaipur Main", "2020-01-10", 500000, "Active"),
            (3, 2, "Savings", "Kolkata Park Street", "2012-11-02", 82000, "Active"),
            (4, 2, "Current", "Kolkata Park Street", "2016-04-18", 310000, "Active"),
            (5, 3, "Savings", "Lucknow Hazratganj", "2008-02-14", 56000, "Active"),
            (6, 4, "Savings", "Pune FC Road", "2018-06-30", 134000, "Active"),
            (7, 5, "Savings", "Chennai T Nagar", "2015-01-12", 98000, "Active"),
            (8, 5, "Current", "Chennai T Nagar", "2019-09-23", 0, "Closed"),
            (9, 6, "Savings", "Hyderabad Ameerpet", "2019-08-05", 47000, "Active"),
            (10, 7, "Savings", "Coimbatore RS Puram", "2011-03-09", 176000, "Active"),
            (11, 7, "Fixed Deposit", "Coimbatore RS Puram", "2023-05-15", 300000, "Active"),
            (12, 8, "Savings", "Delhi Connaught Place", "2021-07-19", 12000, "Active"),
            (13, 10, "Savings", "Mysuru Main", "2005-10-25", 0, "Closed"),
            (14, 10, "Savings", "Mysuru Main", "2022-02-01", 89000, "Active"),
        ],
    )
    db.table(
        "transactions",
        "One row per time money came into or went out of an account.",
        [
            C("transaction_id", "INTEGER", "Number that names one transaction", pk=True),
            C("account_id", "INTEGER", "The account", fk="accounts.account_id"),
            C("made_on", "TEXT", "The day of the transaction"),
            C("type", "TEXT", "Credit (money in) or Debit (money out)"),
            C("amount", "INTEGER", "How much money, in rupees"),
            C("channel", "TEXT", "How it was made: UPI, ATM, NEFT or Branch"),
            C("description", "TEXT", "A short note, like Salary"),
        ],
        [
            (1, 1, "2025-04-01", "Credit", 85000, "NEFT", "Salary"),
            (2, 1, "2025-04-05", "Debit", 2500, "UPI", "Electricity bill"),
            (3, 3, "2025-04-05", "Debit", 4000, "ATM", "Cash withdrawal"),
            (4, 4, "2025-04-07", "Credit", 150000, "NEFT", "Client payment"),
            (5, 6, "2025-04-08", "Credit", 62000, "NEFT", "Salary"),
            (6, 6, "2025-04-10", "Debit", 18000, "UPI", "House rent"),
            (7, 7, "2025-04-10", "Debit", 3000, "ATM", "Cash withdrawal"),
            (8, 9, "2025-04-12", "Credit", 45000, "NEFT", "Salary"),
            (9, 10, "2025-04-15", "Credit", 20000, "Branch", "Cash deposit"),
            (10, 12, "2025-04-15", "Debit", 499, "UPI", "Mobile recharge"),
            (11, 4, "2025-04-18", "Debit", 75000, "NEFT", "Supplier payment"),
            (12, 1, "2025-04-20", "Debit", 15000, "UPI", "School fees"),
            (13, 5, "2025-04-22", "Credit", 30000, "Branch", "Pension"),
            (14, 14, "2025-04-25", "Credit", 30000, "NEFT", "Pension"),
            (15, 9, "2025-04-28", "Debit", 6000, "ATM", "Cash withdrawal"),
            (16, 1, "2025-05-01", "Credit", 85000, "NEFT", "Salary"),
            (17, 6, "2025-05-02", "Credit", 62000, "NEFT", "Salary"),
            (18, 3, "2025-05-05", "Debit", 2200, "UPI", "Electricity bill"),
            (19, 7, "2025-05-06", "Credit", 40000, "NEFT", "Client payment"),
            (20, 9, "2025-05-08", "Credit", 45000, "NEFT", "Salary"),
            (21, 10, "2025-05-10", "Debit", 8000, "UPI", "Groceries"),
            (22, 12, "2025-05-12", "Credit", 25000, "NEFT", "Salary"),
            (23, 4, "2025-05-15", "Credit", 90000, "NEFT", "Client payment"),
            (24, 6, "2025-05-20", "Debit", 18000, "UPI", "House rent"),
            (25, 14, "2025-05-25", "Credit", 30000, "NEFT", "Pension"),
        ],
    )
    db.table(
        "loans",
        "One row per loan the bank gave a customer.",
        [
            C("loan_id", "INTEGER", "Number that names one loan", pk=True),
            C("customer_id", "INTEGER", "The customer who took it", fk="customers.customer_id"),
            C("type", "TEXT", "Home, Car, Personal or Education"),
            C("amount", "INTEGER", "Money lent, in rupees"),
            C("interest_rate", "REAL", "Interest per year, in per cent"),
            C("starts_on", "TEXT", "The day the loan started"),
            C("tenure_months", "INTEGER", "How many months to pay it back"),
            C("status", "TEXT", "Active or Closed"),
        ],
        [
            (1, 1, "Home", 3500000, 8.5, "2018-07-01", 240, "Active"),
            (2, 2, "Car", 800000, 9.2, "2021-03-15", 60, "Active"),
            (3, 4, "Personal", 300000, 11.0, "2023-02-10", 36, "Active"),
            (4, 5, "Home", 4200000, 8.4, "2020-10-01", 240, "Active"),
            (5, 3, "Personal", 200000, 11.5, "2016-05-20", 36, "Closed"),
            (6, 8, "Education", 900000, 9.8, "2021-08-01", 84, "Active"),
            (7, 9, "Personal", 150000, 12.0, "2025-03-01", 24, "Active"),
            (8, 7, "Car", 650000, 9.0, "2017-01-15", 60, "Closed"),
            (9, 1, "Car", 700000, 9.1, "2012-04-01", 60, "Closed"),
        ],
    )
    return db


# --------------------------------------------------------------------------
# Food delivery (chapter 7, 10.3)
# --------------------------------------------------------------------------


def food():
    db = Db(
        "food",
        "Food delivery",
        "A food delivery app: restaurants, their menu items, delivery riders and every delivery with the time it was "
        "placed and delivered.",
        [
            "A restaurant sells many menu items.",
            "A restaurant gets many deliveries; each delivery is for one menu item.",
            "A rider rides many deliveries.",
        ],
        [
            "restaurants: Irani Chai Cafe (8) joined the app on 2025-11-15: no rating yet (NULL) and no deliveries.",
            "riders: Manjunath Swamy (6) has had no deliveries yet.",
            "riders: the phone numbers are written in different ways ('+91 98480 11224', '98480-11225', "
            "' 9845011228') for cleaning text.",
            "deliveries: the customer names are typed in different ways (' ravi kumar', 'RAVI KUMAR ', 'Mohit  Jain' "
            "with two spaces) for cleaning text in 7.4.",
            "deliveries: three areas are typed in different ways too: 'ameerpet ' (9), ' Madhapur' (11) and "
            "'KUKATPALLY' (17).",
            "deliveries: 5 and 13 were Cancelled: no rider (NULL) and no delivered_at (NULL).",
            "deliveries: there are no deliveries on 2025-11-04, 2025-11-05, 2025-11-11, 2025-11-15 and 2025-11-16 "
            "(for finding gaps in 7.3).",
        ],
        {"restaurants": (0, 0), "menu_items": (1, 0), "deliveries": (0, 1), "riders": (1, 1)},
        {
            "menu_items.restaurant_id": "sells",
            "deliveries.restaurant_id": "gets",
            "deliveries.item_id": "in",
            "deliveries.rider_id": "rides",
        },
    )
    db.table(
        "restaurants",
        "One row per restaurant on the app.",
        [
            C("restaurant_id", "INTEGER", "Number that names one restaurant", pk=True),
            C("name", "TEXT", "Name of the restaurant"),
            C("cuisine", "TEXT", "The kind of food it makes"),
            C("city", "TEXT", "The city it is in"),
            C("area", "TEXT", "The area of the city"),
            C("rating", "REAL", "Average customer rating out of 5 (NULL until the first rating)"),
            C("opened_on", "TEXT", "The day it opened"),
        ],
        [
            (1, "Nawab Biryani House", "Biryani", "Hyderabad", "Ameerpet", 4.4, "2015-03-10"),
            (2, "Udupi Tiffins", "South Indian", "Hyderabad", "Kukatpally", 4.2, "2012-07-01"),
            (3, "Punjab Dhaba", "North Indian", "Hyderabad", "Madhapur", 4.0, "2018-11-20"),
            (4, "Dragon Wok", "Chinese", "Hyderabad", "Gachibowli", 3.8, "2020-02-14"),
            (5, "Andhra Ruchulu", "Andhra", "Hyderabad", "Ameerpet", 4.5, "2016-09-05"),
            (6, "Pizza Corner", "Italian", "Bengaluru", "Koramangala", 3.9, "2019-06-18"),
            (7, "Green Bowl", "Healthy", "Bengaluru", "Indiranagar", 4.1, "2022-01-10"),
            (8, "Irani Chai Cafe", "Cafe", "Hyderabad", "Charminar", None, "2025-11-15"),
        ],
    )
    items = [
        (1, 1, "Chicken Biryani", "Main", 280, 0),
        (2, 1, "Veg Biryani", "Main", 220, 1),
        (3, 2, "Masala Dosa", "Breakfast", 90, 1),
        (4, 2, "Idli Vada", "Breakfast", 70, 1),
        (5, 3, "Paneer Butter Masala", "Main", 260, 1),
        (6, 3, "Butter Naan", "Bread", 50, 1),
        (7, 4, "Veg Hakka Noodles", "Main", 180, 1),
        (8, 4, "Chilli Chicken", "Starter", 240, 0),
        (9, 5, "Andhra Meals", "Main", 200, 1),
        (10, 5, "Gongura Mutton", "Main", 380, 0),
        (11, 6, "Margherita Pizza", "Main", 299, 1),
        (12, 6, "Garlic Bread", "Starter", 149, 1),
        (13, 7, "Quinoa Salad", "Main", 249, 1),
        (14, 7, "Fruit Bowl", "Dessert", 129, 1),
        (15, 8, "Irani Chai", "Drinks", 30, 1),
        (16, 8, "Osmania Biscuits", "Snacks", 60, 1),
    ]
    db.table(
        "menu_items",
        "One row per dish a restaurant sells.",
        [
            C("item_id", "INTEGER", "Number that names one menu item", pk=True),
            C("restaurant_id", "INTEGER", "The restaurant that sells it", fk="restaurants.restaurant_id"),
            C("name", "TEXT", "Name of the dish"),
            C("category", "TEXT", "The kind of dish, like Main or Starter"),
            C("price", "INTEGER", "Price of one plate in rupees"),
            C("is_veg", "INTEGER", "1 for vegetarian, 0 for non-vegetarian"),
        ],
        items,
    )
    db.table(
        "riders",
        "One row per delivery rider.",
        [
            C("rider_id", "INTEGER", "Number that names one rider", pk=True),
            C("name", "TEXT", "The rider's full name"),
            C("phone", "TEXT", "Phone number, as the rider typed it"),
            C("city", "TEXT", "The city the rider works in"),
            C("vehicle", "TEXT", "Bike, Scooter or Bicycle"),
            C("joined_on", "TEXT", "The day the rider joined the app"),
        ],
        [
            (1, "Srinu Yadav", "9848011223", "Hyderabad", "Bike", "2021-02-01"),
            (2, "Mohammed Irfan", "+91 98480 11224", "Hyderabad", "Bike", "2021-06-15"),
            (3, "Ramu Naik", "98480-11225", "Hyderabad", "Scooter", "2022-03-10"),
            (4, "Venkat Rao", "9848011226", "Hyderabad", "Bicycle", "2023-08-21"),
            (5, "Prakash Gowda", "9845011227", "Bengaluru", "Bike", "2022-11-05"),
            (6, "Manjunath Swamy", " 9845011228", "Bengaluru", "Scooter", "2024-05-12"),
        ],
    )
    price = {i[0]: i[4] for i in items}
    rest = {i[0]: i[1] for i in items}
    # (item_id, rider_id, customer_name, customer_area, quantity, status, placed_at, minutes to deliver)
    raw = [
        (3, 3, "Sowmya Iyer", "Kukatpally", 2, "Delivered", "2025-11-01 08:30:00", 28),
        (1, 1, "Ravi Kumar", "Ameerpet", 2, "Delivered", "2025-11-01 12:10:00", 35),
        (9, 2, "Harsha Vardhan", "Ameerpet", 1, "Delivered", "2025-11-02 13:05:00", 35),
        (5, 1, " ravi kumar", "Madhapur", 1, "Delivered", "2025-11-02 20:15:00", 40),
        (8, None, "Neelima Reddy", "Gachibowli", 1, "Cancelled", "2025-11-03 12:40:00", None),
        (2, 2, "Sowmya Iyer", "Ameerpet", 1, "Delivered", "2025-11-03 13:20:00", 32),
        (13, 5, "Ananya Bhat", "Indiranagar", 1, "Delivered", "2025-11-06 13:30:00", 28),
        (11, 5, "Rakesh Gowda", "Koramangala", 2, "Delivered", "2025-11-06 21:00:00", 35),
        (10, 1, "RAVI KUMAR ", "ameerpet ", 1, "Delivered", "2025-11-07 14:00:00", 38),
        (4, 3, "Harsha Vardhan", "Kukatpally", 3, "Delivered", "2025-11-08 08:05:00", 25),
        (6, 4, "Neelima Reddy", " Madhapur", 4, "Delivered", "2025-11-08 20:40:00", 40),
        (1, 2, "Mohit  Jain", "Ameerpet", 1, "Delivered", "2025-11-09 12:50:00", 40),
        (12, None, "rakesh gowda", "Koramangala", 2, "Cancelled", "2025-11-10 22:10:00", None),
        (9, 1, "Harsha Vardhan", "Ameerpet", 2, "Delivered", "2025-11-12 13:10:00", 32),
        (7, 4, "Sowmya Iyer", "Gachibowli", 1, "Delivered", "2025-11-12 19:15:00", 35),
        (14, 5, "Ananya Bhat", "Indiranagar", 2, "Delivered", "2025-11-13 16:20:00", 22),
        (3, 3, "Sowmya Iyer", "KUKATPALLY", 1, "Delivered", "2025-11-14 08:45:00", 30),
        (1, 1, "Ravi Kumar", "Ameerpet", 1, "Delivered", "2025-11-14 20:30:00", 45),
        (5, 4, "Mohit Jain", "Madhapur", 2, "Delivered", "2025-11-17 13:40:00", 36),
        (10, 2, "Harsha Vardhan", "Ameerpet", 2, "Delivered", "2025-11-18 14:15:00", 42),
        (11, 5, "Ananya Bhat", "Koramangala", 1, "Delivered", "2025-11-18 20:05:00", 30),
        (2, 1, "Neelima Reddy", "Ameerpet", 2, "Delivered", "2025-11-19 12:25:00", 33),
        (7, 4, "Ravi Kumar", "Gachibowli", 2, "Delivered", "2025-11-19 19:50:00", 38),
        (13, 5, "Rakesh Gowda", "Indiranagar", 1, "Delivered", "2025-11-20 13:00:00", 26),
        (9, 2, "Sowmya Iyer", "Ameerpet", 1, "Delivered", "2025-11-20 13:35:00", 31),
    ]
    rows = []
    for k, (item, rider, cust, area, qty, status, placed, mins) in enumerate(raw, start=1):
        delivered = None
        if mins is not None:
            h, m = int(placed[11:13]), int(placed[14:16]) + mins
            h, m = h + m // 60, m % 60
            delivered = f"{placed[:11]}{h:02d}:{m:02d}:00"
        rows.append((k, rest[item], item, rider, cust, area, qty, qty * price[item], status, placed, delivered))
    db.table(
        "deliveries",
        "One row per order a customer placed on the app.",
        [
            C("delivery_id", "INTEGER", "Number that names one delivery", pk=True),
            C("restaurant_id", "INTEGER", "The restaurant that cooked it", fk="restaurants.restaurant_id"),
            C("item_id", "INTEGER", "The dish ordered", fk="menu_items.item_id"),
            C("rider_id", "INTEGER", "The rider who took it (NULL when cancelled)", fk="riders.rider_id"),
            C("customer_name", "TEXT", "The customer's name, as the customer typed it"),
            C("customer_area", "TEXT", "The area it went to"),
            C("quantity", "INTEGER", "How many plates"),
            C("amount", "INTEGER", "What the customer paid, in rupees"),
            C("status", "TEXT", "Delivered or Cancelled"),
            C("placed_at", "TEXT", "Date and time the order was placed"),
            C("delivered_at", "TEXT", "Date and time it reached the customer (NULL when cancelled)"),
        ],
        rows,
    )
    return db


# --------------------------------------------------------------------------
# Cricket league (chapter 6)
# --------------------------------------------------------------------------


def cricket():
    db = Db(
        "cricket",
        "Cricket league",
        "A city T20 cricket league: four teams, their players, the matches of one season and each player's score "
        "in each match.",
        [
            "A team has many players.",
            "A match is played between two teams; one of them wins.",
            "A player gets one score row in each match the player played.",
        ],
        [
            "matches: match 5 was washed out by rain: winner_id is NULL and it has no scores.",
            "scores: Aakash Reddy (1) and Karthik Raja (4) both scored 48 once, and three players scored 35 "
            "(ties for RANK and DENSE_RANK).",
            "scores: Yash Pawar (12) scored 0 in match 2.",
            "scores: Omkar Jadhav (11) and Yash Pawar (12) both took 6 wickets in the season (a tie in a team).",
            "matches: Chennai Chargers and Hyderabad Hawks both won 2 matches; Bengaluru Blasters won none.",
        ],
        {"teams": (0, 0), "players": (1, 0), "matches": (0, 1), "scores": (1, 1)},
        {
            "players.team_id": "has",
            "matches.team1_id": "plays",
            "matches.team2_id": "plays",
            "matches.winner_id": "wins",
            "scores.match_id": "has",
            "scores.player_id": "gets",
        },
    )
    db.table(
        "teams",
        "One row per team in the league.",
        [
            C("team_id", "INTEGER", "Number that names one team", pk=True),
            C("name", "TEXT", "Name of the team"),
            C("city", "TEXT", "The team's home city"),
            C("coach", "TEXT", "The team's coach"),
            C("founded", "INTEGER", "The year the team started"),
        ],
        [
            (1, "Hyderabad Hawks", "Hyderabad", "Srinivas Rao", 2018),
            (2, "Chennai Chargers", "Chennai", "Ganesh Iyer", 2018),
            (3, "Bengaluru Blasters", "Bengaluru", "Prasad Hegde", 2019),
            (4, "Mumbai Mariners", "Mumbai", "Ajit Deshmukh", 2019),
        ],
    )
    db.table(
        "players",
        "One row per player in the league.",
        [
            C("player_id", "INTEGER", "Number that names one player", pk=True),
            C("name", "TEXT", "The player's full name"),
            C("team_id", "INTEGER", "The player's team", fk="teams.team_id"),
            C("role", "TEXT", "Batter, Bowler or All-rounder"),
            C("batting_hand", "TEXT", "Right or Left"),
            C("born_on", "TEXT", "Date of birth"),
        ],
        [
            (1, "Aakash Reddy", 1, "Batter", "Right", "2000-04-12"),
            (2, "Sai Kiran", 1, "All-rounder", "Left", "1998-09-03"),
            (3, "Mohammed Faiz", 1, "Bowler", "Right", "2001-01-21"),
            (4, "Karthik Raja", 2, "Batter", "Right", "1997-06-30"),
            (5, "Dinesh Kumar", 2, "All-rounder", "Right", "1999-11-15"),
            (6, "Vignesh Babu", 2, "Bowler", "Left", "2002-03-08"),
            (7, "Rahul Hegde", 3, "Batter", "Left", "1996-12-25"),
            (8, "Naveen Shetty", 3, "All-rounder", "Right", "2000-08-19"),
            (9, "Chetan Gowda", 3, "Bowler", "Right", "1998-02-02"),
            (10, "Siddharth Patil", 4, "Batter", "Right", "1999-05-27"),
            (11, "Omkar Jadhav", 4, "All-rounder", "Left", "2001-10-10"),
            (12, "Yash Pawar", 4, "Bowler", "Right", "2003-07-04"),
        ],
    )
    db.table(
        "matches",
        "One row per match of the season.",
        [
            C("match_id", "INTEGER", "Number that names one match", pk=True),
            C("played_on", "TEXT", "The day of the match"),
            C("venue", "TEXT", "The ground it was played at"),
            C("stage", "TEXT", "League or Final"),
            C("team1_id", "INTEGER", "The home team", fk="teams.team_id"),
            C("team2_id", "INTEGER", "The away team", fk="teams.team_id"),
            C("winner_id", "INTEGER", "The team that won (NULL when there was no result)", fk="teams.team_id"),
        ],
        [
            (1, "2025-04-05", "Hyderabad City Ground", "League", 1, 2, 1),
            (2, "2025-04-06", "Bengaluru City Ground", "League", 3, 4, 4),
            (3, "2025-04-12", "Chennai City Ground", "League", 2, 3, 2),
            (4, "2025-04-13", "Mumbai City Ground", "League", 4, 1, 1),
            (5, "2025-04-19", "Hyderabad City Ground", "League", 1, 3, None),
            (6, "2025-04-20", "Chennai City Ground", "Final", 2, 4, 2),
        ],
    )
    db.table(
        "scores",
        "One row per player in a match: runs made and wickets taken.",
        [
            C("score_id", "INTEGER", "Number that names one score row", pk=True),
            C("match_id", "INTEGER", "The match", fk="matches.match_id"),
            C("player_id", "INTEGER", "The player", fk="players.player_id"),
            C("runs", "INTEGER", "Runs the player made"),
            C("balls", "INTEGER", "Balls the player faced"),
            C("fours", "INTEGER", "Fours the player hit"),
            C("sixes", "INTEGER", "Sixes the player hit"),
            C("wickets", "INTEGER", "Wickets the player took"),
        ],
        [
            (1, 1, 1, 64, 42, 6, 3, 0),
            (2, 1, 2, 35, 24, 3, 1, 2),
            (3, 1, 3, 4, 6, 0, 0, 3),
            (4, 1, 4, 48, 39, 5, 1, 0),
            (5, 1, 5, 22, 18, 2, 0, 1),
            (6, 1, 6, 9, 11, 1, 0, 2),
            (7, 2, 7, 30, 27, 3, 0, 0),
            (8, 2, 8, 41, 30, 4, 2, 1),
            (9, 2, 9, 2, 4, 0, 0, 2),
            (10, 2, 10, 72, 48, 8, 3, 0),
            (11, 2, 11, 18, 12, 1, 1, 2),
            (12, 2, 12, 0, 2, 0, 0, 3),
            (13, 3, 4, 62, 41, 6, 2, 0),
            (14, 3, 5, 40, 29, 3, 2, 2),
            (15, 3, 6, 6, 7, 1, 0, 1),
            (16, 3, 7, 58, 40, 6, 2, 0),
            (17, 3, 8, 35, 25, 2, 2, 1),
            (18, 3, 9, 12, 10, 1, 0, 3),
            (19, 4, 10, 45, 35, 5, 1, 0),
            (20, 4, 11, 27, 20, 2, 1, 1),
            (21, 4, 12, 8, 9, 1, 0, 2),
            (22, 4, 1, 48, 36, 5, 1, 0),
            (23, 4, 2, 30, 21, 2, 1, 1),
            (24, 4, 3, 11, 8, 1, 1, 2),
            (25, 6, 4, 52, 38, 6, 1, 0),
            (26, 6, 5, 33, 22, 2, 2, 1),
            (27, 6, 6, 15, 12, 2, 0, 2),
            (28, 6, 10, 40, 33, 4, 1, 0),
            (29, 6, 11, 35, 26, 3, 1, 3),
            (30, 6, 12, 4, 5, 0, 0, 1),
        ],
    )
    return db


BUILDERS = [college, hospital, company, shop, bank, food, cricket]


def check(db, text):
    con = sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(text)
    bad = con.execute("PRAGMA foreign_key_check").fetchall()
    if bad:
        raise SystemExit(f"{db.id}: foreign key problems {bad[:5]}")
    for t in db.tables:
        ids = [r[0] for r in t["rows"]]
        if len(ids) != len(set(ids)):
            raise SystemExit(f"{db.id}.{t['name']}: repeated ids")
        if all(isinstance(i, int) for i in ids) and ids != list(range(1, len(ids) + 1)):
            raise SystemExit(f"{db.id}.{t['name']}: ids must be 1, 2, 3 ... in order")
        if any(len(r) != len(t["columns"]) for r in t["rows"]):
            raise SystemExit(f"{db.id}.{t['name']}: a row has the wrong number of values")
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
        counts = ", ".join(f"{t['name']} {len(t['rows'])}" for t in db.tables)
        print(f"{db.id}: {counts} ({len(text)} bytes)")


if __name__ == "__main__":
    main()
