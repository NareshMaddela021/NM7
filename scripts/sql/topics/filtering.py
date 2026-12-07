"""SQL Practice topic 2: Filtering and NULL (single-table WHERE, NULL handling, LIKE, IN, BETWEEN, dates as text)."""


def P(code, title, text, dataset, tables, examples, hints, answer, how, mistake, similar, checks, **opt):
    d = {"code": code, "title": title, "text": text, "dataset": dataset, "tables": tables, "examples": examples,
         "hints": hints, "answer": answer.strip() + "\n", "how": how, "commonMistake": mistake, "similar": similar,
         "checks": checks}
    d.update(opt)
    return d


PROBLEMS = [
    # ------------------------------------------------------------------ EASY
    P("E1", "High earners",
      "From the employees table, return the name and salary of every employee whose salary is more than 20,00,000 "
      "(2000000). An employee earning exactly 2000000 should not be included.",
      "hr", ["employees"],
      [("Soumik Banerjee earns 5425000", "Soumik Banerjee | 5425000", "5425000 is above 2000000, so the row is kept."),
       ("Ketaki Jadhav earns 2200000", "Ketaki Jadhav | 2200000", "2200000 is still above the limit."),
       ("Gurleen Gill earns 1300000", "(not returned)", "1300000 is below 2000000, so WHERE drops the row.")],
      ["You only need one table and one condition.",
       "Compare the salary column with the number 2000000.",
       "Use WHERE salary > 2000000 (strictly greater, not >=)."],
      """
SELECT name, salary
FROM employees
WHERE salary > 2000000;
""",
      "WHERE keeps only the rows where the condition is true. salary > 2000000 is strictly greater, so a salary of "
      "exactly 2000000 fails the test. Rows with a NULL salary are dropped too, because NULL > 2000000 is not true.",
      "Using >= when the task says 'more than', which wrongly adds employees earning exactly 2000000.",
      ["E13", "M1"],
      [("h1", ""),
       ("h2", "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) VALUES "
              "(901, 'Ritika Sen', 2, 103, 2000000, '2022-06-01', 'Pune');"),
       ("h3", "")]),

    P("E2", "Waitlisted tickets",
      "From the bookings table, return the pnr and passenger of every booking whose status is 'WL' (waitlisted).",
      "trains", ["bookings"],
      [("Pallabi Gogoi, status WL", "4210000101 | Pallabi Gogoi", "Her status is exactly 'WL'."),
       ("Biswajit Mohanty, status WL", "4210000425 | Biswajit Mohanty", "Also waitlisted, so kept."),
       ("Hiren Kalita, status RAC", "(not returned)", "RAC is a different status.")],
      ["Text values go inside single quotes.",
       "Compare the status column with the text 'WL'.",
       "WHERE status = 'WL'."],
      """
SELECT pnr, passenger
FROM bookings
WHERE status = 'WL';
""",
      "A text comparison needs the value in single quotes. Each booking row is tested and only rows whose status is "
      "exactly 'WL' remain.",
      "Writing WHERE status = WL without quotes, which makes SQL look for a column named WL.",
      ["E7", "M2"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E3", "Delivered big orders",
      "From the orders table, return the order_id and amount of every order whose status is 'delivered' and whose "
      "amount is at least 500.",
      "food", ["orders"],
      [("order 1: 1783, delivered", "1 | 1783.0", "Delivered and 1783 is at least 500."),
       ("order 5: 349, delivered", "(not returned)", "Delivered, but 349 is below 500."),
       ("order 2: 1179, cancelled", "(not returned)", "Big enough, but not delivered.")],
      ["Two conditions must both be true.",
       "Join the two tests with AND.",
       "WHERE status = 'delivered' AND amount >= 500."],
      """
SELECT order_id, amount
FROM orders
WHERE status = 'delivered' AND amount >= 500;
""",
      "AND keeps a row only when both sides are true. 'At least 500' means 500 itself counts, so the comparison is >=.",
      "Using > 500, which drops an order of exactly 500.",
      ["M1", "M5"],
      [("h1", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
              "(901, 1, 1, 1, '2024-09-09 12:00:00', 500.0, 'delivered');"),
       ("h2", ""), ("h3", "")]),

    P("E4", "Dairy or oil",
      "From the products table, return the name and price of every product whose category is 'Dairy' or 'Oil'. "
      "Write it with OR.",
      "kirana", ["products"],
      [("Curd 400g, Dairy, 50", "Curd 400g | 50.0", "Dairy is one of the two categories."),
       ("Mustard Oil 1L, Oil, 180", "Mustard Oil 1L | 180.0", "Oil is the other category."),
       ("Masala Chips, category NULL", "(not returned)", "A NULL category equals neither value.")],
      ["A row should be kept if either test is true.",
       "Write category = 'Dairy' and category = 'Oil', joined by the right word.",
       "WHERE category = 'Dairy' OR category = 'Oil'."],
      """
SELECT name, price
FROM products
WHERE category = 'Dairy' OR category = 'Oil';
""",
      "OR keeps a row when at least one side is true. Each side must repeat the column name; "
      "category = 'Dairy' OR 'Oil' does not mean what it looks like.",
      "Writing WHERE category = 'Dairy' OR 'Oil'. The second part is just the text 'Oil', not a comparison.",
      ["E7", "M9"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E5", "Missing CGPA",
      "From the students table, return the roll_no and name of every student whose cgpa is not recorded (NULL).",
      "placements", ["students"],
      [("Aswathy Menon, cgpa NULL", "21EC001 | Aswathy Menon", "Her cgpa is missing."),
       ("Biswajit Panda, cgpa NULL", "22CE001 | Biswajit Panda", "Also missing."),
       ("Kalpesh Shah, cgpa 8.25", "(not returned)", "He has a cgpa.")],
      ["NULL is not a value you can compare with =.",
       "There is a special test for missing values.",
       "WHERE cgpa IS NULL."],
      """
SELECT roll_no, name
FROM students
WHERE cgpa IS NULL;
""",
      "NULL means 'unknown', so cgpa = NULL is never true, not even for missing rows. IS NULL is the test made for "
      "this.",
      "Writing WHERE cgpa = NULL, which returns no rows at all.",
      ["E6", "E11"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E6", "Known city",
      "From the users table, return the name and city of every user whose city is recorded (not NULL).",
      "streaming", ["users"],
      [("Jignesh Mehta, Kolkata", "Jignesh Mehta | Kolkata", "City is present."),
       ("Barnali Bora, city NULL", "(not returned)", "City is missing."),
       ("Bhaskar Baruah and Nagesh Shetty, both Patna", "Bhaskar Baruah | Patna and Nagesh Shetty | Patna",
        "Both have a city, so both are kept.")],
      ["You want the opposite of the missing-value test.",
       "Do not use <> NULL.",
       "WHERE city IS NOT NULL."],
      """
SELECT name, city
FROM users
WHERE city IS NOT NULL;
""",
      "IS NOT NULL keeps every row where the column holds some value. city <> NULL looks similar but is never true, "
      "so it returns nothing.",
      "Writing WHERE city <> NULL or WHERE city != NULL, which gives an empty result.",
      ["E5", "M8"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E7", "Not successful",
      "From the transactions table, return the txn_id and amount of every transaction whose status is 'failed' or "
      "'pending'. Use IN.",
      "upi", ["transactions"],
      [("txn 4: 1326, failed", "4 | 1326.0", "failed is in the list."),
       ("txn 8: 250, failed", "8 | 250.0", "Also failed."),
       ("txn 1: 4958, success", "(not returned)", "success is not in the list.")],
      ["IN checks a value against a list.",
       "Put the two statuses in brackets, separated by a comma.",
       "WHERE status IN ('failed', 'pending')."],
      """
SELECT txn_id, amount
FROM transactions
WHERE status IN ('failed', 'pending');
""",
      "x IN ('a', 'b') is a short way of writing x = 'a' OR x = 'b'. The visible data has no pending rows, but the "
      "query must still keep them when they appear.",
      "Checking only status = 'failed' because the sample shows no pending rows.",
      ["E4", "M13"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E8", "Middle-aged patients",
      "From the patients table, return the name and age of every patient aged from 34 to 50, both ends included. "
      "Use BETWEEN.",
      "hospital", ["patients"],
      [("Sai Kondapalli, 34", "Sai Kondapalli | 34", "34 is the lower end and BETWEEN includes it."),
       ("Chaitra Kamath, 50", "Chaitra Kamath | 50", "50 is the upper end, also included."),
       ("Melwyn Rodrigues, 62", "(not returned)", "62 is above 50.")],
      ["BETWEEN takes a low value and a high value.",
       "BETWEEN includes both ends.",
       "WHERE age BETWEEN 34 AND 50."],
      """
SELECT name, age
FROM patients
WHERE age BETWEEN 34 AND 50;
""",
      "age BETWEEN 34 AND 50 is the same as age >= 34 AND age <= 50, so both 34 and 50 are kept. The smaller number "
      "must come first.",
      "Writing BETWEEN 50 AND 34, which returns nothing because the low end must come first.",
      ["E12", "M13"],
      [("h1", ""),
       ("h2", "INSERT INTO patients (patient_id, name, gender, age, city) VALUES (901, 'Asha Rao', 'F', 34, 'Pune'), "
              "(902, 'Vikram Shetty', 'M', 50, 'Mysuru'), (903, 'Neha Pillai', 'F', 51, 'Kochi');"),
       ("h3", "")]),

    P("E9", "Names starting with A",
      "From the players table, return the name and role of every player whose name starts with the letter 'A'.",
      "cricket", ["players"],
      [("Anirban Chatterjee, batter", "Anirban Chatterjee | batter", "The name begins with A."),
       ("Archana Jha, bowler", "Archana Jha | bowler", "Also begins with A."),
       ("Rashmi Bhat", "(not returned)", "Has an a inside the name but does not start with it.")],
      ["LIKE matches text against a pattern.",
       "% stands for any number of characters.",
       "WHERE name LIKE 'A%'."],
      """
SELECT name, role
FROM players
WHERE name LIKE 'A%';
""",
      "In a LIKE pattern, % matches any run of characters (even none). 'A%' means 'A followed by anything'. In "
      "SQLite LIKE ignores case for plain English letters, so 'a%' would give the same rows.",
      "Writing LIKE '%A%', which matches an A anywhere in the name, not only at the start.",
      ["E17", "M17"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="MySQL LIKE is also case-insensitive with the default collation; a case-sensitive (binary) collation "
            "would change that."),

    P("E10", "Loans not closed",
      "From the loans table, return the loan_id, type and status of every loan whose status is not 'closed'.",
      "banking", ["loans"],
      [("loan 1: education, active", "1 | education | active", "active is not closed."),
       ("loan 2: personal, defaulted", "2 | personal | defaulted", "defaulted is not closed either."),
       ("loan 3: personal, closed", "(not returned)", "This one is closed.")],
      ["You want every status except one.",
       "SQL writes 'not equal' as <> (or !=).",
       "WHERE status <> 'closed'."],
      """
SELECT loan_id, type, status
FROM loans
WHERE status <> 'closed';
""",
      "<> means 'not equal'. Every row whose status is something other than 'closed' is kept. (A NULL status would "
      "be dropped, since NULL <> 'closed' is not true.)",
      "Writing WHERE NOT status = 'active', which answers a different question.",
      ["E2", "M8"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E11", "Orders without a coupon",
      "From the orders table, return the order_id and order_date of every order where no coupon was used "
      "(coupon_code is NULL).",
      "shop", ["orders"],
      [("order 5001, coupon NULL", "5001 | 2024-02-03", "No coupon."),
       ("order 5006, coupon NULL", "5006 | 2024-10-02", "No coupon."),
       ("order 5005, coupon NEWUSER", "(not returned)", "A coupon was used.")],
      ["A missing coupon is stored as NULL.",
       "= NULL never matches anything.",
       "WHERE coupon_code IS NULL."],
      """
SELECT order_id, order_date
FROM orders
WHERE coupon_code IS NULL;
""",
      "Missing values must be tested with IS NULL. coupon_code = NULL is unknown for every row, so it would keep "
      "nothing.",
      "Testing coupon_code = '' (empty text) or = NULL instead of IS NULL.",
      ["E5", "M16"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E12", "April sign-ups",
      "From the learners table, return the name and signup_date of every learner who signed up in April 2024, "
      "that is from 2024-04-01 to 2024-04-30 inclusive. Dates are stored as text in 'YYYY-MM-DD' form.",
      "elearning", ["learners"],
      [("Anirban Ghosh, 2024-04-04", "Anirban Ghosh | 2024-04-04", "Inside April."),
       ("Khushboo Jha and Sayan Mukherjee, 2024-04-21", "both returned", "Same date, both kept."),
       ("Harjeet Grewal, 2024-05-30", "(not returned)", "May, outside the range.")],
      ["'YYYY-MM-DD' text sorts in the same order as the dates.",
       "So you can compare dates like numbers, with both ends inclusive.",
       "WHERE signup_date BETWEEN '2024-04-01' AND '2024-04-30'."],
      """
SELECT name, signup_date
FROM learners
WHERE signup_date BETWEEN '2024-04-01' AND '2024-04-30';
""",
      "Because dates are stored as 'YYYY-MM-DD', comparing the text gives the right date order. BETWEEN includes "
      "both the first and the last day of the month.",
      "Ending the range at '2024-04-31' or '2024-05-01', which either looks wrong or pulls in 1 May.",
      ["E8", "M19"],
      [("h1", "INSERT INTO learners (learner_id, name, state, signup_date) VALUES "
              "(901, 'Rohan Das', 'Assam', '2024-04-01'), (902, 'Meera Iyer', 'Kerala', '2024-03-31');"),
       ("h2", "INSERT INTO learners (learner_id, name, state, signup_date) VALUES "
              "(901, 'Rohan Das', 'Assam', '2024-04-30'), (902, 'Meera Iyer', 'Kerala', '2024-05-01');"),
       ("h3", "")]),

    P("E13", "Child passengers",
      "From the bookings table, return the passenger and age of every booking for a passenger younger than 18.",
      "trains", ["bookings"],
      [("Shalini Tiwari, 6", "Shalini Tiwari | 6", "6 is under 18."),
       ("Biswajit Mohanty, 16", "Biswajit Mohanty | 16", "16 is under 18."),
       ("Kundan Sinha, 19", "(not returned)", "19 is not under 18.")],
      ["'Younger than' is a strict comparison.",
       "An 18-year-old is not younger than 18.",
       "WHERE age < 18."],
      """
SELECT passenger, age
FROM bookings
WHERE age < 18;
""",
      "age < 18 keeps ages 0 to 17. A NULL age is not known to be under 18, so it is dropped.",
      "Using <= 18, which wrongly adds 18-year-olds.",
      ["E1", "M2"],
      [("h1", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "
              "('9990000001', 41011, 'Tara Bose', 18, 'SL', '2024-11-02', 'CNF');"),
       ("h2", ""), ("h3", "")]),

    P("E14", "The top boss",
      "From the employees table, return the emp_id and name of every employee who has no manager (manager_id is "
      "NULL).",
      "hr", ["employees"],
      [("emp 101 Soumik Banerjee, manager NULL", "101 | Soumik Banerjee", "No manager recorded."),
       ("emp 102 Jignesh Desai, manager 101", "(not returned)", "Has a manager."),
       ("emp 110 Gurleen Gill, manager 104", "(not returned)", "Has a manager.")],
      ["A missing manager is stored as NULL.",
       "Use the special NULL test.",
       "WHERE manager_id IS NULL."],
      """
SELECT emp_id, name
FROM employees
WHERE manager_id IS NULL;
""",
      "Only IS NULL can find missing values. In the hidden data there may be more than one such employee.",
      "Writing WHERE manager_id = 0 or = NULL; the missing manager is NULL, not 0.",
      ["E5", "H3"],
      [("h1", ""), ("h2", ""),
       ("h3", "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) VALUES "
              "(901, 'Kabir Malhotra', 3, NULL, 1800000, '2023-02-01', 'Delhi');")]),

    P("E15", "Cash on 3 March",
      "From the sales table, return the bill_no, product_id and qty of every sale paid in 'cash' on 2025-03-03.",
      "kirana", ["sales"],
      [("bill 1003 on 2025-03-03, cash: products 3 and 1", "1003 | 3 | 1 and 1003 | 1 | 6",
        "Both lines are cash on that day."),
       ("bill 1004 on 2025-03-03, card", "(not returned)", "Right day, wrong payment mode."),
       ("bill 1002 on 2025-03-02, cash", "(not returned)", "Cash, but the day before.")],
      ["Two conditions: the date and the payment mode.",
       "The date is text, so put it in quotes.",
       "WHERE sale_date = '2025-03-03' AND payment_mode = 'cash'."],
      """
SELECT bill_no, product_id, qty
FROM sales
WHERE sale_date = '2025-03-03' AND payment_mode = 'cash';
""",
      "Both tests must hold, so they are joined with AND. The date is compared as text in 'YYYY-MM-DD' form.",
      "Writing the date without quotes: 2025-03-03 is read as the sum 2025 - 3 - 3 = 2019.",
      ["E3", "E12"],
      [("h1", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
              "(9001, 1, 2, '2025-03-03', 'cash'), (9002, 2, 1, '2025-03-04', 'cash');"),
       ("h2", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
              "(9001, 3, 4, '2025-03-03', 'cash'), (9003, 3, 1, '2025-03-02', 'cash'), "
              "(9004, 3, 1, '2025-03-03', 'UPI');"),
       ("h3", "")]),

    P("E16", "Long movies",
      "From the titles table, return the name and duration_min of every title of type 'movie' that runs longer than "
      "120 minutes.",
      "streaming", ["titles"],
      [("Dhaba No. 9, movie, 128", "Dhaba No. 9 | 128", "A movie over 120 minutes."),
       ("Godavari Gang Returns, movie, 151", "Godavari Gang Returns | 151", "Also over 120."),
       ("Kolkata Kachori Club, movie, 112", "(not returned)", "Under 120 minutes.")],
      ["Two conditions joined with AND.",
       "'Longer than' is strict.",
       "WHERE type = 'movie' AND duration_min > 120."],
      """
SELECT name, duration_min
FROM titles
WHERE type = 'movie' AND duration_min > 120;
""",
      "Series have a NULL duration here, and NULL > 120 is not true, so they drop out anyway; the type test makes "
      "the intent clear.",
      "Using >= 120, which adds a movie of exactly 120 minutes.",
      ["E3", "M5"],
      [("h1", "INSERT INTO titles (title_id, name, type, genre, language, release_year, duration_min) VALUES "
              "(901, 'Steady Signal', 'movie', 'Drama', 'Hindi', 2024, 120), "
              "(902, 'Long Night Shift', 'series', 'Drama', 'Hindi', 2024, 200);"),
       ("h2", ""), ("h3", "")]),

    P("E17", "Narmada handles",
      "From the users table, return the name and upi_id of every user whose upi_id ends with '@narmada'.",
      "upi", ["users"],
      [("Subrat Sahoo, subrat.s@narmada", "Subrat Sahoo | subrat.s@narmada", "Ends with @narmada."),
       ("Anirban Ghosh, anirban.g@narmada", "Anirban Ghosh | anirban.g@narmada", "Also ends with it."),
       ("Harsha Reddy, upi_id NULL", "(not returned)", "NULL LIKE anything is not true.")],
      ["You need a pattern with a fixed ending.",
       "Put % in front of the fixed part.",
       "WHERE upi_id LIKE '%@narmada'."],
      """
SELECT name, upi_id
FROM users
WHERE upi_id LIKE '%@narmada';
""",
      "'%@narmada' means 'anything, then @narmada at the very end'. A NULL upi_id never matches a LIKE pattern.",
      "Writing LIKE '@narmada%', which looks for handles that start with @narmada.",
      ["E9", "M17"],
      [("h1", "INSERT INTO users (user_id, name, bank, upi_id) VALUES "
              "(901, 'Dev Pandey', 'Narmada Gramin Bank', 'dev.p@narmada');"),
       ("h2", ""), ("h3", "")]),

    P("E18", "Free appointments",
      "From the appointments table, return the appt_id and status of every appointment whose fee is 0.",
      "hospital", ["appointments"],
      [("appt 3: cancelled, fee 0", "3 | cancelled", "Fee is zero."),
       ("appt 11: cancelled, fee 0", "11 | cancelled", "Fee is zero."),
       ("appt 12: cancelled, fee 1000", "(not returned)", "Cancelled, but the fee is not zero.")],
      ["Filter on the fee column only.",
       "Zero is a real value, not NULL.",
       "WHERE fee = 0."],
      """
SELECT appt_id, status
FROM appointments
WHERE fee = 0;
""",
      "0 is a normal number, so = works. Do not filter on status: one cancelled appointment still has a fee.",
      "Filtering on status = 'cancelled' instead, which is not the same set of rows.",
      ["E10", "M19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E19", "Offers of 12 LPA or more",
      "From the offers table, return the roll_no, company_id and ctc_lpa of every offer whose ctc_lpa is 12 or "
      "more.",
      "placements", ["offers"],
      [("22CS001 from company 4: 27.2", "22CS001 | 4 | 27.2", "Well above 12."),
       ("21CE001 from company 2: 12.0", "21CE001 | 2 | 12.0", "Exactly 12 counts."),
       ("22CS001 from company 3: NULL", "(not returned)", "The CTC is unknown.")],
      ["'12 or more' includes 12.",
       "Unknown CTC values drop out on their own.",
       "WHERE ctc_lpa >= 12."],
      """
SELECT roll_no, company_id, ctc_lpa
FROM offers
WHERE ctc_lpa >= 12;
""",
      ">= keeps 12 and everything above. NULL >= 12 is not true, so offers with no CTC are left out.",
      "Using > 12, which loses the several offers of exactly 12.0.",
      ["E1", "M18"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E20", "City or Unknown",
      "From the customers table, return customer_id, name and city for every customer, but show 'Unknown' in place "
      "of a missing (NULL) city. Name the third column city.",
      "food", ["customers"],
      [("customer 1: Navdeep Gill, Nagpur", "1 | Navdeep Gill | Nagpur", "City is present, shown as is."),
       ("customer 3: Chaitra Rai, city NULL", "3 | Chaitra Rai | Unknown", "NULL is replaced with 'Unknown'."),
       ("6 customers in all", "6 rows", "No row is filtered out; only the value changes.")],
      ["You are not filtering rows here, only replacing a value.",
       "There is a function that returns the first value that is not NULL.",
       "COALESCE(city, 'Unknown') AS city."],
      """
SELECT customer_id, name, COALESCE(city, 'Unknown') AS city
FROM customers;
""",
      "COALESCE(a, b) returns a when it is not NULL, otherwise b. So real cities pass through and missing ones "
      "become 'Unknown'. IFNULL(city, 'Unknown') does the same with exactly two arguments.",
      "Adding WHERE city IS NULL, which keeps only the missing rows instead of all customers.",
      ["M6", "M14"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="MySQL has COALESCE and IFNULL too; both work the same way."),

    # ---------------------------------------------------------------- MEDIUM
    P("M1", "Two departments, good pay",
      "From the employees table, return the name, dept_id and salary of employees who are in department 1 or "
      "department 2 and earn at least 2200000. Use OR for the departments and mind the brackets.",
      "hr", ["employees"],
      [("Jignesh Desai, dept 1, 3500000", "Jignesh Desai | 1 | 3500000", "Dept 1 and well paid."),
       ("Shwetha Kamath, dept 2, 2200000", "Shwetha Kamath | 2 | 2200000", "Exactly 2200000 counts."),
       ("Kalpesh Desai, dept 1, 1400000", "(not returned)",
        "Without brackets, dept_id = 1 OR (... AND ...) would wrongly keep him.")],
      ["AND is applied before OR.",
       "Group the two department tests together.",
       "WHERE (dept_id = 1 OR dept_id = 2) AND salary >= 2200000."],
      """
SELECT name, dept_id, salary
FROM employees
WHERE (dept_id = 1 OR dept_id = 2) AND salary >= 2200000;
""",
      "SQL evaluates AND before OR, just as multiplication comes before addition. Brackets make the department "
      "choice one unit, and then the salary test applies to both departments.",
      "Leaving out the brackets: dept_id = 1 OR dept_id = 2 AND salary >= 2200000 keeps every dept 1 employee.",
      ["E3", "M2"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M2", "Seniors and kids on 31 October",
      "From the bookings table, return the pnr, passenger and age of bookings travelling on 2024-10-31 where the "
      "passenger is 60 or older, or younger than 12.",
      "trains", ["bookings"],
      [("Praveen Hegde, 8, on 2024-10-31", "4210000695 | Praveen Hegde | 8", "Under 12 and on the right date."),
       ("Krupa Parikh, 59, on 2024-10-31", "(not returned)", "59 is neither 60+ nor under 12."),
       ("Jonali Bora, 77, on 2024-04-28", "(not returned)", "Senior, but a different date.")],
      ["There is one date test and an either-or age test.",
       "Bracket the two age tests so the date applies to both.",
       "WHERE travel_date = '2024-10-31' AND (age >= 60 OR age < 12)."],
      """
SELECT pnr, passenger, age
FROM bookings
WHERE travel_date = '2024-10-31' AND (age >= 60 OR age < 12);
""",
      "The brackets make the age rule one unit, joined to the date with AND. A NULL age fails both age tests, so "
      "those bookings drop out.",
      "Writing travel_date = '2024-10-31' AND age >= 60 OR age < 12, which also returns children on every other "
      "date.",
      ["M1", "E13"],
      [("h1", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "
              "('9990000001', 41011, 'Tara Bose', 60, 'SL', '2024-10-31', 'CNF'), "
              "('9990000002', 41011, 'Ira Bose', 12, 'SL', '2024-10-31', 'CNF'), "
              "('9990000003', 41011, 'Om Bose', 5, 'SL', '2024-10-30', 'CNF'), "
              "('9990000004', 41011, 'Anu Bose', 70, 'SL', '2024-11-01', 'CNF');"),
       ("h2", ""), ("h3", "")]),

    P("M3", "Other banks, NULL included",
      "From the users table, return the user_id and name of users whose bank is neither 'Narmada Gramin Bank' nor "
      "'Sahyadri Bank'. Users with no bank recorded (NULL) must be included too.",
      "upi", ["users"],
      [("Sanket Gaikwad, Ganga Co-op Bank", "3 | Sanket Gaikwad", "A different bank."),
       ("Harsha Reddy, bank NULL", "5 | Harsha Reddy", "No bank: the task says include it."),
       ("Subrat Sahoo, Narmada Gramin Bank", "(not returned)", "One of the two excluded banks.")],
      ["NOT IN drops NULL rows, because NULL NOT IN (...) is unknown.",
       "Add a separate test for the missing bank.",
       "WHERE bank NOT IN ('Narmada Gramin Bank', 'Sahyadri Bank') OR bank IS NULL."],
      """
SELECT user_id, name
FROM users
WHERE bank NOT IN ('Narmada Gramin Bank', 'Sahyadri Bank') OR bank IS NULL;
""",
      "For a NULL bank, NOT IN gives unknown, and WHERE only keeps rows that are true. OR bank IS NULL brings those "
      "users back.",
      "Using only NOT IN and silently losing every user without a bank.",
      ["H3", "M8"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M4", "Solid CGPA at two colleges",
      "From the students table, return the roll_no, name and cgpa of students at college 1 or 2 whose cgpa is from "
      "7.0 to 8.3, both ends included.",
      "placements", ["students"],
      [("Srinivas Chowdary, college 2, 8.25", "21CE001 | Srinivas Chowdary | 8.25", "College 2, inside the range."),
       ("Hetal Desai, college 2, 7.23", "21CE003 | Hetal Desai | 7.23", "Also inside."),
       ("Kalpesh Shah, college 3, 8.25", "(not returned)", "Good CGPA, but college 3.")],
      ["Two ideas: a list of colleges and a range of CGPA.",
       "IN handles the list, BETWEEN the range.",
       "WHERE college_id IN (1, 2) AND cgpa BETWEEN 7.0 AND 8.3."],
      """
SELECT roll_no, name, cgpa
FROM students
WHERE college_id IN (1, 2) AND cgpa BETWEEN 7.0 AND 8.3;
""",
      "IN (1, 2) picks the colleges and BETWEEN keeps CGPAs from 7.0 to 8.3 inclusive. A NULL CGPA is not between "
      "anything, so it drops out.",
      "Writing college_id = 1 OR college_id = 2 AND cgpa BETWEEN ... without brackets.",
      ["E8", "H2"],
      [("h1", ""),
       ("h2", "INSERT INTO students (roll_no, name, branch, cgpa, college_id) VALUES "
              "('99XX001', 'Pooja Nair', 'ME', 7.0, 1), ('99XX002', 'Arun Kumar', 'ME', 8.3, 2), "
              "('99XX003', 'Sana Khan', 'ME', 8.31, 1);"),
       ("h3", "")]),

    P("M5", "Discounted kitchen and footwear",
      "From the products table, return the name, price and mrp of products in the 'Kitchen' or 'Footwear' "
      "category that sell below their mrp.",
      "shop", ["products"],
      [("Steel Pressure Cooker 5L: 1874 vs 2499", "Steel Pressure Cooker 5L | 1874.0 | 2499.0",
        "Kitchen and cheaper than mrp."),
       ("Non-stick Tawa: 899 vs 899", "(not returned)", "Price equals mrp, so no discount."),
       ("Cotton Kurta: 1169 vs 1299", "(not returned)", "Discounted, but Apparel.")],
      ["You can compare one column with another column.",
       "Combine it with a category list.",
       "WHERE category IN ('Kitchen', 'Footwear') AND price < mrp."],
      """
SELECT name, price, mrp
FROM products
WHERE category IN ('Kitchen', 'Footwear') AND price < mrp;
""",
      "A condition can compare two columns of the same row: price < mrp is true only when there is a real "
      "discount.",
      "Using price <= mrp, which also keeps products sold at full price.",
      ["E16", "M16"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M6", "2025 viewing with device",
      "From the watch_history table, return user_id, title_id, watched_on and device for every view in the year "
      "2025 (2025-01-01 to 2025-12-31). Show 'unknown' where device is NULL, and name that column device.",
      "streaming", ["watch_history"],
      [("user 3 watched title 3 on 2025-01-30 on tv", "3 | 3 | 2025-01-30 | tv", "A 2025 view."),
       ("user 5 watched title 2 on 2024-06-14, device NULL", "(not returned)", "2024, outside the year."),
       ("user 2 watched title 1 on 2025-05-21 on mobile", "2 | 1 | 2025-05-21 | mobile", "Also 2025.")],
      ["Filter the year with a date range on text dates.",
       "Replace NULL devices in the SELECT list.",
       "WHERE watched_on BETWEEN '2025-01-01' AND '2025-12-31', and COALESCE(device, 'unknown')."],
      """
SELECT user_id, title_id, watched_on, COALESCE(device, 'unknown') AS device
FROM watch_history
WHERE watched_on BETWEEN '2025-01-01' AND '2025-12-31';
""",
      "WHERE picks the 2025 rows with an inclusive range. COALESCE only changes what is shown; it does not remove "
      "rows.",
      "Putting COALESCE in WHERE (device = 'unknown') and filtering out real devices.",
      ["E20", "M15"],
      [("h1", "INSERT INTO watch_history (user_id, title_id, episode_id, watched_on, minutes_watched, device) VALUES "
              "(1, 1, NULL, '2025-01-01', 10, NULL), (1, 2, NULL, '2024-12-31', 10, 'tv');"),
       ("h2", "INSERT INTO watch_history (user_id, title_id, episode_id, watched_on, minutes_watched, device) VALUES "
              "(1, 1, NULL, '2025-12-31', 10, 'tv'), (1, 2, NULL, '2026-01-01', 10, NULL);"),
       ("h3", "")]),

    P("M7", "Late or unpaid EMIs",
      "From the emi_payments table, return the loan_id, due_date and paid_date of every EMI that was paid after its "
      "due date or has not been paid at all (paid_date is NULL).",
      "banking", ["emi_payments"],
      [("loan 1, due 2024-01-08, paid 2024-01-20", "1 | 2024-01-08 | 2024-01-20", "Paid 12 days late."),
       ("loan 2, due 2024-06-14, paid NULL", "2 | 2024-06-14 | NULL", "Never paid."),
       ("loan 1, due 2024-02-08, paid 2024-02-08", "(not returned)", "Paid on the due date, so on time.")],
      ["Text dates in 'YYYY-MM-DD' compare correctly.",
       "An unpaid EMI has NULL, and NULL > anything is not true.",
       "WHERE paid_date > due_date OR paid_date IS NULL."],
      """
SELECT loan_id, due_date, paid_date
FROM emi_payments
WHERE paid_date > due_date OR paid_date IS NULL;
""",
      "paid_date > due_date catches late payments; a NULL paid_date makes that test unknown, so IS NULL is needed "
      "to catch the unpaid ones.",
      "Forgetting OR paid_date IS NULL, so the worst cases (never paid) vanish.",
      ["H7", "M3"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M8", "Outside Kochi",
      "From the patients table, return the name and city of every patient who does not live in 'Kochi'. Patients "
      "with no city recorded count as not living in Kochi and must be returned.",
      "hospital", ["patients"],
      [("Rakesh Choudhary, Kolkata", "Rakesh Choudhary | Kolkata", "Not Kochi."),
       ("Lavanya Reddy, city NULL", "Lavanya Reddy | NULL", "Unknown city: the task says include."),
       ("Chaitra Kamath, Kochi", "(not returned)", "Lives in Kochi.")],
      ["city <> 'Kochi' is unknown when city is NULL.",
       "Add the NULL case on its own.",
       "WHERE city <> 'Kochi' OR city IS NULL."],
      """
SELECT name, city
FROM patients
WHERE city <> 'Kochi' OR city IS NULL;
""",
      "Any comparison with NULL is unknown, so city <> 'Kochi' silently drops patients without a city. OR city IS "
      "NULL keeps them.",
      "Assuming city <> 'Kochi' already keeps NULL cities.",
      ["M3", "E6"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M9", "Cheap rice and oil",
      "From the products table, return the name and price of products whose name contains 'Rice' or 'Oil' and whose "
      "price is at most 200.",
      "kirana", ["products"],
      [("Mustard Oil 1L, 180", "Mustard Oil 1L | 180.0", "Contains Oil and costs 200 or less."),
       ("Sunflower Oil 1L, 150", "Sunflower Oil 1L | 150.0", "Same."),
       ("Basmati Rice 5kg, 650", "(not returned)", "Contains Rice but too expensive.")],
      ["Two LIKE tests joined with OR, plus a price test.",
       "Wrap the OR part in brackets.",
       "WHERE (name LIKE '%Rice%' OR name LIKE '%Oil%') AND price <= 200."],
      """
SELECT name, price
FROM products
WHERE (name LIKE '%Rice%' OR name LIKE '%Oil%') AND price <= 200;
""",
      "'%Rice%' finds Rice anywhere in the name. The brackets make the price limit apply to both kinds of product.",
      "Dropping the brackets so every rice product is kept whatever its price.",
      ["E4", "M17"],
      [("h1", "INSERT INTO products (product_id, name, category, price) VALUES "
              "(901, 'Rice Bran Oil 1L', 'Oil', 200.0), (902, 'Puffed Rice 500g', 'Snacks', 45.0);"),
       ("h2", ""), ("h3", "")]),

    P("M10", "No result or 2025 at Sandstone",
      "From the matches table, return the match_id, match_date and venue of matches that either had no winner "
      "(winner is NULL), or were played at 'Sandstone Oval' in 2025 (match_date from 2025-01-01 to 2025-12-31).",
      "cricket", ["matches"],
      [("match 4, 2025-04-09, Cubbon Meadows Ground, winner NULL", "4 | 2025-04-09 | Cubbon Meadows Ground",
        "No winner."),
       ("match 3, 2025-03-27, Sandstone Oval", "3 | 2025-03-27 | Sandstone Oval", "Sandstone in 2025."),
       ("match 1, 2024-04-30, Sandstone Oval", "(not returned)", "Sandstone, but 2024.")],
      ["One branch is a NULL test, the other is two conditions.",
       "Bracket the two-condition branch.",
       "WHERE winner IS NULL OR (venue = 'Sandstone Oval' AND match_date BETWEEN '2025-01-01' AND '2025-12-31')."],
      """
SELECT match_id, match_date, venue
FROM matches
WHERE winner IS NULL
   OR (venue = 'Sandstone Oval' AND match_date BETWEEN '2025-01-01' AND '2025-12-31');
""",
      "The brackets keep the venue and year tests together. Without them the meaning is the same here (AND binds "
      "first), but writing them makes the intent clear and safe to edit.",
      "Testing winner = NULL, which never matches.",
      ["M1", "M6"],
      [("h1", "INSERT INTO matches (match_id, match_date, team1, team2, winner, venue) VALUES "
              "(901, '2025-01-01', 1, 2, 1, 'Sandstone Oval'), (902, '2024-12-31', 1, 2, 2, 'Sandstone Oval');"),
       ("h2", "INSERT INTO matches (match_id, match_date, team1, team2, winner, venue) VALUES "
              "(901, '2025-12-31', 1, 2, 1, 'Sandstone Oval'), (902, '2026-01-01', 1, 2, 2, 'Sandstone Oval');"),
       ("h3", "")]),

    P("M11", "August orders with times",
      "From the orders table, return the order_id, order_time and amount of every order placed in August 2024. "
      "order_time holds a date and a time, like '2024-08-31 21:10:00'; an order late on 31 August still counts.",
      "food", ["orders"],
      [("order 2 at 2024-08-16 10:15:57", "2 | 2024-08-16 10:15:57 | 1179.0", "Mid-August."),
       ("order 4 at 2024-08-30 09:02:15", "4 | 2024-08-30 09:02:15 | 645.0", "Late August."),
       ("an order at '2024-08-31 21:10:00'", "kept",
        "As text it is greater than '2024-08-31', so BETWEEN on the raw column would drop it.")],
      ["Comparing a date-time with a plain date cuts off the last day.",
       "Turn the value into a plain date first.",
       "WHERE date(order_time) BETWEEN '2024-08-01' AND '2024-08-31'."],
      """
SELECT order_id, order_time, amount
FROM orders
WHERE date(order_time) BETWEEN '2024-08-01' AND '2024-08-31';
""",
      "date(order_time) keeps only the 'YYYY-MM-DD' part, so every time on 31 August matches the upper end. Another "
      "safe form is order_time >= '2024-08-01' AND order_time < '2024-09-01'.",
      "Writing order_time BETWEEN '2024-08-01' AND '2024-08-31', which loses orders placed on 31 August after "
      "midnight.",
      ["M6", "H4"],
      [("h1", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
              "(901, 1, 1, 1, '2024-08-31 21:10:00', 250.0, 'delivered'), "
              "(902, 1, 1, 1, '2024-09-01 00:05:00', 300.0, 'delivered');"),
       ("h2", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
              "(901, 1, 1, 1, '2024-08-01 00:01:00', 250.0, 'delivered'), "
              "(902, 1, 1, 1, '2024-07-31 23:59:00', 300.0, 'delivered');"),
       ("h3", "")],
      mysql="MySQL: DATE(order_time) BETWEEN '2024-08-01' AND '2024-08-31' works the same way."),

    P("M12", "May lessons 1 and 2",
      "From the lessons_done table, return the learner_id, lesson_id and done_on of rows where lesson_id is 1 or 2 "
      "and the lesson was done in May 2024. Use the month part of done_on.",
      "elearning", ["lessons_done"],
      [("learner 4, lesson 1, 2024-05-20", "4 | 1 | 2024-05-20", "Lesson 1 in May."),
       ("learner 2, lesson 2, 2024-05-23", "2 | 2 | 2024-05-23", "Lesson 2 in May."),
       ("learner 1, lesson 3, 2024-05-07", "(not returned)", "May, but lesson 3.")],
      ["You can filter on an expression, not only on a column.",
       "The first 7 characters of 'YYYY-MM-DD' are 'YYYY-MM'.",
       "WHERE lesson_id IN (1, 2) AND substr(done_on, 1, 7) = '2024-05'."],
      """
SELECT learner_id, lesson_id, done_on
FROM lessons_done
WHERE lesson_id IN (1, 2) AND substr(done_on, 1, 7) = '2024-05';
""",
      "substr(done_on, 1, 7) cuts the date down to year and month, which is then compared with '2024-05'. "
      "strftime('%Y-%m', done_on) = '2024-05' gives the same result.",
      "Writing done_on LIKE '%05%', which also matches the 5th of any month.",
      ["M15", "E12"],
      [("h1", ""),
       ("h2", "INSERT INTO lessons_done (learner_id, lesson_id, done_on) VALUES "
              "(1, 2, '2024-06-05'), (2, 1, '2024-05-31'), (3, 3, '2024-05-10');"),
       ("h3", "")],
      mysql="MySQL: use SUBSTRING(done_on, 1, 7) or DATE_FORMAT(done_on, '%Y-%m') instead of strftime."),

    P("M13", "Mid-size problem payments",
      "From the transactions table, return the txn_id, amount and status of transactions whose amount is from 500 "
      "to 5000 (both included) and whose status is not 'success'.",
      "upi", ["transactions"],
      [("txn 4: 1326, failed", "4 | 1326.0 | failed", "In range and not successful."),
       ("txn 10: 2728, failed", "10 | 2728.0 | failed", "Same."),
       ("txn 2: 500, success", "(not returned)", "In range but successful.")],
      ["BETWEEN for the amount, <> for the status.",
       "BETWEEN includes 500 and 5000.",
       "WHERE amount BETWEEN 500 AND 5000 AND status <> 'success'."],
      """
SELECT txn_id, amount, status
FROM transactions
WHERE amount BETWEEN 500 AND 5000 AND status <> 'success';
""",
      "The AND inside BETWEEN belongs to BETWEEN; the second AND joins the status test. Pending transactions are "
      "kept too, since they are not 'success'.",
      "Writing status = 'failed', which forgets pending transactions.",
      ["E7", "E8"],
      [("h1", ""),
       ("h2", "INSERT INTO transactions (txn_id, sender_id, receiver_id, amount, txn_time, status) VALUES "
              "(901, 1, 2, 5000.0, '2024-05-05 10:00:00', 'pending'), (902, 1, 2, 5000.5, '2024-05-05 11:00:00', 'failed');"),
       ("h3", "")]),

    P("M14", "Away from the metros",
      "From the employees table, return the name and city of employees who are not based in 'Mumbai' or "
      "'Kolkata'. Employees with no city are included, and their city is shown as 'Unknown' (name the column city).",
      "hr", ["employees"],
      [("Anurag Tiwari, Pune", "Anurag Tiwari | Pune", "Not Mumbai or Kolkata."),
       ("Gurleen Gill, city NULL", "Gurleen Gill | Unknown", "No city: kept, shown as Unknown."),
       ("Jignesh Desai, Kolkata", "(not returned)", "Kolkata is excluded.")],
      ["NOT IN alone drops NULL cities.",
       "Handle the NULL case in WHERE, and replace the value in SELECT.",
       "WHERE city NOT IN ('Mumbai', 'Kolkata') OR city IS NULL, with COALESCE(city, 'Unknown')."],
      """
SELECT name, COALESCE(city, 'Unknown') AS city
FROM employees
WHERE city NOT IN ('Mumbai', 'Kolkata') OR city IS NULL;
""",
      "NOT IN gives unknown for a NULL city, so the IS NULL test brings those rows back. COALESCE then shows "
      "'Unknown' instead of an empty value.",
      "Writing only city NOT IN ('Mumbai', 'Kolkata'), which silently loses every employee with no city.",
      ["M3", "E20"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M15", "Premium sign-ups of 2024",
      "From the users table, return the name and signup_date of users on the 'premium' plan who signed up in 2024. "
      "Use LIKE on the date text.",
      "streaming", ["users"],
      [("Bhaskar Baruah, premium, 2024-06-28", "Bhaskar Baruah | 2024-06-28", "Premium, 2024."),
       ("Nagesh Shetty, premium, 2024-04-16", "Nagesh Shetty | 2024-04-16", "Premium, 2024."),
       ("Barnali Bora, premium, 2023-11-09", "(not returned)", "Premium, but 2023.")],
      ["A 2024 date always starts with '2024-'.",
       "LIKE can test the start of a text value.",
       "WHERE plan = 'premium' AND signup_date LIKE '2024-%'."],
      """
SELECT name, signup_date
FROM users
WHERE plan = 'premium' AND signup_date LIKE '2024-%';
""",
      "Since dates are 'YYYY-MM-DD' text, LIKE '2024-%' keeps every date in 2024. A range "
      "(BETWEEN '2024-01-01' AND '2024-12-31') would work just as well.",
      "Using LIKE '%2024%', which is fine for this column but would also match odd text like '12024'.",
      ["M12", "M6"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M16", "Coupon orders by UPI or card",
      "From the orders table, return the order_id, payment_mode and coupon_code of orders that used a coupon "
      "(coupon_code is not NULL) and were paid by 'UPI' or 'card'.",
      "shop", ["orders"],
      [("order 5005, UPI, NEWUSER", "5005 | UPI | NEWUSER", "Coupon used, paid by UPI."),
       ("order 5007, card, FLAT100", "5007 | card | FLAT100", "Coupon used, paid by card."),
       ("order 5006, COD, no coupon", "(not returned)", "No coupon and paid by COD.")],
      ["One NULL test and one list test.",
       "Join them with AND.",
       "WHERE coupon_code IS NOT NULL AND payment_mode IN ('UPI', 'card')."],
      """
SELECT order_id, payment_mode, coupon_code
FROM orders
WHERE coupon_code IS NOT NULL AND payment_mode IN ('UPI', 'card');
""",
      "IS NOT NULL keeps orders that have any coupon text, and IN keeps the two payment modes.",
      "Writing coupon_code <> NULL, which is never true and returns nothing.",
      ["E11", "M5"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M17", "Second letter a, AC classes",
      "From the bookings table, return the pnr, passenger and class of bookings in class '2A' or '3A' where the "
      "passenger's name has 'a' as its second letter.",
      "trains", ["bookings"],
      [("Barnali Gogoi, 3A", "4210000614 | Barnali Gogoi | 3A", "B-a-..., second letter a, AC class."),
       ("Gopika Menon, 2A", "(not returned)", "Second letter is o."),
       ("Pallabi Gogoi, SL", "(not returned)", "Second letter a, but sleeper class.")],
      ["In LIKE, _ stands for exactly one character.",
       "One _ then 'a' then anything.",
       "WHERE class IN ('2A', '3A') AND passenger LIKE '_a%'."],
      """
SELECT pnr, passenger, class
FROM bookings
WHERE class IN ('2A', '3A') AND passenger LIKE '_a%';
""",
      "_ matches one character and % matches any number, so '_a%' means 'any first letter, then a'. SQLite LIKE "
      "ignores case, so 'A' as the second letter would match too.",
      "Writing '%a%', which matches an a anywhere in the name.",
      ["E9", "M9"],
      [("h1", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "
              "('9990000001', 41011, 'Ravi Kumar', 40, '2A', '2024-11-02', 'CNF'), "
              "('9990000002', 41011, 'Arun Das', 40, '3A', '2024-11-02', 'CNF');"),
       ("h2", ""), ("h3", "")],
      mysql="MySQL LIKE with '_' works the same; whether it ignores case depends on the column collation."),

    P("M18", "Low or missing CTC",
      "From the offers table, return the roll_no, company_id and ctc_lpa of offers where the CTC is missing (NULL) "
      "or below 5.",
      "placements", ["offers"],
      [("21EC001 from company 3: 3.7", "21EC001 | 3 | 3.7", "Below 5."),
       ("22CS001 from company 3: NULL", "22CS001 | 3 | NULL", "Missing CTC."),
       ("22ME002 from company 2: 4.6", "22ME002 | 2 | 4.6", "Below 5.")],
      ["A NULL CTC fails ctc_lpa < 5.",
       "Test the missing case on its own.",
       "WHERE ctc_lpa IS NULL OR ctc_lpa < 5."],
      """
SELECT roll_no, company_id, ctc_lpa
FROM offers
WHERE ctc_lpa IS NULL OR ctc_lpa < 5;
""",
      "NULL < 5 is unknown, so the IS NULL branch is needed to include missing values. 'Below 5' is strict, so 5.0 "
      "itself is out.",
      "Writing only ctc_lpa < 5, which silently loses the offers with no CTC.",
      ["E19", "M7"],
      [("h1", ""),
       ("h2", "INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) VALUES ('99XX001', 1, 5.0, '2024-09-09');"),
       ("h3", "")]),

    P("M19", "July visits that happened",
      "From the appointments table, return the appt_id, appt_date and status of appointments in July 2024 "
      "(2024-07-01 to 2024-07-31) whose status is not 'cancelled'.",
      "hospital", ["appointments"],
      [("appt 2, 2024-07-03, no-show", "2 | 2024-07-03 | no-show", "July and not cancelled."),
       ("appt 3, 2024-07-04, cancelled", "(not returned)", "Cancelled."),
       ("appt 6, 2024-08-05, completed", "(not returned)", "August.")],
      ["One date range and one not-equal test.",
       "BETWEEN with both ends of July.",
       "WHERE appt_date BETWEEN '2024-07-01' AND '2024-07-31' AND status <> 'cancelled'."],
      """
SELECT appt_id, appt_date, status
FROM appointments
WHERE appt_date BETWEEN '2024-07-01' AND '2024-07-31' AND status <> 'cancelled';
""",
      "The range keeps July dates, including the 1st and 31st. <> 'cancelled' keeps completed and no-show visits.",
      "Ending the range at '2024-07-30' and losing visits on the 31st.",
      ["E12", "E18"],
      [("h1", "INSERT INTO appointments (appt_id, patient_id, doctor_id, appt_date, status, fee) VALUES "
              "(901, 1, 1, '2024-07-01', 'completed', 500.0), (902, 1, 1, '2024-06-30', 'completed', 500.0);"),
       ("h2", "INSERT INTO appointments (appt_id, patient_id, doctor_id, appt_date, status, fee) VALUES "
              "(901, 1, 1, '2024-07-31', 'completed', 500.0), (902, 1, 1, '2024-08-01', 'no-show', 500.0);"),
       ("h3", "")]),

    P("M20", "Empty or old accounts",
      "From the accounts table, return the account_no, balance and opened_on of accounts that have a balance of 0 "
      "or were opened before 2021-01-01.",
      "banking", ["accounts"],
      [("SB23201584, balance 0, opened 2022-06-26", "SB23201584 | 0.0 | 2022-06-26", "Zero balance."),
       ("SB91036203, 427611.34, opened 2019-06-07", "SB91036203 | 427611.34 | 2019-06-07", "Opened before 2021."),
       ("SB94578088, 165408.71, opened 2021-03-27", "(not returned)", "Has money and opened after 2020.")],
      ["Either condition is enough.",
       "'Before 2021-01-01' is a strict comparison on text dates.",
       "WHERE balance = 0 OR opened_on < '2021-01-01'."],
      """
SELECT account_no, balance, opened_on
FROM accounts
WHERE balance = 0 OR opened_on < '2021-01-01';
""",
      "OR keeps an account if either test passes. A zero balance is a real value, so = 0 finds it; a NULL balance "
      "would not match.",
      "Writing opened_on <= '2021-01-01', which also keeps accounts opened on New Year's Day 2021.",
      ["E18", "M7"],
      [("h1", "INSERT INTO accounts (account_no, customer_id, type, branch, balance, opened_on) VALUES "
              "('SB90000001', 1, 'savings', 'Kothrud', 1000.0, '2021-01-01'), "
              "('SB90000002', 1, 'savings', 'Kothrud', 1000.0, '2020-12-31');"),
       ("h2", ""), ("h3", "")]),

    # ------------------------------------------------------------------ HARD
    P("H1", "Odisha, however it is typed",
      "From the learners table, return the learner_id and name of learners from Odisha. The state text may have "
      "different upper/lower case and extra spaces at either end (for example 'odisha ' or ' ODISHA'), so match it "
      "ignoring case and surrounding spaces.",
      "elearning", ["learners"],
      [("learner 6: Prasanta Behera, 'Odisha'", "6 | Prasanta Behera", "Matches exactly."),
       ("a learner with state 'odisha '", "kept", "After trimming and lower-casing it is 'odisha'."),
       ("Harjeet Grewal, state NULL", "(not returned)", "NULL never equals anything.")],
      ["state = 'Odisha' misses messy variants.",
       "Clean the value first: remove spaces, then fix the case.",
       "WHERE LOWER(TRIM(state)) = 'odisha'."],
      """
SELECT learner_id, name
FROM learners
WHERE LOWER(TRIM(state)) = 'odisha';
""",
      "TRIM removes spaces at both ends and LOWER makes the case uniform, so every spelling of Odisha becomes "
      "'odisha'. LIKE 'odisha' would handle case in SQLite, but not the extra spaces.",
      "Using state LIKE 'odisha', which ignores case but still misses 'odisha ' with a trailing space.",
      ["H2", "H4"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("H2", "CSE toppers, messy branch",
      "From the students table, return the roll_no, name and cgpa of CSE students whose cgpa is at least 8.25 or "
      "is missing (NULL), since those still need a check. The branch text can have extra spaces or lower case "
      "(like '  CSE ' or 'cse').",
      "placements", ["students"],
      [("22CS001 Kalpesh Shah, CSE, 8.25", "22CS001 | Kalpesh Shah | 8.25", "CSE and exactly 8.25."),
       ("22CS002 Bhavya Naidu, CSE, 5.72", "(not returned)", "CSE but below 8.25."),
       ("a student with branch '  CSE ' and cgpa NULL", "kept", "Cleaned branch is CSE and CGPA is missing.")],
      ["Clean the branch with TRIM and UPPER.",
       "The CGPA rule is an OR, so it needs brackets.",
       "WHERE UPPER(TRIM(branch)) = 'CSE' AND (cgpa >= 8.25 OR cgpa IS NULL)."],
      """
SELECT roll_no, name, cgpa
FROM students
WHERE UPPER(TRIM(branch)) = 'CSE' AND (cgpa >= 8.25 OR cgpa IS NULL);
""",
      "Cleaning the branch catches every spelling of CSE. The brackets keep the either-or CGPA rule together, so "
      "students of other branches with a NULL CGPA do not slip in.",
      "Forgetting the brackets: ... AND cgpa >= 8.25 OR cgpa IS NULL returns every student with a NULL CGPA, "
      "whatever the branch.",
      ["H1", "M4"],
      [("h1", ""),
       ("h2", "INSERT INTO students (roll_no, name, branch, cgpa, college_id) VALUES "
              "('99CS001', 'Nikhil Joshi', ' cse', 8.24, 1), ('99CS002', 'Lata Menon', 'CSE ', 8.25, 2);"),
       ("h3", "")]),

    P("H3", "Not anyone's manager",
      "From the employees table, return the emp_id and name of employees who are not the manager of anybody, that "
      "is, whose emp_id never appears in the manager_id column. Note that manager_id is NULL for the top boss.",
      "hr", ["employees"],
      [("emp 109 Jonali Gogoi", "109 | Jonali Gogoi", "No employee has manager_id 109."),
       ("emp 104 Ketaki Jadhav", "(not returned)", "Employees 107 and 110 report to her."),
       ("emp_id NOT IN (SELECT manager_id FROM employees)", "no rows at all",
        "The list contains a NULL, so NOT IN is never true.")],
      ["A subquery on the same table can list all manager ids.",
       "x NOT IN (1, 2, NULL) is never true, because x <> NULL is unknown.",
       "WHERE emp_id NOT IN (SELECT manager_id FROM employees WHERE manager_id IS NOT NULL)."],
      """
SELECT emp_id, name
FROM employees
WHERE emp_id NOT IN (SELECT manager_id FROM employees WHERE manager_id IS NOT NULL);
""",
      "NOT IN means 'different from every value in the list'. If the list has a NULL, 'different from NULL' is "
      "unknown, so no row passes. Removing NULLs from the subquery (or using NOT EXISTS) fixes it.",
      "Writing NOT IN (SELECT manager_id FROM employees) and getting an empty result because of the top boss's "
      "NULL.",
      ["M3", "E14"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("H4", "Festive coupons, messy codes",
      "From the orders table, return the order_id, order_date and coupon_code of orders placed from 2024-10-01 to "
      "2024-11-30 (inclusive) that used the DIWALI10 or the FLAT100 coupon. The coupon text may have odd case or "
      "spaces, such as ' diwali10', so match it ignoring case and surrounding spaces, but return it as stored.",
      "shop", ["orders"],
      [("order 5007 on 2024-10-12 with FLAT100", "5007 | 2024-10-12 | FLAT100", "Right coupon, inside the window."),
       ("an order on 2024-11-04 with ' diwali10'", "kept", "After TRIM and UPPER it is DIWALI10."),
       ("order 5005 on 2024-10-02 with NEWUSER", "(not returned)", "A different coupon.")],
      ["Clean the coupon text before comparing.",
       "IN works on a cleaned expression too; add a date range on the text dates.",
       "WHERE UPPER(TRIM(coupon_code)) IN ('DIWALI10', 'FLAT100') AND order_date BETWEEN '2024-10-01' AND "
       "'2024-11-30'."],
      """
SELECT order_id, order_date, coupon_code
FROM orders
WHERE UPPER(TRIM(coupon_code)) IN ('DIWALI10', 'FLAT100')
  AND order_date BETWEEN '2024-10-01' AND '2024-11-30';
""",
      "TRIM and UPPER turn every variant into the clean code, which is then checked against the list. A NULL "
      "coupon stays NULL after cleaning and is dropped. BETWEEN keeps both the first and last day of the window.",
      "Comparing coupon_code IN ('DIWALI10', 'FLAT100') directly and missing ' diwali10'.",
      ["H1", "M11"],
      [("h1", "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) VALUES "
              "(9001, 1, '2024-10-01', 'UPI', 'Diwali10 '), (9002, 1, '2024-09-30', 'UPI', 'DIWALI10'), "
              "(9003, 1, '2024-11-30', 'card', 'flat100'), (9004, 1, '2024-12-01', 'card', 'FLAT100');"),
       ("h2", ""), ("h3", "")]),

    P("H5", "Tamil Nadu customers",
      "From the customers table, return the customer_id and name of customers whose city is Chennai, Coimbatore or "
      "Madurai. City text may be in any case and may have spaces around it (like 'CHENNAI' or ' coimbatore').",
      "food", ["customers"],
      [("customer 5: Sangeetha Selvam, Chennai", "5 | Sangeetha Selvam", "Chennai is in the list."),
       ("a customer with city 'CHENNAI'", "kept", "Lower-cased it is 'chennai'."),
       ("customer 3: Chaitra Rai, city NULL", "(not returned)", "A NULL city is in no list.")],
      ["IN works on any expression, not just a bare column.",
       "Clean the city, then compare with a lower-case list.",
       "WHERE LOWER(TRIM(city)) IN ('chennai', 'coimbatore', 'madurai')."],
      """
SELECT customer_id, name
FROM customers
WHERE LOWER(TRIM(city)) IN ('chennai', 'coimbatore', 'madurai');
""",
      "Cleaning once and then using IN keeps the query short. The list must use the same case as the cleaned value "
      "(all lower case here).",
      "Cleaning the column with LOWER but writing the list as ('Chennai', ...), so nothing matches.",
      ["H1", "M3"],
      [("h1", "INSERT INTO customers (customer_id, name, city, joined_on) VALUES "
              "(901, 'Karthik Raja', ' Madurai ', '2024-01-01'), (902, 'Divya Ram', 'Chennai', '2024-02-02');"),
       ("h2", ""), ("h3", "")]),

    P("H6", "Subscribed on New Year's Day",
      "From the subscriptions table, return the user_id and plan of every subscription that was active on "
      "2025-01-01. A subscription is active on a day if it started on or before that day and its end_date is on or "
      "after that day, or end_date is NULL (still running).",
      "streaming", ["subscriptions"],
      [("user 1, premium, from 2024-03-23, no end", "1 | premium", "Started before and never ended."),
       ("user 6, premium, 2024-04-16 to 2024-10-15", "(not returned)", "Ended before 2025."),
       ("user 2, basic, from 2025-02-07", "(not returned)", "Started after the day.")],
      ["Two date tests and a NULL case.",
       "The end test is an OR; bracket it.",
       "WHERE start_date <= '2025-01-01' AND (end_date IS NULL OR end_date >= '2025-01-01')."],
      """
SELECT user_id, plan
FROM subscriptions
WHERE start_date <= '2025-01-01'
  AND (end_date IS NULL OR end_date >= '2025-01-01');
""",
      "A period covers a day when it starts on or before it and ends on or after it. A NULL end means open-ended, so "
      "it needs its own test, and the brackets keep the start test applying to both cases.",
      "Writing end_date >= '2025-01-01' without the IS NULL branch, which drops every subscription that is still "
      "running.",
      ["H8", "M7"],
      [("h1", "INSERT INTO subscriptions (user_id, plan, start_date, end_date, amount) VALUES "
              "(901, 'basic', '2025-01-01', NULL, 149.0), (902, 'standard', '2024-06-01', '2025-01-01', 299.0);"),
       ("h2", "INSERT INTO subscriptions (user_id, plan, start_date, end_date, amount) VALUES "
              "(901, 'basic', '2025-01-02', NULL, 149.0), (902, 'standard', '2024-06-01', '2024-12-31', 299.0), "
              "(903, 'premium', '2024-06-01', '2025-01-02', 499.0);"),
       ("h3", "")]),

    P("H7", "More than a week late",
      "From the emi_payments table, return loan_id, due_date, paid_date and days_late (the number of days between "
      "due_date and paid_date, as a whole number) for EMIs that were paid more than 7 days after the due date. "
      "Unpaid EMIs are not part of this list.",
      "banking", ["emi_payments"],
      [("loan 1, due 2024-01-08, paid 2024-01-20", "1 | 2024-01-08 | 2024-01-20 | 12", "12 days late."),
       ("loan 6, due 2024-08-28, paid 2024-09-09", "6 | 2024-08-28 | 2024-09-09 | 12", "Also 12 days."),
       ("loan 2, due 2024-06-14, paid NULL", "(not returned)", "The difference is NULL, so the test fails.")],
      ["julianday() turns a date into a day number.",
       "Subtract the two day numbers and compare with 7.",
       "WHERE julianday(paid_date) - julianday(due_date) > 7, and CAST(... AS INTEGER) AS days_late."],
      """
SELECT loan_id, due_date, paid_date,
       CAST(julianday(paid_date) - julianday(due_date) AS INTEGER) AS days_late
FROM emi_payments
WHERE julianday(paid_date) - julianday(due_date) > 7;
""",
      "Text dates cannot be subtracted directly, but julianday() gives day numbers that can. A NULL paid_date "
      "makes the difference NULL, which fails the > test, so unpaid EMIs drop out on their own.",
      "Subtracting the text dates directly (paid_date - due_date), which only subtracts the year numbers.",
      ["M7", "H8"],
      [("h1", ""),
       ("h2", "INSERT INTO emi_payments (loan_id, due_date, paid_date, amount) VALUES "
              "(901, '2024-02-25', '2024-03-03', 1000.0), (902, '2024-02-25', '2024-03-04', 1000.0);"),
       ("h3", "")],
      mysql="MySQL: DATEDIFF(paid_date, due_date) > 7 instead of the julianday difference."),

    P("H8", "Bills on the last day of a month",
      "From the pharmacy_bills table, return the bill_id, bill_date and amount of bills dated on the last day of "
      "their month (for example 2024-05-31, 2024-06-30 or 2024-02-29 in a leap year).",
      "hospital", ["pharmacy_bills"],
      [("bill 2 on 2024-05-31", "2 | 2024-05-31 | 5790.0", "31 May is the last day of May."),
       ("bill 7 on 2024-06-08", "(not returned)", "Not the end of June."),
       ("a bill on 2024-02-29", "kept", "The next day is 1 March, so it is a month end.")],
      ["Months end on different days, so a fixed day number will not work.",
       "The day after a month end is always the 1st.",
       "WHERE strftime('%d', date(bill_date, '+1 day')) = '01'."],
      """
SELECT bill_id, bill_date, amount
FROM pharmacy_bills
WHERE strftime('%d', date(bill_date, '+1 day')) = '01';
""",
      "date(bill_date, '+1 day') moves to the next day, and strftime('%d', ...) takes its day of month. If that is "
      "'01', the bill was on a month end. This handles 30-day months and leap years without a list.",
      "Testing substr(bill_date, 9, 2) IN ('30', '31'), which misses February and wrongly keeps 30 January.",
      ["H6", "H10"],
      [("h1", ""),
       ("h2", "INSERT INTO pharmacy_bills (bill_id, patient_id, bill_date, amount) VALUES "
              "(901, 1, '2024-02-29', 300.0), (902, 1, '2023-02-28', 200.0), (903, 1, '2024-01-30', 100.0), "
              "(904, 1, '2024-04-30', 50.0);"),
       ("h3", "")],
      mysql="MySQL: WHERE bill_date = LAST_DAY(bill_date)."),

    P("H9", "Fast scorers",
      "From the batting table, return match_id, player_id, runs, balls and strike_rate (runs * 100 / balls, rounded "
      "to 2 decimals) for innings with a strike rate of at least 120. Order by strike_rate from highest to lowest, "
      "then by match_id, then by player_id.",
      "cricket", ["batting"],
      [("match 3, player 5: 4 runs off 3 balls", "3 | 5 | 4 | 3 | 133.33", "4 * 100 / 3 = 133.33, above 120."),
       ("match 1, player 5: 42 off 30", "1 | 5 | 42 | 30 | 140.0", "Strike rate 140."),
       ("match 2, player 12: 36 off 30", "2 | 12 | 36 | 30 | 120.0", "Exactly 120 is 'at least 120'.")],
      ["Filter on a calculated value.",
       "Multiply by 100.0 (not 100) so the division is not whole-number division.",
       "WHERE runs * 100.0 / balls >= 120, then ORDER BY strike_rate DESC, match_id, player_id."],
      """
SELECT match_id, player_id, runs, balls, ROUND(runs * 100.0 / balls, 2) AS strike_rate
FROM batting
WHERE runs * 100.0 / balls >= 120
ORDER BY strike_rate DESC, match_id, player_id;
""",
      "runs * 100.0 forces decimal division. The filter repeats the expression because WHERE runs before SELECT, "
      "so the alias is not reliable there. In SQLite, dividing by 0 balls gives NULL, so such rows fail the test.",
      "Writing runs * 100 / balls with whole numbers: 4 * 100 / 3 becomes 133 and 50 * 100 / 45 becomes 111, "
      "and borderline innings are judged wrongly.",
      ["H7", "M5"],
      [("h1", "INSERT INTO batting (match_id, player_id, runs, balls) VALUES (901, 1, 12, 10), (902, 2, 5, 0);"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL division always gives a decimal, so runs * 100 / balls works there; dividing by 0 gives NULL "
            "too."),

    P("H10", "Weekend tickets not confirmed",
      "From the bookings table, return the pnr, passenger, travel_date and status of bookings whose travel_date "
      "falls on a Saturday or Sunday and whose status is not 'CNF'.",
      "trains", ["bookings"],
      [("Hiren Kalita, 2024-10-27 (a Sunday), RAC", "4210000179 | Hiren Kalita | 2024-10-27 | RAC",
        "Sunday and not confirmed."),
       ("Pallabi Gogoi, 2024-10-31 (a Thursday), WL", "(not returned)", "Not a weekend."),
       ("Barnali Gogoi, 2024-04-19 (a Friday), CNF", "(not returned)", "Friday and confirmed.")],
      ["strftime('%w', date) gives the weekday as text: '0' is Sunday and '6' is Saturday.",
       "Combine it with IN and a status test.",
       "WHERE strftime('%w', travel_date) IN ('0', '6') AND status <> 'CNF'."],
      """
SELECT pnr, passenger, travel_date, status
FROM bookings
WHERE strftime('%w', travel_date) IN ('0', '6') AND status <> 'CNF';
""",
      "strftime('%w', ...) returns '0' to '6' as text, so the IN list must use quoted digits. Filtering on an "
      "expression like this works the same as filtering on a column.",
      "Writing IN (0, 6) with numbers: strftime returns text, so in SQLite '0' = 0 is false and nothing matches.",
      ["H8", "M2"],
      [("h1", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "
              "('9990000001', 41011, 'Tara Bose', 30, 'SL', '2024-11-02', 'WL'), "
              "('9990000002', 41011, 'Ira Bose', 30, 'SL', '2024-11-03', 'CNF'), "
              "('9990000003', 41011, 'Om Bose', 30, 'SL', '2024-11-01', 'RAC');"),
       ("h2", ""), ("h3", "")],
      mysql="MySQL: DAYOFWEEK(travel_date) IN (1, 7) (1 = Sunday, 7 = Saturday)."),
]
