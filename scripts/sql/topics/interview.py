"""Topic 10: Interview mix.

Interview-style questions that mix every earlier topic: joins, GROUP BY / HAVING, subqueries, CTEs, window
functions, dates and CASE. Classic shapes, written in our own words on our own datasets.
"""


def P(code, title, text, dataset, tables, examples, hints, answer, how, mistake, similar, checks, **extra):
    d = {"code": code, "title": title, "text": text, "dataset": dataset, "tables": tables, "examples": examples,
         "hints": hints, "answer": answer.strip() + "\n", "how": how, "commonMistake": mistake, "similar": similar,
         "checks": checks}
    d.update(extra)
    return d


EMP = "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) VALUES "
ORD = "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
TXN = "INSERT INTO transactions (txn_id, sender_id, receiver_id, amount, txn_time, status) VALUES "
SALE = "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
WH = "INSERT INTO watch_history (user_id, title_id, episode_id, watched_on, minutes_watched, device) VALUES "
LD = "INSERT INTO lessons_done (learner_id, lesson_id, done_on) VALUES "
BK = "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "
SHOP_ORD = "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) VALUES "
ITEM = "INSERT INTO order_items (order_id, product_id, qty, price) VALUES "

PROBLEMS = [
    # ------------------------------------------------------------------ EASY
    P("E1", "Runner-up salary",
      "From the employees table, return one column second_salary: the second highest different salary in the "
      "company. If every employee earns the same, return NULL (one row with NULL, not an empty result).",
      "hr", ["employees"],
      [("salaries: 5425000 (top), 3500000, 3100000, ...", "3500000", "3500000 is the largest salary below the top one."),
       ("two people both on the top salary", "the next lower salary", "Ties at the top count as one value, so the "
        "answer is the next different salary."),
       ("everyone on the same salary", "NULL", "No salary is below the maximum, so MAX over no rows gives NULL.")],
      ["First find the highest salary.",
       "Then find the highest salary that is strictly less than it.",
       "SELECT MAX(salary) FROM employees WHERE salary < (SELECT MAX(salary) FROM employees), wrapped as a value."],
      """
SELECT (SELECT MAX(salary) FROM employees
        WHERE salary < (SELECT MAX(salary) FROM employees)) AS second_salary;
""",
      "The inner query gives the top salary. The middle query takes the maximum of everything below it, which is the "
      "second different salary. MAX over an empty set is NULL, and the outer SELECT always returns exactly one row, "
      "so the 'no second salary' case comes out as NULL.",
      "Using ORDER BY salary DESC LIMIT 1 OFFSET 1: when two people share the top salary it returns the top salary "
      "again, and when there is only one salary it returns no row instead of NULL.",
      ["E14", "M1", "H1"],
      [("h1", ""), ("h2", ""), ("h3", "UPDATE employees SET salary = 1500000;")]),

    P("E2", "Patients never seen",
      "Using the patients and appointments tables, return the patient_id and name of every patient who has no "
      "appointment at all.",
      "hospital", ["patients", "appointments"],
      [("patient 4 Chaitra Kamath: no appointment rows", "4 | Chaitra Kamath", "Nothing in appointments points to her."),
       ("patients 7 and 8: no appointment rows", "7 | Rimjhim Gogoi, 8 | Rituraj Kalita", "Same reason."),
       ("patient 3 Melwyn Rodrigues: two cancelled visits and one completed", "(not returned)",
        "Any appointment, even a cancelled one, counts.")],
      ["You want patients for whom a matching row does not exist.",
       "Look for appointments with the same patient_id.",
       "WHERE NOT EXISTS (SELECT 1 FROM appointments a WHERE a.patient_id = p.patient_id)."],
      """
SELECT p.patient_id, p.name
FROM patients p
WHERE NOT EXISTS (SELECT 1 FROM appointments a WHERE a.patient_id = p.patient_id);
""",
      "For each patient the subquery searches appointments for that patient. NOT EXISTS keeps the patients for whom "
      "the search finds nothing. Unlike NOT IN, it is not upset by NULL patient ids in appointments.",
      "Writing WHERE patient_id NOT IN (SELECT patient_id FROM appointments) when that column can hold NULL: the "
      "whole NOT IN becomes unknown and no patient is returned.",
      ["E11", "M4"],
      [("h1", ""), ("h2", "INSERT INTO appointments (appt_id, patient_id, doctor_id, appt_date, status, fee) "
                          "VALUES (9001, NULL, 1, '2025-01-01', 'cancelled', 0);"),
       ("h3", "")]),

    P("E3", "Close to the boss",
      "Using the employees table (each row's manager_id is another employee's emp_id), return name, salary, manager "
      "(the manager's name) and manager_salary for every employee whose salary is at least 65% of their manager's "
      "salary.",
      "hr", ["employees"],
      [("Shwetha Kamath 2200000, manager Anurag Tiwari 3100000", "Shwetha Kamath | 2200000 | Anurag Tiwari | 3100000",
        "2200000 is about 71% of 3100000."),
       ("Bhaskar Baruah 950000, manager Kalpesh Desai 1400000", "Bhaskar Baruah | 950000 | Kalpesh Desai | 1400000",
        "About 68%."),
       ("Jignesh Desai 3500000, manager Soumik Banerjee 5425000", "(not returned)", "About 64.5%, just under 65%.")],
      ["Put the employees table in the query twice: once for the employee, once for the manager.",
       "Join the employee's manager_id to the manager's emp_id.",
       "JOIN employees m ON m.emp_id = e.manager_id WHERE e.salary * 100 >= m.salary * 65."],
      """
SELECT e.name, e.salary, m.name AS manager, m.salary AS manager_salary
FROM employees e
JOIN employees m ON m.emp_id = e.manager_id
WHERE e.salary * 100 >= m.salary * 65;
""",
      "A self join puts each employee next to their manager in one row. The comparison is done with whole numbers "
      "(salary * 100 against manager salary * 65) so there is no rounding. The top boss has no manager and drops out "
      "of the inner join.",
      "Writing e.salary >= m.salary * 0.65 and trusting it at the exact boundary: decimal fractions are not exact, "
      "so it is safer to compare whole numbers. Another slip is joining e.emp_id = m.manager_id, which pairs each "
      "person with their reports instead.",
      ["H7", "M2"],
      [("h1", EMP + "(9000, 'Edge Boss', 1, NULL, 2000000, '2024-01-01', 'Pune'), "
              "(9001, 'Exactly Sixty Five', 1, 9000, 1300000, '2024-02-01', 'Pune'), "
              "(9002, 'Just Below', 1, 9000, 1299999, '2024-02-01', 'Pune');"),
       ("h2", ""), ("h3", "")],
      equivalent={"L3 join: JOIN -> LEFT JOIN": "An employee with no matching manager gets m.salary = NULL, and the "
                  "WHERE test against NULL is never true, so the extra LEFT JOIN rows are always filtered out."}),

    P("E4", "Repeat offers from one company",
      "From the offers table, return roll_no, company_id and offers (the number of rows) for every student and "
      "company pair that appears more than once.",
      "placements", ["offers"],
      [("21EC001 has three offer rows from company 1", "21EC001 | 1 | 3", "Same student and same company three times."),
       ("21EC001 has one offer from company 3", "(not returned)", "Only one row for that pair."),
       ("22ME002 has offers from companies 4 and 2", "(not returned)", "Two different companies, one row each.")],
      ["A duplicate means the same pair of values shows up in several rows.",
       "Group by both columns that define the pair.",
       "GROUP BY roll_no, company_id HAVING COUNT(*) > 1."],
      """
SELECT roll_no, company_id, COUNT(*) AS offers
FROM offers
GROUP BY roll_no, company_id
HAVING COUNT(*) > 1;
""",
      "Grouping by the two columns puts all rows of one pair together. HAVING keeps only groups with more than one "
      "row, which are exactly the repeated pairs.",
      "Putting COUNT(*) > 1 in WHERE: WHERE runs before grouping, so aggregates are not allowed there.",
      ["M3", "E15"],
      [("h1", ""), ("h2", "INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) "
                          "SELECT roll_no, company_id, ctc_lpa, '2025-06-30' FROM offers LIMIT 1;"),
       ("h3", "")]),

    P("E5", "Delivered revenue by month",
      "From the orders table, return month (the order_time as 'YYYY-MM') and revenue (the total amount of "
      "'delivered' orders in that month), ordered by month. Months with no delivered order are not listed.",
      "food", ["orders"],
      [("delivered in 2025-01: orders 8 (1609) and 9 (499)", "2025-01 | 2108", "Order 7 that month was cancelled."),
       ("delivered in 2024-09: orders 5 (349) and 6 (349)", "2024-09 | 698", "Two equal amounts both count."),
       ("2024-08: one cancelled and two pending orders", "(no row)", "Nothing delivered that month.")],
      ["Turn each timestamp into a month label first.",
       "strftime('%Y-%m', order_time) gives 'YYYY-MM'.",
       "WHERE status = 'delivered' GROUP BY month ORDER BY month."],
      """
SELECT strftime('%Y-%m', order_time) AS month, SUM(amount) AS revenue
FROM orders
WHERE status = 'delivered'
GROUP BY month
ORDER BY month;
""",
      "strftime cuts each timestamp down to its year and month, the WHERE keeps delivered orders, and the GROUP BY "
      "adds up amounts per month. The 'YYYY-MM' text sorts in date order.",
      "Grouping by strftime('%m', order_time) alone: January 2024 and January 2025 fall into the same group.",
      ["E19", "M9", "H4"],
      [("h1", ""), ("h2", ORD + "(9001, 1, 1, 1, '2024-12-31 23:59:59', 100, 'delivered'), "
                          "(9002, 1, 1, 1, '2025-01-01 00:00:00', 200, 'delivered');"),
       ("h3", "")],
      ordered=True,
      mysql="Use DATE_FORMAT(order_time, '%Y-%m') instead of strftime."),

    P("E6", "Bill size ranking",
      "From the pharmacy_bills table, return bill_id, patient_id, amount and size_rank, where size_rank is 1 for the "
      "largest amount, equal amounts share a rank, and the next different amount gets the next number (no gaps).",
      "hospital", ["pharmacy_bills"],
      [("bill 2: 5790, the largest", "2 | 4 | 5790 | 1", "Top amount gets rank 1."),
       ("bills 3 and 6: both 420", "3 | 6 | 420 | 6, 6 | 6 | 420 | 6", "A tie shares one rank."),
       ("bill 4: 250, the smallest", "4 | 2 | 250 | 7", "Rank 7 follows rank 6 with no gap.")],
      ["You need a ranking that keeps every row.",
       "Ties share a rank and the next rank has no gap: that is DENSE_RANK.",
       "DENSE_RANK() OVER (ORDER BY amount DESC)."],
      """
SELECT bill_id, patient_id, amount,
       DENSE_RANK() OVER (ORDER BY amount DESC) AS size_rank
FROM pharmacy_bills;
""",
      "DENSE_RANK numbers the different amounts from the largest down. Bills with the same amount get the same "
      "number, and the following amount takes the next number, so the ranks have no gaps.",
      "Using RANK: after two bills tied at rank 6, RANK jumps to 8. ROW_NUMBER is wrong too, as it splits the tie.",
      ["M1", "M6"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E7", "EMI payment label",
      "From the emi_payments table, return loan_id, due_date and label, where label is 'unpaid' when paid_date is "
      "NULL, 'late' when paid_date is after due_date, and 'on time' otherwise.",
      "banking", ["emi_payments"],
      [("loan 1, due 2024-01-08, paid 2024-01-20", "1 | 2024-01-08 | late", "Paid 12 days after the due date."),
       ("loan 1, due 2024-02-08, paid 2024-02-08", "1 | 2024-02-08 | on time", "Paying on the due date is on time."),
       ("loan 2, due 2024-06-14, paid_date NULL", "2 | 2024-06-14 | unpaid", "No payment yet.")],
      ["Three labels means a CASE with several WHEN branches.",
       "Check for NULL first, because comparing NULL with a date is never true.",
       "CASE WHEN paid_date IS NULL THEN 'unpaid' WHEN paid_date > due_date THEN 'late' ELSE 'on time' END."],
      """
SELECT loan_id, due_date,
       CASE WHEN paid_date IS NULL THEN 'unpaid'
            WHEN paid_date > due_date THEN 'late'
            ELSE 'on time'
       END AS label
FROM emi_payments;
""",
      "CASE tries the branches in order. The NULL check comes first; then a payment after the due date is late; "
      "everything left was paid on or before the due date. ISO date text compares correctly as text.",
      "Putting the 'late' test first and letting ELSE give 'on time': NULL > due_date is not true, so unpaid EMIs "
      "fall through to ELSE and are labelled 'on time'.",
      ["M19", "E8"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E8", "Nights in hospital",
      "From the admissions table, return admission_id, patient_id and nights (discharge_date minus admit_date in "
      "whole days) for every admission that has a discharge_date.",
      "hospital", ["admissions"],
      [("admission 1: 2025-05-12 to 2025-05-21", "1 | 3 | 9", "Nine nights."),
       ("admission 2: 2025-05-28 to 2025-06-05", "2 | 2 | 8", "The stay crosses a month end; julianday handles it."),
       ("admission 5: discharge_date NULL", "(not returned)", "The patient is still admitted.")],
      ["Date text cannot be subtracted directly; turn it into day numbers.",
       "julianday() gives a day number for a date.",
       "CAST(julianday(discharge_date) - julianday(admit_date) AS INTEGER), WHERE discharge_date IS NOT NULL."],
      """
SELECT admission_id, patient_id,
       CAST(julianday(discharge_date) - julianday(admit_date) AS INTEGER) AS nights
FROM admissions
WHERE discharge_date IS NOT NULL;
""",
      "julianday turns each date into a day count, so the difference is the number of nights, even across month and "
      "year ends. CAST makes it a whole number. Open admissions are filtered out.",
      "Subtracting the date strings directly: SQLite converts '2025-05-21' to the number 2025, so every stay comes "
      "out as 0.",
      ["M17", "E13"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="Use DATEDIFF(discharge_date, admit_date) instead of julianday."),

    P("E9", "Wins for every team",
      "Using the teams and matches tables, return each team's name and wins (the number of matches whose winner is "
      "that team). Teams that never won must appear with 0.",
      "cricket", ["teams", "matches"],
      [("Hooghly Tigers (team 4) won matches 1, 5 and 6", "Hooghly Tigers | 3", "Three matches list winner = 4."),
       ("Konkan Waves never won", "Konkan Waves | 0", "The LEFT JOIN keeps the team with a count of 0."),
       ("match 4 has winner NULL", "(counted for nobody)", "A match with no result matches no team.")],
      ["Start from teams so every team is kept.",
       "LEFT JOIN matches on winner = team_id.",
       "COUNT(m.match_id) counts only real matches, giving 0 for teams with none."],
      """
SELECT t.name, COUNT(m.match_id) AS wins
FROM teams t
LEFT JOIN matches m ON m.winner = t.team_id
GROUP BY t.team_id, t.name;
""",
      "The LEFT JOIN keeps every team, adding a row of NULLs when a team won nothing. COUNT of a matches column "
      "skips those NULLs, so such teams get 0.",
      "Using COUNT(*): the single NULL row of a team with no wins is counted, so it shows 1 instead of 0.",
      ["M18", "M4"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E10", "First day of study",
      "Using the learners and lessons_done tables, return each learner's name and first_lesson (the earliest done_on "
      "date). Learners who finished nothing are not listed.",
      "elearning", ["learners", "lessons_done"],
      [("Anirban Ghosh finished lessons on 2024-04-05, 04-06, 05-07, 06-07", "Anirban Ghosh | 2024-04-05",
        "The earliest of his dates."),
       ("Harjeet Grewal finished lessons on 2024-05-31, 07-01, 07-03", "Harjeet Grewal | 2024-05-31", "Earliest date."),
       ("Prasanta Behera has no lessons_done rows", "(not returned)", "The inner join drops him.")],
      ["One row per learner means GROUP BY the learner.",
       "MIN of a date column gives the earliest date.",
       "JOIN lessons_done, GROUP BY l.learner_id, l.name, MIN(d.done_on)."],
      """
SELECT l.name, MIN(d.done_on) AS first_lesson
FROM learners l
JOIN lessons_done d ON d.learner_id = l.learner_id
GROUP BY l.learner_id, l.name;
""",
      "The join pairs each learner with their finished lessons and MIN picks the earliest date per learner. Grouping "
      "by learner_id as well keeps two learners with the same name apart.",
      "Grouping only by name: two different learners who share a name are merged into one row.",
      ["E17", "H2"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E11", "Signed up, never watched",
      "Using the users and watch_history tables, return the user_id and name of every user with no row in "
      "watch_history.",
      "streaming", ["users", "watch_history"],
      [("user 6 Nagesh Shetty: no viewing rows", "6 | Nagesh Shetty", "He has a premium subscription but never watched."),
       ("user 3 Bhaskar Baruah: two viewing rows", "(not returned)", "He watched something."),
       ("user 5 Praveen Bhat: a viewing row with device NULL", "(not returned)", "A NULL device is still a viewing.")],
      ["Keep every user, then look for the ones with nothing on the right side.",
       "A LEFT JOIN gives NULLs where no viewing matched.",
       "LEFT JOIN watch_history w ON w.user_id = u.user_id WHERE w.user_id IS NULL."],
      """
SELECT u.user_id, u.name
FROM users u
LEFT JOIN watch_history w ON w.user_id = u.user_id
WHERE w.user_id IS NULL;
""",
      "The LEFT JOIN keeps every user. Users with viewing rows get them attached; the rest get one row of NULLs, and "
      "the WHERE keeps only those.",
      "Testing a column that can be NULL anyway, like w.device IS NULL: users who watched with an unknown device "
      "are wrongly returned.",
      ["E2", "M4"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E12", "Repeat shoppers",
      "Using the customers and orders tables, return the name and orders (number of orders) of every customer who "
      "placed at least 3 orders.",
      "shop", ["customers", "orders"],
      [("Prasanta Behera: orders 5001, 5003, 5008", "Prasanta Behera | 3", "Exactly 3 is enough."),
       ("Krupa Mehta: orders 5002, 5006, 5007", "Krupa Mehta | 3", "Three orders."),
       ("Debolina Mukherjee: order 5005 only", "(not returned)", "One order.")],
      ["Count orders per customer.",
       "Filter on the count after grouping.",
       "GROUP BY c.customer_id, c.name HAVING COUNT(*) >= 3."],
      """
SELECT c.name, COUNT(*) AS orders
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
HAVING COUNT(*) >= 3;
""",
      "The join gives one row per order with the customer's name; grouping by customer counts them and HAVING keeps "
      "customers with three or more.",
      "Writing HAVING COUNT(*) > 3: customers with exactly three orders are left out.",
      ["E4", "M12"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L3 join: JOIN -> LEFT JOIN": "A customer with no orders becomes one row with COUNT(*) = 1, which "
                  "never passes HAVING COUNT(*) >= 3, so the result cannot change."}),

    P("E13", "Days between matches",
      "From the matches table, return match_id, match_date and days_since_last (days since the previous match in "
      "date order; NULL for the first match), ordered by match_date, then match_id.",
      "cricket", ["matches"],
      [("match 1 on 2024-04-30 is the first", "1 | 2024-04-30 | NULL", "No earlier match."),
       ("match 2 on 2024-05-16 after match 1", "2 | 2024-05-16 | 16", "16 days later."),
       ("match 3 on 2025-03-27 after match 2", "3 | 2025-03-27 | 315", "A long off-season gap.")],
      ["You need the previous row's date next to each row.",
       "LAG(match_date) looks one row back in the order you give it.",
       "julianday(match_date) - julianday(LAG(match_date) OVER (ORDER BY match_date, match_id))."],
      """
SELECT match_id, match_date,
       julianday(match_date) - julianday(LAG(match_date) OVER (ORDER BY match_date, match_id)) AS days_since_last
FROM matches
ORDER BY match_date, match_id;
""",
      "LAG fetches the previous match's date in date order. julianday turns both into day numbers so they can be "
      "subtracted. The first match has no previous row, so LAG gives NULL and the difference is NULL too.",
      "Ordering the window by match_id only: if ids are not in date order, the 'previous' match is not the one "
      "just before in time.",
      ["M9", "M14"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="Use DATEDIFF(match_date, LAG(match_date) OVER (...)) instead of julianday."),

    P("E14", "Third best package",
      "From the offers table, return one column third_ctc: the third highest different ctc_lpa value (ignore NULLs). "
      "If there are fewer than three different values, return NULL.",
      "placements", ["offers"],
      [("different packages: 27.2, 15.1, 12.2, 12.0, 4.6, 3.7", "12.2", "Third value from the top."),
       ("12.0 appears four times", "(counted once)", "DISTINCT makes repeated values count once."),
       ("only two different packages", "NULL", "There is no third value.")],
      ["Repeated values must count once.",
       "Sort the distinct values from high to low and skip two.",
       "SELECT (SELECT DISTINCT ctc_lpa FROM offers WHERE ctc_lpa IS NOT NULL ORDER BY ctc_lpa DESC LIMIT 1 OFFSET 2)."],
      """
SELECT (SELECT DISTINCT ctc_lpa
        FROM offers
        WHERE ctc_lpa IS NOT NULL
        ORDER BY ctc_lpa DESC
        LIMIT 1 OFFSET 2) AS third_ctc;
""",
      "DISTINCT collapses repeated packages, ORDER BY DESC puts the largest first and OFFSET 2 skips the top two. "
      "Wrapping it as a scalar subquery turns 'no row' into NULL, so the result always has one row.",
      "Leaving out DISTINCT: with 12.0 repeated, the third row may be a repeat of a value already passed, giving "
      "the wrong package.",
      ["E1", "H1"],
      [("h1", "INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) VALUES ('X1', 1, 99.5, '2025-01-01'), "
              "('X2', 1, 99.5, '2025-01-02');"),
       ("h2", ""), ("h3", "DELETE FROM offers WHERE ctc_lpa < (SELECT MAX(ctc_lpa) FROM offers);")],
      equivalent={"L5 limit: LIMIT 1 -> LIMIT 2": "The query is a scalar subquery, which only ever uses its first "
                  "row, so LIMIT 2 returns the same value."}),

    P("E15", "Shared first names",
      "From the employees table, return first_name (the part of name before the first space) and people (how many "
      "employees have it) for every first name used by more than one employee.",
      "hr", ["employees"],
      [("Jignesh Desai and Jignesh Trivedi", "Jignesh | 2", "Two employees share the first name."),
       ("Kalpesh Desai", "(not returned)", "The surname Desai repeats, but the first name does not."),
       ("Soumik Banerjee", "(not returned)", "A first name used once.")],
      ["Cut the first name out of the full name.",
       "instr(name, ' ') finds the space; substr takes the text before it.",
       "GROUP BY substr(name, 1, instr(name, ' ') - 1) HAVING COUNT(*) > 1."],
      """
SELECT substr(name, 1, instr(name, ' ') - 1) AS first_name, COUNT(*) AS people
FROM employees
GROUP BY first_name
HAVING COUNT(*) > 1;
""",
      "instr gives the position of the first space, so substr up to one character before it is the first name. "
      "Grouping by that value and keeping groups with more than one row finds the shared names.",
      "Using instr(name, ' ') as the length: it includes the space, so 'Jignesh ' is grouped, which looks right but "
      "breaks matches against other tables.",
      ["E4", "M3"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="Use SUBSTRING_INDEX(name, ' ', 1) for the first name."),

    P("E16", "Card or cash share",
      "From the sales table, return payment_mode, bills (the number of different bill_no values paid that way) and "
      "pct (that number as a percentage of all different bills, rounded to 2 decimals).",
      "kirana", ["sales"],
      [("bills 1001, 1004, 1005 paid by card (9 lines in all)", "card | 3 | 60.0", "3 of the 5 bills."),
       ("bills 1002, 1003 paid in cash", "cash | 2 | 40.0", "2 of the 5 bills."),
       ("bill 1001 has three lines", "(counts once)", "A bill is counted once, not per line.")],
      ["One bill has several lines, so count distinct bill numbers.",
       "The total for the percentage comes from a subquery over the whole table.",
       "ROUND(100.0 * COUNT(DISTINCT bill_no) / (SELECT COUNT(DISTINCT bill_no) FROM sales), 2)."],
      """
SELECT payment_mode,
       COUNT(DISTINCT bill_no) AS bills,
       ROUND(100.0 * COUNT(DISTINCT bill_no) / (SELECT COUNT(DISTINCT bill_no) FROM sales), 2) AS pct
FROM sales
GROUP BY payment_mode;
""",
      "COUNT(DISTINCT bill_no) counts bills, not lines, in each group. The scalar subquery gives the total number of "
      "bills once, and multiplying by 100.0 keeps decimals.",
      "Using COUNT(*): it counts bill lines, so a bill with three items counts three times.",
      ["M13", "E18"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E17", "Last time each user watched",
      "Using the users and watch_history tables, return each user's name and last_watched (the latest watched_on "
      "date). Users with no viewing are not listed.",
      "streaming", ["users", "watch_history"],
      [("Jignesh Mehta watched on 2024-05-26 and 2025-04-24", "Jignesh Mehta | 2025-04-24", "The later date."),
       ("Navneet Grewal watched four times, last on 2025-05-21", "Navneet Grewal | 2025-05-21", "The latest of four."),
       ("Nagesh Shetty never watched", "(not returned)", "The inner join drops him.")],
      ["One row per user.",
       "MAX of an ISO date gives the latest one.",
       "JOIN watch_history, GROUP BY u.user_id, u.name, MAX(w.watched_on)."],
      """
SELECT u.name, MAX(w.watched_on) AS last_watched
FROM users u
JOIN watch_history w ON w.user_id = u.user_id
GROUP BY u.user_id, u.name;
""",
      "Each user is joined to their viewing rows and MAX picks the most recent date in each group. ISO dates sort "
      "correctly as text, so MAX works on them.",
      "Selecting other columns of the viewing row (like device) next to MAX without grouping on them: SQLite returns "
      "a value from some row, not necessarily the latest one.",
      ["E10", "M12"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E18", "Status counts side by side",
      "From the bookings table, return train_no and three columns cnf, rac and wl: the number of that train's "
      "bookings with status 'CNF', 'RAC' and 'WL'. One row per train that has bookings.",
      "trains", ["bookings"],
      [("train 41011: four CNF and one WL", "41011 | 4 | 0 | 1", "Each status gets its own column."),
       ("train 41027: two CNF and two RAC", "41027 | 2 | 2 | 0", "No WL, so 0."),
       ("train 41059: one CNF", "41059 | 1 | 0 | 0", "One booking.")],
      ["Turning rows into columns is done with a CASE inside an aggregate.",
       "Each column adds 1 for its status and 0 otherwise.",
       "SUM(CASE WHEN status = 'CNF' THEN 1 ELSE 0 END) AS cnf, and the same for RAC and WL; GROUP BY train_no."],
      """
SELECT train_no,
       SUM(CASE WHEN status = 'CNF' THEN 1 ELSE 0 END) AS cnf,
       SUM(CASE WHEN status = 'RAC' THEN 1 ELSE 0 END) AS rac,
       SUM(CASE WHEN status = 'WL' THEN 1 ELSE 0 END) AS wl
FROM bookings
GROUP BY train_no;
""",
      "Each CASE turns a booking into 1 or 0 for one status, and SUM adds them up per train. This is the usual way to "
      "pivot a few known values into columns.",
      "Leaving out ELSE 0 and using COUNT(CASE ... THEN 1 ELSE 0 END): COUNT counts the zeros too, so every column "
      "shows the total number of bookings.",
      ["E16", "M19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E19", "Busiest order month",
      "From the orders table, return month (order_time as 'YYYY-MM') and orders (the number of orders) for the single "
      "month with the most orders. If months tie, pick the earliest month.",
      "food", ["orders"],
      [("2024-08: orders 2, 3 and 4", "2024-08 | 3", "Three orders, more than any other month."),
       ("2025-01: orders 7, 8 and 9", "(not returned)", "Also three, but 2024-08 is earlier."),
       ("2025-03: order 10 only", "(not returned)", "One order.")],
      ["Count orders per month first.",
       "Sort by the count from high to low, with the month as the tie-breaker, and keep one row.",
       "GROUP BY month ORDER BY orders DESC, month LIMIT 1."],
      """
SELECT strftime('%Y-%m', order_time) AS month, COUNT(*) AS orders
FROM orders
GROUP BY month
ORDER BY orders DESC, month
LIMIT 1;
""",
      "Grouping by the month label counts orders per month. Sorting by the count from high to low and then by month "
      "puts the earliest of the busiest months first, and LIMIT 1 keeps it.",
      "Sorting only by orders DESC: when two months tie, which one comes first is not defined.",
      ["E5", "M20"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="Use DATE_FORMAT(order_time, '%Y-%m') instead of strftime."),

    P("E20", "Swap the two teams",
      "In the matches table, swap the values of team1 and team2 for every match played at 'Sandstone Oval'. Other "
      "matches stay as they are.",
      "cricket", ["matches"],
      [("match 1 at Sandstone Oval: team1 2, team2 4", "1 | 4 | 2", "The two values change places."),
       ("match 3 at Sandstone Oval: team1 2, team2 3", "3 | 3 | 2", "Swapped as well."),
       ("match 2 at Riverbank Stadium: team1 4, team2 2", "2 | 4 | 2", "Another venue, so unchanged.")],
      ["One UPDATE can set two columns at once.",
       "In SQLite every right-hand side reads the row as it was before the update.",
       "UPDATE matches SET team1 = team2, team2 = team1 WHERE venue = 'Sandstone Oval'."],
      """
UPDATE matches
SET team1 = team2, team2 = team1
WHERE venue = 'Sandstone Oval';
""",
      "In standard SQL (and SQLite) all expressions in SET are worked out from the old row, so team1 gets the old "
      "team2 and team2 gets the old team1. No temporary column is needed.",
      "Splitting it into two UPDATE statements (first team1 = team2, then team2 = team1): after the first one both "
      "columns hold the same value, so the second one changes nothing.",
      ["M2", "M15"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      after="SELECT match_id, team1, team2 FROM matches ORDER BY match_id;",
      mysql="MySQL runs SET assignments left to right, so team2 = team1 would read the new team1; use a temporary "
            "value or a self join there."),

    # ------------------------------------------------------------------ MEDIUM
    P("M1", "Second salary in each department",
      "Using the employees and departments tables, return department (the department name) and salary for the "
      "second highest different salary in each department. Departments with only one different salary are not "
      "listed. Each department and salary once.",
      "hr", ["employees", "departments"],
      [("Engineering salaries: 3500000, 2200000, 2200000, 1400000, ...", "Engineering | 2200000",
        "Two people share the second salary, but it is listed once."),
       ("Sales salaries: 3100000, 2200000, 1400000, 862500", "Sales | 2200000", "Second different value."),
       ("Finance has one employee", "(not returned)", "There is no second salary.")],
      ["Rank salaries inside each department, with ties sharing a rank.",
       "DENSE_RANK with PARTITION BY dept_id; then keep rank 2.",
       "DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) in a CTE, WHERE rnk = 2, SELECT DISTINCT."],
      """
WITH r AS (
  SELECT dept_id, salary,
         DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
  FROM employees
  WHERE dept_id IS NOT NULL
)
SELECT DISTINCT d.name AS department, r.salary
FROM r
JOIN departments d ON d.dept_id = r.dept_id
WHERE r.rnk = 2;
""",
      "DENSE_RANK restarts at 1 in every department and gives tied salaries the same rank, so rank 2 is always the "
      "second different salary. DISTINCT removes the repeat when several people share it.",
      "Using ROW_NUMBER: when two people share the top salary, row 2 is the top salary again.",
      ["E1", "H1", "E6"],
      [("h1", ""), ("h2", EMP + "(9001, 'Lost Dept A', 77, NULL, 900000, '2024-01-01', 'Pune'), "
                          "(9002, 'Lost Dept B', 77, NULL, 800000, '2024-01-01', 'Pune');"),
       ("h3", "")]),

    P("M2", "Raise for the below-average",
      "In the employees table, add 100000 to the salary of every employee whose salary is below the average salary "
      "of their own department (dept_id). Employees with no dept_id are not changed.",
      "hr", ["employees"],
      [("Engineering (dept 1) averages about 1941667; Kalpesh Desai earns 1400000", "107 | 1500000",
        "Below his department's average, so he gets the raise."),
       ("Jignesh Trivedi earns 2200000 in Engineering", "106 | 2200000", "Above the average, unchanged."),
       ("Soumik Banerjee has no dept_id", "101 | 5425000", "Not changed.")],
      ["The average depends on each row's department, so the subquery must refer to the row being updated.",
       "Inside the subquery, compare its dept_id with employees.dept_id of the outer row.",
       "WHERE salary < (SELECT AVG(e2.salary) FROM employees e2 WHERE e2.dept_id = employees.dept_id)."],
      """
UPDATE employees
SET salary = salary + 100000
WHERE dept_id IS NOT NULL
  AND salary < (SELECT AVG(e2.salary) FROM employees e2 WHERE e2.dept_id = employees.dept_id);
""",
      "The correlated subquery works out the department average for each row. SQLite decides which rows match before "
      "changing any of them, so the averages are the ones from before the raise.",
      "Comparing with the company-wide average (a subquery with no WHERE): people in a low-paid department all get "
      "the raise, and below-average people in a high-paid one may not.",
      ["E20", "H7"],
      [("h1", EMP + "(9001, 'Even One', 99, NULL, 1000000, '2024-01-01', 'Pune'), "
              "(9002, 'Even Two', 99, NULL, 1000000, '2024-01-01', 'Pune');"),
       ("h2", ""), ("h3", "")],
      after="SELECT emp_id, salary FROM employees ORDER BY emp_id;"),

    P("M3", "Keep only the latest offer",
      "Some students have several offer rows from the same company. Delete from the offers table every row for which "
      "the same roll_no and company_id has another row with a later offer_date, so only the latest offer per "
      "student and company is kept.",
      "placements", ["offers"],
      [("21EC001 from company 1: 2024-08-13, 2024-12-04, 2025-04-28", "21EC001 | 1 | 12.0 | 2025-04-28",
        "The two older rows are deleted."),
       ("21EC001 from company 3: one row on 2024-11-06", "21EC001 | 3 | 3.7 | 2024-11-06", "Nothing later, kept."),
       ("22CS001 from company 3, ctc NULL", "22CS001 | 3 | NULL | 2025-03-01", "Only row for that pair, kept.")],
      ["A row should go when a newer row for the same pair exists.",
       "Use a correlated EXISTS that looks for that newer row.",
       "DELETE FROM offers WHERE EXISTS (SELECT 1 FROM offers o2 WHERE same pair AND o2.offer_date > offers.offer_date)."],
      """
DELETE FROM offers
WHERE EXISTS (SELECT 1 FROM offers o2
              WHERE o2.roll_no = offers.roll_no
                AND o2.company_id = offers.company_id
                AND o2.offer_date > offers.offer_date);
""",
      "For each row the subquery asks whether the same student has a newer offer from the same company. If so the "
      "row is older and is deleted. The latest row has nothing newer and survives.",
      "Using >= instead of >: every row finds itself, so all offers are deleted.",
      ["E4", "H6"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      after="SELECT roll_no, company_id, ctc_lpa, offer_date FROM offers ORDER BY roll_no, company_id, offer_date;"),

    P("M4", "Nothing delivered yet",
      "Using the customers and orders tables, return the customer_id and name of every customer who has no "
      "'delivered' order. Customers with no orders at all count too.",
      "food", ["customers", "orders"],
      [("customer 5 Sangeetha Selvam: no orders", "5 | Sangeetha Selvam", "No orders means no delivered order."),
       ("customer 6 Srinivas Goud: no orders", "6 | Srinivas Goud", "Same."),
       ("customer 1 Navdeep Gill: orders 9 and 10 delivered", "(not returned)", "He has delivered orders.")],
      ["Look for customers where a delivered order does not exist.",
       "The status filter belongs inside the subquery.",
       "WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id AND o.status = 'delivered')."],
      """
SELECT c.customer_id, c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o
                  WHERE o.customer_id = c.customer_id AND o.status = 'delivered');
""",
      "The subquery searches only delivered orders for each customer. NOT EXISTS keeps customers for whom it finds "
      "none, which covers customers with only cancelled or pending orders and those with no orders.",
      "Writing a LEFT JOIN and then WHERE o.status <> 'delivered': this returns customers who have any other order "
      "(even if they also have delivered ones) and drops customers with no orders, because NULL <> 'delivered' is "
      "not true.",
      ["E2", "E11"],
      [("h1", ORD + "(9001, 2, 1, NULL, '2025-01-01 10:00:00', 100, 'cancelled');"), ("h2", ""), ("h3", "")]),

    P("M5", "Back-to-back study days",
      "Using the lessons_done and learners tables, return the name of every learner who finished lessons on two "
      "consecutive calendar days at least once. Each name once.",
      "elearning", ["lessons_done", "learners"],
      [("Anirban Ghosh: 2024-04-05 and 2024-04-06", "Anirban Ghosh", "Two days in a row."),
       ("Khushboo Jha: 2024-06-23 and 2024-06-24", "Khushboo Jha", "Two days in a row."),
       ("Harjeet Grewal: 2024-05-31, 2024-07-01, 2024-07-03", "(not returned)", "There is always a gap of a day or more.")],
      ["Pair each lesson row with another row of the same learner.",
       "The second row's date must be the first row's date plus one day.",
       "JOIN lessons_done b ON b.learner_id = a.learner_id AND b.done_on = date(a.done_on, '+1 day'), SELECT DISTINCT."],
      """
SELECT DISTINCT l.name
FROM lessons_done a
JOIN lessons_done b ON b.learner_id = a.learner_id AND b.done_on = date(a.done_on, '+1 day')
JOIN learners l ON l.learner_id = a.learner_id;
""",
      "The self join matches a day with the next calendar day for the same learner; date(..., '+1 day') handles "
      "month and year ends and 29 February. DISTINCT keeps each learner once even with many such pairs.",
      "Comparing lesson_id + 1 instead of dates: consecutive lessons are not the same as consecutive days.",
      ["H2", "M14"],
      [("h1", LD + "(999, 1, '2024-03-01'), (999, 2, '2024-03-02');"), ("h2", ""), ("h3", "")],
      mysql="Use DATE_ADD(a.done_on, INTERVAL 1 DAY) instead of date(..., '+1 day')."),

    P("M6", "Top two sellers per category",
      "Using the products and sales tables, return category, name and units (total qty sold) for the top 2 products "
      "by units in each category. Ties share a place (use RANK, so a tie for second keeps both). Skip products with "
      "no category and products never sold.",
      "kirana", ["products", "sales"],
      [("Dairy: Toned Milk 10 units, Curd 7 units", "Dairy | Toned Milk 500ml | 10, Dairy | Curd 400g | 7",
        "The only two sold dairy products."),
       ("Grains: Basmati Rice 7, Sona Masoori Rice 1", "both returned", "Two products in the category."),
       ("Masala Chips: category NULL", "(not returned)", "No category.")],
      ["First add up units per product.",
       "Then rank products within their category by that total.",
       "RANK() OVER (PARTITION BY p.category ORDER BY SUM(s.qty) DESC) in a CTE; keep rnk <= 2."],
      """
WITH t AS (
  SELECT p.category, p.name, SUM(s.qty) AS units,
         RANK() OVER (PARTITION BY p.category ORDER BY SUM(s.qty) DESC) AS rnk
  FROM products p
  JOIN sales s ON s.product_id = p.product_id
  WHERE p.category IS NOT NULL
  GROUP BY p.product_id, p.category, p.name
)
SELECT category, name, units
FROM t
WHERE rnk <= 2;
""",
      "GROUP BY gives one row per product with its units; the window function then runs on those grouped rows and "
      "ranks them inside each category. Filtering on the rank needs the CTE, because WHERE cannot see window results.",
      "Putting WHERE rnk <= 2 in the same SELECT that computes rnk: window results are not available in WHERE.",
      ["M18", "M11", "E6"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M7", "Middle order amount",
      "From the orders table, return median_amount: the median of amount, rounded to 2 decimals. With an even number "
      "of orders it is the average of the two middle amounts. Ignore NULL amounts.",
      "food", ["orders"],
      [("12 amounts sorted: 310, 349, 349, 349, 480, 499, 645, 840, ...", "572.0", "The 6th and 7th are 499 and 645; "
        "their average is 572."),
       ("an odd count like 7 amounts", "the 4th amount", "Both middle positions are the same row."),
       ("a NULL amount", "(ignored)", "It is not part of the sorted list.")],
      ["Number the amounts in order and count them.",
       "The middle positions are (n + 1) / 2 and (n + 2) / 2 with whole-number division.",
       "ROW_NUMBER() OVER (ORDER BY amount) and COUNT(*) OVER (); then AVG of the rows at those positions."],
      """
WITH s AS (
  SELECT amount,
         ROW_NUMBER() OVER (ORDER BY amount) AS rn,
         COUNT(*) OVER () AS n
  FROM orders
  WHERE amount IS NOT NULL
)
SELECT ROUND(AVG(amount), 2) AS median_amount
FROM s
WHERE rn IN ((n + 1) / 2, (n + 2) / 2);
""",
      "Each amount gets its position and the total count. For an odd n both formulas point at the same middle row; "
      "for an even n they point at the two middle rows, and AVG of those is the median. SQLite has no MEDIAN function.",
      "Using AVG(amount): the mean is pulled by large orders and is not the median.",
      ["M8", "E16"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L3 order: ORDER BY amount -> ORDER BY amount DESC": "The two middle positions are symmetric: "
                  "numbering from the top picks the same middle amounts as numbering from the bottom, so the median "
                  "is the same."}),

    P("M8", "Running sales total",
      "Using the sales and products tables, return sale_date, revenue (the sum of qty * price that day) and "
      "running_revenue (the total of revenue from the first day up to that day), ordered by sale_date.",
      "kirana", ["sales", "products"],
      [("2025-03-01: chips 1 x 20, milk 3 x 28, curd 3 x 50", "2025-03-01 | 254 | 254", "First day: running equals revenue."),
       ("2025-03-02: revenue 308", "2025-03-02 | 308 | 562", "254 + 308."),
       ("2025-03-03: revenue 4750", "2025-03-03 | 4750 | 5312", "562 + 4750.")],
      ["Work out each day's revenue first.",
       "Then add a running SUM over the days in date order.",
       "A CTE with GROUP BY sale_date, then SUM(revenue) OVER (ORDER BY sale_date)."],
      """
WITH d AS (
  SELECT s.sale_date, SUM(s.qty * p.price) AS revenue
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.sale_date
)
SELECT sale_date, revenue,
       SUM(revenue) OVER (ORDER BY sale_date) AS running_revenue
FROM d
ORDER BY sale_date;
""",
      "The CTE gives one row per day with that day's revenue. A SUM window with ORDER BY adds up all rows from the "
      "first day to the current one, which is the running total.",
      "Running the window over the bill lines instead of daily totals: lines from the same day all get the full "
      "day total at once, and there are several rows per day.",
      ["M9", "H4", "M7"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True),

    P("M9", "Month-on-month change",
      "From the transactions table, using only 'success' rows, return month (txn_time as 'YYYY-MM'), total (sum of "
      "amount that month) and change (total minus the previous listed month's total; NULL for the first month), "
      "ordered by month.",
      "upi", ["transactions"],
      [("2024-03: 4958; 2024-04: 500", "2024-03 | 4958 | NULL, 2024-04 | 500 | -4458", "The first month has no previous."),
       ("2024-05: 14761", "2024-05 | 14761 | 14261", "14761 - 500."),
       ("2024-07: only a failed payment", "(no row)", "Failed rows are ignored, so July is not listed.")],
      ["Get one row per month first.",
       "LAG(total) brings the previous month's total onto the current row.",
       "A CTE with GROUP BY month, then total - LAG(total) OVER (ORDER BY month)."],
      """
WITH m AS (
  SELECT strftime('%Y-%m', txn_time) AS month, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY month
)
SELECT month, total,
       total - LAG(total) OVER (ORDER BY month) AS change
FROM m
ORDER BY month;
""",
      "The CTE makes one row per month with successful money moved. LAG looks one row back in month order, so the "
      "difference is the change from the previous listed month.",
      "Applying LAG to the raw transactions instead of monthly totals: it compares single payments, not months.",
      ["M8", "H4", "E5"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="Use DATE_FORMAT(txn_time, '%Y-%m') instead of strftime."),

    P("M10", "Paid but never paid back",
      "From the transactions table, using only 'success' rows, return sender_id and receiver_id for every pair where "
      "the sender paid the receiver but the receiver never paid the sender back. Each pair once.",
      "upi", ["transactions"],
      [("user 3 paid user 1 twice; user 1 never paid user 3", "3 | 1", "One-way, listed once."),
       ("user 4 paid user 5 and user 5 paid user 4", "(not returned)", "Money went both ways."),
       ("user 2 paid user 4 but the payment failed", "(not returned)", "Failed payments do not count.")],
      ["Take each successful payment and look for one in the opposite direction.",
       "Opposite direction means sender and receiver swapped.",
       "NOT EXISTS (SELECT 1 FROM transactions r WHERE r.sender_id = t.receiver_id AND r.receiver_id = t.sender_id "
       "AND r.status = 'success'), with SELECT DISTINCT."],
      """
SELECT DISTINCT t.sender_id, t.receiver_id
FROM transactions t
WHERE t.status = 'success'
  AND NOT EXISTS (SELECT 1 FROM transactions r
                  WHERE r.sender_id = t.receiver_id
                    AND r.receiver_id = t.sender_id
                    AND r.status = 'success');
""",
      "For each successful payment the subquery looks for a successful payment back. If none exists the pair is "
      "one-way. DISTINCT removes repeats when the same person paid the same receiver several times.",
      "Forgetting the status filter inside the subquery: a failed payment back makes a one-way pair look mutual.",
      ["H9", "M4"],
      [("h1", ""), ("h2", TXN + "(9001, 1, 3, 50, '2025-01-01 10:00:00', 'failed');"), ("h3", "")]),

    P("M11", "Favourite device",
      "From the watch_history table, return user_id, device and views for each user's most used device (the most "
      "viewing rows). If devices tie, return all of them. Ignore rows with no device.",
      "streaming", ["watch_history"],
      [("user 4: tv twice, mobile once, tablet once, laptop once", "4 | tv | 2", "tv wins."),
       ("user 1: mobile once, laptop once", "1 | mobile | 1, 1 | laptop | 1", "A tie, so both."),
       ("user 5: laptop once, device NULL once", "5 | laptop | 1", "The NULL row is ignored.")],
      ["Count views per user and device.",
       "Rank devices inside each user by the count, keeping ties.",
       "RANK() OVER (PARTITION BY user_id ORDER BY COUNT(*) DESC) in a CTE, then WHERE rnk = 1."],
      """
WITH c AS (
  SELECT user_id, device, COUNT(*) AS views,
         RANK() OVER (PARTITION BY user_id ORDER BY COUNT(*) DESC) AS rnk
  FROM watch_history
  WHERE device IS NOT NULL
  GROUP BY user_id, device
)
SELECT user_id, device, views
FROM c
WHERE rnk = 1;
""",
      "Grouping gives one row per user and device. RANK then orders each user's devices by count; every device tied "
      "for the top gets rank 1 and is kept.",
      "Using ROW_NUMBER: when two devices tie, one of them is dropped at random.",
      ["M6", "M20"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M12", "Second order of each customer",
      "From the orders table, return customer_id, order_id and order_date of each customer's second order (by "
      "order_date, then order_id). Customers with fewer than two orders are not listed.",
      "shop", ["orders"],
      [("customer 1: orders on 2024-02-03, 2024-05-04, 2024-11-25", "1 | 5003 | 2024-05-04", "The second by date."),
       ("customer 4: 5002 on 2024-04-21, then 5006 and 5007", "4 | 5006 | 2024-10-02", "5006 comes second."),
       ("customer 3: one order", "(not returned)", "There is no second order.")],
      ["Number each customer's orders in date order.",
       "ROW_NUMBER restarts for each customer with PARTITION BY.",
       "ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) in a CTE; keep rn = 2."],
      """
WITH r AS (
  SELECT customer_id, order_id, order_date,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS rn
  FROM orders
)
SELECT customer_id, order_id, order_date
FROM r
WHERE rn = 2;
""",
      "ROW_NUMBER gives 1, 2, 3, ... to each customer's orders in date order, with order_id breaking same-day ties. "
      "Keeping rn = 2 returns exactly one order per customer who has at least two.",
      "Using RANK: two orders on the same first day both get 1, and the order really placed second is never 2.",
      ["M16", "E12"],
      [("h1", ""), ("h2", SHOP_ORD + "(9001, 3, '2024-10-02', 'UPI', NULL);"), ("h3", "")]),

    P("M13", "Lesson funnel",
      "From the lessons_done table, for lessons 1 to 4 return lesson_id, learners (number of different learners "
      "who finished it) and pct_of_lesson1 (learners as a percentage of the learners who finished lesson 1, rounded "
      "to 2 decimals), ordered by lesson_id.",
      "elearning", ["lessons_done"],
      [("lesson 1 finished by learners 1, 2, 3, 4, 5", "1 | 5 | 100.0", "The base of the funnel."),
       ("lesson 3 finished by learners 1, 2, 3", "3 | 3 | 60.0", "3 of 5."),
       ("lesson 4 finished by learners 1 and 2", "4 | 2 | 40.0", "2 of 5.")],
      ["Count different learners per lesson.",
       "The lesson 1 count is the base; get it with a scalar subquery.",
       "COUNT(DISTINCT learner_id) per lesson_id, divided by (SELECT COUNT(DISTINCT learner_id) ... WHERE lesson_id = 1)."],
      """
SELECT lesson_id,
       COUNT(DISTINCT learner_id) AS learners,
       ROUND(100.0 * COUNT(DISTINCT learner_id) /
             (SELECT COUNT(DISTINCT learner_id) FROM lessons_done WHERE lesson_id = 1), 2) AS pct_of_lesson1
FROM lessons_done
WHERE lesson_id BETWEEN 1 AND 4
GROUP BY lesson_id
ORDER BY lesson_id;
""",
      "Each funnel step is a lesson; counting different learners per lesson shows how many got that far. Dividing by "
      "the lesson 1 count turns it into the share that stayed.",
      "Using COUNT(*): a learner who finished a lesson twice is counted twice.",
      ["E16", "H5", "H3"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True),

    P("M14", "Ordered again within a week",
      "Using the orders and customers tables, return the name of every customer who placed an order at most 7 days "
      "(by calendar date) after their previous order. Any status counts. Each name once.",
      "food", ["orders", "customers"],
      [("Navdeep Gill: orders on 2025-01-21 and 2025-01-27", "Navdeep Gill", "6 days apart."),
       ("Sweta Jha: orders on 2024-06-22, 2024-08-16, 2024-09-28", "(not returned)", "The gaps are much longer."),
       ("Chaitra Rai: 2024-09-12, 2025-01-25, 2025-05-29", "(not returned)", "Months apart.")],
      ["Put each order next to the same customer's previous order.",
       "LAG(order_time) with PARTITION BY customer_id does that.",
       "julianday(date(order_time)) - julianday(date(prev_time)) <= 7, then SELECT DISTINCT names."],
      """
WITH r AS (
  SELECT customer_id, order_time,
         LAG(order_time) OVER (PARTITION BY customer_id ORDER BY order_time, order_id) AS prev_time
  FROM orders
)
SELECT DISTINCT c.name
FROM r
JOIN customers c ON c.customer_id = r.customer_id
WHERE julianday(date(r.order_time)) - julianday(date(r.prev_time)) <= 7;
""",
      "LAG gives each order the time of the same customer's previous order. date() drops the clock time so the gap is "
      "in calendar days. A first order has prev_time NULL, the difference is NULL and the row is dropped.",
      "Comparing full timestamps: an order 7 days and 2 hours later gives 7.08 and is wrongly left out.",
      ["M5", "E13", "H3"],
      [("h1", "INSERT INTO customers (customer_id, name, city, joined_on) VALUES (9001, 'Weekly Diner', 'Pune', "
              "'2024-01-01');" + ORD + "(9001, 9001, 1, 1, '2025-03-01 22:00:00', 100, 'pending'), "
              "(9002, 9001, 1, 1, '2025-03-08 08:00:00', 100, 'pending');"),
       ("h2", ORD + "(9001, 9999, 1, 1, '2025-03-01 10:00:00', 100, 'pending'), "
              "(9002, 9999, 1, 1, '2025-03-03 10:00:00', 100, 'pending');"), ("h3", "")]),

    P("M15", "Open a starter account",
      "Every customer without an account should get one. Insert into the accounts table one row for each customer "
      "with no account: account_no 'SB' followed by the customer_id padded to 8 digits (customer 4 gets "
      "'SB00000004'), type 'savings', branch 'Online', balance 0 and opened_on '2025-07-01'.",
      "banking", ["customers", "accounts"],
      [("customer 4 Praveen Gowda has no account", "SB00000004 | 4 | savings | Online | 0 | 2025-07-01", "A new row is added."),
       ("customer 6 Subrat Pradhan has no account", "SB00000006 | 6 | savings | Online | 0 | 2025-07-01", "Also added."),
       ("customer 5 already has SB62426592", "(no new row)", "Customers with an account are skipped.")],
      ["INSERT can take its rows from a SELECT.",
       "Select the customers for whom no account exists.",
       "INSERT INTO accounts (...) SELECT 'SB' || printf('%08d', c.customer_id), ... WHERE NOT EXISTS (...)."],
      """
INSERT INTO accounts (account_no, customer_id, type, branch, balance, opened_on)
SELECT 'SB' || printf('%08d', c.customer_id), c.customer_id, 'savings', 'Online', 0, '2025-07-01'
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM accounts a WHERE a.customer_id = c.customer_id);
""",
      "INSERT ... SELECT adds one row per selected customer. NOT EXISTS picks the customers with no account, and "
      "printf('%08d', ...) pads the id with zeros to build the account number.",
      "Using a LEFT JOIN from customers to accounts without the IS NULL test: every customer gets a new account, and "
      "customers with several accounts get several.",
      ["E20", "M2"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      after="SELECT account_no, customer_id, type, branch, balance, opened_on FROM accounts "
            "ORDER BY customer_id, account_no;",
      mysql="Use CONCAT('SB', LPAD(c.customer_id, 8, '0')) instead of || and printf."),

    P("M16", "Coupon on the first order",
      "Using the orders and customers tables, return name and coupon_code for every customer whose first order (by "
      "order_date, then order_id) used a coupon (coupon_code is not NULL).",
      "shop", ["orders", "customers"],
      [("Debolina Mukherjee's only order 5005 used NEWUSER", "Debolina Mukherjee | NEWUSER", "First order, with a coupon."),
       ("Prasanta Behera: first order 5001 had no coupon; 5008 used FLAT100", "(not returned)",
        "Only the first order matters."),
       ("Krupa Mehta: first order 5002 had no coupon", "(not returned)", "A later coupon does not count.")],
      ["Find each customer's first order.",
       "ROW_NUMBER per customer in date order marks it with 1.",
       "In a CTE, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id); keep rn = 1 AND "
       "coupon_code IS NOT NULL."],
      """
WITH f AS (
  SELECT customer_id, coupon_code,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS rn
  FROM orders
)
SELECT c.name, f.coupon_code
FROM f
JOIN customers c ON c.customer_id = f.customer_id
WHERE f.rn = 1 AND f.coupon_code IS NOT NULL;
""",
      "ROW_NUMBER picks out exactly one first order per customer. The coupon test is applied after that, so a "
      "customer is returned only when that first order had a coupon.",
      "Filtering coupon_code IS NOT NULL inside the CTE before numbering: it finds the first order with a coupon, "
      "not the first order.",
      ["M12", "H5"],
      [("h1", SHOP_ORD + "(9001, 1, '2020-01-01', 'UPI', 'WELCOME');"),
       ("h2", SHOP_ORD + "(9002, 9999, '2024-01-01', 'UPI', 'GHOST');"), ("h3", "")]),

    P("M17", "Patients who often skip",
      "Using the appointments and patients tables, return name, appointments (their number of appointments) and "
      "no_shows (how many have status 'no-show') for every patient whose no-shows are at least half of their "
      "appointments.",
      "hospital", ["appointments", "patients"],
      [("Sai Kondapalli: 4 appointments, 2 of them no-show", "Sai Kondapalli | 4 | 2", "Exactly half is enough."),
       ("Lavanya Reddy: 2 appointments, no no-shows", "(not returned)", "No no-shows."),
       ("Shashank Choudhary: 2 completed appointments", "(not returned)", "He always came.")],
      ["Count all appointments and only the no-shows in the same GROUP BY.",
       "SUM(CASE WHEN status = 'no-show' THEN 1 ELSE 0 END) counts one status.",
       "HAVING 2 * SUM(CASE ...) >= COUNT(*) avoids decimals."],
      """
SELECT p.name, COUNT(*) AS appointments,
       SUM(CASE WHEN a.status = 'no-show' THEN 1 ELSE 0 END) AS no_shows
FROM appointments a
JOIN patients p ON p.patient_id = a.patient_id
GROUP BY p.patient_id, p.name
HAVING 2 * SUM(CASE WHEN a.status = 'no-show' THEN 1 ELSE 0 END) >= COUNT(*);
""",
      "Per patient, COUNT(*) counts all appointments and the CASE sum counts no-shows. Doubling the no-shows and "
      "comparing with the total checks 'at least half' without dividing integers.",
      "Writing no_shows / appointments >= 0.5: in SQLite integer division gives 0 for 2 / 4, so nobody is returned.",
      ["E18", "M19"],
      [("h1", "INSERT INTO appointments (appt_id, patient_id, doctor_id, appt_date, status, fee) VALUES "
              "(9001, 1, 1, '2025-01-01', 'no-show', 300), (9002, 1, 1, '2025-01-02', 'completed', 300), "
              "(9003, 1, 1, '2025-01-03', 'completed', 300);"),
       ("h2", ""), ("h3", "")]),

    P("M18", "Leading run-getter per team",
      "Using the players, batting and teams tables, return team (team name), player (player name) and runs (the "
      "player's total runs) for the top run-scorer of each team. If players tie, return all of them. Teams whose "
      "players never batted are not listed.",
      "cricket", ["players", "batting", "teams"],
      [("Hooghly Tigers: Amrendra Jha 50 + 36 + 5 = 91, Janhavi Kulkarni 33", "Hooghly Tigers | Amrendra Jha | 91",
        "Highest total in the team."),
       ("Thar Falcons: Kundan Choudhary 46, Gurleen Gill 14, Smruti Sahoo 12", "Thar Falcons | Kundan Choudhary | 46",
        "Top of his team."),
       ("Doaba Riders: no players", "(not returned)", "Nobody to rank.")],
      ["Total each player's runs first.",
       "Rank players by that total inside their team.",
       "RANK() OVER (PARTITION BY pl.team_id ORDER BY SUM(b.runs) DESC) in a CTE; keep rnk = 1."],
      """
WITH p AS (
  SELECT pl.team_id, pl.name, SUM(b.runs) AS runs,
         RANK() OVER (PARTITION BY pl.team_id ORDER BY SUM(b.runs) DESC) AS rnk
  FROM players pl
  JOIN batting b ON b.player_id = pl.player_id
  GROUP BY pl.player_id, pl.team_id, pl.name
)
SELECT t.name AS team, p.name AS player, p.runs
FROM p
JOIN teams t ON t.team_id = p.team_id
WHERE p.rnk = 1;
""",
      "GROUP BY totals runs per player; RANK orders the players of each team by that total, and rank 1 (with ties) is "
      "the leader. The final join swaps the team id for its name.",
      "Taking MAX(runs) per team from the batting rows: that is the best single innings, not the best total.",
      ["M6", "M11", "E9"],
      [("h1", "INSERT INTO players (player_id, name, team_id, role) VALUES (9001, 'Stray Batter', 99, 'batter'); "
              "INSERT INTO batting (match_id, player_id, runs, balls) VALUES (1, 9001, 70, 40);"),
       ("h2", "INSERT INTO teams (team_id, name, home_city) VALUES (98, 'Bench Warmers', 'Nagpur'); "
              "INSERT INTO players (player_id, name, team_id, role) VALUES (9002, 'Never Batted', 98, 'bowler');"),
       ("h3", "")]),

    P("M19", "On-time EMI rate",
      "From the emi_payments table, return loan_id, emis (number of EMI rows) and on_time_pct (the percentage of "
      "EMIs paid on or before due_date, rounded to 2 decimals). Unpaid EMIs count as not on time.",
      "banking", ["emi_payments"],
      [("loan 1: paid early, paid late, paid on the day", "1 | 3 | 66.67", "2 of 3 on time."),
       ("loan 2: one on time, two unpaid", "2 | 3 | 33.33", "NULL paid_date is not on time."),
       ("loan 4: both on time", "4 | 2 | 100.0", "All paid by the due date.")],
      ["Count on-time EMIs with a CASE inside SUM.",
       "An unpaid EMI has paid_date NULL and must not count as on time.",
       "ROUND(100.0 * SUM(CASE WHEN paid_date IS NOT NULL AND paid_date <= due_date THEN 1 ELSE 0 END) / COUNT(*), 2)."],
      """
SELECT loan_id, COUNT(*) AS emis,
       ROUND(100.0 * SUM(CASE WHEN paid_date IS NOT NULL AND paid_date <= due_date THEN 1 ELSE 0 END)
             / COUNT(*), 2) AS on_time_pct
FROM emi_payments
GROUP BY loan_id;
""",
      "The CASE gives 1 for each EMI paid by its due date and 0 otherwise, so the SUM is the on-time count. Dividing by "
      "all EMIs of the loan, with 100.0 to keep decimals, gives the rate.",
      "Dividing by COUNT(paid_date): unpaid EMIs drop out of the total and the rate looks better than it is.",
      ["E7", "M17"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M20", "Busiest day of each train",
      "From the bookings table, return train_no, travel_date and bookings (the number of bookings) for the travel "
      "date with the most bookings on each train. If dates tie, return all of them.",
      "trains", ["bookings"],
      [("train 41011: three bookings on 2024-10-31", "41011 | 2024-10-31 | 3", "More than any other date."),
       ("train 41027: two on 2024-10-31, one each on other dates", "41027 | 2024-10-31 | 2", "The busiest date."),
       ("train 41043: four dates with one booking each", "four rows for 41043", "All tie, so all are returned.")],
      ["Count bookings per train and date.",
       "Rank the dates inside each train by that count, keeping ties.",
       "RANK() OVER (PARTITION BY train_no ORDER BY COUNT(*) DESC); keep rnk = 1."],
      """
WITH c AS (
  SELECT train_no, travel_date, COUNT(*) AS bookings,
         RANK() OVER (PARTITION BY train_no ORDER BY COUNT(*) DESC) AS rnk
  FROM bookings
  GROUP BY train_no, travel_date
)
SELECT train_no, travel_date, bookings
FROM c
WHERE rnk = 1;
""",
      "Grouping by train and date counts bookings. RANK inside each train puts the busiest date first and keeps every "
      "date tied with it.",
      "Using MAX(COUNT(*)): aggregates cannot be nested, so the count has to be done first (in a CTE) and ranked or "
      "compared afterwards.",
      ["M11", "E19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    # ------------------------------------------------------------------ HARD
    P("H1", "Third salary or nothing",
      "Using the departments and employees tables, return every department's name as department and third_salary: "
      "the third highest different salary in that department, or NULL when the department has fewer than three "
      "different salaries (or no employees). Order by department, then dept_id.",
      "hr", ["departments", "employees"],
      [("Engineering: 3500000, 2200000 (x2), 1400000 (x2), 950000", "Engineering | 1400000",
        "Ties count once, so 1400000 is third."),
       ("Finance: one employee", "Finance | NULL", "No third salary."),
       ("Legal: no employees", "Legal | NULL", "Every department is still listed.")],
      ["Rank salaries inside each department with ties sharing a rank.",
       "Start from departments so that none is lost, and fetch rank 3 for each.",
       "DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) in a CTE; a scalar subquery per department for "
       "rnk = 3."],
      """
WITH r AS (
  SELECT dept_id, salary,
         DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rnk
  FROM employees
)
SELECT d.name AS department,
       (SELECT DISTINCT r.salary FROM r WHERE r.dept_id = d.dept_id AND r.rnk = 3) AS third_salary
FROM departments d
ORDER BY d.name, d.dept_id;
""",
      "DENSE_RANK finds the third different salary inside each department. Driving the query from departments and "
      "fetching that value with a scalar subquery keeps every department; when there is no rank 3 the subquery gives "
      "NULL.",
      "Joining departments to the ranked rows and filtering WHERE rnk = 3: departments without a third salary vanish "
      "instead of showing NULL.",
      ["E1", "M1", "E14"],
      [("h1", ""), ("h2", ""), ("h3", "INSERT INTO departments (dept_id, name) VALUES (98, 'Audit'), (99, 'Audit');")],
      ordered=True,
      equivalent={"L7 distinct: DISTINCT -> ": "It is a scalar subquery: only its first row is used, and every row "
                  "it can return holds the same salary, so DISTINCT does not change the value."}),

    P("H2", "Longest study streak",
      "Using the lessons_done and learners tables, return each learner's name and longest_streak: the largest number "
      "of consecutive calendar days on which they finished at least one lesson. Several lessons on one day count as "
      "one day. Learners with no lessons are not listed.",
      "elearning", ["lessons_done", "learners"],
      [("Anirban Ghosh: 2024-04-05, 04-06, then 05-07, 06-07", "Anirban Ghosh | 2", "04-05 and 04-06 form a 2-day run."),
       ("Khushboo Jha: 04-22, 05-23, 06-23, 06-24", "Khushboo Jha | 2", "06-23 and 06-24."),
       ("Reshma Varghese: 05-20, 06-20", "Reshma Varghese | 1", "No two days in a row.")],
      ["First reduce the data to one row per learner and day.",
       "Inside a run of consecutive days, the day number minus the row number stays the same.",
       "julianday(done_on) - ROW_NUMBER() OVER (PARTITION BY learner_id ORDER BY done_on) as a group key; count per "
       "group, then take MAX per learner."],
      """
WITH days AS (
  SELECT DISTINCT learner_id, done_on FROM lessons_done
), g AS (
  SELECT learner_id, done_on,
         julianday(done_on) - ROW_NUMBER() OVER (PARTITION BY learner_id ORDER BY done_on) AS grp
  FROM days
), s AS (
  SELECT learner_id, COUNT(*) AS streak
  FROM g
  GROUP BY learner_id, grp
)
SELECT l.name, MAX(s.streak) AS longest_streak
FROM s
JOIN learners l ON l.learner_id = s.learner_id
GROUP BY l.learner_id, l.name;
""",
      "This is the gaps-and-islands trick. On consecutive days both the day number and the row number go up by 1, so "
      "their difference stays fixed and labels the run; a gap changes it. Counting rows per label gives each run's "
      "length and MAX picks the longest. DISTINCT first stops two lessons on one day from breaking the pattern.",
      "Skipping the DISTINCT step: two lessons on the same day get different row numbers, the difference shifts, and "
      "one streak is split in two.",
      ["M5", "M14"],
      [("h1", LD + "(1, 9, '2024-02-28'), (1, 10, '2024-02-29'), (1, 11, '2024-02-29'), (1, 12, '2024-03-01'), "
              "(1, 13, '2024-03-02');"),
       ("h2", ""), ("h3", "")]),

    P("H3", "Next-month retention",
      "Using the learners and lessons_done tables, group learners by signup month (cohort, as 'YYYY-MM'). Return "
      "cohort, signups (learners in it), retained (how many finished at least one lesson in the calendar month right "
      "after their signup month) and retained_pct (retained as a percentage of signups, rounded to 2 decimals), "
      "ordered by cohort. Skip learners with no signup_date.",
      "elearning", ["learners", "lessons_done"],
      [("cohort 2024-04: learners 1, 2, 4, 5, all with a lesson in 2024-05", "2024-04 | 4 | 4 | 100.0",
        "Everyone came back the next month."),
       ("cohort 2024-05: Harjeet Grewal, lessons on 05-31 and in July", "2024-05 | 1 | 0 | 0.0",
        "Nothing in June, so not retained."),
       ("signup on 2024-01-31", "next month is 2024-02", "Go to the start of the month first, then add a month.")],
      ["Work out each learner's cohort and the month after it.",
       "date(signup_date, 'start of month', '+1 month') is safe; adding a month to 31 January directly lands in March.",
       "A CTE with cohort and next_month; then COUNT(*) and SUM(CASE WHEN EXISTS (lesson in next_month) THEN 1 ELSE 0 "
       "END) per cohort."],
      """
WITH c AS (
  SELECT learner_id,
         strftime('%Y-%m', signup_date) AS cohort,
         strftime('%Y-%m', signup_date, 'start of month', '+1 month') AS next_month
  FROM learners
  WHERE signup_date IS NOT NULL
), k AS (
  SELECT c.cohort,
         CASE WHEN EXISTS (SELECT 1 FROM lessons_done d
                           WHERE d.learner_id = c.learner_id
                             AND strftime('%Y-%m', d.done_on) = c.next_month) THEN 1 ELSE 0 END AS kept
  FROM c
)
SELECT cohort, COUNT(*) AS signups, SUM(kept) AS retained,
       ROUND(100.0 * SUM(kept) / COUNT(*), 2) AS retained_pct
FROM k
GROUP BY cohort
ORDER BY cohort;
""",
      "The first CTE gives each learner a cohort and the label of the following month. The second marks each learner "
      "1 if any lesson falls in that month. Grouping by cohort then counts signups, adds up the marks and turns them "
      "into a rate.",
      "Using date(signup_date, '+1 month') without 'start of month': a signup on 31 January becomes 2 March, so "
      "February activity is checked against March.",
      ["M13", "M14", "H8"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="Use DATE_FORMAT(DATE_ADD(signup_date - INTERVAL DAY(signup_date) - 1 DAY, INTERVAL 1 MONTH), '%Y-%m') "
            "for the next month."),

    P("H4", "Monthly revenue growth",
      "Using the orders and order_items tables, return month (order_date as 'YYYY-MM'), revenue (sum of qty * price "
      "that month) and growth_pct (percentage change from the previous listed month, rounded to 2 decimals; NULL for "
      "the first month and when the previous revenue is 0), ordered by month.",
      "shop", ["orders", "order_items"],
      [("2024-02: 4195, the first month", "2024-02 | 4195 | NULL", "Nothing to compare with."),
       ("2024-04: 1169 after 4195", "2024-04 | 1169 | -72.13", "(1169 - 4195) / 4195 x 100."),
       ("2024-05: 3196 after 1169", "2024-05 | 3196 | 173.4", "Revenue more than doubled.")],
      ["Build monthly revenue first, then compare each month with the one before.",
       "LAG(revenue) gives the previous month; NULLIF(prev, 0) avoids dividing by zero.",
       "ROUND(100.0 * (revenue - prev) / NULLIF(prev, 0), 2) in a second CTE step."],
      """
WITH m AS (
  SELECT strftime('%Y-%m', o.order_date) AS month, SUM(i.qty * i.price) AS revenue
  FROM orders o
  JOIN order_items i ON i.order_id = o.order_id
  GROUP BY month
), g AS (
  SELECT month, revenue, LAG(revenue) OVER (ORDER BY month) AS prev
  FROM m
)
SELECT month, revenue,
       ROUND(100.0 * (revenue - prev) / NULLIF(prev, 0), 2) AS growth_pct
FROM g
ORDER BY month;
""",
      "The first CTE adds up order lines per month. The second puts the previous month's revenue on each row with LAG. "
      "The final step turns the difference into a percentage; NULLIF turns a zero base into NULL so there is no "
      "division by zero, and the first month has no previous value at all.",
      "Counting orders (or summing any order-level value) after joining to order_items: each order is repeated once "
      "per line, so it is counted several times.",
      ["M9", "M8", "E5"],
      [("h1", SHOP_ORD + "(9001, 1, '2026-03-10', 'UPI', NULL);"), ("h2", ""), ("h3", SHOP_ORD + "(9001, 1, '2026-01-15', 'UPI', NULL), (9002, 1, '2026-02-15', 'UPI', NULL); "
                          + ITEM + "(9001, 1, 1, 0), (9002, 1, 1, 500);")],
      ordered=True,
      mysql="Use DATE_FORMAT(o.order_date, '%Y-%m') instead of strftime."),

    P("H5", "Viewer funnel by plan",
      "Using the users, watch_history and ratings tables, return one row per plan (from users.plan) with: users "
      "(number of users), watched (users with at least one viewing row), two_plus_titles (users who watched at least "
      "two different titles) and rated_watched (users who rated at least one title they also watched). Order by plan.",
      "streaming", ["users", "watch_history", "ratings"],
      [("basic: users 1 and 2; user 1 watched title 5 only, user 2 watched titles 3, 2, 1 and rated title 2",
        "basic | 2 | 2 | 1 | 1", "Both watched, one watched two or more titles, one rated something watched."),
       ("premium: users 3, 4, 6; user 6 never watched", "premium | 3 | 2 | 2 | 1",
        "User 4 rated title 1 and watched it; user 3's ratings are for titles he did not watch."),
       ("standard: user 5 rated titles 3 and 1 but watched 2 and 4", "standard | 1 | 1 | 1 | 0",
        "His ratings do not match what he watched.")],
      ["Make one small result per step: titles watched per user, and users who rated something they watched.",
       "LEFT JOIN those to users so nobody is lost, then count per plan.",
       "COUNT(w.user_id) for watched, SUM(CASE WHEN w.titles >= 2 THEN 1 ELSE 0 END), COUNT(r.user_id) for raters."],
      """
WITH w AS (
  SELECT user_id, COUNT(DISTINCT title_id) AS titles
  FROM watch_history
  GROUP BY user_id
), r AS (
  SELECT DISTINCT r.user_id
  FROM ratings r
  JOIN watch_history h ON h.user_id = r.user_id AND h.title_id = r.title_id
)
SELECT u.plan, COUNT(*) AS users,
       COUNT(w.user_id) AS watched,
       SUM(CASE WHEN w.titles >= 2 THEN 1 ELSE 0 END) AS two_plus_titles,
       COUNT(r.user_id) AS rated_watched
FROM users u
LEFT JOIN w ON w.user_id = u.user_id
LEFT JOIN r ON r.user_id = u.user_id
GROUP BY u.plan
ORDER BY u.plan;
""",
      "Each CTE has at most one row per user, so LEFT JOINing both to users keeps one row per user and does not "
      "multiply anything. Counting a CTE column counts only users who reached that step.",
      "Joining watch_history and ratings straight onto users and counting: each user is repeated once per viewing "
      "and rating, so every step is overcounted.",
      ["M13", "E11", "H3"],
      [("h1", ""), ("h2", ""), ("h3", "INSERT INTO users (user_id, name, city, plan, signup_date) VALUES "
                                      "(9001, 'Zed Watcher', 'Pune', 'aaa', '2025-01-01');" + WH +
                                      "(9001, 1, NULL, '2025-02-01', 10, 'tv'), (9001, 1, NULL, '2025-02-02', 10, 'tv');")],
      ordered=True),

    P("H6", "Remove repeat bookings",
      "Some passengers were booked twice on the same train and date, sometimes with different letter case or extra "
      "spaces in the name. Delete from the bookings table every booking for which another booking has the same "
      "train_no, the same travel_date and the same passenger name (ignoring case and leading or trailing spaces) with "
      "a smaller pnr. The booking with the smallest pnr stays.",
      "trains", ["bookings"],
      [("no repeated passenger on the same train and date in the sample", "all 14 bookings stay",
        "Nothing to delete here; the hidden data has repeats."),
       ("'Sohini Bose' and 'sohini bose ' on 41027, 2024-02-01", "only the smaller pnr stays",
        "lower(trim(...)) makes the names equal."),
       ("same name on another date", "both stay", "A different date is a different trip.")],
      ["A booking is a repeat when an earlier pnr exists for the same trip and person.",
       "Clean the names with lower(trim(passenger)) on both sides.",
       "DELETE FROM bookings WHERE EXISTS (SELECT 1 FROM bookings b WHERE same train, date and cleaned name AND "
       "b.pnr < bookings.pnr)."],
      """
DELETE FROM bookings
WHERE EXISTS (SELECT 1 FROM bookings b
              WHERE b.train_no = bookings.train_no
                AND b.travel_date = bookings.travel_date
                AND lower(trim(b.passenger)) = lower(trim(bookings.passenger))
                AND b.pnr < bookings.pnr);
""",
      "For each booking the subquery looks for the same trip and the same cleaned name with a smaller pnr. If one "
      "exists this booking is a later copy and is deleted. The smallest pnr of each group has no smaller copy and "
      "stays.",
      "Comparing raw names: 'Sohini Bose' and 'sohini bose ' look different, so the copy survives.",
      ["M3", "E4"],
      [("h1", BK + "('9000000001', 41011, 'Repeat Rider', 30, 'SL', '2025-01-01', 'CNF'), "
              "('9000000002', 41011, ' REPEAT rider', 30, 'SL', '2025-01-01', 'WL'), "
              "('9000000003', 41011, 'Repeat Rider', 30, 'SL', '2025-01-02', 'CNF');"),
       ("h2", ""), ("h3", "")],
      after="SELECT pnr, passenger, train_no, travel_date FROM bookings ORDER BY pnr;"),

    P("H7", "Best paid among teammates",
      "Using the employees table, for every manager with at least two direct reports, return name, salary and manager "
      "(the manager's name) of the report who earns strictly more than every other report of that manager. If the "
      "top salary is shared, return nobody for that manager.",
      "hr", ["employees"],
      [("Soumik Banerjee's reports: Jignesh Desai 3500000, Anurag Tiwari 3100000",
        "Jignesh Desai | 3500000 | Soumik Banerjee", "Clearly the highest of the two."),
       ("Jignesh Desai's reports: Ketaki Jadhav and Jignesh Trivedi, both 2200000", "(nobody)",
        "The top salary is shared."),
       ("Kalpesh Desai has one report", "(nobody)", "A manager needs at least two reports.")],
      ["Look at reports grouped by their manager_id.",
       "Rank by salary inside each manager's team, and also count the team and how many share each salary.",
       "RANK() OVER (PARTITION BY manager_id ORDER BY salary DESC), COUNT(*) OVER (PARTITION BY manager_id, salary), "
       "COUNT(*) OVER (PARTITION BY manager_id); keep rnk = 1, same_pay = 1, team >= 2."],
      """
WITH r AS (
  SELECT emp_id, name, manager_id, salary,
         RANK() OVER (PARTITION BY manager_id ORDER BY salary DESC) AS rnk,
         COUNT(*) OVER (PARTITION BY manager_id, salary) AS same_pay,
         COUNT(*) OVER (PARTITION BY manager_id) AS team
  FROM employees
  WHERE manager_id IS NOT NULL
)
SELECT r.name, r.salary, m.name AS manager
FROM r
JOIN employees m ON m.emp_id = r.manager_id
WHERE r.rnk = 1 AND r.same_pay = 1 AND r.team >= 2;
""",
      "Three window functions over the same team answer three questions at once: is this the top salary, is anyone "
      "else on it, and does the team have at least two people. The self join then adds the manager's name.",
      "Keeping only rnk = 1: when two reports share the top salary, both are returned even though neither earns more "
      "than every other.",
      ["E3", "M1", "M2"],
      [("h1", EMP + "(9000, 'Solo Lead', 1, NULL, 3000000, '2024-01-01', 'Pune'), "
              "(9001, 'Only Report', 1, 9000, 1000000, '2024-01-01', 'Pune');"),
       ("h2", EMP + "(9001, 'Lost Report A', 1, 8888, 900000, '2024-01-01', 'Pune'), "
              "(9002, 'Lost Report B', 1, 8888, 800000, '2024-01-01', 'Pune');"),
       ("h3", "")]),

    P("H8", "Lapsed subscribers",
      "Using the subscriptions and users tables, find users whose most recent subscription (latest start_date) ended "
      "before 2025-06-30, meaning they did not renew. Return name, plan and end_date of that last subscription, and "
      "days_lapsed (whole days from end_date to 2025-06-30). Users whose latest subscription has no end_date are still "
      "active.",
      "streaming", ["subscriptions", "users"],
      [("Nagesh Shetty: one premium subscription ending 2024-10-15", "Nagesh Shetty | premium | 2024-10-15 | 258",
        "258 days from 2024-10-15 to 2025-06-30."),
       ("Jignesh Mehta: basic ended 2024-03-22, then premium with no end", "(not returned)",
        "His latest subscription is still running."),
       ("Navneet Grewal: basic ends 2025-08-06, then standard", "(not returned)", "The latest one has no end date.")],
      ["Pick each user's latest subscription first.",
       "ROW_NUMBER per user ordered by start_date DESC marks it with 1.",
       "Keep rn = 1 AND end_date < '2025-06-30'; days_lapsed = julianday('2025-06-30') - julianday(end_date)."],
      """
WITH last AS (
  SELECT user_id, plan, start_date, end_date,
         ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY start_date DESC) AS rn
  FROM subscriptions
)
SELECT u.name, l.plan, l.end_date,
       CAST(julianday('2025-06-30') - julianday(l.end_date) AS INTEGER) AS days_lapsed
FROM last l
JOIN users u ON u.user_id = l.user_id
WHERE l.rn = 1 AND l.end_date < '2025-06-30';
""",
      "ROW_NUMBER isolates each user's latest subscription. Only if that one ended before the cut-off has the user "
      "lapsed; an older ended subscription followed by a newer one is a renewal. NULL end_date fails the < test, so "
      "active users drop out.",
      "Filtering end_date < '2025-06-30' before picking the latest row: users who renewed are reported as lapsed "
      "because an old subscription of theirs ended.",
      ["H3", "M12"],
      [("h1", "INSERT INTO subscriptions (user_id, plan, start_date, end_date, amount) VALUES "
              "(9999, 'basic', '2023-10-01', '2024-01-01', 149);"),
       ("h2", ""), ("h3", "INSERT INTO subscriptions (user_id, plan, start_date, end_date, amount) VALUES "
                                      "(6, 'basic', '2025-06-01', '2025-06-29', 149), "
                                      "(5, 'basic', '2030-01-01', '2025-06-30', 149);")],
      mysql="Use DATEDIFF('2025-06-30', l.end_date) instead of julianday."),

    P("H9", "Net settlement between mutual payers",
      "From the transactions table, using only 'success' rows, find every pair of users who have paid each other "
      "(both directions). Return user_a (the smaller id), user_b (the larger id), a_to_b (total sent from user_a to "
      "user_b), b_to_a (total sent back) and net_a_to_b (a_to_b minus b_to_a). Each pair once.",
      "upi", ["transactions"],
      [("user 4 sent user 5 4958; user 5 sent user 4 14761 + 10089", "4 | 5 | 4958 | 24850 | -19892",
        "User 4 is the smaller id; the net is negative because 5 sent more."),
       ("user 3 paid user 1 twice, user 1 never paid user 3", "(not returned)", "One direction only."),
       ("user 2 to user 4: failed", "(not returned)", "Failed payments are ignored.")],
      ["Total the money for each ordered (sender, receiver) pair first.",
       "Join that result to itself with sender and receiver swapped.",
       "Keep a.sender_id < a.receiver_id so each pair appears once."],
      """
WITH s AS (
  SELECT sender_id, receiver_id, SUM(amount) AS sent
  FROM transactions
  WHERE status = 'success'
  GROUP BY sender_id, receiver_id
)
SELECT a.sender_id AS user_a, a.receiver_id AS user_b,
       a.sent AS a_to_b, b.sent AS b_to_a,
       a.sent - b.sent AS net_a_to_b
FROM s a
JOIN s b ON b.sender_id = a.receiver_id AND b.receiver_id = a.sender_id
WHERE a.sender_id < a.receiver_id;
""",
      "Summing first gives one row per direction. The self join with the ids swapped finds pairs that exist both "
      "ways, and the < condition keeps only the copy with the smaller id first.",
      "Joining the raw transactions to themselves and then summing: each payment one way is repeated once per "
      "payment the other way, so the totals are multiplied.",
      ["M10", "H10"],
      [("h1", TXN + "(9001, 3, 3, 100, '2025-01-01 10:00:00', 'success');"), ("h2", TXN + "(9001, 1, 2, 300, '2025-01-01 10:00:00', 'success'), "
                          "(9002, 2, 1, 300, '2025-01-02 10:00:00', 'success'), "
                          "(9003, 2, 1, 200, '2025-01-03 10:00:00', 'success');"),
       ("h3", "")]),

    P("H10", "Most common product pair",
      "Using the sales and products tables, find the pair of different products that appear together in the most "
      "bills. Return product_1 and product_2 (names, product_1 being the one with the smaller product_id) and bills "
      "(number of bills containing both). If pairs tie, return all of them.",
      "kirana", ["sales", "products"],
      [("Curd and Toned Milk are both in bills 1001, 1002 and 1005", "Curd 400g | Toned Milk 500ml | 3",
        "No other pair shares three bills."),
       ("Masala Chips and Toned Milk share bills 1001 and 1002", "(not returned)", "Only two bills."),
       ("Basmati Rice and Curd share bills 1003 and 1005", "(not returned)", "Two bills.")],
      ["Pair up lines from the same bill with a self join.",
       "a.product_id < b.product_id keeps each pair once and stops a product pairing with itself.",
       "Count bills per pair in a CTE, then keep the pairs whose count equals the MAX."],
      """
WITH pairs AS (
  SELECT a.product_id AS p1, b.product_id AS p2, COUNT(DISTINCT a.bill_no) AS bills
  FROM sales a
  JOIN sales b ON b.bill_no = a.bill_no AND a.product_id < b.product_id
  GROUP BY a.product_id, b.product_id
)
SELECT x.name AS product_1, y.name AS product_2, pairs.bills
FROM pairs
JOIN products x ON x.product_id = pairs.p1
JOIN products y ON y.product_id = pairs.p2
WHERE pairs.bills = (SELECT MAX(bills) FROM pairs);
""",
      "The self join on bill_no lists every pair of products in the same bill once. COUNT(DISTINCT bill_no) counts "
      "bills even if a product appears on two lines of one bill. Comparing with the maximum keeps all tied pairs.",
      "Using a.product_id <> b.product_id: every pair appears twice (A,B and B,A), and ORDER BY ... LIMIT 1 then hides "
      "ties.",
      ["H9", "M6"],
      [("h1", ""), ("h2", SALE + "(9001, 3, 1, '2025-06-01', 'cash'), (9001, 3, 1, '2025-06-01', 'cash'), "
                          "(9001, 7, 1, '2025-06-01', 'cash');"),
       ("h3", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) "
              "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < (SELECT MAX(c) FROM "
              "(SELECT COUNT(DISTINCT a.bill_no) AS c FROM sales a JOIN sales b ON b.bill_no = a.bill_no "
              "AND a.product_id < b.product_id GROUP BY a.product_id, b.product_id))) "
              "SELECT 70000 + n.i, p.id, 1, '2025-06-01', 'cash' FROM n, "
              "(SELECT 0 AS id UNION ALL SELECT 3 UNION ALL SELECT 999) p;")]),
]


# ---- more hidden rows -------------------------------------------------------------------------------------------
# Rows that catch more wrong answers: a value whose ROUND matters (more than two decimals before rounding), rows
# stored out of order so that leaving out the final ORDER BY changes the result, ties that RANK and ROW_NUMBER number
# differently, and rows that an INNER JOIN drops but a LEFT JOIN keeps. build_topic.py adds each entry as one more
# hidden check; MORE_EQUIVALENT lists the mutants no data can catch, with the reason.
def reorder(table, order):
    """Store a table's rows again in the given order (same rows, a different scan order)."""
    return (f"CREATE TABLE tmp_{table} AS SELECT * FROM {table}; DELETE FROM {table}; "
            f"INSERT INTO {table} SELECT * FROM tmp_{table} ORDER BY {order}; DROP TABLE tmp_{table};")


TOL = ("the values here are many thousands of rupees, and taking the ROUND away changes them by less than 0.005, "
       "which is below the judge's number tolerance (1e-6 of the value), so the results count as equal")
GROUPED = ("the final ORDER BY sorts by the GROUP BY key, and SQLite sorts the groups by that key to form them, so "
           "the rows come out in this order with or without ORDER BY; no hidden rows can change that")


def by_rowid(table, col):
    return (f"{col} is the INTEGER PRIMARY KEY of {table} (its rowid): SQLite reads {table} in rowid order (looking any "
            f"joined rows up by key), so the rows come out by {col} with or without ORDER BY; no hidden rows can change "
            "that")
WINDOWED = ("the window function's OVER (ORDER BY ...) makes SQLite sort the rows in that same order to compute it, so "
            "they come out in this order with or without the final ORDER BY; no hidden rows can change that")


MORE_CHECKS = {
    "E12": ("h1", "INSERT INTO customers (customer_id, name, city, pincode, signup_date) "
                  "VALUES (901, 'Nikhil Joshi', 'Pune', '411001', '2024-05-20');"),
    "M1": ("h1", "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) "
                 "SELECT 901, 'Neha Kulkarni', 1, 102, MAX(salary), '2024-04-01', 'Pune' FROM employees WHERE dept_id = 1;"),
    "M6": ("h1", "INSERT INTO products (product_id, name, category, price) VALUES (901, 'Ragi Flour 1kg', 'Grains', 85.0); "
                 "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
                 "(1010, 901, 8, '2024-09-05', 'cash'), (1011, 901, 7, '2024-09-06', 'UPI');"),
    "M18": ("h1", "INSERT INTO players (player_id, name, team_id, role) VALUES (901, 'Aditya Rane', 1, 'batter'); "
                  "INSERT INTO batting (match_id, player_id, runs, balls) VALUES (1, 901, 45, 31);"),
}

MORE_EQUIVALENT = {
    "E5": {"L5 order: ORDER BY month -> no ORDER BY": GROUPED},
    "E12": {"L3 join: JOIN -> LEFT JOIN":
            "a customer with no orders (the hidden rows have one) makes a LEFT JOIN group of exactly one row, so its "
            "COUNT(*) is 1, and HAVING COUNT(*) >= 3 can never keep it"},
    "E13": {"L4 order: ORDER BY match_date, match_id -> no ORDER BY": WINDOWED},
    "M7": {"L8 round: ROUND(AVG(amount), 2) -> (AVG(amount))":
           "amounts have at most two decimals, so the median is one amount or the mean of two; only an exact half-cent "
           "mean would change, and engines round an exact half differently, so the hidden rows leave that case out"},
    "M8": {"L10 order: ORDER BY sale_date -> no ORDER BY": WINDOWED},
    "M9": {"L10 order: ORDER BY month -> no ORDER BY": WINDOWED},
    "M13": {"L8 order: ORDER BY lesson_id -> no ORDER BY": GROUPED},
    "H3": {"L18 order: ORDER BY cohort -> no ORDER BY": GROUPED},
    "H4": {"L13 order: ORDER BY month -> no ORDER BY": WINDOWED},
    "H5": {"L18 order: ORDER BY u.plan -> no ORDER BY": GROUPED},
    "H7": {"L3 rank: RANK() -> ROW_NUMBER()":
           "same_pay = 1 already demands that nobody else on the team has the top salary, so the top row is unique and "
           "RANK and ROW_NUMBER both give it 1"},
}
