-- Company sample database (SQL course). Made-up people and data.
CREATE TABLE departments (
  dept_id INTEGER PRIMARY KEY,
  name TEXT,
  city TEXT,
  budget INTEGER
);
CREATE TABLE employees (
  employee_id INTEGER PRIMARY KEY,
  name TEXT,
  email TEXT,
  job_title TEXT,
  dept_id INTEGER REFERENCES departments(dept_id),
  manager_id INTEGER REFERENCES employees(employee_id),
  joined_on TEXT,
  city TEXT
);
CREATE TABLE salaries (
  salary_id INTEGER PRIMARY KEY,
  employee_id INTEGER REFERENCES employees(employee_id),
  amount INTEGER,
  starts_on TEXT,
  ends_on TEXT
);
CREATE TABLE projects (
  project_id INTEGER PRIMARY KEY,
  name TEXT,
  dept_id INTEGER REFERENCES departments(dept_id),
  lead_id INTEGER REFERENCES employees(employee_id),
  starts_on TEXT,
  ends_on TEXT,
  budget INTEGER
);
CREATE TABLE project_members (
  member_id INTEGER PRIMARY KEY,
  project_id INTEGER REFERENCES projects(project_id),
  employee_id INTEGER REFERENCES employees(employee_id),
  role TEXT,
  hours_per_week INTEGER
);
INSERT INTO departments VALUES
  (1, 'Leadership', 'Hyderabad', 20000000),
  (2, 'Engineering', 'Hyderabad', 12000000),
  (3, 'Sales', 'Bengaluru', 6000000),
  (4, 'Finance', 'Mumbai', 4000000),
  (5, 'Human Resources', 'Hyderabad', 2500000),
  (6, 'Legal', 'Delhi', 1500000);
INSERT INTO employees VALUES
  (1, 'Rajesh Iyer', 'rajesh.iyer@company.example', 'Chief Executive Officer', 1, NULL, '2015-04-01', 'Hyderabad'),
  (2, 'Anita Desai', 'anita.desai@company.example', 'Head of Engineering', 2, 1, '2016-06-15', 'Hyderabad'),
  (3, 'Vikram Rao', 'vikram.rao@company.example', 'Head of Sales', 3, 1, '2017-01-09', 'Bengaluru'),
  (4, 'Meera Pillai', 'meera.pillai@company.example', 'Finance Manager', 4, 1, '2016-11-21', 'Mumbai'),
  (5, 'Sanjay Kulkarni', 'sanjay.kulkarni@company.example', 'Engineering Manager', 2, 2, '2018-03-12', 'Hyderabad'),
  (6, 'Pooja Shetty', 'pooja.shetty@company.example', 'HR Manager', 5, 1, '2019-07-01', 'Hyderabad'),
  (7, 'Arjun Menon', 'arjun.menon@company.example', 'Senior Developer', 2, 5, '2019-02-18', 'Hyderabad'),
  (8, 'Kavya Nair', 'kavya.nair@company.example', 'Senior Developer', 2, 5, '2020-08-03', 'Bengaluru'),
  (9, 'Rohit Bansal', 'rohit.bansal@company.example', 'Sales Executive', 3, 3, '2021-05-10', 'Bengaluru'),
  (10, 'Neha Joshi', 'neha.joshi@company.example', 'Accountant', 4, 4, '2021-09-27', 'Mumbai'),
  (11, 'Farhan Qureshi', 'farhan.qureshi@company.example', 'Developer', 2, 7, '2022-01-17', 'Hyderabad'),
  (12, 'Divya Krishnan', 'divya.krishnan@company.example', 'Developer', 2, 7, '2022-07-04', 'Chennai'),
  (13, 'Manish Agarwal', 'manish.agarwal@company.example', 'Sales Executive', 3, 3, '2023-02-13', 'Pune'),
  (14, 'Shalini Das', 'shalini.das@company.example', 'HR Executive', 5, 6, '2023-06-19', 'Hyderabad'),
  (15, 'Tarun Bose', 'tarun.bose@company.example', 'Junior Developer', 2, 11, '2024-07-15', 'Hyderabad'),
  (16, 'Ishita Malhotra', 'ishita.malhotra@company.example', 'Junior Developer', 2, 8, '2025-01-06', 'Bengaluru');
INSERT INTO salaries VALUES
  (1, 1, 400000, '2015-04-01', '2022-03-31'),
  (2, 1, 550000, '2022-04-01', NULL),
  (3, 2, 300000, '2016-06-15', NULL),
  (4, 3, 250000, '2017-01-09', NULL),
  (5, 4, 180000, '2016-11-21', NULL),
  (6, 5, 150000, '2018-03-12', '2023-03-31'),
  (7, 5, 190000, '2023-04-01', NULL),
  (8, 6, 120000, '2019-07-01', NULL),
  (9, 7, 95000, '2019-02-18', '2024-03-31'),
  (10, 7, 130000, '2024-04-01', NULL),
  (11, 8, 125000, '2020-08-03', NULL),
  (12, 9, 60000, '2021-05-10', NULL),
  (13, 10, 70000, '2021-09-27', NULL),
  (14, 11, 65000, '2022-01-17', '2024-03-31'),
  (15, 11, 85000, '2024-04-01', NULL),
  (16, 12, 80000, '2022-07-04', NULL),
  (17, 13, 55000, '2023-02-13', NULL),
  (18, 14, 45000, '2023-06-19', NULL),
  (19, 15, 40000, '2024-07-15', NULL),
  (20, 16, 40000, '2025-01-06', NULL);
INSERT INTO projects VALUES
  (1, 'Payroll App', 2, 5, '2024-01-15', '2024-09-30', 2500000),
  (2, 'Customer Portal', 2, 7, '2024-06-01', NULL, 4000000),
  (3, 'Sales Dashboard', 3, 3, '2025-02-01', NULL, 1500000),
  (4, 'Tax Filing Tool', 4, 4, '2025-04-01', '2025-08-31', 800000),
  (5, 'Hiring Tracker', 5, 6, '2025-10-01', NULL, 600000);
INSERT INTO project_members VALUES
  (1, 1, 5, 'Lead', 10),
  (2, 1, 7, 'Developer', 30),
  (3, 1, 11, 'Developer', 40),
  (4, 2, 7, 'Lead', 20),
  (5, 2, 8, 'Developer', 40),
  (6, 2, 12, 'Developer', 40),
  (7, 2, 15, 'Tester', 20),
  (8, 3, 3, 'Lead', 10),
  (9, 3, 9, 'Analyst', 20),
  (10, 3, 13, 'Analyst', 20),
  (11, 3, 12, 'Developer', 15),
  (12, 4, 4, 'Lead', 15),
  (13, 4, 10, 'Analyst', 30);
