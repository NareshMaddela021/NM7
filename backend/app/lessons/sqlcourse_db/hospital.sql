-- Hospital sample database (SQL course). Made-up people and data.
CREATE TABLE doctors (
  doctor_id INTEGER PRIMARY KEY,
  name TEXT,
  specialty TEXT,
  fee INTEGER,
  phone TEXT,
  joined_on TEXT
);
CREATE TABLE patients (
  patient_id INTEGER PRIMARY KEY,
  name TEXT,
  gender TEXT,
  born_on TEXT,
  city TEXT,
  phone TEXT,
  blood_group TEXT,
  insurance TEXT
);
CREATE TABLE appointments (
  appointment_id INTEGER PRIMARY KEY,
  patient_id INTEGER REFERENCES patients(patient_id),
  doctor_id INTEGER REFERENCES doctors(doctor_id),
  appointment_on TEXT,
  appointment_time TEXT,
  status TEXT,
  reason TEXT
);
CREATE TABLE admissions (
  admission_id INTEGER PRIMARY KEY,
  patient_id INTEGER REFERENCES patients(patient_id),
  doctor_id INTEGER REFERENCES doctors(doctor_id),
  ward TEXT,
  admitted_on TEXT,
  discharged_on TEXT,
  bill INTEGER
);
INSERT INTO doctors VALUES
  (1, 'Dr. Ramesh Gupta', 'Cardiology', 800, '9848030001', '2012-06-01'),
  (2, 'Dr. Sunita Rao', 'Paediatrics', 500, '9848030002', '2014-01-15'),
  (3, 'Dr. Imran Khan', 'Dermatology', 600, '9848030003', '2016-08-10'),
  (4, 'Dr. Kavitha Reddy', 'General Medicine', 400, '9848030004', '2010-03-22'),
  (5, 'Dr. Anil Mehta', 'Neurology', 1000, '9848030005', '2018-11-05'),
  (6, 'Dr. Farah Siddiqui', 'ENT', 500, '9848030006', '2019-07-01'),
  (7, 'Dr. Prakash Joshi', 'Cardiology', 900, '9848030007', '2021-02-12'),
  (8, 'Dr. Deepa Nair', 'General Medicine', 400, '9848030008', '2025-10-01');
INSERT INTO patients VALUES
  (1, 'Anil Kumar', 'M', '1968-04-12', 'Hyderabad', '9848022001', 'B+', 'Star Health'),
  (2, 'Sita Devi', 'F', '1975-09-03', 'Vijayawada', '9848022002', 'O+', NULL),
  (3, 'Rajesh Patel', 'M', '1982-01-25', 'Pune', '9822033003', 'A+', 'HDFC Ergo'),
  (4, 'Fatima Begum', 'F', '1990-07-14', 'Hyderabad', NULL, 'O-', 'Ayushman Bharat'),
  (5, 'Vijay Kumar', 'M', '2015-03-30', 'Guntur', '9848022005', 'B+', NULL),
  (6, 'Lakshmi Prasad', 'F', '1958-11-08', 'Visakhapatnam', '9848022006', 'AB+', 'Star Health'),
  (7, 'Arun Joshi', 'M', '1995-05-21', 'Bengaluru', '9845044007', 'O+', 'HDFC Ergo'),
  (8, 'Nisha Agarwal', 'F', '2001-12-02', 'Delhi', '9810055008', 'A-', NULL),
  (9, 'Mohan Das', 'M', '1949-02-17', 'Chennai', '9840066009', 'B-', 'Ayushman Bharat'),
  (10, 'Kavya Reddy', 'F', '2018-08-09', 'Hyderabad', '9848022010', 'O+', 'Star Health'),
  (11, 'Sanjay Mishra', 'M', '1987-10-27', 'Mumbai', NULL, 'A+', NULL),
  (12, 'Geeta Sharma', 'F', '1972-06-19', 'Pune', '9822033012', 'B+', 'HDFC Ergo'),
  (13, 'Ravi Teja', 'M', '1999-03-11', 'Warangal', '9848022013', NULL, NULL),
  (14, 'Padma Rao', 'F', '1965-01-04', 'Vijayawada', '9848022014', 'O+', 'Ayushman Bharat'),
  (15, 'Harish Kumar', 'M', '1979-09-23', 'Hyderabad', '9848022015', 'AB-', 'Star Health'),
  (16, 'Shreya Iyer', 'F', '2010-04-15', 'Chennai', '9840066016', 'A+', 'HDFC Ergo'),
  (17, 'Abdul Rahman', 'M', '1955-12-29', 'Hyderabad', '9848022017', 'O+', NULL),
  (18, 'Neha Kapoor', 'F', '1993-07-07', 'Delhi', '9810055018', 'B+', 'Star Health'),
  (19, 'Suresh Naidu', 'M', '1970-08-16', 'Guntur', '9848022019', 'A+', 'Ayushman Bharat'),
  (20, 'Anitha Kumari', 'F', '1984-02-28', 'Visakhapatnam', '9848022020', 'O-', NULL);
