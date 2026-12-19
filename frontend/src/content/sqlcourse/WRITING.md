# Writing the SQL course (Plan SQLP)

This guide is for everyone who writes SQL course content: lesson steps, intro cards, cheat sheets, MCQ quizzes, coding
problems and assignments. Follow it exactly. The tests check most of it (see "Checks" at the end).

The course order is `order.json`. Lesson ids (like `sql-1-7`) never change; students see the display number (like 2.7).

## 1. One database per lesson

Every part of a lesson uses one database: the lesson steps and their animated tables, the intro card, the cheat sheet,
the quiz, the 10 problems and the assignment. `db/lessons.json` says which one. The chapter rule:

| Chapter | Database |
| --- | --- |
| 1 Tables and queries | College |
| 2 Filtering and NULL | Hospital |
| 3 Joins | College; 3.6 Self join uses Company |
| 4 Aggregation | Online shop |
| 5 Subqueries and CTEs | Bank; 5.8 Recursive CTE uses Company |
| 6 Window functions | Cricket league |
| 7 Dates, strings and CASE | Food delivery |
| 8 Changing data | Company |
| 9 Indexes and speed | Online shop |
| 10 SQL in real apps | 10.1 College, 10.2 Online shop, 10.3 Food delivery, 10.4 Company, 10.5 Hospital |

Rules:

- Use only the tables and columns of that database, with exactly the names Show tables shows. Never make a
  lesson-only table (like `submissions`). Chapter 8 may create new tables in its own SQL (`CREATE TABLE ...`), because
  that is what it teaches.
- Lesson steps and intro cards show a **small slice** of a real table: 3 to 6 rows and only the columns the step needs.
  Every value in a slice is the real value of that row (same id, same name, same city). Keep the rows in id order.
- Never change the data to suit one problem. If a lesson really needs a new row, it is a change to
  `scripts/sqlcourse/build_dbs.py` for everyone: ask first, then rebuild (see "Commands").

## 2. The data

The sample data is made up but realistic: Indian names and cities, money in rupees, dates as `YYYY-MM-DD`, date and
time as `YYYY-MM-DD HH:MM:SS`. Ids start at 1 with no gaps, and rows are stored and shown in id order. The same row has
the same values everywhere: Asha Reddy is always student 1, CSE, Hyderabad.

Column names are simple `lower_snake_case` English and mean the same thing in every table: `name`, `city`,
`joined_on` (the day a person joined), `born_on` (date of birth), `<thing>_id` for keys. Dates end in `_on`; date and
time values end in `_at`; a time of day (`HH:MM`) ends in `_time`. Tables stay small enough to read: 4 to 30 rows
(most have 25 or fewer).

Each database lists its **edge rows**: the NULLs, rows with no match, ties and messy text that some lessons need. Use
them on purpose, and say so in the text (for example: "Suresh Babu has no marks yet, so INNER JOIN drops him").

`db/<id>.meta.json` holds each table's one-line meaning and each column's plain description (Show tables > View schema
shows them). `db/<id>.sql` holds the rows. Both are written by `scripts/sqlcourse/build_dbs.py`; never edit them by
hand. The copy of the rows below is a reading aid; a test keeps it the same as the database.

## 3. Lesson parts and their order

A lesson's text, cheat sheet, quiz and problems follow **the same order of ideas**. If the lesson teaches idea A, then
B, then C:

- the steps teach A, then B, then C;
- the cheat sheet's key points and syntax list A, B, C in that order;
- the 5 quiz questions go A, B, C (one or two per idea);
- problems x.y.1 to x.y.4 (Easy) use A, then add B; x.y.5 to x.y.8 (Medium) add C; x.y.9 and x.y.10 (Hard) combine
  the lesson with earlier lessons.

Every problem adds **one** new thing to the one before it. x.y.1 is almost the cheat sheet's first example. Hard
problems combine this lesson with SQL from earlier lessons, never later ones. Difficulty also grows from chapter to
chapter: a chapter 6 Easy is harder than a chapter 1 Easy.

Rule 2: no SQL before the lesson that teaches it (the `TAUGHT` list in `lib/sqlcourse/questions.test.js` and
`lib/sqlcourse/rule2.js`). This covers solutions, starters, mistakes, hints, steps, the why text and the example text.
In prose, a keyword written in capitals counts. Before 2.3 (What NULL means) do not show the word NULL anywhere,
examples included: pick example rows with no NULL in them.

## 4. Text rules

Write for a first-year student whose English is a second language.

- Short, simple sentences. One idea per sentence.
- Explain a word before you use it. No jargon that has not been taught.
- Use the same word every time: **row**, **column**, **table**, **query**, **result**, **database**. Never write
  "record" (say row), "field" (say column) or "relation" (say table).
- Spelling is British: practise (verb), practice (noun), colour, behaviour, centre, organise, analyse, favourite,
  catalogue, cancelled, labelled, licence (noun). The test rejects the American spellings.
