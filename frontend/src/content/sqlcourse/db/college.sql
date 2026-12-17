-- College sample database (SQL course). Made-up people and data.
CREATE TABLE departments (
  dept TEXT PRIMARY KEY,
  name TEXT,
  building TEXT,
  head TEXT,
  started_year INTEGER
);
CREATE TABLE students (
  student_id INTEGER PRIMARY KEY,
  name TEXT,
  dept TEXT REFERENCES departments(dept),
  year INTEGER,
  city TEXT,
  gender TEXT,
  cgpa REAL,
  email TEXT,
  joined_on TEXT
);
CREATE TABLE courses (
  course_id INTEGER PRIMARY KEY,
  name TEXT,
  dept TEXT REFERENCES departments(dept),
  credits INTEGER,
  semester INTEGER
);
CREATE TABLE marks (
  mark_id INTEGER PRIMARY KEY,
  student_id INTEGER REFERENCES students(student_id),
  course_id INTEGER REFERENCES courses(course_id),
  exam TEXT,
  score INTEGER,
  exam_on TEXT
);
INSERT INTO departments VALUES
  ('CSE', 'Computer Science', 'Block A', 'Dr. Padma Rao', 1998),
  ('ECE', 'Electronics and Communication', 'Block B', 'Dr. Venkat Iyer', 1998),
  ('MECH', 'Mechanical', 'Block C', 'Dr. Sunil Naidu', 2001),
  ('CIVIL', 'Civil', 'Block C', 'Dr. Ramesh Varma', 2003),
  ('AIML', 'AI and Machine Learning', 'Block D', 'Dr. Farhan Ali', 2025);
INSERT INTO students VALUES
  (1, 'Asha Reddy', 'CSE', 2, 'Hyderabad', 'F', 8.7, 'asha.reddy@college.example', '2024-08-01'),
  (2, 'Ravi Kumar', 'CSE', 3, 'Vijayawada', 'M', 7.9, 'ravi.kumar@college.example', '2023-08-01'),
  (3, 'Priya Sharma', 'ECE', 1, 'Hyderabad', 'F', 9.1, 'priya.sharma@college.example', '2025-08-04'),
  (4, 'Arjun Naidu', 'MECH', 4, 'Guntur', 'M', 6.8, 'arjun.naidu@college.example', '2022-08-01'),
  (5, 'Meena Iyer', 'CSE', 1, 'Chennai', 'F', 8.2, 'meena.iyer@college.example', '2025-08-04'),
  (6, 'Naveen Gupta', 'CSE', 2, 'Hyderabad', 'M', 8.0, NULL, '2024-08-01'),
  (7, 'Divya Menon', 'CIVIL', 3, 'Bengaluru', 'F', 8.9, 'divya.menon@college.example', '2023-08-01'),
  (8, 'Rahul Verma', 'CSE', 4, 'Pune', 'M', 6.5, 'rahul.verma@college.example', '2022-08-01'),
  (9, 'Sneha Patil', 'MECH', 2, 'Pune', 'F', 7.7, 'sneha.patil@college.example', '2024-08-01'),
  (10, 'Vikram Singh', 'CIVIL', 1, 'Visakhapatnam', 'M', 7.1, 'vikram.singh@college.example', '2025-08-04'),
  (11, 'Lakshmi Devi', 'ECE', 3, 'Vijayawada', 'F', 9.4, 'lakshmi.devi@college.example', '2023-08-01'),
  (12, 'Kiran Rao', 'ECE', 2, 'Warangal', 'M', 7.4, NULL, '2024-08-01'),
  (13, 'Pooja Desai', 'CIVIL', 2, 'Mumbai', 'F', 7.6, 'pooja.desai@college.example', '2024-08-01'),
  (14, 'Suresh Babu', 'MECH', 1, 'Guntur', 'M', 6.2, 'suresh.babu@college.example', '2025-08-04'),
  (15, 'Anjali Nair', 'CSE', 3, 'Bengaluru', 'F', 9.0, 'anjali.nair@college.example', '2023-08-01'),
  (16, 'Teja Varma', 'ECE', 4, 'Visakhapatnam', 'M', 7.6, 'teja.varma@college.example', '2022-08-01'),
  (17, 'Harini Krishnan', 'MECH', 3, 'Chennai', 'F', 8.4, 'harini.krishnan@college.example', '2023-08-01'),
  (18, 'Manoj Kumar', 'CIVIL', 4, 'Warangal', 'M', 6.9, 'manoj.kumar@college.example', '2022-08-01'),
  (19, 'Swathi Reddy', 'ECE', 1, 'Hyderabad', 'F', 8.6, 'swathi.reddy@college.example', '2025-08-04'),
  (20, 'Karthik Iyer', 'CSE', 1, 'Chennai', 'M', 7.3, 'karthik.iyer@college.example', '2025-08-04');
INSERT INTO courses VALUES
  (1, 'Programming in C', 'CSE', 4, 1),
  (2, 'Data Structures', 'CSE', 4, 3),
  (3, 'Database Systems', 'CSE', 3, 5),
  (4, 'Digital Electronics', 'ECE', 4, 3),
  (5, 'Signals and Systems', 'ECE', 3, 4),
  (6, 'Engineering Drawing', 'MECH', 3, 1),
  (7, 'Surveying', 'CIVIL', 3, 3),
  (8, 'Communication Skills', NULL, 2, 1);
INSERT INTO marks VALUES
  (1, 1, 2, 'Mid', 78, '2025-09-22'),
  (2, 1, 2, 'Final', 85, '2025-12-08'),
  (3, 1, 3, 'Mid', 72, '2025-09-23'),
  (4, 2, 2, 'Mid', 64, '2025-09-22'),
  (5, 2, 2, 'Final', 70, '2025-12-08'),
  (6, 2, 3, 'Final', 58, '2025-12-09'),
  (7, 5, 1, 'Mid', 81, '2025-09-24'),
  (8, 5, 1, 'Final', 88, '2025-12-10'),
  (9, 8, 3, 'Final', 49, '2025-12-09'),
  (10, 6, 2, 'Mid', 66, '2025-09-22'),
  (11, 15, 3, 'Final', 91, '2025-12-09'),
  (12, 3, 4, 'Mid', 93, '2025-09-25'),
  (13, 3, 4, 'Final', 95, '2025-12-11'),
  (14, 12, 4, 'Final', NULL, '2025-12-11'),
  (15, 11, 5, 'Mid', 87, '2025-09-26'),
  (16, 16, 5, 'Final', 61, '2025-12-12'),
  (17, 19, 4, 'Mid', 79, '2025-09-25'),
  (18, 4, 6, 'Final', 55, '2025-12-13'),
  (19, 9, 6, 'Mid', 74, '2025-09-27'),
  (20, 17, 6, 'Final', 82, '2025-12-13');
INSERT INTO marks VALUES
  (21, 7, 7, 'Mid', 90, '2025-09-29'),
  (22, 7, 7, 'Final', 86, '2025-12-15'),
  (23, 10, 7, 'Final', 68, '2025-12-15'),
  (24, 13, 7, 'Mid', 77, '2025-09-29'),
  (25, 18, 7, 'Final', 63, '2025-12-15');
