-- Bank sample database (SQL course). Made-up people and data.
CREATE TABLE customers (
  customer_id INTEGER PRIMARY KEY,
  name TEXT,
  city TEXT,
  born_on TEXT,
  joined_on TEXT,
  email TEXT,
  kyc_status TEXT
);
CREATE TABLE accounts (
  account_id INTEGER PRIMARY KEY,
  customer_id INTEGER REFERENCES customers(customer_id),
  type TEXT,
  branch TEXT,
  opened_on TEXT,
  balance INTEGER,
  status TEXT
);
CREATE TABLE transactions (
  transaction_id INTEGER PRIMARY KEY,
  account_id INTEGER REFERENCES accounts(account_id),
  made_on TEXT,
  type TEXT,
  amount INTEGER,
  channel TEXT,
  description TEXT
);
CREATE TABLE loans (
  loan_id INTEGER PRIMARY KEY,
  customer_id INTEGER REFERENCES customers(customer_id),
  type TEXT,
  amount INTEGER,
  interest_rate REAL,
  starts_on TEXT,
  tenure_months INTEGER,
  status TEXT
);
INSERT INTO customers VALUES
  (1, 'Ramesh Choudhary', 'Jaipur', '1972-03-15', '2010-05-20', 'ramesh.choudhary@mail.example', 'Verified'),
  (2, 'Sunita Agarwal', 'Kolkata', '1980-07-08', '2012-11-02', 'sunita.agarwal@mail.example', 'Verified'),
  (3, 'Mahesh Pandey', 'Lucknow', '1965-12-01', '2008-02-14', 'mahesh.pandey@mail.example', 'Verified'),
  (4, 'Priyanka Joshi', 'Pune', '1992-04-22', '2018-06-30', 'priyanka.joshi@mail.example', 'Verified'),
  (5, 'Venkatesh Subramanian', 'Chennai', '1985-09-10', '2015-01-12', 'venkatesh.subramanian@mail.example', 'Verified'),
  (6, 'Asif Khan', 'Hyderabad', '1990-01-28', '2019-08-05', NULL, 'Verified'),
  (7, 'Kavitha Raman', 'Coimbatore', '1978-06-17', '2011-03-09', 'kavitha.raman@mail.example', 'Verified'),
  (8, 'Nitin Saxena', 'Delhi', '1995-10-05', '2021-07-19', 'nitin.saxena@mail.example', 'Pending'),
  (9, 'Shruti Bhatt', 'Ahmedabad', '2000-02-11', '2024-09-01', 'shruti.bhatt@mail.example', 'Pending'),
  (10, 'Gopal Krishna', 'Mysuru', '1960-05-30', '2005-10-25', 'gopal.krishna@mail.example', 'Verified');
INSERT INTO accounts VALUES
  (1, 1, 'Savings', 'Jaipur Main', '2010-05-20', 245000, 'Active'),
  (2, 1, 'Fixed Deposit', 'Jaipur Main', '2020-01-10', 500000, 'Active'),
  (3, 2, 'Savings', 'Kolkata Park Street', '2012-11-02', 82000, 'Active'),
  (4, 2, 'Current', 'Kolkata Park Street', '2016-04-18', 310000, 'Active'),
  (5, 3, 'Savings', 'Lucknow Hazratganj', '2008-02-14', 56000, 'Active'),
  (6, 4, 'Savings', 'Pune FC Road', '2018-06-30', 134000, 'Active'),
  (7, 5, 'Savings', 'Chennai T Nagar', '2015-01-12', 98000, 'Active'),
  (8, 5, 'Current', 'Chennai T Nagar', '2019-09-23', 0, 'Closed'),
  (9, 6, 'Savings', 'Hyderabad Ameerpet', '2019-08-05', 47000, 'Active'),
  (10, 7, 'Savings', 'Coimbatore RS Puram', '2011-03-09', 176000, 'Active'),
  (11, 7, 'Fixed Deposit', 'Coimbatore RS Puram', '2023-05-15', 300000, 'Active'),
  (12, 8, 'Savings', 'Delhi Connaught Place', '2021-07-19', 12000, 'Active'),
  (13, 10, 'Savings', 'Mysuru Main', '2005-10-25', 0, 'Closed'),
  (14, 10, 'Savings', 'Mysuru Main', '2022-02-01', 89000, 'Active');