- No emojis, no arrows and no tick or cross characters. Write "to" or "then" instead of an arrow.
- Names in text use code style when they are SQL: `students`, `student_id`, `ORDER BY`.
- Money is in rupees. In text write it as Rs 500; the data holds plain numbers.

## 5. The problems file

`questions/<lesson>.json`:

```json
{
  "lesson": "sql-3-2",
  "db": "college",
  "finished": true,
  "questions": [ 10 practice problems, then 1 assignment ]
}
```

- `db` is the lesson's database (`db/lessons.json`).
- `finished: true` turns on every strict check for the lesson (the 4/4/2 shape, the examples, the names, the text).
  Set it when the lesson is done. A lesson without it is still in the old shape (3 practice questions and an
  assignment) and gets only the old checks. When all 64 lessons are finished, the flag and the old shape go away.

Each problem:

```json
{
  "id": "sql-3-2-q5",
  "display": "3.2.2",
  "kind": "practice",
  "title": "Students with their department name",
  "level": "Easy",
  "db": "college",
  "tables": ["students", "departments"],
  "prompt": "Return each student's name as student and the full name of their department as department.",
  "examples": [
    { "rows": { "students": [1, 3], "departments": ["CSE", "ECE"] }, "why": "...", "input": "...", "output": "..." },
    { "rows": { ... }, "why": "..." },
    { "rows": { ... }, "why": "..." }
  ],
  "hints": ["...", "..."],
  "tutorial": { "steps": ["...", "..."], "why": "...", "answer": "<the solution, exactly>" },
  "solution": "SELECT s.name AS student, d.name AS department\nFROM students s\nJOIN departments d ON d.dept = s.dept;",
  "orderMatters": false,
  "starter": "SELECT *\nFROM students;",
  "mistake": { "sql": "...", "why": "..." }
}
```

- **10 practice problems**, `kind: "practice"`, in this order: 4 `Easy`, 4 `Medium`, 2 `Hard`. Their `display` is
  `3.2.1` to `3.2.10` by position.
- Then **exactly one assignment**, last: `kind: "assignment"`, `display: "Assignment 3.2"`, any level (usually
  Medium or Hard), with the same parts. It is the lesson's only assignment: the lesson's extras file
  (`content/courses/sql/extras/<lesson>.json`) holds only the cheat sheet and the quiz.
- **Ids never move.** An id names one problem for ever: students' scores are saved under it. Keep the id of an old
  problem you keep (even when its display number changes). The old assignment is `<lesson>-q4`; keep that id if you
  keep that assignment. A new problem takes the next free number (`-q5`, `-q6`, ...). Never give an old id to a
  different problem; a rewritten problem that asks something new gets a new id.
- `tables`: every table the solution reads.
- `names` (on the file, next to `db`, optional): names the lesson makes up on purpose that are not in its database,
  such as a new table in 8.1 (`"names": ["clubs"]`). The name check allows them. Names a query makes itself (a CTE,
  an alias, a table it creates) are found without it.
- `orderMatters: true` only when the prompt asks for an order and the solution has `ORDER BY`. Make the order total
  (add a tie-breaker such as the id), so there is only one right order.
- `hints`: 2 or 3, from a nudge to almost the answer. `tutorial.steps`: 2 to 5 steps. `tutorial.why`: why it works.
- `starter`: where the student starts (usually `SELECT *` from the main table). It must not already pass.
- `mistake`: the most common wrong query and why it is wrong. It must fail at least one of the 3 checks.
- Each prompt says the exact output column names (use `AS` once 1.7 has taught it) and the order when it matters.

### Examples

Each problem has exactly 3 examples. You choose the rows; a script writes the rest:

- `rows`: for **every** table in `tables`, the primary keys of the sample rows the example shows (`[]` for none), in
  id order. Pick 1 to 4 rows per table: enough to show the idea, small enough to read.
- `why`: one or two short sentences: why these rows give this output.
- `input` and `output` are written by `node scripts/sqlcourse-examples.mjs <lesson>`: it runs the solution on a copy of
  the database that holds only those rows. `input` shows each table's rows (the key and the columns the solution
  uses; add `"columns": { "students": ["student_id", "name", "city"] }` to show others). `output` is the result's
  column names, then its rows in the order the solution returns them, or `(no rows)`.
- Make the 3 examples different: a normal row, a row the query drops (a filter that fails, no match), and an edge
  (a tie, a NULL after 2.3, a group of two).

## 6. Lesson steps, intro cards, cheat sheets and quizzes

- Lesson files: `content/courses/sql/lessons/<lesson>.json` (`tables` are the slices the steps animate). Intro cards:
  `content/courses/sql/intros/<lesson>.json` (`picture.tables`). Cheat sheet and quiz:
  `content/courses/sql/extras/<lesson>.json` (format: `content/courses/EXTRAS.md`; no `assignment`).
