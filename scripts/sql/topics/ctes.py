"""Topic 6: CTEs (WITH), chained CTEs, reusing a CTE, CTE + JOIN, and recursive CTEs (series, gaps, hierarchies).

No window functions (topic 7). Every recursive CTE has a stop condition; hierarchy walks also carry a depth guard
(depth < 20) and date series a LIMIT 1000 safety cap, so a bad row can never make a query run forever.
"""

import re


def P(code, title, text, dataset, tables, examples, hints, answer, how, mistake, similar, checks, **extra):
    d = {"code": code, "title": title, "text": text, "dataset": dataset, "tables": tables, "examples": examples,
         "hints": hints, "answer": answer.strip() + "\n", "how": how, "commonMistake": mistake, "similar": similar,
         "checks": checks}
    d.update(extra)
    guards = auto_equivalent(d["answer"])
    if guards:
        d["equivalent"] = {**guards, **d.get("equivalent", {})}
    return d


def auto_equivalent(answer):
    """Mutants of the pure safety guards (LIMIT 1000 caps, depth < 20 checks) and of the recursive join, where the
    guard in WHERE tests a column of the CTE row, so a LEFT JOIN's unmatched rows are filtered out anyway."""
    eq = {}
    m = re.search(r"WITH RECURSIVE\s+(?:\w+\s+AS\s*\(.*?\),\s*)?(\w+)\(", answer, re.S)
    rec = m.group(1) if m else None
    for n, line in enumerate(answer.splitlines(), 1):
        if "LIMIT 1000" in line:
            eq[f"L{n} limit: LIMIT 1000 -> LIMIT 1001"] = CAP
            eq[f"L{n} limit: LIMIT 1000 -> LIMIT 999"] = CAP
        if re.search(r"\.(depth|level|step) < 20\b", line):
            eq[f"L{n} cmp: < -> <="] = DEPTH
        if rec and re.match(rf"\s*JOIN {rec} \w+ ON", line):
            eq[f"L{n} join: JOIN -> LEFT JOIN"] = REC_JOIN
    return eq


REC_MYSQL = "MySQL 8.0 and later support WITH RECURSIVE the same way; MySQL 5.7 has no CTEs at all."
DAY_MYSQL = ("MySQL 8+: WITH RECURSIVE works; write DATE_ADD(d, INTERVAL 1 DAY) instead of date(d, '+1 day'). MySQL "
             "also stops any recursion after 1000 rounds by default (cte_max_recursion_depth).")
MONTH_MYSQL = ("MySQL 8+: use DATE_ADD(m, INTERVAL 1 MONTH) for the step and DATE_FORMAT(x, '%Y-%m') instead of "
               "strftime('%Y-%m', x); in MySQL the first SELECT of a recursive CTE sets the column type.")
CAP = "the LIMIT 1000 is only a safety cap against runaway recursion; no series in these tables is anywhere near 1000 rows"
REC_JOIN = ("LEFT JOIN vs JOIN in the recursive step: an unmatched employee row has NULLs for the CTE "
            "columns, and the depth guard in WHERE (a CTE column < 20) is never true for NULL, so those rows are dropped")
DEPTH = "depth < 20 is only a guard against loops in bad data; no reporting chain is anywhere near 20 levels deep"