INSERT INTO transactions VALUES
  (1, 1, '2025-04-01', 'Credit', 85000, 'NEFT', 'Salary'),
  (2, 1, '2025-04-05', 'Debit', 2500, 'UPI', 'Electricity bill'),
  (3, 3, '2025-04-05', 'Debit', 4000, 'ATM', 'Cash withdrawal'),
  (4, 4, '2025-04-07', 'Credit', 150000, 'NEFT', 'Client payment'),
  (5, 6, '2025-04-08', 'Credit', 62000, 'NEFT', 'Salary'),
  (6, 6, '2025-04-10', 'Debit', 18000, 'UPI', 'House rent'),
  (7, 7, '2025-04-10', 'Debit', 3000, 'ATM', 'Cash withdrawal'),
  (8, 9, '2025-04-12', 'Credit', 45000, 'NEFT', 'Salary'),
  (9, 10, '2025-04-15', 'Credit', 20000, 'Branch', 'Cash deposit'),
  (10, 12, '2025-04-15', 'Debit', 499, 'UPI', 'Mobile recharge'),
  (11, 4, '2025-04-18', 'Debit', 75000, 'NEFT', 'Supplier payment'),
  (12, 1, '2025-04-20', 'Debit', 15000, 'UPI', 'School fees'),
  (13, 5, '2025-04-22', 'Credit', 30000, 'Branch', 'Pension'),
  (14, 14, '2025-04-25', 'Credit', 30000, 'NEFT', 'Pension'),
  (15, 9, '2025-04-28', 'Debit', 6000, 'ATM', 'Cash withdrawal'),
  (16, 1, '2025-05-01', 'Credit', 85000, 'NEFT', 'Salary'),
  (17, 6, '2025-05-02', 'Credit', 62000, 'NEFT', 'Salary'),
  (18, 3, '2025-05-05', 'Debit', 2200, 'UPI', 'Electricity bill'),
  (19, 7, '2025-05-06', 'Credit', 40000, 'NEFT', 'Client payment'),
  (20, 9, '2025-05-08', 'Credit', 45000, 'NEFT', 'Salary');
INSERT INTO transactions VALUES
  (21, 10, '2025-05-10', 'Debit', 8000, 'UPI', 'Groceries'),
  (22, 12, '2025-05-12', 'Credit', 25000, 'NEFT', 'Salary'),
  (23, 4, '2025-05-15', 'Credit', 90000, 'NEFT', 'Client payment'),
  (24, 6, '2025-05-20', 'Debit', 18000, 'UPI', 'House rent'),
  (25, 14, '2025-05-25', 'Credit', 30000, 'NEFT', 'Pension');
INSERT INTO loans VALUES
  (1, 1, 'Home', 3500000, 8.5, '2018-07-01', 240, 'Active'),
  (2, 2, 'Car', 800000, 9.2, '2021-03-15', 60, 'Active'),
  (3, 4, 'Personal', 300000, 11.0, '2023-02-10', 36, 'Active'),
  (4, 5, 'Home', 4200000, 8.4, '2020-10-01', 240, 'Active'),
  (5, 3, 'Personal', 200000, 11.5, '2016-05-20', 36, 'Closed'),
  (6, 8, 'Education', 900000, 9.8, '2021-08-01', 84, 'Active'),
  (7, 9, 'Personal', 150000, 12.0, '2025-03-01', 24, 'Active'),
  (8, 7, 'Car', 650000, 9.0, '2017-01-15', 60, 'Closed'),
  (9, 1, 'Car', 700000, 9.1, '2012-04-01', 60, 'Closed');