- A slice table has the real table name, real column names and types, and real rows (see section 1).
- Cheat sheet syntax examples run on the lesson's database, one after another (a CREATE INDEX changes what the next
  one sees). Each one that gives rows shows them under it: `node scripts/sqlcourse-cheats.mjs <lesson>` writes that
  `result`; never type it by hand. Numbers show by one rule everywhere in the course (`lib/lessons/engine.js`
  cellText): in a REAL column (cgpa, interest_rate, rating, or any column with a decimal value) a whole number shows
  as 9.0, not 9.
- The quiz has exactly 5 questions with 4 options each, one right answer, spread over the 4 places; each explanation
  says why in one or two sentences.

## 7. Checks

Run these before you push (from `frontend/`, after `npm ci` or with `node_modules` linked):

```
node scripts/sqlcourse-examples.mjs sql-3-2      # write the examples of a lesson you changed
node scripts/sqlcourse-examples.mjs --check      # every finished lesson's examples are in step
node scripts/sqlcourse-cheats.mjs sql-3-2        # write the results under a lesson's cheat sheet queries
node scripts/sqlcourse-cheats.mjs --check        # every cheat sheet result is in step
node scripts/sqlcourse-minutes.mjs               # the course times (content/sqlcourse/minutes.json) after a change
npx vitest run src/lib/sqlcourse src/lib/lessons src/pages/me/courses
npx eslint src/lib/sqlcourse scripts/sqlcourse-examples.mjs scripts/sqlcourse-cheats.mjs scripts/sqlcourse-minutes.mjs
```

and from `backend/`:

```
uv run python scripts/sqlcourse_keys.py          # the server's copy of the solutions and databases
uv run python scripts/lesson_extras.py           # the server's copy of the extras (quiz keys, steps)
uv run pytest --noconftest tests/test_sqlcourse.py tests/test_lesson_steps.py
```

What the tests check (`lib/sqlcourse/content.test.js`, `questions.test.js`, `rule2.test.js`, `db.test.js` and the
backend tests):

- every database: ids unique, 1 to n and in order; every table and column described; names in `lower_snake_case`;
  dates in `YYYY-MM-DD`; edge rows listed; the rows copied in this guide match the database;
- every lesson: its file's `db` matches `db/lessons.json` and the chapter; every solution runs; no two problems share a
  solution or a prompt; no SQL before its lesson (rule 2); the spelling and term check over all course text;
- a finished lesson: 10 practice problems (4 Easy, 4 Medium, 2 Hard, displays x.y.1 to x.y.10) and one assignment,
  last; ids unique; 3 examples each with `rows` for every table, and their `input` and `output` exactly what the
  solution gives on those rows; hints, tutorial and mistake; the starter and the mistake fail a check; every table and
  column named in its lesson steps, intro card, cheat sheet, quiz and problems exists in its database (names in
  backticks, `table.column`, names with an underscore and the tables after FROM and JOIN); every slice row is a real
  row;
- every lesson's cheat sheet: each query that gives rows has `result`, exactly the rows (same order, same columns)
  SQLite gives on the lesson's database after the queries above it; a query that gives none has no `result`;
- the server: `sqlcourse_keys.json` and `sqlcourse_db/` match the frontend files; each lesson has exactly one
  assignment, last.

## 8. The databases
### College (`college`): chapter 1, chapter 3 (3.1 to 3.5), 10.1

A college: its departments, the students in each department, the courses it runs and the students' exam marks.

- `departments` (5 rows): One row per department of the college. Columns: `dept`, `name`, `building`, `head`, `started_year`.
- `students` (20 rows): One row per student. Columns: `student_id`, `name`, `dept`, `year`, `city`, `gender`, `cgpa`, `email`, `joined_on`.
- `courses` (8 rows): One row per course the college runs. Columns: `course_id`, `name`, `dept`, `credits`, `semester`.
- `marks` (25 rows): One row per exam a student wrote in a course. Columns: `mark_id`, `student_id`, `course_id`, `exam`, `score`, `exam_on`.

`departments` (dept, name, building, head, started_year):

```
CSE | Computer Science | Block A | Dr. Padma Rao | 1998
ECE | Electronics and Communication | Block B | Dr. Venkat Iyer | 1998
MECH | Mechanical | Block C | Dr. Sunil Naidu | 2001
CIVIL | Civil | Block C | Dr. Ramesh Varma | 2003
AIML | AI and Machine Learning | Block D | Dr. Farhan Ali | 2025
```

`students` (student_id, name, dept, year, city, gender):

```
1 | Asha Reddy | CSE | 2 | Hyderabad | F
2 | Ravi Kumar | CSE | 3 | Vijayawada | M
3 | Priya Sharma | ECE | 1 | Hyderabad | F
4 | Arjun Naidu | MECH | 4 | Guntur | M
5 | Meena Iyer | CSE | 1 | Chennai | F
6 | Naveen Gupta | CSE | 2 | Hyderabad | M
7 | Divya Menon | CIVIL | 3 | Bengaluru | F
8 | Rahul Verma | CSE | 4 | Pune | M
9 | Sneha Patil | MECH | 2 | Pune | F
10 | Vikram Singh | CIVIL | 1 | Visakhapatnam | M
11 | Lakshmi Devi | ECE | 3 | Vijayawada | F
12 | Kiran Rao | ECE | 2 | Warangal | M
13 | Pooja Desai | CIVIL | 2 | Mumbai | F
14 | Suresh Babu | MECH | 1 | Guntur | M
15 | Anjali Nair | CSE | 3 | Bengaluru | F
16 | Teja Varma | ECE | 4 | Visakhapatnam | M
17 | Harini Krishnan | MECH | 3 | Chennai | F
18 | Manoj Kumar | CIVIL | 4 | Warangal | M
19 | Swathi Reddy | ECE | 1 | Hyderabad | F
20 | Karthik Iyer | CSE | 1 | Chennai | M
```