PROBLEMS = [
    # ------------------------------------------------------------------ EASY
    P("E1", "Big delivered orders",
      "Write a CTE named delivered that holds the order_id and amount of every order in the orders table with status "
      "'delivered'. Then, from delivered, return the order_id and amount of the orders with an amount above 500.",
      "food", ["orders"],
      [("order 1: 1783, delivered", "1 | 1783", "Delivered and above 500."),
       ("order 2: 1179, cancelled", "(not returned)", "It is big, but the CTE only keeps delivered orders."),
       ("order 5: 349, delivered", "(not returned)", "Delivered, but 349 is not above 500.")],
      ["A CTE is a named query you write first, after the word WITH, and then use like a table.",
       "Put the status filter inside the CTE and the amount filter in the main query.",
       "WITH delivered AS (SELECT order_id, amount FROM orders WHERE status = 'delivered') SELECT ... FROM delivered "
       "WHERE amount > 500."],
      """
WITH delivered AS (
  SELECT order_id, amount
  FROM orders
  WHERE status = 'delivered'
)
SELECT order_id, amount
FROM delivered
WHERE amount > 500;
""",
      "WITH gives a name to a query so the main SELECT can read from it like a table. Here the CTE narrows the orders "
      "to delivered ones and the main query applies the amount filter. The result is the same as one WHERE with AND, "
      "but each step is easy to read on its own.",
      "Writing the main query as SELECT ... FROM orders WHERE amount > 500: the CTE is defined but never used, so "
      "cancelled and pending orders come back too.",
      ["E7", "E11", "E19"],
      [("h1", ""), ("h2", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES (9001, 1, 1, 1, '2025-01-01 10:00:00', 500.0, 'delivered');"), ("h3", "")]),

    P("E2", "Bills above 500",
      "Using a CTE named bill_totals that gives each bill_no in the sales table its total value (the sum of qty times "
      "the product's price from the products table), return the bill_no and total of every bill whose total is above "
      "500.",
      "kirana", ["sales", "products"],
      [("bill 1003: 1 curd (50) + 6 basmati (650)", "1003 | 3950", "50 + 3900 = 3950."),
       ("bill 1004: chips 20 + sona masoori 420 + 2 mustard oil 360", "1004 | 800", "20 + 420 + 360 = 800."),
       ("bill 1001: 1 chips + 3 milk + 3 curd", "(not returned)", "20 + 84 + 150 = 254, not above 500.")],
      ["First work out one number per bill, then filter those numbers.",
       "Inside the CTE, join sales to products to get the price and group by bill_no.",
       "WITH bill_totals AS (SELECT s.bill_no, SUM(s.qty * p.price) AS total FROM sales s JOIN products p ... GROUP BY "
       "s.bill_no) SELECT ... WHERE total > 500."],
      """
WITH bill_totals AS (
  SELECT s.bill_no, SUM(s.qty * p.price) AS total
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.bill_no
)
SELECT bill_no, total
FROM bill_totals
WHERE total > 500;
""",
      "The CTE turns bill lines into one row per bill with its total. Because the total is now an ordinary column of "
      "bill_totals, the main query can filter it with a plain WHERE instead of HAVING.",
      "Filtering WHERE s.qty * p.price > 500 inside the CTE: that tests single lines, not the whole bill.",
      ["E13", "M2", "H3"],
      [("h1", ""), ("h2", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES (99001, 1, 1, '2024-05-05', 'cash'); INSERT INTO products (product_id, name, category, price) VALUES (901, 'Test Pack', 'Misc', 500.0); INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES (99002, 901, 1, '2024-05-05', 'cash');"), ("h3", "")],
      equivalent={"L4 join: JOIN -> LEFT JOIN": "a sale line whose product is unknown gets a NULL price, and NULL adds nothing to SUM; a bill made only of such lines has a NULL total, which is not above 500, so the result is the same"}),

    P("E3", "Busy doctors",
      "Write a CTE that counts the rows of the appointments table for each doctor_id (any status). From it, return "
      "the doctor_id and the count, named appt_count, for doctors with 3 or more appointments.",
      "hospital", ["appointments"],
      [("doctor 2: appointments 6, 8, 9, 10", "2 | 4", "Four appointments."),
       ("doctor 3: appointments 7, 11, 12", "3 | 3", "Exactly 3 is enough."),
       ("doctor 1: appointments 1, 4", "(not returned)", "Only two.")],
      ["Count per doctor first, then filter the counts.",
       "GROUP BY doctor_id inside the CTE; give COUNT(*) the name appt_count.",
       "Then SELECT doctor_id, appt_count FROM the CTE WHERE appt_count >= 3."],
      """
WITH doctor_load AS (
  SELECT doctor_id, COUNT(*) AS appt_count
  FROM appointments
  GROUP BY doctor_id
)
SELECT doctor_id, appt_count
FROM doctor_load
WHERE appt_count >= 3;
""",
      "Aggregate-then-filter: the CTE does the counting and names the result, so the outer query reads like a filter "
      "on a normal table. It replaces GROUP BY ... HAVING COUNT(*) >= 3.",
      "Using > 3 instead of >= 3: a doctor with exactly three appointments is dropped.",
      ["E6", "E12", "M13"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E4", "Count up to the biggest quantity",
      "Using a recursive CTE, return the whole numbers from 1 up to the largest qty in the sales table, one per row, in "
      "a column named n.",
      "kirana", ["sales"],
      [("largest qty in sales: 6", "1, 2, 3, 4, 5, 6", "The series starts at 1 and stops at 6."),
       ("the first row", "1", "The anchor part, SELECT 1, gives the first row."),
       ("after 6", "(no 7)", "The WHERE n < 6 check stops the recursion after 6 is produced.")],
      ["A recursive CTE has two parts joined by UNION ALL: a starting row and a step that builds the next row from the "
       "previous one.",
       "Start with SELECT 1, and in the step SELECT n + 1 from the CTE itself.",
       "WITH RECURSIVE nums(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM nums WHERE n < (SELECT MAX(qty) FROM sales)) "
       "SELECT n FROM nums."],
      """
WITH RECURSIVE nums(n) AS (
  SELECT 1
  UNION ALL
  SELECT n + 1 FROM nums
  WHERE n < (SELECT MAX(qty) FROM sales)
)
SELECT n FROM nums;
""",
      "The anchor row is 1. Each round takes the rows from the previous round and adds 1, as long as n is still below "
      "the largest quantity. When the WHERE fails, no new row is made and the recursion ends. The WHERE is the limit "
      "that keeps the recursion from running forever.",
      "Writing WHERE n <= max: the step runs once more from the max itself and produces one number too many.",
      ["E14", "M14", "H7"],
      [("h1", ""), ("h2", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES (99001, 1, 9, '2024-05-05', 'cash');"), ("h3", "")],
      mysql=REC_MYSQL),

    P("E5", "Trains with older travellers",
      "Write a CTE giving each train_no in the bookings table the average passenger age. Return the train_no and the "
      "average rounded to 2 decimals, named avg_age, for trains whose average age is above 40.",
      "trains", ["bookings"],
      [("train 41027: ages 77, 40, 51, 59", "41027 | 56.75", "227 / 4 = 56.75."),
       ("train 41011: ages 34, NULL, 19, 34, 58", "(not returned)", "AVG skips the NULL: 145 / 4 = 36.25."),
       ("train 41059: age 8", "(not returned)", "Average 8.")],
      ["Work out one average per train first.",
       "AVG(age) with GROUP BY train_no inside the CTE.",
       "In the main query use WHERE avg_age > 40 and ROUND(avg_age, 2)."],
      """
WITH train_ages AS (
  SELECT train_no, AVG(age) AS avg_age
  FROM bookings
  GROUP BY train_no
)
SELECT train_no, ROUND(avg_age, 2) AS avg_age
FROM train_ages
WHERE avg_age > 40;
""",
      "The CTE computes one average per train. The outer query filters on the unrounded average and rounds only for "
      "display. AVG ignores NULL ages.",
      "Using AVG(COALESCE(age, 0)): a missing age is counted as a newborn and drags the average down.",
      ["E3", "M13", "E19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E6", "Fifty-plus run scorers",
      "Write a CTE that sums runs for each player_id in the batting table. From it, return the player_id and the sum, "
      "named total_runs, for players with 50 or more runs in total.",
      "cricket", ["batting"],
      [("player 12: 50, 36, 5", "12 | 91", "50 + 36 + 5 = 91."),
       ("player 5: 42, 4", "(not returned)", "46 in total."),
       ("player 9: 42", "(not returned)", "One innings of 42.")],
      ["Total per player first.",
       "SUM(runs) with GROUP BY player_id inside the CTE.",
       "Filter the CTE with WHERE total_runs >= 50."],
      """
WITH player_runs AS (
  SELECT player_id, SUM(runs) AS total_runs
  FROM batting
  GROUP BY player_id
)
SELECT player_id, total_runs
FROM player_runs
WHERE total_runs >= 50;
""",
      "The CTE turns innings into one row per player. The outer query keeps the totals of 50 or more.",
      "Filtering WHERE runs >= 50 before grouping: that finds single fifties, not players whose total reaches 50.",
      ["E3", "M12", "E12"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E7", "Successful payments per sender",
      "Write a CTE named ok that holds the sender_id and amount of every transaction with status 'success'. From ok, "
      "return each sender_id and how many successful transactions they sent, named txn_count.",
      "upi", ["transactions"],
      [("user 3 sent txns 5, 6, 9, all success", "3 | 3", "Three successful payments."),
       ("user 2 sent txns 4 (failed), 10 (failed), 13 (success)", "2 | 1", "Only the successful one is in ok."),
       ("user 6 sent nothing", "(not returned)", "No rows in ok for user 6.")],
      ["Filter first, then count.",
       "Put WHERE status = 'success' inside the CTE.",
       "SELECT sender_id, COUNT(*) AS txn_count FROM ok GROUP BY sender_id."],
      """
WITH ok AS (
  SELECT sender_id, amount
  FROM transactions
  WHERE status = 'success'
)
SELECT sender_id, COUNT(*) AS txn_count
FROM ok
GROUP BY sender_id;
""",
      "The CTE keeps only successful transactions; the outer query groups what is left by sender and counts. "
      "Splitting the filter from the count makes each step easy to check.",
      "Counting from the transactions table in the main query instead of from ok: failed payments are counted too.",
      ["E1", "E19", "M7"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E8", "Best offer of 12 LPA or more",
      "Write a CTE that gives each roll_no in the offers table its highest ctc_lpa, named best_ctc. Return the roll_no "
      "and best_ctc of students whose best offer is 12 or more.",
      "placements", ["offers"],
      [("21EC001: offers 12.0, 12.2, 12.0, 3.7", "21EC001 | 12.2", "The highest of the four is 12.2."),
       ("21CE001: one offer of 12.0", "21CE001 | 12.0", "Exactly 12 counts."),
       ("22CS001: offers 27.2 and NULL", "22CS001 | 27.2", "MAX ignores the NULL offer.")],
      ["One best offer per student, then filter.",
       "MAX(ctc_lpa) with GROUP BY roll_no inside the CTE.",
       "WHERE best_ctc >= 12 in the main query."],
      """
WITH best AS (
  SELECT roll_no, MAX(ctc_lpa) AS best_ctc
  FROM offers
  GROUP BY roll_no
)
SELECT roll_no, best_ctc
FROM best
WHERE best_ctc >= 12;
""",
      "The CTE keeps one row per student with the best package. The main query filters those rows; a student whose "
      "only offers have a NULL ctc gets a NULL best_ctc and is not returned.",
      "Using > 12: a student whose best offer is exactly 12 LPA is left out.",
      ["E15", "H10", "M9"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E9", "Minutes by device",
      "Write a CTE that sums minutes_watched for each device in the watch_history table, leaving out rows where device "
      "is NULL. Return each device and the sum, named total_minutes.",
      "streaming", ["watch_history"],
      [("laptop rows: 111, 56, 99", "laptop | 266", "111 + 56 + 99 = 266."),
       ("tablet rows: 30, 27, 45", "tablet | 102", "30 + 27 + 45 = 102."),
       ("one row with device NULL, 37 minutes", "(no NULL row)", "Rows with an unknown device are filtered out.")],
      ["Group by device inside the CTE.",
       "Remove NULL devices with WHERE device IS NOT NULL before grouping.",
       "Then SELECT device, total_minutes FROM the CTE."],
      """
WITH device_minutes AS (
  SELECT device, SUM(minutes_watched) AS total_minutes
  FROM watch_history
  WHERE device IS NOT NULL
  GROUP BY device
)
SELECT device, total_minutes
FROM device_minutes;
""",
      "The CTE filters out unknown devices and adds up the minutes per device. GROUP BY would otherwise put all NULL "
      "devices together in one extra group.",
      "Writing WHERE device <> NULL: a comparison with NULL is never true, so every row is removed.",
      ["E20", "M19", "E11"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E10", "Customers holding over 5 lakh",
      "Write a CTE that gives each customer_id in the accounts table the sum of their balances. Return the customer_id "
      "and that sum rounded to 2 decimals, named total_balance, for customers whose total is above 500000.",
      "banking", ["accounts"],
      [("customer 1: 0, 858658.82, 427611.34, 75967.45", "1 | 1362237.61", "The four balances add up to 1362237.61."),
       ("customer 3: one FD of 842808.05", "3 | 842808.05", "One account is enough."),
       ("customer 2: 165408.71 and 0", "(not returned)", "165408.71 is below 500000.")],
      ["Add up balances per customer in the CTE.",
       "Filter the total in the main query.",
       "SELECT customer_id, ROUND(total_balance, 2) ... WHERE total_balance > 500000."],
      """
WITH holdings AS (
  SELECT customer_id, SUM(balance) AS total_balance
  FROM accounts
  GROUP BY customer_id
)
SELECT customer_id, ROUND(total_balance, 2) AS total_balance
FROM holdings
WHERE total_balance > 500000;
""",
      "The CTE sums all accounts of a customer. The main query keeps totals above five lakh and rounds them, because "
      "adding decimal balances can leave tiny floating point tails.",
      "Filtering WHERE balance > 500000 before grouping: a customer with several smaller accounts that add up to more "
      "than 5 lakh is missed.",
      ["E3", "M18", "E2"],
      [("h1", ""), ("h2", "INSERT INTO accounts (account_no, customer_id, type, branch, balance, opened_on) VALUES ('SB00000001', 901, 'savings', 'Test', 500000.0, '2024-01-01');"), ("h3", "")]),

    P("E11", "Fees per doctor",
      "Write a CTE named completed holding the doctor_id and fee of every appointment with status 'completed'. From "
      "it, return each doctor_id and the sum of fees, named total_fees.",
      "hospital", ["appointments"],
      [("doctor 2: completed fees 1050, 800, 1200, 950", "2 | 4000", "Four completed visits."),
       ("doctor 3: completed 1350; cancelled 0 and 1000", "3 | 1350", "Only the completed appointment counts."),
       ("doctor 4: no-shows and a cancellation", "(not returned)", "No rows in completed for doctor 4.")],
      ["Filter appointments in the CTE.",
       "WHERE status = 'completed' inside it.",
       "SELECT doctor_id, SUM(fee) AS total_fees FROM completed GROUP BY doctor_id."],
      """
WITH completed AS (
  SELECT doctor_id, fee
  FROM appointments
  WHERE status = 'completed'
)
SELECT doctor_id, SUM(fee) AS total_fees
FROM completed
GROUP BY doctor_id;
""",
      "The CTE narrows the table to completed visits; the outer query totals the fees per doctor. Doctors with no "
      "completed visit simply have no group.",
      "Summing over every appointment: the cancelled visit with a 1000 fee would wrongly count for doctor 3.",
      ["E1", "E3", "M10"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E12", "Learners with three or more lessons",
      "Write a CTE that counts the rows of the lessons_done table for each learner_id. Return the learner_id and the "
      "count, named lessons, for learners with at least 3 rows.",
      "elearning", ["lessons_done"],
      [("learner 1: lessons 1, 2, 3, 4", "1 | 4", "Four lessons."),
       ("learner 3: lessons 1, 2, 3", "3 | 3", "Exactly three."),
       ("learner 5: lessons 1, 2", "(not returned)", "Only two.")],
      ["Count first, filter second.",
       "COUNT(*) with GROUP BY learner_id in the CTE.",
       "WHERE lessons >= 3 in the main query."],
      """
WITH progress AS (
  SELECT learner_id, COUNT(*) AS lessons
  FROM lessons_done
  GROUP BY learner_id
)
SELECT learner_id, lessons
FROM progress
WHERE lessons >= 3;
""",
      "The CTE gives each learner a lesson count, and the outer query filters on it like a normal column.",
      "Starting from the learners table and counting there: learners is one row per person, so every count would be 1.",
      ["E3", "E6", "H8"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E13", "Orders worth over 2000",
      "Write a CTE named order_totals that gives each order_id in the order_items table its total, the sum of qty times "
      "price. Return the order_id and total of orders whose total is above 2000.",
      "shop", ["order_items"],
      [("order 5001: 3 x 999 and 2 x 599", "5001 | 4195", "2997 + 1198 = 4195."),
       ("order 5010: 1 x 2399", "5010 | 2399", "Above 2000."),
       ("order 5008: 2 x 899", "(not returned)", "1798 is not above 2000.")],
      ["One total per order.",
       "SUM(qty * price) with GROUP BY order_id inside the CTE.",
       "Then WHERE total > 2000."],
      """
WITH order_totals AS (
  SELECT order_id, SUM(qty * price) AS total
  FROM order_items
  GROUP BY order_id
)
SELECT order_id, total
FROM order_totals
WHERE total > 2000;
""",
      "The CTE builds order totals from the lines; the main query keeps the large ones. Using the line price from "
      "order_items is right because it is the price actually paid.",
      "Writing SUM(qty) * SUM(price): with two lines that multiplies the wrong things and overstates the total.",
      ["E2", "M5", "M16"],
      [("h1", ""), ("h2", "INSERT INTO order_items (order_id, product_id, qty, price) VALUES (9901, 1, 1, 2000.0);"), ("h3", "")]),

    P("E14", "Every day of the sales period",
      "Using a recursive CTE, return every calendar date from the earliest sale_date to the latest sale_date in the "
      "sales table, including dates with no sales, one per row in a column named sale_date.",
      "kirana", ["sales"],
      [("sales dates: 03-01, 03-02, 03-03, 03-05 (2025)", "2025-03-01 ... 2025-03-05 (5 rows)",
        "The series covers every day from the first to the last."),
       ("2025-03-04 has no sales", "2025-03-04", "The series still includes it; that is the point of a date series."),
       ("the last row", "2025-03-05", "The recursion stops once the latest sale date is reached.")],
      ["Start from the earliest date and keep adding one day.",
       "date(d, '+1 day') gives the next day in SQLite.",
       "WITH RECURSIVE days(d) AS (SELECT MIN(sale_date) FROM sales UNION ALL SELECT date(d, '+1 day') FROM days "
       "WHERE d < (SELECT MAX(sale_date) FROM sales)) ..."],
      """
WITH RECURSIVE days(d) AS (
  SELECT MIN(sale_date) FROM sales
  UNION ALL
  SELECT date(d, '+1 day') FROM days
  WHERE d < (SELECT MAX(sale_date) FROM sales)
  LIMIT 1000
)
SELECT d AS sale_date FROM days;
""",
      "The anchor is the first sale date; each round adds one day while the date is still before the last sale date. "
      "Dates stored as YYYY-MM-DD compare correctly as text. LIMIT 1000 is an extra safety cap so a mistake in the "
      "stop condition cannot loop forever.",
      "Selecting DISTINCT sale_date FROM sales: that skips the days when nothing was sold, which is exactly what a date "
      "series is for.",
      ["E4", "M2", "M11"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql=DAY_MYSQL),

    P("E15", "Above-average CGPA",
      "Write a CTE that holds the average cgpa of all students in the students table. Use it to return the roll_no, "
      "name and cgpa of every student whose cgpa is above that average.",
      "placements", ["students"],
      [("8 known CGPAs averaging about 7.30", "22ME002 | Manjunath Kamath | 8.43", "8.43 is above the average."),
       ("21CE003 Hetal Desai: 7.23", "(not returned)", "Just below the average."),
       ("21EC001 Aswathy Menon: NULL", "(not returned)", "AVG skips NULLs and NULL is never above anything.")],
      ["The CTE can return a single row with a single value.",
       "Join (or cross join) the students table to that one-row CTE so every student row can see the average.",
       "WITH avg_cgpa AS (SELECT AVG(cgpa) AS a FROM students) SELECT ... FROM students s, avg_cgpa WHERE s.cgpa > "
       "avg_cgpa.a."],
      """
WITH avg_cgpa AS (
  SELECT AVG(cgpa) AS a FROM students
)
SELECT s.roll_no, s.name, s.cgpa
FROM students s, avg_cgpa
WHERE s.cgpa > avg_cgpa.a;
""",
      "The CTE produces one row with the average. Listing it next to students in FROM pairs that row with every "
      "student, so the WHERE can compare each cgpa with the average.",
      "Writing WHERE cgpa > a without listing avg_cgpa in FROM: a CTE's columns are only visible if the CTE is in FROM "
      "(or used in a subquery).",
      ["E8", "M1", "M8"],
      [("h1", ""), ("h2", "DELETE FROM students; INSERT INTO students (roll_no, name, branch, cgpa, college_id) VALUES ('T1', 'Asha Rao', 'CSE', 6.0, 1), ('T2', 'Ravi Nair', 'ECE', 7.0, 1), ('T3', 'Meena Iyer', 'ME', 8.0, 2), ('T4', 'Kiran Das', 'CE', NULL, 2);"), ("h3", "")]),

    P("E16", "Orders per restaurant, with names",
      "Write a CTE that counts the orders for each restaurant_id in the orders table. Join it to the restaurants table "
      "and return the restaurant name and the count, named order_count, for restaurants that have orders.",
      "food", ["orders", "restaurants"],
      [("restaurant 3, Pind Tandoor Kothi: orders 6, 7, 9, 11", "Pind Tandoor Kothi | 4", "Four orders."),
       ("restaurant 1, Green Leaf Bowls: order 12", "Green Leaf Bowls | 1", "One order."),
       ("restaurant 5, Konkan Kinara: no orders", "(not returned)", "It has no row in the CTE, so the join drops it.")],
      ["Count in the CTE using only the orders table.",
       "Then join the CTE to restaurants on restaurant_id to pick up the name.",
       "SELECT r.name, c.order_count FROM counts c JOIN restaurants r ON r.restaurant_id = c.restaurant_id."],
      """
WITH counts AS (
  SELECT restaurant_id, COUNT(*) AS order_count
  FROM orders
  GROUP BY restaurant_id
)
SELECT r.name, c.order_count
FROM counts c
JOIN restaurants r ON r.restaurant_id = c.restaurant_id;
""",
      "Counting in the CTE first keeps the join simple: one row per restaurant meets one row per restaurant. An inner "
      "join keeps only restaurants that appear in both.",
      "Grouping by r.name only: two restaurants with the same name would be merged into one count.",
      ["E18", "M9", "M20"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E17", "Chain of command for employee 111",
      "Using a recursive CTE on the employees table, walk upward from the employee with emp_id 111 to the top of the "
      "company. Return step (0 for employee 111, 1 for their manager, 2 for the manager's manager, and so on), emp_id "
      "and name, ordered by step.",
      "hr", ["employees"],
      [("employee 111 Bhaskar Baruah, manager 107", "0 | 111 | Bhaskar Baruah", "The starting row is step 0."),
       ("107 Kalpesh Desai reports to 104, who reports to 102", "1 | 107 | Kalpesh Desai, 2 | 104 | Ketaki Jadhav",
        "Each step follows manager_id one level up."),
       ("101 Soumik Banerjee has no manager", "4 | 101 | Soumik Banerjee", "manager_id is NULL, so the walk stops.")],
      ["Start with the row for emp_id 111.",
       "In the recursive step, join employees to the CTE so that the employee's emp_id equals the CTE row's manager_id.",
       "... UNION ALL SELECT e.emp_id, e.name, e.manager_id, u.step + 1 FROM employees e JOIN up u ON e.emp_id = "
       "u.manager_id WHERE u.step < 20."],
      """
WITH RECURSIVE up(emp_id, name, manager_id, step) AS (
  SELECT emp_id, name, manager_id, 0
  FROM employees
  WHERE emp_id = 111
  UNION ALL
  SELECT e.emp_id, e.name, e.manager_id, u.step + 1
  FROM employees e
  JOIN up u ON e.emp_id = u.manager_id
  WHERE u.step < 20
)
SELECT step, emp_id, name
FROM up
ORDER BY step;
""",
      "Each round finds the manager of the row added in the previous round. At the top, manager_id is NULL, the join "
      "finds nothing and the recursion ends. The step < 20 check is a guard so a loop in bad data (A manages B, B "
      "manages A) cannot run forever.",
      "Joining the wrong way round (e.manager_id = u.emp_id): that walks down to the reports instead of up to the "
      "managers.",
      ["M3", "M4", "H1"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql=REC_MYSQL),

    P("E18", "Wins per team, with names",
      "Write a CTE named decided holding the winner of every match in the matches table that has a winner (not NULL). "
      "Join it to the teams table and return each team name and its number of wins, named wins, for teams with at "
      "least one win.",
      "cricket", ["matches", "teams"],
      [("Hooghly Tigers (4) won matches 1, 5, 6", "Hooghly Tigers | 3", "Three wins."),
       ("Thar Falcons (2) won matches 2, 3", "Thar Falcons | 2", "Two wins."),
       ("match 4 has winner NULL", "(not counted)", "The CTE leaves out matches with no result.")],
      ["Keep only decided matches in the CTE.",
       "Join decided.winner to teams.team_id.",
       "GROUP BY t.team_id, t.name and COUNT(*)."],
      """
WITH decided AS (
  SELECT winner
  FROM matches
  WHERE winner IS NOT NULL
)
SELECT t.name, COUNT(*) AS wins
FROM decided d
JOIN teams t ON t.team_id = d.winner
GROUP BY t.team_id, t.name;
""",
      "The CTE keeps one row per decided match with the winning team id. Joining to teams turns ids into names, and "
      "grouping counts the wins.",
      "Joining on team1 or team2 instead of winner: that counts matches played, not matches won.",
      ["E16", "H9", "M12"],
      [("h1", ""), ("h2", ""), ("h3", "INSERT INTO matches (match_id, match_date, team1, team2, winner, venue) VALUES (9001, '2025-01-01', 99, 1, 99, 'Test Ground');")]),

    P("E19", "Confirmed seats by class",
      "Write a CTE named confirmed holding the class of every booking in the bookings table with status 'CNF'. Return "
      "each class and the number of confirmed bookings, named seats.",
      "trains", ["bookings"],
      [("CNF bookings in SL: 7", "SL | 7", "Seven confirmed sleeper bookings."),
       ("CNF bookings in 3A: 2", "3A | 2", "Two confirmed AC three-tier bookings."),
       ("2A bookings are all RAC or WL", "(no 2A row)", "Nothing from 2A is in confirmed.")],
      ["Filter on status in the CTE.",
       "WHERE status = 'CNF'.",
       "SELECT class, COUNT(*) AS seats FROM confirmed GROUP BY class."],
      """
WITH confirmed AS (
  SELECT class
  FROM bookings
  WHERE status = 'CNF'
)
SELECT class, COUNT(*) AS seats
FROM confirmed
GROUP BY class;
""",
      "The CTE narrows bookings to confirmed ones, and the main query counts them per class.",
      "Counting RAC as confirmed: RAC passengers share a berth and are a separate status here.",
      ["E7", "E5", "M13"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E20", "Two CTEs: movie minutes",
      "Write two chained CTEs: movies, holding the title_id and name of every title in the titles table with type "
      "'movie', and movie_views, joining movies to the watch_history table to get each view's minutes_watched. From "
      "movie_views, return each movie name and its total minutes watched, named total_minutes.",
      "streaming", ["titles", "watch_history"],
      [("Dhaba No. 9: views of 37, 128, 30, 27 minutes", "Dhaba No. 9 | 222", "37 + 128 + 30 + 27 = 222."),
       ("Godavari Gang Returns: 151 and 56", "Godavari Gang Returns | 207", "Two views."),
       ("series such as Madurai Midnight Kitchen", "(not returned)", "The movies CTE keeps only type 'movie'.")],
      ["Several CTEs are separated by commas after one WITH; a later CTE can read an earlier one.",
       "movie_views can be SELECT m.name, w.minutes_watched FROM movies m JOIN watch_history w ON ...",
       "Finish with SELECT name, SUM(minutes_watched) ... FROM movie_views GROUP BY name."],
      """
WITH movies AS (
  SELECT title_id, name
  FROM titles
  WHERE type = 'movie'
),
movie_views AS (
  SELECT m.title_id, m.name, w.minutes_watched
  FROM movies m
  JOIN watch_history w ON w.title_id = m.title_id
)
SELECT name, SUM(minutes_watched) AS total_minutes
FROM movie_views
GROUP BY title_id, name;
""",
      "Chained CTEs read top to bottom like steps: pick the movies, attach their views, then total them. Only one WITH "
      "is written; each further CTE follows a comma.",
      "Writing WITH a second time before movie_views: SQL allows only one WITH per query; the CTEs are separated by "
      "commas.",
      ["E9", "M1", "M19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    # ------------------------------------------------------------------ MEDIUM
    P("M1", "Customers who spend above average",
      "Using two chained CTEs, first total the amount of 'delivered' orders in the orders table per customer_id, then "
      "compute the average of those totals. Return the customer name (from the customers table) and their delivered "
      "total, named total, for customers whose total is above that average.",
      "food", ["orders", "customers"],
      [("delivered totals: c1 848, c2 2132, c3 1958, c4 480", "Sweta Jha | 2132, Chaitra Rai | 1958",
        "The average of the four totals is 1354.5."),
       ("customer 1 Navdeep Gill: 499 + 349", "(not returned)", "848 is below 1354.5."),
       ("customer 6: no orders", "(not returned)", "No delivered total, so not part of the average either.")],
      ["Step 1: one total per customer. Step 2: one number, the average of step 1.",
       "The second CTE can read the first: avg_spend AS (SELECT AVG(total) AS a FROM spend).",
       "Join spend to customers and filter WHERE s.total > (SELECT a FROM avg_spend)."],
      """
WITH spend AS (
  SELECT customer_id, SUM(amount) AS total
  FROM orders
  WHERE status = 'delivered'
  GROUP BY customer_id
),
avg_spend AS (
  SELECT AVG(total) AS a FROM spend
)
SELECT c.name, s.total
FROM spend s
JOIN customers c ON c.customer_id = s.customer_id
WHERE s.total > (SELECT a FROM avg_spend);
""",
      "The first CTE turns orders into customer totals; the second averages those totals (an average of averages-style "
      "step that is awkward without CTEs). The main query compares each total with it and adds names.",
      "Comparing with AVG(amount) over all orders: that is the average order size, not the average customer total.",
      ["E15", "M8", "M13"],
      [("h1", "DELETE FROM orders; INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES (1, 1, 1, 1, '2025-01-01 10:00:00', 100.0, 'delivered'), (2, 2, 1, 1, '2025-01-02 10:00:00', 200.0, 'delivered'), (3, 3, 1, 1, '2025-01-03 10:00:00', 300.0, 'delivered'), (4, 3, 1, 1, '2025-01-04 10:00:00', 900.0, 'cancelled');"), ("h2", ""), ("h3", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES (9001, 999, 1, 1, '2025-01-01 10:00:00', 99999.0, 'delivered');")]),

    P("M2", "Daily revenue with zero days",
      "Using a recursive date series from the earliest to the latest sale_date in the sales table, return every date "
      "and that day's revenue (sum of qty times price from the products table), named revenue, showing 0 for days "
      "with no sales. Columns: sale_date, revenue. Order by sale_date.",
      "kirana", ["sales", "products"],
      [("2025-03-03: bills 1003 and 1004", "2025-03-03 | 4750", "3950 + 800 = 4750."),
       ("2025-03-04: no sales", "2025-03-04 | 0", "The date series supplies the day and COALESCE turns NULL into 0."),
       ("2025-03-01: bill 1001", "2025-03-01 | 254", "20 + 84 + 150 = 254.")],
      ["Build the list of all days first, then attach the sales to it.",
       "One CTE for the days (recursive) and one for daily revenue (GROUP BY sale_date).",
       "days LEFT JOIN daily ON daily.sale_date = days.d, and COALESCE(daily.revenue, 0)."],
      """
WITH RECURSIVE days(d) AS (
  SELECT MIN(sale_date) FROM sales
  UNION ALL
  SELECT date(d, '+1 day') FROM days
  WHERE d < (SELECT MAX(sale_date) FROM sales)
  LIMIT 1000
),
daily AS (
  SELECT s.sale_date, SUM(s.qty * p.price) AS revenue
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.sale_date
)
SELECT days.d AS sale_date, COALESCE(daily.revenue, 0) AS revenue
FROM days
LEFT JOIN daily ON daily.sale_date = days.d
ORDER BY days.d;
""",
      "The recursive CTE lists every day in the period. The daily CTE has rows only for days with sales. A LEFT JOIN "
      "from the days keeps the empty days, and COALESCE shows them as 0. WITH RECURSIVE is written once even though "
      "only the first CTE is recursive.",
      "Joining with a plain JOIN: the empty days disappear again and the series was built for nothing.",
      ["E14", "H3", "M11"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L11 join: JOIN -> LEFT JOIN": "a sale line with an unknown product adds a NULL price, which SUM ignores; a day with only such lines gets a NULL revenue, which COALESCE turns into the same 0 as a missing day"},
      ordered=True, mysql=DAY_MYSQL),

    P("M3", "Everyone under employee 102",
      "Using a recursive CTE on the employees table, return the emp_id and name of every employee who reports to "
      "employee 102 directly or indirectly (at any depth). Do not include 102 itself.",
      "hr", ["employees"],
      [("104 and 106 have manager_id 102", "104 | Ketaki Jadhav, 106 | Jignesh Trivedi", "Direct reports."),
       ("107 reports to 104, 111 reports to 107", "107 | Kalpesh Desai, 111 | Bhaskar Baruah",
        "Indirect reports are found by repeating the step."),
       ("105 reports to 103", "(not returned)", "That is a different branch of the company.")],
      ["Start with the direct reports of 102 (WHERE manager_id = 102).",
       "The step finds employees whose manager_id is an emp_id already in the CTE.",
       "JOIN team t ON e.manager_id = t.emp_id, with a depth column and WHERE t.depth < 20 as a guard."],
      """
WITH RECURSIVE team(emp_id, name, depth) AS (
  SELECT emp_id, name, 1
  FROM employees
  WHERE manager_id = 102
  UNION ALL
  SELECT e.emp_id, e.name, t.depth + 1
  FROM employees e
  JOIN team t ON e.manager_id = t.emp_id
  WHERE t.depth < 20
)
SELECT emp_id, name
FROM team;
""",
      "The anchor is the direct reports. Each round adds the people who report to someone found in the previous round, "
      "until a round finds nobody. The depth column is not needed for the answer but makes a safe stop condition.",
      "Starting the anchor with WHERE emp_id = 102: then 102 itself appears in the result.",
      ["E17", "H2", "H4"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql=REC_MYSQL),

    P("M4", "Level of every employee",
      "Using a recursive CTE on the employees table, give every employee their level in the company: 1 for anyone with "
      "no manager (manager_id NULL), 2 for their direct reports, and so on. Return emp_id, name and level. Employees "
      "who cannot be reached from a top person are left out.",
      "hr", ["employees"],
      [("101 Soumik Banerjee has no manager", "101 | Soumik Banerjee | 1", "The top of the tree."),
       ("102 and 103 report to 101", "102 | Jignesh Desai | 2, 103 | Anurag Tiwari | 2", "One level down."),
       ("111 reports to 107 who is at level 4", "111 | Bhaskar Baruah | 5", "Level of the manager plus one.")],
      ["Anchor: the people with manager_id IS NULL, at level 1.",
       "Step: an employee's level is the manager's level + 1.",
       "JOIN org o ON e.manager_id = o.emp_id, SELECT o.level + 1, WHERE o.level < 20."],
      """
WITH RECURSIVE org(emp_id, name, level) AS (
  SELECT emp_id, name, 1
  FROM employees
  WHERE manager_id IS NULL
  UNION ALL
  SELECT e.emp_id, e.name, o.level + 1
  FROM employees e
  JOIN org o ON e.manager_id = o.emp_id
  WHERE o.level < 20
)
SELECT emp_id, name, level
FROM org;
""",
      "The recursion walks the tree from the top down, one level per round. An employee whose manager_id points to a "
      "person who does not exist is never joined, so they are not reached.",
      "Writing WHERE manager_id = NULL in the anchor: that comparison is never true, so the CTE is empty.",
      ["E17", "M17", "H1"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql=REC_MYSQL),

    P("M5", "The biggest order",
      "Write a CTE named order_totals giving each order_id in the order_items table its total (sum of qty times price). "
      "Use the CTE twice in one query to return the order_id and total of the order or orders whose total equals the "
      "largest total.",
      "shop", ["order_items"],
      [("order 5004: 2 x 1169 and 4 x 2499", "5004 | 12334", "2338 + 9996 = 12334, the largest total."),
       ("order 5001: 4195", "(not returned)", "Second largest."),
       ("two orders tied for the top", "both rows", "= keeps every order equal to the maximum.")],
      ["You need the totals once to list them and once to find the maximum.",
       "A CTE can appear in the main FROM and again inside a subquery.",
       "WHERE total = (SELECT MAX(total) FROM order_totals)."],
      """
WITH order_totals AS (
  SELECT order_id, SUM(qty * price) AS total
  FROM order_items
  GROUP BY order_id
)
SELECT order_id, total
FROM order_totals
WHERE total = (SELECT MAX(total) FROM order_totals);
""",
      "Without a CTE the grouping query would have to be written twice. With it, the totals are defined once and used "
      "both as the table to read and as the source of the maximum. Ties at the top all come back.",
      "Using ORDER BY total DESC LIMIT 1: a second order with the same top total is lost.",
      ["E13", "M8", "M13"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M6", "Late EMIs per loan",
      "An EMI is late if its paid_date is NULL or after its due_date. Write a CTE counting late EMIs per loan_id in the "
      "emi_payments table, then join it to the loans and customers tables. Return the customer name, loan_id and the "
      "count, named late_count, for loans with at least one late EMI.",
      "banking", ["emi_payments", "loans", "customers"],
      [("loan 2 (Pallabi Kalita): 06-14 and 07-14 unpaid", "Pallabi Kalita | 2 | 2", "Two NULL paid dates."),
       ("loan 1 (Prasanta Sahoo): paid 2024-01-20 for due 2024-01-08", "Prasanta Sahoo | 1 | 1",
        "Paid after the due date once."),
       ("loan 4: paid on or before every due date", "(not returned)", "No late EMI, so no row in the CTE.")],
      ["Count late rows per loan first.",
       "WHERE paid_date IS NULL OR paid_date > due_date, GROUP BY loan_id.",
       "Join the CTE to loans on loan_id, then loans to customers on customer_id."],
      """
WITH late AS (
  SELECT loan_id, COUNT(*) AS late_count
  FROM emi_payments
  WHERE paid_date IS NULL OR paid_date > due_date
  GROUP BY loan_id
)
SELECT c.name, l.loan_id, late.late_count
FROM late
JOIN loans l ON l.loan_id = late.loan_id
JOIN customers c ON c.customer_id = l.customer_id;
""",
      "The CTE does the per-loan counting on its own, and the joins only add names. Comparing ISO dates as text works "
      "because YYYY-MM-DD sorts the same way as the dates.",
      "Forgetting paid_date IS NULL: a NULL paid date makes paid_date > due_date unknown, so unpaid EMIs are not "
      "counted.",
      ["E10", "M18", "H7"],
      [("h1", ""), ("h2", "INSERT INTO emi_payments (loan_id, due_date, paid_date, amount) VALUES (999, '2024-05-01', NULL, 100.0); INSERT INTO loans (loan_id, customer_id, type, amount, interest_rate, tenure_months, start_date, status) VALUES (998, 999, 'personal', 1000.0, 10.0, 12, '2024-04-01', 'active'); INSERT INTO emi_payments (loan_id, due_date, paid_date, amount) VALUES (998, '2024-05-01', NULL, 100.0);"), ("h3", "")],
      equivalent={"L9 join: JOIN -> LEFT JOIN": "an EMI whose loan is unknown gets a NULL customer_id, and the next inner join to customers drops that row anyway"}),

    P("M7", "Money sent and received",
      "Using two CTEs, one with the total successful amount sent per user (sender_id) and one with the total successful "
      "amount received per user (receiver_id) from the transactions table, return every user in the users table with "
      "their name, sent and received, showing 0 when there is none.",
      "upi", ["users", "transactions"],
      [("user 3 sent 29177 + 7196 + 9852, received 500", "Sanket Gaikwad | 46225 | 500", "Successful rows only."),
       ("user 2 sent 2000 (success) plus two failed", "Chaitra Shetty | 2000 | 14937", "Failed payments are ignored."),
       ("user 6: no transactions", "Royston Rodrigues | 0 | 0", "LEFT JOINs keep the user and COALESCE shows 0.")],
      ["Build sent and received as two separate CTEs, each grouped by its own user column.",
       "Start the main query from users so nobody is lost.",
       "users LEFT JOIN sent ... LEFT JOIN received ..., with COALESCE(total, 0)."],
      """
WITH sent AS (
  SELECT sender_id AS user_id, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY sender_id
),
received AS (
  SELECT receiver_id AS user_id, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY receiver_id
)
SELECT u.name,
       COALESCE(s.total, 0) AS sent,
       COALESCE(r.total, 0) AS received
FROM users u
LEFT JOIN sent s ON s.user_id = u.user_id
LEFT JOIN received r ON r.user_id = u.user_id;
""",
      "Each CTE is already one row per user, so joining both to users cannot multiply rows. Joining the raw "
      "transactions table twice instead would pair every sent row with every received row and inflate both sums.",
      "Joining transactions twice and summing: a user with 3 sent and 2 received payments gets each sent amount "
      "counted twice.",
      ["E7", "M10", "M19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M8", "Titles rated above the typical title",
      "Write a CTE giving each title_id in the ratings table its average stars. Using the CTE twice, return the title "
      "name (from the titles table) and its average rounded to 2 decimals, named avg_stars, for titles whose average "
      "is above the average of all the title averages.",
      "streaming", ["ratings", "titles"],
      [("title averages: 1 -> 3.33, 2 -> 4, 3 -> 4.5, 4 -> 1, 5 -> 2.5", "Madurai Midnight Kitchen | 4.5",
        "The average of the five averages is 3.07."),
       ("Paanchvi Manzil Ka Chaukidar: 3, 3, 4", "Paanchvi Manzil Ka Chaukidar | 3.33", "3.33 is above 3.07."),
       ("Godavari Gang Returns: 1 and 4", "(not returned)", "2.5 is below 3.07.")],
      ["First one average per title, then the average of those.",
       "The second number can be a subquery on the same CTE.",
       "WHERE ta.avg_stars > (SELECT AVG(avg_stars) FROM title_avg)."],
      """
WITH title_avg AS (
  SELECT title_id, AVG(stars) AS avg_stars
  FROM ratings
  GROUP BY title_id
)
SELECT t.name, ROUND(ta.avg_stars, 2) AS avg_stars
FROM title_avg ta
JOIN titles t ON t.title_id = ta.title_id
WHERE ta.avg_stars > (SELECT AVG(avg_stars) FROM title_avg);
""",
      "The CTE is read twice: once as the list of titles and once to compute the benchmark. Each title counts once in "
      "the benchmark, however many ratings it has.",
      "Comparing with AVG(stars) over all ratings: titles with many ratings then weigh more in the benchmark.",
      ["M1", "M5", "H10"],
      [("h1", "DELETE FROM ratings; INSERT INTO ratings (user_id, title_id, stars, rated_on) VALUES (1, 1, 3, '2024-01-01'), (1, 2, 4, '2024-01-01'), (2, 3, 5, '2024-01-01');"), ("h2", ""), ("h3", "INSERT INTO ratings (user_id, title_id, stars, rated_on) VALUES (1, 999, 5, '2024-01-01');")]),

    P("M9", "Offers per college, including none",
      "Write a CTE counting offers per college_id (join the offers table to the students table on roll_no). Return "
      "every college in the colleges table with its name and the count, named offer_count, showing 0 for colleges with "
      "no offers.",
      "placements", ["offers", "students", "colleges"],
      [("college 1: 21EC001 has 4 offers, 22ME002 has 2", "Ganga Valley Engineering College | 6", "4 + 2 = 6."),
       ("college 3: 22CS001 has 2, 22ME001 has 1", "Brahmaputra Delta Institute of Technology | 3", "Three offers."),
       ("college 4: no offers", "Coromandel Coast Tech University | 0", "Kept by the LEFT JOIN, shown as 0.")],
      ["Count in a CTE; then start the main query from colleges.",
       "colleges LEFT JOIN the CTE ON college_id.",
       "COALESCE(co.offer_count, 0) turns the missing count into 0."],
      """
WITH college_offers AS (
  SELECT s.college_id, COUNT(*) AS offer_count
  FROM offers o
  JOIN students s ON s.roll_no = o.roll_no
  GROUP BY s.college_id
)
SELECT c.name, COALESCE(co.offer_count, 0) AS offer_count
FROM colleges c
LEFT JOIN college_offers co ON co.college_id = c.college_id;
""",
      "The CTE only has colleges with offers. Starting from colleges and LEFT JOINing keeps the rest with NULL, which "
      "COALESCE shows as 0.",
      "Writing COUNT(*) in the main query after a LEFT JOIN of raw tables: a college with no offers would count 1, "
      "not 0.",
      ["E16", "M20", "H10"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L4 join: JOIN -> LEFT JOIN": "an offer for an unknown roll_no lands in a NULL college_id group, and that group never matches a row of colleges in the final join"}),

    P("M10", "Total spend per patient",
      "Using two CTEs, one summing fee of 'completed' appointments per patient_id and one summing pharmacy_bills amount "
      "per patient_id, return every patient in the patients table with their name and total_spend (both sums added, "
      "with a missing sum counted as 0).",
      "hospital", ["patients", "appointments", "pharmacy_bills"],
      [("patient 2: completed fee 800; bills 2010, 250, 2870", "Sai Kondapalli | 5930", "800 + 5130 = 5930."),
       ("patient 4: no completed visits; bill 5790", "Chaitra Kamath | 5790", "Fees count as 0."),
       ("patient 7: nothing", "Rimjhim Gogoi | 0", "Both sums missing, so 0 + 0.")],
      ["Two CTEs, each one row per patient.",
       "Start from patients and LEFT JOIN both CTEs.",
       "COALESCE(f.total, 0) + COALESCE(ph.total, 0) AS total_spend."],
      """
WITH fees AS (
  SELECT patient_id, SUM(fee) AS total
  FROM appointments
  WHERE status = 'completed'
  GROUP BY patient_id
),
pharmacy AS (
  SELECT patient_id, SUM(amount) AS total
  FROM pharmacy_bills
  GROUP BY patient_id
)
SELECT p.name,
       COALESCE(f.total, 0) + COALESCE(ph.total, 0) AS total_spend
FROM patients p
LEFT JOIN fees f ON f.patient_id = p.patient_id
LEFT JOIN pharmacy ph ON ph.patient_id = p.patient_id;
""",
      "Pre-aggregating each source in its own CTE avoids multiplying rows when both are joined. COALESCE is needed on "
      "each side, because anything + NULL is NULL.",
      "Writing f.total + ph.total without COALESCE: a patient with fees but no pharmacy bill gets NULL instead of the "
      "fee total.",
      ["M7", "E11", "M19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M11", "June lessons, day by day",
      "Using a recursive date series for every day from 2024-06-01 to 2024-06-30, return each day and the number of "
      "rows in the lessons_done table with that done_on date, named lessons, showing 0 for days with none. Columns: "
      "day, lessons. Order by day.",
      "elearning", ["lessons_done"],
      [("2024-06-07: learner 1 finished lesson 4", "2024-06-07 | 1", "One row that day."),
       ("2024-06-01: nothing", "2024-06-01 | 0", "The series supplies the day; the count is 0."),
       ("2024-06-30", "2024-06-30 | 0", "The series ends on the last day of June (30 rows in all).")],
      ["Build the 30 days first.",
       "Anchor '2024-06-01', step date(d, '+1 day'), stop when d reaches '2024-06-30'.",
       "LEFT JOIN a per-day count CTE and use COALESCE(..., 0)."],
      """
WITH RECURSIVE days(d) AS (
  SELECT '2024-06-01'
  UNION ALL
  SELECT date(d, '+1 day') FROM days
  WHERE d < '2024-06-30'
  LIMIT 1000
),
daily AS (
  SELECT done_on, COUNT(*) AS lessons
  FROM lessons_done
  GROUP BY done_on
)
SELECT days.d AS day, COALESCE(daily.lessons, 0) AS lessons
FROM days
LEFT JOIN daily ON daily.done_on = days.d
ORDER BY days.d;
""",
      "The recursive CTE gives exactly one row per June day. The counts are joined on, and the missing days get 0. "
      "Without the series, days with no activity would simply not appear.",
      "Counting with COUNT(*) after LEFT JOINing lessons_done directly to the days: an empty day still counts 1 "
      "(the day row itself). Count a column of lessons_done instead, or pre-aggregate as here.",
      ["M2", "E14", "H5"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql=DAY_MYSQL),

    P("M12", "Top scorer of each team",
      "Write a CTE giving each player their total runs in the batting table along with their team_id and name (from "
      "the players table), and a second CTE with the best total per team. Return the team name (from teams), the "
      "player name and total_runs of each team's top scorer; if players tie, return all of them. Columns: team, "
      "player, total_runs.",
      "cricket", ["batting", "players", "teams"],
      [("Hooghly Tigers: Amrendra Jha 91, Janhavi Kulkarni 33", "Hooghly Tigers | Amrendra Jha | 91",
        "91 is the team best."),
       ("Thar Falcons: Kundan Choudhary 46, Gurleen Gill 14, Smruti Sahoo 12",
        "Thar Falcons | Kundan Choudhary | 46", "46 is the highest."),
       ("Doaba Riders: no batting rows", "(not returned)", "No player of that team batted.")],
      ["First player totals, then the maximum per team, then match the two.",
       "team_best AS (SELECT team_id, MAX(total_runs) AS best FROM player_runs GROUP BY team_id).",
       "Join player_runs to team_best ON team_id AND best = total_runs, then to teams for the name."],
      """
WITH player_runs AS (
  SELECT p.team_id, p.name, SUM(b.runs) AS total_runs
  FROM batting b
  JOIN players p ON p.player_id = b.player_id
  GROUP BY p.player_id, p.team_id, p.name
),
team_best AS (
  SELECT team_id, MAX(total_runs) AS best
  FROM player_runs
  GROUP BY team_id
)
SELECT t.name AS team, pr.name AS player, pr.total_runs
FROM player_runs pr
JOIN team_best tb ON tb.team_id = pr.team_id AND tb.best = pr.total_runs
JOIN teams t ON t.team_id = pr.team_id;
""",
      "player_runs is used twice: once to find each team's best and once to find who reached it. Joining on both "
      "team_id and the total returns every player who ties for the top.",
      "Joining team_best only on the total: a player from another team with the same total would be matched too.",
      ["E6", "M5", "H9"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L4 join: JOIN -> LEFT JOIN": "a batting row with an unknown player gets a NULL team_id, and the join to team_best on team_id never matches NULL, so the row is dropped anyway"}),

    P("M13", "Busier-than-average trains",
      "Write a CTE counting bookings per train_no in the bookings table (in place of a subquery in FROM). Return the "
      "train name (from the trains table) and the count, named booking_count, for trains whose count is above the "
      "average count per train in that CTE.",
      "trains", ["bookings", "trains"],
      [("counts: 41011 -> 5, 41027 -> 4, 41043 -> 4, 41059 -> 1", "Thar Sunrise Express | 5",
        "The average of 5, 4, 4, 1 is 3.5."),
       ("41027 Kaveri Breeze Express: 4", "Kaveri Breeze Express | 4", "4 is above 3.5."),
       ("41065 Malabar Coastline Express: no bookings", "(not returned)",
        "It has no row in the CTE, so it is not part of the average either.")],
      ["Without a CTE you would write the grouping query inside FROM ( ... ) and again in the WHERE.",
       "With a CTE, name it once: per_train.",
       "WHERE pt.booking_count > (SELECT AVG(booking_count) FROM per_train)."],
      """
WITH per_train AS (
  SELECT train_no, COUNT(*) AS booking_count
  FROM bookings
  GROUP BY train_no
)
SELECT t.name, pt.booking_count
FROM per_train pt
JOIN trains t ON t.train_no = pt.train_no
WHERE pt.booking_count > (SELECT AVG(booking_count) FROM per_train);
""",
      "A derived table can be used only where it is written; a CTE has a name and can be read both in FROM and in the "
      "WHERE subquery. That removes the copy-paste of the grouping query.",
      "Computing the average as COUNT(*) / COUNT(DISTINCT train_no) over the trains table: trains with no bookings "
      "then pull the average down.",
      ["M5", "M8", "E5"],
      [("h1", "DELETE FROM bookings; INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES ('P1', 41011, 'Asha Rao', 30, 'SL', '2024-05-01', 'CNF'), ('P2', 41011, 'Ravi Nair', 31, 'SL', '2024-05-01', 'CNF'), ('P3', 41011, 'Meena Iyer', 32, 'SL', '2024-05-01', 'CNF'), ('P4', 41027, 'Kiran Das', 33, 'SL', '2024-05-01', 'CNF'), ('P5', 41043, 'Uma Sen', 34, 'SL', '2024-05-01', 'CNF'), ('P6', 41043, 'Anil Roy', 35, 'SL', '2024-05-01', 'CNF');"), ("h2", ""), ("h3", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES ('X1', 99999, 'Asha Rao', 30, 'SL', '2024-05-01', 'CNF'), ('X2', 99999, 'Ravi Nair', 30, 'SL', '2024-05-01', 'CNF'), ('X3', 99999, 'Meena Iyer', 30, 'SL', '2024-05-01', 'CNF'), ('X4', 99999, 'Kiran Das', 30, 'SL', '2024-05-01', 'CNF'), ('X5', 99999, 'Uma Sen', 30, 'SL', '2024-05-01', 'CNF'), ('X6', 99999, 'Anil Roy', 30, 'SL', '2024-05-01', 'CNF'), ('X7', 99999, 'Joy Pal', 30, 'SL', '2024-05-01', 'CNF'), ('X8', 99999, 'Lata Jain', 30, 'SL', '2024-05-01', 'CNF'), ('X9', 99999, 'Om Puri', 30, 'SL', '2024-05-01', 'CNF'), ('X10', 99999, 'Ira Sen', 30, 'SL', '2024-05-01', 'CNF');")]),

    P("M14", "Quantity histogram with gaps",
      "Using a recursive CTE for the numbers 1 up to the largest qty in the sales table, return each number as qty and "
      "how many sales rows have exactly that qty, named lines, showing 0 for quantities never sold. Order by qty.",
      "kirana", ["sales"],
      [("qty 1 appears on 7 sale lines", "1 | 7", "Seven lines sold a single unit."),
       ("no line has qty 4 or 5", "4 | 0, 5 | 0", "The number series supplies the missing quantities."),
       ("largest qty is 6, on 2 lines", "6 | 2", "The series ends at the largest quantity.")],
      ["First make the numbers 1..max(qty), then count lines for each.",
       "A second CTE can count rows per qty with GROUP BY qty.",
       "nums LEFT JOIN that CTE ON qty = n, COALESCE(lines, 0)."],
      """
WITH RECURSIVE nums(n) AS (
  SELECT 1
  UNION ALL
  SELECT n + 1 FROM nums
  WHERE n < (SELECT MAX(qty) FROM sales)
),
per_qty AS (
  SELECT qty, COUNT(*) AS lines
  FROM sales
  GROUP BY qty
)
SELECT nums.n AS qty, COALESCE(per_qty.lines, 0) AS lines
FROM nums
LEFT JOIN per_qty ON per_qty.qty = nums.n
ORDER BY nums.n;
""",
      "A number series works for numbers the way a date series works for days: it lists every value, so the gaps show "
      "up as 0 after a LEFT JOIN.",
      "Grouping the sales table alone: quantities that were never sold are missing instead of showing 0.",
      ["E4", "M2", "M15"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql=REC_MYSQL),

    P("M15", "Successful payments per month",
      "Using a recursive series of months from the month of the earliest txn_time to the month of the latest txn_time "
      "in the transactions table, return each month as 'YYYY-MM' (named month) and the number of 'success' "
      "transactions in it (named txns), showing 0 for months without any. Order by month.",
      "upi", ["transactions"],
      [("first transaction 2024-03-13, last 2025-06-28", "16 rows, 2024-03 to 2025-06",
        "Every month in between appears once."),
       ("October 2024: txns 5, 6, 7, all success", "2024-10 | 3", "Three successful payments."),
       ("2024-07: only txn 4, which failed", "2024-07 | 0", "Failed payments do not count.")],
      ["Build month starts with date(..., 'start of month') and step with '+1 month'.",
       "Count successful transactions per strftime('%Y-%m', txn_time) in a second CTE.",
       "LEFT JOIN the counts on the month text and COALESCE to 0."],
      """
WITH RECURSIVE months(m) AS (
  SELECT date(MIN(txn_time), 'start of month') FROM transactions
  UNION ALL
  SELECT date(m, '+1 month') FROM months
  WHERE m < (SELECT date(MAX(txn_time), 'start of month') FROM transactions)
  LIMIT 1000
),
monthly AS (
  SELECT strftime('%Y-%m', txn_time) AS ym, COUNT(*) AS txns
  FROM transactions
  WHERE status = 'success'
  GROUP BY ym
)
SELECT strftime('%Y-%m', months.m) AS month, COALESCE(monthly.txns, 0) AS txns
FROM months
LEFT JOIN monthly ON monthly.ym = strftime('%Y-%m', months.m)
ORDER BY month;
""",
      "Stepping from the first day of a month by '+1 month' always lands on the first of the next month, so the series "
      "never skips. The month text then matches the counts CTE.",
      "Stepping from the raw first timestamp (say the 31st) by '+1 month': SQLite normalises 31 February into March, "
      "and a month can be skipped.",
      ["M2", "H6", "M14"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql=MONTH_MYSQL),

    P("M16", "Revenue and returns per product",
      "Using one CTE with revenue per product_id from the order_items table (sum of qty times price) and another with "
      "the number of rows per product_id in the returns table, return the product name (from products), revenue and "
      "returns (0 when none) for every product that has been ordered.",
      "shop", ["order_items", "returns", "products"],
      [("Kolhapuri Chappal: lines 2 x 599, 4 x 799, 1 x 599; 2 returns", "Kolhapuri Chappal | 4993 | 2",
        "1198 + 3196 + 599 = 4993."),
       ("Steel Pressure Cooker 5L: 4 x 2499; no returns", "Steel Pressure Cooker 5L | 9996 | 0",
        "LEFT JOIN gives 0 returns."),
       ("Bluetooth Earbuds: never ordered", "(not returned)", "Not in the revenue CTE.")],
      ["Two CTEs, each grouped by product_id.",
       "Join revenue to products, and LEFT JOIN the returns CTE.",
       "COALESCE(rt.return_count, 0)."],
      """
WITH revenue AS (
  SELECT product_id, SUM(qty * price) AS total
  FROM order_items
  GROUP BY product_id
),
returned AS (
  SELECT product_id, COUNT(*) AS return_count
  FROM returns
  GROUP BY product_id
)
SELECT p.name, r.total AS revenue, COALESCE(rt.return_count, 0) AS returns
FROM revenue r
JOIN products p ON p.product_id = r.product_id
LEFT JOIN returned rt ON rt.product_id = r.product_id;
""",
      "Each CTE collapses its table to one row per product, so the joins cannot double anything. The LEFT JOIN keeps "
      "products that were never returned.",
      "Joining order_items to returns before grouping: every order line is paired with every return of that product, "
      "and the revenue is counted several times.",
      ["E13", "M7", "M10"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M17", "Headcount per level",
      "Using a recursive CTE that gives every employee in the employees table a level (1 for those with no manager, "
      "then +1 per step down), return each level and the number of employees at it, named headcount. Order by level.",
      "hr", ["employees"],
      [("101 has no manager", "1 | 1", "Only one person at the top."),
       ("102 and 103 report to 101", "2 | 2", "Two people one step below."),
       ("111 and 112 are five levels down", "5 | 2", "The deepest level.")],
      ["First give every employee a level (see the org-chart pattern), then group.",
       "The recursive CTE only needs emp_id and level.",
       "SELECT level, COUNT(*) FROM org GROUP BY level ORDER BY level."],
      """
WITH RECURSIVE org(emp_id, level) AS (
  SELECT emp_id, 1
  FROM employees
  WHERE manager_id IS NULL
  UNION ALL
  SELECT e.emp_id, o.level + 1
  FROM employees e
  JOIN org o ON e.manager_id = o.emp_id
  WHERE o.level < 20
)
SELECT level, COUNT(*) AS headcount
FROM org
GROUP BY level
ORDER BY level;
""",
      "A recursive CTE can be aggregated like any other table once it is built. Here it supplies the level and the "
      "outer query counts people per level.",
      "Counting manager_id values per manager instead: that gives team sizes, not how deep each person sits.",
      ["M4", "H2", "H4"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql=REC_MYSQL),

    P("M18", "Big borrowers and their accounts",
      "Write one CTE with each customer_id whose loans in the loans table add up to more than 1000000 (any status), "
      "and another counting accounts per customer_id in the accounts table. Return the customer name (from customers), "
      "total_loans and accounts (0 when none).",
      "banking", ["loans", "accounts", "customers"],
      [("customer 3: loans 2500000 and 520000", "Prasanta Sahoo | 3020000 | 1", "One FD account."),
       ("customer 1: loans 510000 and 2150000; 4 accounts", "Pallabi Kalita | 2660000 | 4", "Above 10 lakh."),
       ("customer 2: loans 580000 and 120000", "(not returned)", "700000 is not above 1000000.")],
      ["Filter the loan totals inside the first CTE with HAVING.",
       "Count accounts in a second CTE.",
       "Join borrowed to customers, LEFT JOIN the account counts, COALESCE to 0."],
      """
WITH borrowed AS (
  SELECT customer_id, SUM(amount) AS total_loans
  FROM loans
  GROUP BY customer_id
  HAVING SUM(amount) > 1000000
),
acct AS (
  SELECT customer_id, COUNT(*) AS accounts
  FROM accounts
  GROUP BY customer_id
)
SELECT c.name, b.total_loans, COALESCE(a.accounts, 0) AS accounts
FROM borrowed b
JOIN customers c ON c.customer_id = b.customer_id
LEFT JOIN acct a ON a.customer_id = b.customer_id;
""",
      "The first CTE aggregates and filters in one go, so only big borrowers come out of it. The second CTE adds the "
      "account count, with a LEFT JOIN so a borrower with no accounts still appears.",
      "Joining loans and accounts directly and then summing: a customer with 4 accounts has every loan counted 4 "
      "times.",
      ["E10", "M6", "M16"],
      [("h1", ""), ("h2", "INSERT INTO customers (customer_id, name, city, pan_last4, credit_score, joined_on) VALUES (901, 'Asha Rao', 'Pune', '1111', 700, '2024-01-01'); INSERT INTO loans (loan_id, customer_id, type, amount, interest_rate, tenure_months, start_date, status) VALUES (901, 901, 'home', 1000000.0, 9.0, 120, '2024-01-01', 'active');"), ("h3", "INSERT INTO loans (loan_id, customer_id, type, amount, interest_rate, tenure_months, start_date, status) VALUES (902, 999, 'home', 5000000.0, 9.0, 120, '2024-01-01', 'active');")]),

    P("M19", "Viewers: minutes and ratings",
      "Using one CTE with total minutes_watched per user_id from the watch_history table and another with the number "
      "of ratings per user_id from the ratings table, return the name (from users), minutes and ratings (0 when none) "
      "of every user who has watched something.",
      "streaming", ["watch_history", "ratings", "users"],
      [("user 4 Barnali Bora: 25 + 128 + 52 + 45 + 111 minutes; 1 rating", "Barnali Bora | 361 | 1",
        "Minutes add up to 361."),
       ("user 3 Bhaskar Baruah: 30 + 27 minutes; 3 ratings", "Bhaskar Baruah | 57 | 3", "Three ratings."),
       ("user 6 Nagesh Shetty: watched nothing", "(not returned)", "Not in the watched CTE.")],
      ["Two CTEs, each one row per user.",
       "Start from the watched CTE, join users for the name, LEFT JOIN the ratings CTE.",
       "COALESCE(r.ratings, 0)."],
      """
WITH watched AS (
  SELECT user_id, SUM(minutes_watched) AS minutes
  FROM watch_history
  GROUP BY user_id
),
rated AS (
  SELECT user_id, COUNT(*) AS ratings
  FROM ratings
  GROUP BY user_id
)
SELECT u.name, w.minutes, COALESCE(r.ratings, 0) AS ratings
FROM watched w
JOIN users u ON u.user_id = w.user_id
LEFT JOIN rated r ON r.user_id = w.user_id;
""",
      "Aggregating each table in its own CTE gives one row per user on both sides, so joining them is safe. The LEFT "
      "JOIN keeps viewers who never rated.",
      "Joining watch_history to ratings and then summing minutes: each view is repeated once per rating.",
      ["M7", "M10", "E9"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M20", "Delivery partners' record",
      "Write a CTE with, per partner_id, the number of 'delivered' orders in the orders table and their average amount. "
      "Return every partner in the delivery_partners table with their name, deliveries (0 when none) and avg_amount "
      "rounded to 2 decimals (NULL when none).",
      "food", ["orders", "delivery_partners"],
      [("partner 2 Sharon Fernandes: delivered 349, 1609, 499, 480", "Sharon Fernandes | 4 | 734.25",
        "2937 / 4 = 734.25."),
       ("partner 3 Naveen Naidu: delivered 1783", "Naveen Naidu | 1 | 1783", "One delivery."),
       ("partner 4 Harjeet Grewal: no orders", "Harjeet Grewal | 0 | NULL", "Kept by the LEFT JOIN.")],
      ["Aggregate the delivered orders per partner in the CTE.",
       "Start from delivery_partners and LEFT JOIN the CTE.",
       "COALESCE(d.deliveries, 0) and ROUND(d.avg_amount, 2)."],
      """
WITH done AS (
  SELECT partner_id, COUNT(*) AS deliveries, AVG(amount) AS avg_amount
  FROM orders
  WHERE status = 'delivered'
  GROUP BY partner_id
)
SELECT dp.name, COALESCE(d.deliveries, 0) AS deliveries, ROUND(d.avg_amount, 2) AS avg_amount
FROM delivery_partners dp
LEFT JOIN done d ON d.partner_id = dp.partner_id;
""",
      "The CTE holds one row per partner who delivered something. A LEFT JOIN from the partners table keeps everyone; "
      "a missing count is shown as 0 but a missing average stays NULL, since there is nothing to average.",
      "Putting WHERE status = 'delivered' in the main query after a LEFT JOIN of the raw orders: partners with no "
      "delivered orders are filtered out.",
      ["E16", "M9", "M1"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    # ------------------------------------------------------------------ HARD
    P("H1", "Reporting path strings",
      "Using a recursive CTE on the employees table, build for every employee reachable from a top person (manager_id "
      "NULL) a path of names from the top down to them, joined with ' > '. Return emp_id and path, ordered by emp_id.",
      "hr", ["employees"],
      [("101 Soumik Banerjee is the top", "101 | Soumik Banerjee", "The path of the top person is just their name."),
       ("104 Ketaki Jadhav reports to 102 who reports to 101",
        "104 | Soumik Banerjee > Jignesh Desai > Ketaki Jadhav", "The manager's path plus ' > ' and the name."),
       ("111 is five levels down",
        "111 | Soumik Banerjee > Jignesh Desai > Ketaki Jadhav > Kalpesh Desai > Bhaskar Baruah",
        "Each round appends one more name.")],
      ["Carry the path as a column of the CTE.",
       "Anchor: the name of each top person. Step: the parent row's path || ' > ' || the employee's name.",
       "SELECT e.emp_id, p.path || ' > ' || e.name, p.depth + 1 FROM employees e JOIN paths p ON e.manager_id = "
       "p.emp_id WHERE p.depth < 20."],
      """
WITH RECURSIVE paths(emp_id, path, depth) AS (
  SELECT emp_id, name, 1
  FROM employees
  WHERE manager_id IS NULL
  UNION ALL
  SELECT e.emp_id, p.path || ' > ' || e.name, p.depth + 1
  FROM employees e
  JOIN paths p ON e.manager_id = p.emp_id
  WHERE p.depth < 20
)
SELECT emp_id, path
FROM paths
ORDER BY emp_id;
""",
      "A recursive CTE can carry any value down the tree, not just a level. Each employee inherits the path of their "
      "manager and adds their own name, so the path shows the whole chain of command.",
      "Building the path as e.name || ' > ' || p.path: the names come out bottom-up, the reverse of what was asked.",
      ["M4", "E17", "H5"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql="MySQL 8+: use CONCAT(p.path, ' > ', e.name), and CAST the anchor's name AS CHAR(1000) "
                          "so the column is wide enough for long paths."),

    P("H2", "Total reports per manager",
      "For every employee in the employees table who has anyone under them, count all the people below them at any "
      "depth (direct and indirect reports). Return emp_id, name and the count, named total_reports, ordered by "
      "total_reports from highest to lowest, then by emp_id.",
      "hr", ["employees"],
      [("101 is above everyone else", "101 | Soumik Banerjee | 11", "All 11 other employees roll up to 101."),
       ("102's tree: 104, 106, 107, 109, 110, 111", "102 | Jignesh Desai | 6", "Two direct reports, four indirect."),
       ("111 manages no one", "(not returned)", "No one is below 111.")],
      ["Build pairs (boss, someone below the boss) recursively.",
       "Anchor: every (manager_id, emp_id) pair. Step: if X is below boss B and Y reports to X, then Y is below B.",
       "Then GROUP BY boss and COUNT(*); join employees for the boss's name."],
      """
WITH RECURSIVE under(boss_id, emp_id, depth) AS (
  SELECT manager_id, emp_id, 1
  FROM employees
  WHERE manager_id IS NOT NULL
  UNION ALL
  SELECT u.boss_id, e.emp_id, u.depth + 1
  FROM employees e
  JOIN under u ON e.manager_id = u.emp_id
  WHERE u.depth < 20
)
SELECT m.emp_id, m.name, COUNT(*) AS total_reports
FROM under u
JOIN employees m ON m.emp_id = u.boss_id
GROUP BY m.emp_id, m.name
ORDER BY total_reports DESC, m.emp_id;
""",
      "The CTE keeps the boss fixed while walking down, so it produces one row for every (boss, person below) pair in "
      "the company. Counting rows per boss gives the size of each subtree. The join to employees drops manager ids "
      "that do not belong to a real employee.",
      "Counting only rows where manager_id = boss: that gives direct reports and misses everyone further down.",
      ["M3", "H4", "M17"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql=REC_MYSQL),

    P("H3", "Running revenue, step by step",
      "Using a recursive CTE that moves one day at a time from the earliest to the latest sale_date in the sales "
      "table, return every date and the running total of revenue up to and including that day (revenue = qty times "
      "the price from products; days with no sales add 0). Columns: sale_date, running_revenue. Order by sale_date. "
      "Do not use window functions.",
      "kirana", ["sales", "products"],
      [("2025-03-01 revenue 254, 2025-03-02 revenue 308", "2025-03-01 | 254, 2025-03-02 | 562", "254 + 308 = 562."),
       ("2025-03-04: no sales", "2025-03-04 | 5312", "Nothing is added, so the total stays the same."),
       ("2025-03-05 revenue 728", "2025-03-05 | 6040", "5312 + 728 = 6040.")],
      ["First a CTE with revenue per day.",
       "The recursive CTE carries (day, total): the next row is (day + 1, total + that day's revenue or 0).",
       "Anchor: MIN(sale_date) with its revenue. Step: date(r.d, '+1 day'), r.total + COALESCE((SELECT revenue FROM "
       "daily WHERE sale_date = date(r.d, '+1 day')), 0)."],
      """
WITH RECURSIVE daily AS (
  SELECT s.sale_date, SUM(s.qty * p.price) AS revenue
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.sale_date
),
running(d, total) AS (
  SELECT sale_date, revenue
  FROM daily
  WHERE sale_date = (SELECT MIN(sale_date) FROM daily)
  UNION ALL
  SELECT date(r.d, '+1 day'),
         r.total + COALESCE((SELECT revenue FROM daily WHERE sale_date = date(r.d, '+1 day')), 0)
  FROM running r
  WHERE r.d < (SELECT MAX(sale_date) FROM daily)
  LIMIT 1000
)
SELECT d AS sale_date, total AS running_revenue
FROM running
ORDER BY d;
""",
      "Each recursive round knows the previous day's total, so adding one day's revenue gives the next total. Walking "
      "the calendar day by day also fills days without sales. This is a natural use of recursion; window functions "
      "(next topic) do the same job more simply when every day already has a row.",
      "Stepping only through days that have sales (joining daily in the step): the walk stops at the first day "
      "without sales.",
      ["M2", "E14", "H5"],
      [("h1", ""), ("h2", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) SELECT 99001, 999, 1, date(MIN(sale_date), '-1 day'), 'cash' FROM sales;"), ("h3", "")],
      ordered=True, mysql=DAY_MYSQL),

    P("H4", "Team size and cost under each department head",
      "A department head here is anyone whose manager is a top person (manager_id NULL). For each head, count their "
      "whole team, themselves included plus everyone below them at any depth, and add up the team's salaries. Return "
      "the head's name, team_size and team_salary, ordered by team_salary from highest to lowest, then by name.",
      "hr", ["employees"],
      [("102 Jignesh Desai and 6 people under him", "Jignesh Desai | 7 | 12950000",
        "3500000 + 2200000 + 2200000 + 1400000 + 1400000 + 1300000 + 950000."),
       ("103 Anurag Tiwari, 105, 108, 112", "Anurag Tiwari | 4 | 7562500", "Four people in the team."),
       ("101 is the top person, not a head", "(not returned)", "Heads are the people directly below the top.")],
      ["Anchor: each head paired with themselves (head_id = emp_id).",
       "Step: carry head_id down to the employees whose manager is in the CTE.",
       "Group by head_id: COUNT(*) and SUM(salary)."],
      """
WITH RECURSIVE team(head_id, emp_id, salary, depth) AS (
  SELECT e.emp_id, e.emp_id, e.salary, 1
  FROM employees e
  JOIN employees boss ON boss.emp_id = e.manager_id
  WHERE boss.manager_id IS NULL
  UNION ALL
  SELECT t.head_id, e.emp_id, e.salary, t.depth + 1
  FROM employees e
  JOIN team t ON e.manager_id = t.emp_id
  WHERE t.depth < 20
)
SELECT h.name, COUNT(*) AS team_size, SUM(t.salary) AS team_salary
FROM team t
JOIN employees h ON h.emp_id = t.head_id
GROUP BY t.head_id, h.name
ORDER BY team_salary DESC, h.name;
""",
      "The anchor finds the heads by a self join (their manager has no manager). The recursion keeps head_id fixed as it "
      "walks down, so every row says which head a person rolls up to. Grouping by head gives team size and cost.",
      "Starting the anchor from the direct reports of each head instead of the head: the head's own salary and the "
      "head themselves are left out of the team.",
      ["H2", "M3", "M17"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L14 join: JOIN -> LEFT JOIN": "head_id is always an emp_id taken from the employees table in the anchor, so every team row finds its head"},
      ordered=True, mysql=REC_MYSQL),

    P("H5", "Patients in hospital each day of May 2025",
      "Using a recursive date series for every day from 2025-05-01 to 2025-05-31, return each day and the number of "
      "admissions in the admissions table that cover it, named in_hospital. An admission covers a day if admit_date "
      "is on or before the day and the patient has not yet left: discharge_date is NULL or after the day. Columns: "
      "day, in_hospital. Order by day.",
      "hospital", ["admissions"],
      [("admission 5: admitted 2025-04-06, not discharged", "2025-05-01 | 1", "Still in hospital all of May."),
       ("admission 1: 2025-05-12 to 2025-05-21", "2025-05-12 | 2 ... 2025-05-20 | 2, 2025-05-21 | 1",
        "Counted from the admit day up to the day before discharge."),
       ("admission 2: admitted 2025-05-28", "2025-05-28 | 2", "Joins the count on its admit day.")],
      ["Build the 31 days, then attach admissions with a range condition instead of equality.",
       "LEFT JOIN admissions a ON a.admit_date <= d AND (a.discharge_date IS NULL OR a.discharge_date > d).",
       "COUNT(a.admission_id), not COUNT(*), so days with nobody show 0; GROUP BY the day."],
      """
WITH RECURSIVE days(d) AS (
  SELECT '2025-05-01'
  UNION ALL
  SELECT date(d, '+1 day') FROM days
  WHERE d < '2025-05-31'
  LIMIT 1000
)
SELECT days.d AS day, COUNT(a.admission_id) AS in_hospital
FROM days
LEFT JOIN admissions a
  ON a.admit_date <= days.d
 AND (a.discharge_date IS NULL OR a.discharge_date > days.d)
GROUP BY days.d
ORDER BY days.d;
""",
      "The date series gives one row per day; the join condition matches every admission whose stay covers that day. "
      "A patient discharged on a day is not counted that day. COUNT of a column from admissions is 0 for days with "
      "no match because the LEFT JOIN puts NULL there.",
      "Using COUNT(*): a day with nobody in hospital still has one joined row (with NULLs) and is counted as 1.",
      ["M11", "M2", "H3"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True, mysql=DAY_MYSQL),

    P("H6", "Months with no deliveries",
      "Using a recursive series of months from the month of the earliest order_time to the month of the latest "
      "order_time in the orders table (orders of any status), return each month, as 'YYYY-MM' named month, in which "
      "there was no order with status 'delivered'. Order by month.",
      "food", ["orders"],
      [("orders run from 2024-06 to 2025-05", "12 months in the series", "Every month between the first and last."),
       ("2024-08: orders 2 (cancelled), 3 and 4 (pending)", "2024-08", "Orders exist, but none was delivered."),
       ("2024-07: no orders at all", "2024-07", "An empty month also has no delivery.")],
      ["Build the month series first, starting from the first of the month.",
       "Then list the months that had a delivered order in a second CTE.",
       "Keep the series months whose 'YYYY-MM' is NOT IN the delivered months."],
      """
WITH RECURSIVE months(m) AS (
  SELECT date(MIN(order_time), 'start of month') FROM orders
  UNION ALL
  SELECT date(m, '+1 month') FROM months
  WHERE m < (SELECT date(MAX(order_time), 'start of month') FROM orders)
  LIMIT 1000
),
delivered_months AS (
  SELECT DISTINCT strftime('%Y-%m', order_time) AS ym
  FROM orders
  WHERE status = 'delivered'
)
SELECT strftime('%Y-%m', m) AS month
FROM months
WHERE strftime('%Y-%m', m) NOT IN (SELECT ym FROM delivered_months)
ORDER BY month;
""",
      "The series lists every month in the range, including ones with no orders at all. Removing the months that "
      "appear in delivered_months leaves the gaps. NOT IN is safe here because ym is never NULL.",
      "Grouping orders by month and keeping groups with no delivered order: months with no orders at all have no group "
      "and are missed.",
      ["M15", "M2", "H5"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L9 distinct: DISTINCT -> ": "the CTE is only used with NOT IN, and repeated month values do not change what NOT IN finds"},
      ordered=True, mysql=MONTH_MYSQL),

    P("H7", "EMI schedule for short loans",
      "For every loan in the loans table with tenure_months of 12 or less, generate its schedule with a recursive CTE: "
      "installment_no from 1 to tenure_months and due_date = start_date plus installment_no months. Show the paid_date "
      "from the emi_payments table where a row exists for that loan and due date (NULL otherwise). Columns: loan_id, "
      "installment_no, due_date, paid_date. Order by loan_id, then installment_no.",
      "banking", ["loans", "emi_payments"],
      [("loan 3 starts 2024-07-08, 12 months", "3 | 1 | 2024-08-08 | 2024-08-08", "One month after the start."),
       ("loan 6: installment 1 due 2024-08-28 paid 2024-09-09", "6 | 1 | 2024-08-28 | 2024-09-09",
        "The paid date comes from emi_payments."),
       ("loan 6 installment 3 due 2024-10-28: no EMI row", "6 | 3 | 2024-10-28 | NULL", "Not paid yet.")],
      ["Recursion can run per row: carry loan_id, start_date and tenure in the CTE with a counter n.",
       "Anchor n = 1 for each short loan; step n + 1 while n < tenure.",
       "due_date = date(start_date, '+' || n || ' months'); LEFT JOIN emi_payments on loan_id and that due date."],
      """
WITH RECURSIVE schedule(loan_id, start_date, tenure, n) AS (
  SELECT loan_id, start_date, tenure_months, 1
  FROM loans
  WHERE tenure_months <= 12
  UNION ALL
  SELECT loan_id, start_date, tenure, n + 1
  FROM schedule
  WHERE n < tenure
)
SELECT s.loan_id, s.n AS installment_no,
       date(s.start_date, '+' || s.n || ' months') AS due_date,
       e.paid_date
FROM schedule s
LEFT JOIN emi_payments e
  ON e.loan_id = s.loan_id
 AND e.due_date = date(s.start_date, '+' || s.n || ' months')
ORDER BY s.loan_id, s.n;
""",
      "The anchor has one row per short loan; each round adds the next installment for every loan that still has "
      "some left, so each loan stops at its own tenure. Building the modifier text '+3 months' from n gives the due "
      "date, and the LEFT JOIN shows which installments have a payment row.",
      "Computing due dates as date(d, '+1 month') from the previous due date: a loan starting on the 31st drifts after "
      "a short month. Adding n months to the start date avoids the drift.",
      ["E4", "M6", "M15"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL 8+: DATE_ADD(s.start_date, INTERVAL s.n MONTH) instead of building the '+n months' text."),

    P("H8", "Longest daily streak",
      "A streak is a run of consecutive calendar days on which a learner finished at least one lesson (lessons_done "
      "table). Using a recursive CTE (no window functions), return each learner_id that has any lessons and the length "
      "of their longest streak in days, named longest_streak.",
      "elearning", ["lessons_done"],
      [("learner 1: 2024-04-05, 04-06, 05-07, 06-07", "1 | 2", "04-05 and 04-06 are back to back."),
       ("learner 2: 06-23 and 06-24 among others", "2 | 2", "Two days in a row."),
       ("learner 4: 05-20 and 06-20", "4 | 1", "No two days touch, so the longest streak is 1.")],
      ["Work with distinct (learner, day) pairs first.",
       "Start a streak on a day whose previous day has no lesson; extend it while the next day has one.",
       "Anchor: NOT EXISTS (same learner, day = date(d, '-1 day')). Step: JOIN on day = date(s.d, '+1 day'), len + 1. "
       "Then MAX(len) per learner."],
      """
WITH RECURSIVE active AS (
  SELECT DISTINCT learner_id, done_on AS d
  FROM lessons_done
),
streak(learner_id, d, len) AS (
  SELECT a.learner_id, a.d, 1
  FROM active a
  WHERE NOT EXISTS (
    SELECT 1 FROM active b
    WHERE b.learner_id = a.learner_id AND b.d = date(a.d, '-1 day')
  )
  UNION ALL
  SELECT s.learner_id, a.d, s.len + 1
  FROM streak s
  JOIN active a ON a.learner_id = s.learner_id AND a.d = date(s.d, '+1 day')
  WHERE s.len < 1000
)
SELECT learner_id, MAX(len) AS longest_streak
FROM streak
GROUP BY learner_id;
""",
      "Each streak starts on a day with no activity the day before. The recursion follows it forward one day at a "
      "time, counting its length, and stops when the next day has no lesson. DISTINCT first keeps one row per learner "
      "and day, so a day with two lessons does not repeat every streak.",
      "Writing a.d = s.d + 1 instead of date(s.d, '+1 day'): adding a number to a text date gives a number, which "
      "never equals a date string, so every streak stays at length 1.",
      ["E12", "M11", "H3"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="MySQL 8+: DATE_SUB(a.d, INTERVAL 1 DAY) and DATE_ADD(s.d, INTERVAL 1 DAY) for the day steps.",
      equivalent={"L2 distinct: DISTINCT -> ": "duplicate (learner, day) rows only repeat streak rows with the same lengths, so MAX(len) is unchanged", "L16 cmp: < -> <=": "len < 1000 is only a guard against runaway recursion; no streak is anywhere "
                                       "near 1000 days long"}),

    P("H9", "Win percentage per team",
      "Using chained CTEs, list each team's appearances in the matches table (as team1 or team2, with the match "
      "winner), then each team's matches played and won. Return the team name (from teams), played, won and the win "
      "percentage rounded to 2 decimals, named win_pct, for teams that played at least once. Order by win_pct from "
      "highest to lowest, then by name.",
      "cricket", ["matches", "teams"],
      [("Hooghly Tigers played matches 1, 2, 4, 5, 6 and won 1, 5, 6", "Hooghly Tigers | 5 | 3 | 60",
        "3 out of 5."),
       ("Thar Falcons played 1, 2, 3, 6 and won 2, 3", "Thar Falcons | 4 | 2 | 50", "2 out of 4."),
       ("match 4 has no winner", "counts as played, not won", "Both teams get a played match.")],
      ["A team can be in team1 or team2, so stack both columns with UNION ALL in the first CTE.",
       "Second CTE: COUNT(*) as played and SUM(CASE WHEN winner = team_id THEN 1 ELSE 0 END) as won.",
       "ROUND(100.0 * won / played, 2); the 100.0 avoids integer division."],
      """
WITH appearances AS (
  SELECT team1 AS team_id, winner FROM matches
  UNION ALL
  SELECT team2, winner FROM matches
),
record AS (
  SELECT team_id,
         COUNT(*) AS played,
         SUM(CASE WHEN winner = team_id THEN 1 ELSE 0 END) AS won
  FROM appearances
  GROUP BY team_id
)
SELECT t.name, r.played, r.won, ROUND(100.0 * r.won / r.played, 2) AS win_pct
FROM record r
JOIN teams t ON t.team_id = r.team_id
ORDER BY win_pct DESC, t.name;
""",
      "The first CTE turns each match into two rows, one per team, so every appearance is counted. The second CTE "
      "counts played and won per team. A NULL winner never equals a team id, so no-result matches count as played "
      "only.",
      "Writing 100 * won / played: integer division turns 2 out of 3 into 66 instead of 66.67.",
      ["E18", "M12", "M7"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True),

    P("H10", "Students beating their college average",
      "Using chained CTEs: take each student's best offer (highest ctc_lpa in the offers table), attach their "
      "college_id from the students table, then compute the average best offer per college. Return the student name, "
      "their best_ctc and their college's average rounded to 2 decimals, named college_avg, for students whose best "
      "offer is above their college's average.",
      "placements", ["offers", "students"],
      [("college 3: 22CS001 best 27.2, 22ME001 best 15.1", "Kalpesh Shah | 27.2 | 21.15",
        "The average of 27.2 and 15.1 is 21.15."),
       ("college 1: 21EC001 best 12.2, 22ME002 best 12.0", "Aswathy Menon | 12.2 | 12.1",
        "12.2 is above 12.1."),
       ("college 2: only 21CE001 has an offer, 12.0", "(not returned)", "Equal to its own average, not above.")],
      ["Three steps: best per student, add the college, average per college.",
       "Each CTE reads the one before it.",
       "Join student_best to college_avg on college_id and keep best_ctc > avg_best."],
      """
WITH best AS (
  SELECT roll_no, MAX(ctc_lpa) AS best_ctc
  FROM offers
  GROUP BY roll_no
),
student_best AS (
  SELECT s.name, s.college_id, b.best_ctc
  FROM students s
  JOIN best b ON b.roll_no = s.roll_no
),
college_avg AS (
  SELECT college_id, AVG(best_ctc) AS avg_best
  FROM student_best
  GROUP BY college_id
)
SELECT sb.name, sb.best_ctc, ROUND(ca.avg_best, 2) AS college_avg
FROM student_best sb
JOIN college_avg ca ON ca.college_id = sb.college_id
WHERE sb.best_ctc > ca.avg_best;
""",
      "Chained CTEs keep a three-level question readable: each step has a name and can be checked on its own. The "
      "college average is over students' best offers, so a student with four offers still counts once.",
      "Averaging ctc_lpa over all offers of the college: students with many offers count several times in the "
      "average.",
      ["E8", "M8", "M9"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L9 join: JOIN -> LEFT JOIN": "a student with no offers would get a NULL best_ctc, which AVG skips and which is never above an average, so the output is the same", "L18 join: JOIN -> LEFT JOIN": "every college_id in student_best has a group in college_avg; the only misses are NULL college ids, whose rows compare with NULL and are dropped by the WHERE anyway"}),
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
SERIES = ("the recursive CTE makes the series one step at a time, from the first value up, and the series is the "
          "left (outer) table of the query, so the rows come out in series order with or without ORDER BY; no hidden "
          "rows can change that")


MORE_CHECKS = {
    "E2": ("h1", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
                 "(2001, 999, 2, '2024-10-05', 'cash'), (2002, 1, 1, '2024-10-06', 'UPI'), (2002, 998, 1, '2024-10-06', 'UPI');"),
    "H10": ("h1", "INSERT INTO colleges (college_id, name, city, tier) VALUES (901, 'Konkan Institute of Technology', 'Ratnagiri', 3); "
                  "INSERT INTO students (roll_no, name, branch, cgpa, college_id) VALUES "
                  "('25CE901', 'Pranav Sawant', 'CE', 7.4, 901), ('25ME902', 'Ritu Rana', 'ME', 8.1, 1);"),
}

H10_B = ("the WHERE tests sb.best_ctc > ca.avg_best, columns of the joined best and college_avg tables: a student "
         "with no offers has a NULL best_ctc and a student whose college has no average gets a NULL avg_best (the hidden "
         "rows have a student with no offers and a college whose only student has none), so the WHERE drops every row "
         "the LEFT JOINs add, and AVG skips the NULL best_ctc, so no college average changes")

MORE_EQUIVALENT = {
    "E2": {"L4 join: JOIN -> LEFT JOIN":
           "the WHERE tests total > 500, and total is SUM(s.qty * p.price) over columns of the joined products table: "
           "a line whose product is unknown adds NULL, so a bill with some unknown lines keeps the same total and a "
           "bill of only unknown lines (the hidden rows have both) gets a NULL total that the WHERE drops"},
    "E10": {"L6 round: ROUND(total_balance, 2) -> (total_balance)": TOL},
    "E17": {"L13 order: ORDER BY step -> no ORDER BY":
            "the walk up the chain adds one row per step (step 0, then 1, then 2), and each step has one manager, so "
            "the CTE gives its rows in step order with or without ORDER BY; no hidden rows can change that"},
    "M2": {"L17 order: ORDER BY days.d -> no ORDER BY": SERIES},
    "M11": {"L16 order: ORDER BY days.d -> no ORDER BY": SERIES},
    "M14": {"L15 order: ORDER BY nums.n -> no ORDER BY": SERIES},
    "M15": {"L17 order: ORDER BY month -> no ORDER BY": SERIES},
    "M17": {"L14 order: ORDER BY level -> no ORDER BY": GROUPED},
    "H3": {"L20 order: ORDER BY d -> no ORDER BY": SERIES},
    "H5": {"L14 order: ORDER BY days.d -> no ORDER BY": GROUPED},
    "H6": {"L16 order: ORDER BY month -> no ORDER BY": SERIES},
    "H10": {"L9 join: JOIN -> LEFT JOIN": H10_B, "L18 join: JOIN -> LEFT JOIN": H10_B,
            "all joins: JOIN -> LEFT JOIN": H10_B},
}