INSERT INTO appointments VALUES
  (1, 1, 1, '2025-11-03', '09:30', 'Completed', 'Chest pain'),
  (2, 2, 4, '2025-11-03', '10:00', 'Completed', 'Fever'),
  (3, 3, 3, '2025-11-04', '11:00', 'Completed', 'Skin rash'),
  (4, 5, 2, '2025-11-04', '09:00', 'Completed', 'Cough and cold'),
  (5, 6, 7, '2025-11-05', '12:00', 'Cancelled', NULL),
  (6, 7, 5, '2025-11-06', '10:30', 'Completed', 'Headache'),
  (7, 9, 1, '2025-11-07', '09:30', 'Completed', 'High blood pressure'),
  (8, 10, 2, '2025-11-07', '10:00', 'Completed', 'Fever'),
  (9, 4, 4, '2025-11-10', '11:30', 'Cancelled', NULL),
  (10, 11, 6, '2025-11-10', '15:00', 'Completed', 'Ear pain'),
  (11, 12, 3, '2025-11-11', '16:00', 'Completed', 'Hair fall'),
  (12, 1, 1, '2025-11-12', '09:30', 'Completed', 'Follow-up'),
  (13, 14, 4, '2025-11-13', '10:00', 'Completed', 'Diabetes check'),
  (14, 15, 7, '2025-11-14', '11:00', 'Completed', 'Chest pain'),
  (15, 16, 2, '2025-11-17', '09:00', 'Completed', 'Vaccination'),
  (16, 8, 6, '2025-11-18', '17:00', 'Cancelled', NULL),
  (17, 17, 5, '2025-11-19', '10:30', 'Completed', 'Dizziness'),
  (18, 18, 3, '2025-11-20', '12:30', 'Completed', 'Acne'),
  (19, 19, 1, '2025-11-21', '09:30', 'Completed', 'Follow-up'),
  (20, 2, 4, '2025-11-24', '10:00', 'Completed', 'Follow-up');
INSERT INTO appointments VALUES
  (21, 13, 6, '2025-11-25', '15:30', 'Completed', 'Sore throat'),
  (22, 20, 4, '2025-12-01', '11:00', 'Booked', 'Back pain'),
  (23, 3, 5, '2025-12-02', '10:30', 'Booked', 'Migraine'),
  (24, 6, 7, '2025-12-03', '12:00', 'Booked', 'Chest pain'),
  (25, 9, 1, '2025-12-04', '09:30', 'Booked', 'Follow-up');
INSERT INTO admissions VALUES
  (1, 1, 1, 'Cardiac', '2025-10-02', '2025-10-08', 185000),
  (2, 9, 1, 'Cardiac', '2025-10-11', '2025-10-20', 240000),
  (3, 5, 2, 'Children', '2025-10-15', '2025-10-18', 32000),
  (4, 17, 5, 'General', '2025-10-21', '2025-10-29', 96000),
  (5, 6, 7, 'Cardiac', '2025-10-27', '2025-11-04', 210000),
  (6, 14, 4, 'General', '2025-11-02', '2025-11-06', 45000),
  (7, 10, 2, 'Children', '2025-11-08', '2025-11-11', 28000),
  (8, 2, 4, 'General', '2025-11-14', '2025-11-19', 52000),
  (9, 19, 1, 'ICU', '2025-11-20', '2025-11-27', 310000),
  (10, 15, 7, 'Cardiac', '2025-11-26', NULL, NULL),
  (11, 12, 4, 'General', '2025-11-28', NULL, NULL),
  (12, 11, 5, 'ICU', '2025-11-29', NULL, NULL);