`courses` (course_id, name, dept, credits, semester):

```
1 | Programming in C | CSE | 4 | 1
2 | Data Structures | CSE | 4 | 3
3 | Database Systems | CSE | 3 | 5
4 | Digital Electronics | ECE | 4 | 3
5 | Signals and Systems | ECE | 3 | 4
6 | Engineering Drawing | MECH | 3 | 1
7 | Surveying | CIVIL | 3 | 3
8 | Communication Skills | NULL | 2 | 1
```

Edge rows (keep them; lessons need them):

- departments: AIML is new. It has no students and no courses yet (for LEFT JOIN and FULL JOIN).
- students: Naveen Gupta (6) and Kiran Rao (12) have no email (NULL).
- students: Suresh Babu (14) and Karthik Iyer (20) joined in 2025 and have no marks yet (for LEFT JOIN).
- courses: Communication Skills (8) is an open course with no department (dept is NULL) and no marks yet.
- marks: Kiran Rao (12) was absent for the Digital Electronics Final, so that score is NULL (mark 14).
- marks: Rahul Verma scored 49 in the Database Systems Final, the only score below 50 (mark 9).

### Hospital (`hospital`): chapter 2, 10.5

A city hospital: its doctors, its patients, their appointments and their stays in a ward.

- `doctors` (8 rows): One row per doctor of the hospital. Columns: `doctor_id`, `name`, `specialty`, `fee`, `phone`, `joined_on`.
- `patients` (20 rows): One row per patient who has come to the hospital. Columns: `patient_id`, `name`, `gender`, `born_on`, `city`, `phone`, `blood_group`, `insurance`.
- `appointments` (25 rows): One row per appointment a patient booked with a doctor. Columns: `appointment_id`, `patient_id`, `doctor_id`, `appointment_on`, `appointment_time`, `status`, `reason`.
- `admissions` (12 rows): One row per stay of a patient in a hospital ward. Columns: `admission_id`, `patient_id`, `doctor_id`, `ward`, `admitted_on`, `discharged_on`, `bill`.

`doctors` (doctor_id, name, specialty, fee, joined_on):

```
1 | Dr. Ramesh Gupta | Cardiology | 800 | 2012-06-01
2 | Dr. Sunita Rao | Paediatrics | 500 | 2014-01-15
3 | Dr. Imran Khan | Dermatology | 600 | 2016-08-10
4 | Dr. Kavitha Reddy | General Medicine | 400 | 2010-03-22
5 | Dr. Anil Mehta | Neurology | 1000 | 2018-11-05
6 | Dr. Farah Siddiqui | ENT | 500 | 2019-07-01
7 | Dr. Prakash Joshi | Cardiology | 900 | 2021-02-12
8 | Dr. Deepa Nair | General Medicine | 400 | 2025-10-01
```

`patients` (patient_id, name, gender, born_on, city, blood_group):

```
1 | Anil Kumar | M | 1968-04-12 | Hyderabad | B+
2 | Sita Devi | F | 1975-09-03 | Vijayawada | O+
3 | Rajesh Patel | M | 1982-01-25 | Pune | A+
4 | Fatima Begum | F | 1990-07-14 | Hyderabad | O-
5 | Vijay Kumar | M | 2015-03-30 | Guntur | B+
6 | Lakshmi Prasad | F | 1958-11-08 | Visakhapatnam | AB+
7 | Arun Joshi | M | 1995-05-21 | Bengaluru | O+
8 | Nisha Agarwal | F | 2001-12-02 | Delhi | A-
9 | Mohan Das | M | 1949-02-17 | Chennai | B-
10 | Kavya Reddy | F | 2018-08-09 | Hyderabad | O+
11 | Sanjay Mishra | M | 1987-10-27 | Mumbai | A+
12 | Geeta Sharma | F | 1972-06-19 | Pune | B+
13 | Ravi Teja | M | 1999-03-11 | Warangal | NULL
14 | Padma Rao | F | 1965-01-04 | Vijayawada | O+
15 | Harish Kumar | M | 1979-09-23 | Hyderabad | AB-
16 | Shreya Iyer | F | 2010-04-15 | Chennai | A+
17 | Abdul Rahman | M | 1955-12-29 | Hyderabad | O+
18 | Neha Kapoor | F | 1993-07-07 | Delhi | B+
19 | Suresh Naidu | M | 1970-08-16 | Guntur | A+
20 | Anitha Kumari | F | 1984-02-28 | Visakhapatnam | O-
```

Edge rows (keep them; lessons need them):

- doctors: Dr. Deepa Nair (8) joined in 2025 and has no appointments or admissions yet.
- patients: Fatima Begum (4) and Sanjay Mishra (11) have no phone number (NULL).
- patients: Ravi Teja (13) has no blood group saved (NULL).
- patients: 7 patients have no insurance (NULL): 2, 5, 8, 11, 13, 17 and 20.
- patients: Anitha Kumari (20) matches LIKE '%Kumar%' as well as the three Kumars.
- appointments: the 3 Cancelled ones (5, 9, 16) have no reason (NULL).
- appointments: 22 to 25 are Booked for December 2025 and have not happened yet.
- admissions: 10, 11 and 12 are still in the ward: discharged_on and bill are NULL.

### Company (`company`): 3.6, 5.8, chapter 8, 10.4

A software company: its departments, its employees (each with a manager), their salary history and projects.

- `departments` (6 rows): One row per department of the company. Columns: `dept_id`, `name`, `city`, `budget`.
- `employees` (16 rows): One row per person who works at the company. Columns: `employee_id`, `name`, `email`, `job_title`, `dept_id`, `manager_id`, `joined_on`, `city`.
- `salaries` (20 rows): One row per salary an employee was paid over a stretch of time. Columns: `salary_id`, `employee_id`, `amount`, `starts_on`, `ends_on`.
- `projects` (5 rows): One row per project the company runs. Columns: `project_id`, `name`, `dept_id`, `lead_id`, `starts_on`, `ends_on`, `budget`.
- `project_members` (13 rows): One row per employee working on a project. Columns: `member_id`, `project_id`, `employee_id`, `role`, `hours_per_week`.

`departments` (dept_id, name, city, budget):

```
1 | Leadership | Hyderabad | 20000000
2 | Engineering | Hyderabad | 12000000
3 | Sales | Bengaluru | 6000000
4 | Finance | Mumbai | 4000000
5 | Human Resources | Hyderabad | 2500000
6 | Legal | Delhi | 1500000
```

`employees` (employee_id, name, job_title, dept_id, manager_id, joined_on):

```
1 | Rajesh Iyer | Chief Executive Officer | 1 | NULL | 2015-04-01
2 | Anita Desai | Head of Engineering | 2 | 1 | 2016-06-15
3 | Vikram Rao | Head of Sales | 3 | 1 | 2017-01-09
4 | Meera Pillai | Finance Manager | 4 | 1 | 2016-11-21
5 | Sanjay Kulkarni | Engineering Manager | 2 | 2 | 2018-03-12
6 | Pooja Shetty | HR Manager | 5 | 1 | 2019-07-01
7 | Arjun Menon | Senior Developer | 2 | 5 | 2019-02-18
8 | Kavya Nair | Senior Developer | 2 | 5 | 2020-08-03
9 | Rohit Bansal | Sales Executive | 3 | 3 | 2021-05-10
10 | Neha Joshi | Accountant | 4 | 4 | 2021-09-27
11 | Farhan Qureshi | Developer | 2 | 7 | 2022-01-17
12 | Divya Krishnan | Developer | 2 | 7 | 2022-07-04
13 | Manish Agarwal | Sales Executive | 3 | 3 | 2023-02-13
14 | Shalini Das | HR Executive | 5 | 6 | 2023-06-19
15 | Tarun Bose | Junior Developer | 2 | 11 | 2024-07-15
16 | Ishita Malhotra | Junior Developer | 2 | 8 | 2025-01-06
```

`projects` (project_id, name, dept_id, lead_id, starts_on, ends_on):

```
1 | Payroll App | 2 | 5 | 2024-01-15 | 2024-09-30
2 | Customer Portal | 2 | 7 | 2024-06-01 | NULL
3 | Sales Dashboard | 3 | 3 | 2025-02-01 | NULL
4 | Tax Filing Tool | 4 | 4 | 2025-04-01 | 2025-08-31
5 | Hiring Tracker | 5 | 6 | 2025-10-01 | NULL
```

Edge rows (keep them; lessons need them):

- departments: Legal (6) has no employees and no projects yet (for LEFT JOIN).
- employees: Rajesh Iyer (1), the CEO, has no manager (manager_id is NULL).
- employees: the chain Rajesh Iyer > Anita Desai > Sanjay Kulkarni > Arjun Menon > Farhan Qureshi > Tarun Bose is 6 levels deep (for self join and recursive CTE).
- salaries: every employee has exactly one current row (ends_on is NULL); employees 1, 5, 7 and 11 also have an older row.
- salaries: Tarun Bose (15) and Ishita Malhotra (16) earn the same, 40000 (a tie).
- projects: Payroll App (1) and Tax Filing Tool (4) have ended; the others have ends_on NULL.
- projects: Hiring Tracker (5) has no members yet.
- project_members: employees 1, 2, 6, 14 and 16 are on no project.

### Online shop (`shop`): chapter 4, chapter 9, 10.2

An online shop: its customers, the products it sells, the orders customers place and the items in each order.

- `customers` (12 rows): One row per customer with an account at the shop. Columns: `customer_id`, `name`, `email`, `city`, `state`, `joined_on`, `phone`.
- `products` (12 rows): One row per product the shop sells. Columns: `product_id`, `name`, `category`, `brand`, `price`, `stock`.
- `orders` (18 rows): One row per order a customer placed. Columns: `order_id`, `customer_id`, `ordered_on`, `status`, `payment_method`, `shipping_fee`.
- `order_items` (25 rows): One row per product in an order. Columns: `order_item_id`, `order_id`, `product_id`, `quantity`, `unit_price`.

`customers` (customer_id, name, city, state, joined_on):

```
1 | Rohan Mehta | Mumbai | Maharashtra | 2023-01-14
2 | Sneha Kulkarni | Pune | Maharashtra | 2023-03-02
3 | Aditya Rao | Bengaluru | Karnataka | 2023-04-18
4 | Fatima Shaikh | Hyderabad | Telangana | 2023-06-25
5 | Gaurav Singh | Delhi | Delhi | 2023-08-09
6 | Lavanya Reddy | Hyderabad | Telangana | 2023-10-30
7 | Prakash Yadav | Lucknow | Uttar Pradesh | 2024-01-05
8 | Deepika Menon | Kochi | Kerala | 2024-02-20
9 | Imran Sheikh | Mumbai | Maharashtra | 2024-05-11
10 | Bhavna Patel | Ahmedabad | Gujarat | 2024-07-22
11 | Kiran Shetty | Bengaluru | Karnataka | 2024-11-03
12 | Ritu Chawla | Delhi | Delhi | 2025-01-19
```

`products` (product_id, name, category, brand, price, stock):

```
1 | Wireless Mouse | Electronics | Orbit | 699 | 120
2 | USB-C Charger | Electronics | Orbit | 1299 | 80
3 | Bluetooth Speaker | Electronics | Zenith | 2499 | 45
4 | Cotton Kurta | Clothing | Kaveri | 899 | 60
5 | Denim Jeans | Clothing | Kaveri | 1599 | 40
6 | Running Shoes | Footwear | Stride | 2999 | 25
7 | Steel Water Bottle | Home | Nilgiri | 449 | 150
8 | Pressure Cooker | Home | Nilgiri | 2199 | 30
9 | Notebook Pack | Stationery | Saffron | 250 | 200
10 | Ball Pen Box | Stationery | Saffron | 120 | 0
11 | Yoga Mat | Sports | Stride | 799 | 35
12 | Smart Watch | Electronics | Zenith | 4999 | 15
```

Edge rows (keep them; lessons need them):

- customers: Kiran Shetty (11) and Ritu Chawla (12) have placed no orders (for LEFT JOIN and COUNT).
- customers: Fatima Shaikh (4) has no phone number (NULL).
- products: Yoga Mat (11) and Smart Watch (12) have never been ordered.
- products: Ball Pen Box (10) is out of stock (stock is 0).
- orders: 5 and 12 were Cancelled; 15, 16 and 18 are still Shipped.
- orders: Rohan Mehta (1) placed 3 orders, the most.

### Bank (`bank`): chapter 5 (not 5.8)

A bank: its customers, their accounts, the money moving in and out of each account, and their loans.

- `customers` (10 rows): One row per customer of the bank. Columns: `customer_id`, `name`, `city`, `born_on`, `joined_on`, `email`, `kyc_status`.
- `accounts` (14 rows): One row per bank account. Columns: `account_id`, `customer_id`, `type`, `branch`, `opened_on`, `balance`, `status`.
- `transactions` (25 rows): One row per time money came into or went out of an account. Columns: `transaction_id`, `account_id`, `made_on`, `type`, `amount`, `channel`, `description`.
- `loans` (9 rows): One row per loan the bank gave a customer. Columns: `loan_id`, `customer_id`, `type`, `amount`, `interest_rate`, `starts_on`, `tenure_months`, `status`.

`customers` (customer_id, name, city, born_on, joined_on, kyc_status):

```
1 | Ramesh Choudhary | Jaipur | 1972-03-15 | 2010-05-20 | Verified
2 | Sunita Agarwal | Kolkata | 1980-07-08 | 2012-11-02 | Verified
3 | Mahesh Pandey | Lucknow | 1965-12-01 | 2008-02-14 | Verified
4 | Priyanka Joshi | Pune | 1992-04-22 | 2018-06-30 | Verified
5 | Venkatesh Subramanian | Chennai | 1985-09-10 | 2015-01-12 | Verified
6 | Asif Khan | Hyderabad | 1990-01-28 | 2019-08-05 | Verified
7 | Kavitha Raman | Coimbatore | 1978-06-17 | 2011-03-09 | Verified
8 | Nitin Saxena | Delhi | 1995-10-05 | 2021-07-19 | Pending
9 | Shruti Bhatt | Ahmedabad | 2000-02-11 | 2024-09-01 | Pending
10 | Gopal Krishna | Mysuru | 1960-05-30 | 2005-10-25 | Verified
```

`accounts` (account_id, customer_id, type, branch, opened_on, balance):

```
1 | 1 | Savings | Jaipur Main | 2010-05-20 | 245000
2 | 1 | Fixed Deposit | Jaipur Main | 2020-01-10 | 500000
3 | 2 | Savings | Kolkata Park Street | 2012-11-02 | 82000
4 | 2 | Current | Kolkata Park Street | 2016-04-18 | 310000
5 | 3 | Savings | Lucknow Hazratganj | 2008-02-14 | 56000
6 | 4 | Savings | Pune FC Road | 2018-06-30 | 134000
7 | 5 | Savings | Chennai T Nagar | 2015-01-12 | 98000
8 | 5 | Current | Chennai T Nagar | 2019-09-23 | 0
9 | 6 | Savings | Hyderabad Ameerpet | 2019-08-05 | 47000
10 | 7 | Savings | Coimbatore RS Puram | 2011-03-09 | 176000
11 | 7 | Fixed Deposit | Coimbatore RS Puram | 2023-05-15 | 300000
12 | 8 | Savings | Delhi Connaught Place | 2021-07-19 | 12000
13 | 10 | Savings | Mysuru Main | 2005-10-25 | 0
14 | 10 | Savings | Mysuru Main | 2022-02-01 | 89000
```

Edge rows (keep them; lessons need them):

- customers: Shruti Bhatt (9) has a loan but no account (for NOT EXISTS and EXCEPT).
- customers: Asif Khan (6) and Gopal Krishna (10) have no loan.
- customers: Asif Khan (6) has no email (NULL); Nitin Saxena (8) and Shruti Bhatt (9) are still Pending KYC.
- accounts: 8 and 13 are Closed with balance 0.
- accounts: the Fixed Deposits (2, 11) and the closed accounts (8, 13) have no transactions.
- transactions: Salary comes in every month for accounts 1, 6 and 9, so the same amount repeats.
- loans: 5, 8 and 9 are Closed; the rest are Active.
- loans: Ramesh Choudhary (1) has 2 loans and 2 accounts, so a join of the two repeats his rows (for row explosion in 5.5).

### Food delivery (`food`): chapter 7, 10.3

A food delivery app: restaurants, their menu items, delivery riders and every delivery with the time it was placed and delivered.

- `restaurants` (8 rows): One row per restaurant on the app. Columns: `restaurant_id`, `name`, `cuisine`, `city`, `area`, `rating`, `opened_on`.
- `menu_items` (16 rows): One row per dish a restaurant sells. Columns: `item_id`, `restaurant_id`, `name`, `category`, `price`, `is_veg`.
- `riders` (6 rows): One row per delivery rider. Columns: `rider_id`, `name`, `phone`, `city`, `vehicle`, `joined_on`.
- `deliveries` (25 rows): One row per order a customer placed on the app. Columns: `delivery_id`, `restaurant_id`, `item_id`, `rider_id`, `customer_name`, `customer_area`, `quantity`, `amount`, `status`, `placed_at`, `delivered_at`.

`restaurants` (restaurant_id, name, cuisine, city, area, rating):

```
1 | Nawab Biryani House | Biryani | Hyderabad | Ameerpet | 4.4
2 | Udupi Tiffins | South Indian | Hyderabad | Kukatpally | 4.2
3 | Punjab Dhaba | North Indian | Hyderabad | Madhapur | 4.0
4 | Dragon Wok | Chinese | Hyderabad | Gachibowli | 3.8
5 | Andhra Ruchulu | Andhra | Hyderabad | Ameerpet | 4.5
6 | Pizza Corner | Italian | Bengaluru | Koramangala | 3.9
7 | Green Bowl | Healthy | Bengaluru | Indiranagar | 4.1
8 | Irani Chai Cafe | Cafe | Hyderabad | Charminar | NULL
```

`menu_items` (item_id, restaurant_id, name, category, price, is_veg):

```
1 | 1 | Chicken Biryani | Main | 280 | 0
2 | 1 | Veg Biryani | Main | 220 | 1
3 | 2 | Masala Dosa | Breakfast | 90 | 1
4 | 2 | Idli Vada | Breakfast | 70 | 1
5 | 3 | Paneer Butter Masala | Main | 260 | 1
6 | 3 | Butter Naan | Bread | 50 | 1
7 | 4 | Veg Hakka Noodles | Main | 180 | 1
8 | 4 | Chilli Chicken | Starter | 240 | 0
9 | 5 | Andhra Meals | Main | 200 | 1
10 | 5 | Gongura Mutton | Main | 380 | 0
11 | 6 | Margherita Pizza | Main | 299 | 1
12 | 6 | Garlic Bread | Starter | 149 | 1
13 | 7 | Quinoa Salad | Main | 249 | 1
14 | 7 | Fruit Bowl | Dessert | 129 | 1
15 | 8 | Irani Chai | Drinks | 30 | 1
16 | 8 | Osmania Biscuits | Snacks | 60 | 1
```

`riders` (rider_id, name, city, vehicle, joined_on):

```
1 | Srinu Yadav | Hyderabad | Bike | 2021-02-01
2 | Mohammed Irfan | Hyderabad | Bike | 2021-06-15
3 | Ramu Naik | Hyderabad | Scooter | 2022-03-10
4 | Venkat Rao | Hyderabad | Bicycle | 2023-08-21
5 | Prakash Gowda | Bengaluru | Bike | 2022-11-05
6 | Manjunath Swamy | Bengaluru | Scooter | 2024-05-12
```

Edge rows (keep them; lessons need them):

- restaurants: Irani Chai Cafe (8) joined the app on 2025-11-15: no rating yet (NULL) and no deliveries.
- riders: Manjunath Swamy (6) has had no deliveries yet.
- riders: the phone numbers are written in different ways ('+91 98480 11224', '98480-11225', ' 9845011228') for cleaning text.
- deliveries: the customer names are typed in different ways (' ravi kumar', 'RAVI KUMAR ', 'Mohit  Jain' with two spaces) for cleaning text in 7.4.
- deliveries: three areas are typed in different ways too: 'ameerpet ' (9), ' Madhapur' (11) and 'KUKATPALLY' (17).
- deliveries: 5 and 13 were Cancelled: no rider (NULL) and no delivered_at (NULL).
- deliveries: there are no deliveries on 2025-11-04, 2025-11-05, 2025-11-11, 2025-11-15 and 2025-11-16 (for finding gaps in 7.3).

### Cricket league (`cricket`): chapter 6

A city T20 cricket league: four teams, their players, the matches of one season and each player's score in each match.

- `teams` (4 rows): One row per team in the league. Columns: `team_id`, `name`, `city`, `coach`, `founded`.
- `players` (12 rows): One row per player in the league. Columns: `player_id`, `name`, `team_id`, `role`, `batting_hand`, `born_on`.
- `matches` (6 rows): One row per match of the season. Columns: `match_id`, `played_on`, `venue`, `stage`, `team1_id`, `team2_id`, `winner_id`.
- `scores` (30 rows): One row per player in a match: runs made and wickets taken. Columns: `score_id`, `match_id`, `player_id`, `runs`, `balls`, `fours`, `sixes`, `wickets`.

`teams` (team_id, name, city, coach, founded):

```
1 | Hyderabad Hawks | Hyderabad | Srinivas Rao | 2018
2 | Chennai Chargers | Chennai | Ganesh Iyer | 2018
3 | Bengaluru Blasters | Bengaluru | Prasad Hegde | 2019
4 | Mumbai Mariners | Mumbai | Ajit Deshmukh | 2019
```

`players` (player_id, name, team_id, role, batting_hand, born_on):

```
1 | Aakash Reddy | 1 | Batter | Right | 2000-04-12
2 | Sai Kiran | 1 | All-rounder | Left | 1998-09-03
3 | Mohammed Faiz | 1 | Bowler | Right | 2001-01-21
4 | Karthik Raja | 2 | Batter | Right | 1997-06-30
5 | Dinesh Kumar | 2 | All-rounder | Right | 1999-11-15
6 | Vignesh Babu | 2 | Bowler | Left | 2002-03-08
7 | Rahul Hegde | 3 | Batter | Left | 1996-12-25
8 | Naveen Shetty | 3 | All-rounder | Right | 2000-08-19
9 | Chetan Gowda | 3 | Bowler | Right | 1998-02-02
10 | Siddharth Patil | 4 | Batter | Right | 1999-05-27
11 | Omkar Jadhav | 4 | All-rounder | Left | 2001-10-10
12 | Yash Pawar | 4 | Bowler | Right | 2003-07-04
```

`matches` (match_id, played_on, venue, stage, team1_id, team2_id):

```
1 | 2025-04-05 | Hyderabad City Ground | League | 1 | 2
2 | 2025-04-06 | Bengaluru City Ground | League | 3 | 4
3 | 2025-04-12 | Chennai City Ground | League | 2 | 3
4 | 2025-04-13 | Mumbai City Ground | League | 4 | 1
5 | 2025-04-19 | Hyderabad City Ground | League | 1 | 3
6 | 2025-04-20 | Chennai City Ground | Final | 2 | 4
```

Edge rows (keep them; lessons need them):

- matches: match 5 was washed out by rain: winner_id is NULL and it has no scores.
- scores: Aakash Reddy (1) and Karthik Raja (4) both scored 48 once, and three players scored 35 (ties for RANK and DENSE_RANK).
- scores: Yash Pawar (12) scored 0 in match 2.
- scores: Omkar Jadhav (11) and Yash Pawar (12) both took 6 wickets in the season (a tie in a team).
- matches: Chennai Chargers and Hyderabad Hawks both won 2 matches; Bengaluru Blasters won none.

