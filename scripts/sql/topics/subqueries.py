"""Topic 5: Subqueries (scalar, IN / NOT IN, EXISTS / NOT EXISTS, correlated, derived tables, subqueries in SELECT).

No CTEs (topic 6) and no window functions (topic 7).
"""


def P(code, title, text, dataset, tables, examples, hints, answer, how, mistake, similar, checks, **extra):
    d = {"code": code, "title": title, "text": text, "dataset": dataset, "tables": tables, "examples": examples,
         "hints": hints, "answer": answer.strip() + "\n", "how": how, "commonMistake": mistake, "similar": similar,
         "checks": checks}
    d.update(extra)
    return d


PROBLEMS = [
    # ------------------------------------------------------------------ EASY
    P("E1", "Orders above the average",
      "From the orders table, return the order_id and amount of every order whose amount is greater than the average "
      "amount of all orders.",
      "food", ["orders"],
      [("12 orders whose amounts average 815", "1 | 1783, 2 | 1179, 7 | 840, 8 | 1609, 12 | 1388",
        "Only these five orders have an amount above 815."),
       ("order 9: 499", "(not returned)", "499 is below the average of 815."),
       ("order 11: 480", "(not returned)", "480 is below the average too.")],
      ["First work out the single number every order is compared with.",
       "You cannot write AVG(amount) directly in WHERE, because WHERE looks at one row at a time.",
       "Put SELECT AVG(amount) FROM orders in brackets on the right side of the > comparison."],
      """
SELECT order_id, amount
FROM orders
WHERE amount > (SELECT AVG(amount) FROM orders);
""",
      "The inner query returns one value, the overall average. The outer query keeps the rows whose amount is above it. "
      "A subquery that returns exactly one value can be used anywhere a single value is allowed.",
      "Writing WHERE amount > AVG(amount): aggregates are not allowed in WHERE, so SQLite raises an error.",
      ["E3", "E13", "M2"],
      [("h1", ""), ("h2", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) "
                          "SELECT 9001, 1, 1, NULL, '2025-01-01 10:00:00', AVG(amount), 'delivered' FROM orders;"),
       ("h3", "")]),

    P("E2", "Top earners",
      "From the employees table, return the name and salary of the employee or employees whose salary equals the highest "
      "salary in the company.",
      "hr", ["employees"],
      [("highest salary in the table: 5425000", "Soumik Banerjee | 5425000", "He is the only one paid the maximum."),
       ("Jignesh Desai: 3500000", "(not returned)", "His salary is below the maximum."),
       ("two people tied at the top", "both names", "Comparing with = keeps every row that matches the maximum.")],
      ["Find the highest salary with one small query.",
       "Then keep the employees whose salary equals that number.",
       "WHERE salary = (SELECT MAX(salary) FROM employees)."],
      """
SELECT name, salary
FROM employees
WHERE salary = (SELECT MAX(salary) FROM employees);
""",
      "The subquery finds the maximum salary once. The outer query returns every employee paid exactly that amount, so "
      "ties at the top all appear.",
      "Using ORDER BY salary DESC LIMIT 1: it hides a second employee who earns the same top salary.",
      ["E4", "E14", "H1"],
      [("h1", ""), ("h2", "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) "
                          "SELECT 9001, 'Tie Top', 1, NULL, MAX(salary), '2024-01-01', 'Pune' FROM employees;"),
       ("h3", "")]),

    P("E3", "Pricier than average",
      "From the products table, return the name and price of every product whose price is above the average price of "
      "all products.",
      "kirana", ["products"],
      [("8 products whose prices average 193.5", "Basmati Rice 5kg | 650, Sona Masoori Rice 5kg | 420",
        "Only the two rice packs cost more than 193.5."),
       ("Mustard Oil 1L: 180", "(not returned)", "180 is just below 193.5."),
       ("Masala Chips: 20", "(not returned)", "Far below the average.")],
      ["Which single number is every price compared with?",
       "Compute the average in its own query first.",
       "WHERE price > (SELECT AVG(price) FROM products)."],
      """
SELECT name, price
FROM products
WHERE price > (SELECT AVG(price) FROM products);
""",
      "The scalar subquery computes the average price once; the outer query keeps the products priced above it. AVG "
      "skips NULL prices, and a NULL price is never greater than anything, so it is not returned.",
      "Grouping by product and using HAVING price > AVG(price): inside a one-row group the average is the price itself, "
      "so nothing is returned.",
      ["E1", "E17", "M9"],
      [("h1", ""), ("h2", "DELETE FROM products; INSERT INTO products (product_id, name, category, price) VALUES "
                          "(1, 'Item A', 'Misc', 100.0), (2, 'Item B', 'Misc', 200.0), (3, 'Item C', 'Misc', 300.0);"),
       ("h3", "")]),

    P("E4", "Oldest passengers",
      "From the bookings table, return the pnr, passenger and age of the booking or bookings with the highest passenger "
      "age.",
      "trains", ["bookings"],
      [("highest age among bookings: 77", "4210000083 | Jonali Bora | 77", "No one else is 77."),
       ("Hiren Kalita: 71", "(not returned)", "71 is below the maximum."),
       ("Rutuja Deshmukh: age NULL", "(not returned)", "MAX ignores NULL ages and NULL never equals 77.")],
      ["Find the highest age first.",
       "Then keep the bookings with that age.",
       "WHERE age = (SELECT MAX(age) FROM bookings)."],
      """
SELECT pnr, passenger, age
FROM bookings
WHERE age = (SELECT MAX(age) FROM bookings);
""",
      "The subquery returns the largest age; the outer query keeps every booking with that age, so ties are all shown.",
      "Sorting by age DESC with LIMIT 1: in SQLite NULLs sort first in ascending order and last in descending order, "
      "but either way a tie for the oldest is lost.",
      ["E2", "E14", "M17"],
      [("h1", ""), ("h2", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) "
                          "SELECT '9999999999', 41011, 'Tie Oldest', MAX(age), 'SL', '2025-01-01', 'CNF' FROM bookings;"),
       ("h3", "")]),

    P("E5", "Users who have sent money",
      "From the users table, return the user_id and name of every user who appears as the sender of at least one "
      "transaction (any status).",
      "upi", ["users", "transactions"],
      [("user 1 sent txn 11", "1 | Subrat Sahoo", "User 1 is a sender at least once."),
       ("user 5 sent txns 3, 7, 8, 12, 14", "5 | Harsha Reddy", "Several transactions, but the user is listed once."),
       ("user 6 sent nothing", "(not returned)", "User 6 only exists in the users table.")],
      ["Build the list of sender ids from the transactions table.",
       "Then keep the users whose id is in that list.",
       "WHERE user_id IN (SELECT sender_id FROM transactions)."],
      """
SELECT user_id, name
FROM users
WHERE user_id IN (SELECT sender_id FROM transactions);
""",
      "The subquery returns a column of sender ids. IN keeps each user whose id appears in it. Unlike a join, IN never "
      "repeats a user who sent many times.",
      "Joining users to transactions without DISTINCT: a user who sent five times comes back five times.",
      ["E18", "E19", "E20"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E6", "Students with no offers",
      "From the students table, return the roll_no and name of every student who has no row in the offers table.",
      "placements", ["students", "offers"],
      [("22CS002 Bhavya Naidu: no offers", "22CS002 | Bhavya Naidu", "No offer row has this roll number."),
       ("21EC001 Aswathy Menon: 4 offers", "(not returned)", "She has offers."),
       ("22CS001: one offer with ctc NULL", "(not returned)", "A row exists, even if its ctc is unknown.")],
      ["You need students for whom a matching offer row does not exist.",
       "Link the inner query to the outer student by roll_no.",
       "WHERE NOT EXISTS (SELECT 1 FROM offers o WHERE o.roll_no = s.roll_no)."],
      """
SELECT roll_no, name
FROM students s
WHERE NOT EXISTS (SELECT 1 FROM offers o WHERE o.roll_no = s.roll_no);
""",
      "For each student the inner query looks for an offer with the same roll_no. NOT EXISTS is true when it finds "
      "none. What the inner query selects does not matter, so SELECT 1 is common.",
      "Forgetting the link o.roll_no = s.roll_no: the inner query then finds every offer for every student, and NOT "
      "EXISTS returns nobody.",
      ["E7", "E10", "E12"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E7", "Products never ordered",
      "From the products table, return the product_id and name of every product that does not appear in any row of "
      "the order_items table.",
      "shop", ["products", "order_items"],
      [("product 7 Bluetooth Earbuds: no order lines", "7 | Bluetooth Earbuds", "Only in carts, never ordered."),
       ("product 8 Power Bank: no order lines", "8 | Power Bank 10000mAh", "Never ordered either."),
       ("product 6 Kolhapuri Chappal: 3 order lines", "(not returned)", "It has been ordered.")],
      ["Which products have no matching order line?",
       "A correlated NOT EXISTS checks this per product.",
       "WHERE NOT EXISTS (SELECT 1 FROM order_items oi WHERE oi.product_id = p.product_id)."],
      """
SELECT product_id, name
FROM products p
WHERE NOT EXISTS (SELECT 1 FROM order_items oi WHERE oi.product_id = p.product_id);
""",
      "NOT EXISTS returns a product when the inner search for its order lines comes back empty. It is safe even if "
      "order_items.product_id has NULLs, unlike NOT IN.",
      "Writing product_id NOT IN (SELECT product_id FROM order_items): if any order line has a NULL product_id the "
      "result is empty.",
      ["E6", "E11", "M4"],
      [("h1", ""), ("h2", "INSERT INTO order_items (order_id, product_id, qty, price) VALUES (9001, NULL, 1, 10.0);"),
       ("h3", "")]),

    P("E8", "Players who never batted",
      "From the players table, return the player_id and name of every player who has no row in the batting table.",
      "cricket", ["players", "batting"],
      [("player 1 Leena D'Souza: no batting rows", "1 | Leena D'Souza", "She never batted."),
       ("player 12 Amrendra Jha: 3 innings", "(not returned)", "He batted three times."),
       ("player 11 Spoorthi Kamath: no batting rows", "11 | Spoorthi Kamath", "Never batted.")],
      ["Look for players with no matching batting row.",
       "Connect the inner query to the outer player by player_id.",
       "Use WHERE NOT EXISTS (SELECT 1 FROM batting b WHERE b.player_id = p.player_id)."],
      """
SELECT player_id, name
FROM players p
WHERE NOT EXISTS (SELECT 1 FROM batting b WHERE b.player_id = p.player_id);
""",
      "The correlated subquery runs once per player and NOT EXISTS keeps players for whom it finds no innings.",
      "Using a LEFT JOIN and filtering on b.runs IS NULL: an innings with a NULL runs value would wrongly count as "
      "'never batted'. Test the join key, or use NOT EXISTS.",
      ["E6", "E12", "M20"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E9", "Patients who were admitted",
      "From the patients table, return the patient_id and name of every patient who has at least one row in the "
      "admissions table.",
      "hospital", ["patients", "admissions"],
      [("patient 2: two admissions", "2 | Sai Kondapalli", "Listed once even with two admissions."),
       ("patient 4: one admission", "4 | Chaitra Kamath", "Admitted once."),
       ("patient 1: no admissions", "(not returned)", "Only appointments, never admitted.")],
      ["The question is yes/no per patient: is there an admission?",
       "EXISTS answers exactly that.",
       "WHERE EXISTS (SELECT 1 FROM admissions a WHERE a.patient_id = p.patient_id)."],
      """
SELECT patient_id, name
FROM patients p
WHERE EXISTS (SELECT 1 FROM admissions a WHERE a.patient_id = p.patient_id);
""",
      "EXISTS stops at the first matching admission and returns true, so each patient appears once no matter how many "
      "admissions they had.",
      "Joining patients to admissions: a patient admitted twice is listed twice.",
      ["E5", "E10", "M11"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E10", "Customers without accounts",
      "From the customers table, return the customer_id and name of every customer who has no row in the accounts "
      "table.",
      "banking", ["customers", "accounts"],
      [("customer 4 Praveen Gowda: no accounts", "4 | Praveen Gowda", "He has no account rows."),
       ("customer 6 Subrat Pradhan: no accounts", "6 | Subrat Pradhan", "No account rows either."),
       ("customer 3: one FD account", "(not returned)", "Any account type counts.")],
      ["Which customers have no matching account?",
       "Link accounts to the outer customer by customer_id.",
       "WHERE NOT EXISTS (SELECT 1 FROM accounts a WHERE a.customer_id = c.customer_id)."],
      """
SELECT customer_id, name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM accounts a WHERE a.customer_id = c.customer_id);
""",
      "For each customer the inner query searches the accounts table; NOT EXISTS keeps those with no hit.",
      "Using NOT IN (SELECT customer_id FROM accounts) when some account has a NULL customer_id: every comparison "
      "becomes unknown and no customer is returned.",
      ["E6", "E12", "H4"],
      [("h1", ""), ("h2", "INSERT INTO accounts (account_no, customer_id, type, branch, balance, opened_on) "
                          "VALUES ('SB00000000', NULL, 'savings', 'Salt Lake', 10.0, '2024-01-01');"),
       ("h3", "")]),

    P("E11", "Titles nobody watched",
      "From the titles table, return the title_id and name of every title that has no row in the watch_history table.",
      "streaming", ["titles", "watch_history"],
      [("title 6 Puneri Paati Detective: no watch rows", "6 | Puneri Paati Detective", "Nobody has watched it."),
       ("title 3: watched 4 times", "(not returned)", "It has watch rows."),
       ("title 4: watched twice", "(not returned)", "It has watch rows.")],
      ["You want titles where no watch row exists.",
       "Match watch_history to the outer title by title_id.",
       "WHERE NOT EXISTS (SELECT 1 FROM watch_history w WHERE w.title_id = t.title_id)."],
      """
SELECT title_id, name
FROM titles t
WHERE NOT EXISTS (SELECT 1 FROM watch_history w WHERE w.title_id = t.title_id);
""",
      "The correlated NOT EXISTS keeps titles for which the inner search finds no viewing at all.",
      "Checking ratings instead of watch_history: a title can be rated without being watched, and the other way round.",
      ["E7", "E8", "M11"],
      [("h1", ""), ("h2", "INSERT INTO titles (title_id, name, type, genre, language, release_year, duration_min) "
                          "VALUES (9001, 'Unseen Reel', 'movie', 'Drama', 'Hindi', 2025, 100);"),
       ("h3", "")]),

    P("E12", "Learners who finished nothing",
      "From the learners table, return the learner_id and name of every learner who has no row in the lessons_done "
      "table.",
      "elearning", ["learners", "lessons_done"],
      [("learner 6 Prasanta Behera: no lessons done", "6 | Prasanta Behera", "Signed up but finished nothing."),
       ("learner 3: three lessons", "(not returned)", "Has finished lessons."),
       ("learner 4: two lessons", "(not returned)", "Has finished lessons.")],
      ["Look for learners with no matching lessons_done row.",
       "Correlate on learner_id.",
       "WHERE NOT EXISTS (SELECT 1 FROM lessons_done d WHERE d.learner_id = l.learner_id)."],
      """
SELECT learner_id, name
FROM learners l
WHERE NOT EXISTS (SELECT 1 FROM lessons_done d WHERE d.learner_id = l.learner_id);
""",
      "NOT EXISTS is true for a learner when the inner query finds no finished lesson with that learner_id.",
      "Writing NOT EXISTS (SELECT 1 FROM lessons_done) without the WHERE link: it is false for everyone once the table "
      "has any row.",
      ["E6", "E8", "H2"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("E13", "Fees above the average fee",
      "From the appointments table, return the appt_id and fee of every appointment whose fee is greater than the "
      "average fee of all appointments.",
      "hospital", ["appointments"],
      [("12 appointments, fees average about 645.83", "2 | 800, 6 | 1050, 7 | 1350, 8 | 800, 9 | 1200, 10 | 950, 12 | 1000",
        "These seven fees are above the average."),
       ("appointment 1: fee 300", "(not returned)", "300 is below the average."),
       ("appointment 3: fee 0", "(not returned)", "Zero fees still count in the average and pull it down.")],
      ["The fee of each row is compared with one overall number.",
       "Compute that number in a subquery.",
       "WHERE fee > (SELECT AVG(fee) FROM appointments)."],
      """
SELECT appt_id, fee
FROM appointments
WHERE fee > (SELECT AVG(fee) FROM appointments);
""",
      "The scalar subquery returns the overall average fee, including zero fees; the outer query keeps fees above it.",
      "Averaging only completed appointments: the question asks for the average of all appointments.",
      ["E1", "E15", "M13"],
      [("h1", ""), ("h2", "DELETE FROM appointments; INSERT INTO appointments (appt_id, patient_id, doctor_id, appt_date, status, fee) VALUES "
                          "(1, 1, 1, '2025-01-01', 'completed', 100.0), (2, 1, 1, '2025-01-02', 'completed', 200.0), "
                          "(3, 1, 1, '2025-01-03', 'completed', 300.0);"),
       ("h3", "")]),

    P("E14", "Highest individual score",
      "From the batting table, return the match_id, player_id and runs of every innings whose runs equal the highest "
      "runs scored in any innings.",
      "cricket", ["batting"],
      [("highest runs in batting: 50", "1 | 12 | 50", "Player 12 made 50 in match 1."),
       ("player 9: 42 in match 3", "(not returned)", "42 is below 50."),
       ("two innings of 50", "both rows", "Every innings equal to the maximum is returned.")],
      ["Find the highest score first.",
       "Then return the innings with that score.",
       "WHERE runs = (SELECT MAX(runs) FROM batting)."],
      """
SELECT match_id, player_id, runs
FROM batting
WHERE runs = (SELECT MAX(runs) FROM batting);
""",
      "The subquery gives the top score once; the outer query keeps every innings equal to it.",
      "Selecting match_id, player_id, MAX(runs) without GROUP BY: SQLite returns one row whose match and player come "
      "from the max row, hiding ties.",
      ["E2", "E4", "H10"],
      [("h1", ""), ("h2", "INSERT INTO batting (match_id, player_id, runs, balls) "
                          "SELECT 9001, 1, MAX(runs), 60 FROM batting;"),
       ("h3", "")]),

    P("E15", "Loans below the average",
      "From the loans table, return the loan_id, type and amount of every loan whose amount is less than the average "
      "loan amount.",
      "banking", ["loans"],
      [("6 loans averaging about 1063333.33", "2 | personal | 510000, 3 | personal | 520000, 5 | personal | 580000, 6 | personal | 120000",
        "All personal loans are below the average."),
       ("loan 1: education, 2500000", "(not returned)", "Far above the average."),
       ("loan 4: education, 2150000", "(not returned)", "Above the average.")],
      ["Compare each loan with one overall average.",
       "Put the average in its own query.",
       "WHERE amount < (SELECT AVG(amount) FROM loans)."],
      """
SELECT loan_id, type, amount
FROM loans
WHERE amount < (SELECT AVG(amount) FROM loans);
""",
      "The scalar subquery computes the average loan amount; the outer query keeps loans strictly below it.",
      "Comparing with the average of loans of the same type: the question asks about the average of all loans.",
      ["E1", "E13", "M10"],
      [("h1", ""), ("h2", "INSERT INTO loans (loan_id, customer_id, type, amount, interest_rate, tenure_months, start_date, status) "
                          "SELECT 9001, 1, 'personal', AVG(amount), 10.0, 12, '2024-01-01', 'active' FROM loans;"),
       ("h3", "")]),

    P("E16", "Longer than the average movie",
      "From the titles table, return the name and duration_min of every title of type 'movie' whose duration_min is "
      "greater than the average duration_min of movies.",
      "streaming", ["titles"],
      [("movies: 128, 112, 151 minutes; average about 130.33", "Godavari Gang Returns | 151",
        "Only the 151 minute movie beats the movie average."),
       ("Dhaba No. 9: 128", "(not returned)", "Just under the average."),
       ("series rows with duration NULL", "(not returned)", "They are not movies, and they must not enter the average.")],
      ["The average should be over movies only.",
       "Filter type = 'movie' both outside and inside the subquery.",
       "WHERE type = 'movie' AND duration_min > (SELECT AVG(duration_min) FROM titles WHERE type = 'movie')."],
      """
SELECT name, duration_min
FROM titles
WHERE type = 'movie'
  AND duration_min > (SELECT AVG(duration_min) FROM titles WHERE type = 'movie');
""",
      "A subquery has its own WHERE. Filtering movies inside it makes the average a movie average; filtering outside "
      "makes sure only movies are returned.",
      "Leaving out the filter inside the subquery: the average then covers every title with a duration, not just movies.",
      ["E3", "M18", "H5"],
      [("h1", ""), ("h2", "INSERT INTO titles (title_id, name, type, genre, language, release_year, duration_min) "
                          "VALUES (9001, 'Long Series', 'series', 'Drama', 'Hindi', 2024, 900);"),
       ("h3", "DELETE FROM titles WHERE type = 'movie'; INSERT INTO titles (title_id, name, type, genre, language, release_year, duration_min) "
              "VALUES (9002, 'Movie A', 'movie', 'Drama', 'Hindi', 2024, 100), (9003, 'Movie B', 'movie', 'Drama', 'Hindi', 2024, 120), "
              "(9004, 'Movie C', 'movie', 'Drama', 'Hindi', 2024, 140);")]),

    P("E17", "Same category as product 3",
      "From the products table, return the product_id and name of every product in the same category as the product "
      "with product_id 3, leaving out product 3 itself.",
      "kirana", ["products"],
      [("product 3 is Curd 400g in Dairy", "7 | Toned Milk 500ml", "Toned Milk is the only other Dairy product."),
       ("product 4: Spices", "(not returned)", "Different category."),
       ("product 3 has category NULL", "no rows", "category = NULL is never true, so nothing matches.")],
      ["First look up the category of product 3.",
       "Use that lookup as a value in the outer WHERE.",
       "WHERE category = (SELECT category FROM products WHERE product_id = 3) AND product_id <> 3."],
      """
SELECT product_id, name
FROM products
WHERE category = (SELECT category FROM products WHERE product_id = 3)
  AND product_id <> 3;
""",
      "The subquery returns one value, the category of product 3, and the outer query keeps products with the same "
      "category. Because product_id is the key, the lookup can return at most one row.",
      "Forgetting product_id <> 3: product 3 itself is in its own category and shows up in the result.",
      ["E3", "E18", "M15"],
      [("h1", "UPDATE products SET category = 'Spices' WHERE product_id = 3;"), ("h2", ""), ("h3", "")]),

    P("E18", "Orders from Nagpur customers",
      "From the orders table, return the order_id and amount of every order placed by a customer whose city is "
      "'Nagpur' in the customers table.",
      "food", ["orders", "customers"],
      [("customer 1 Navdeep Gill lives in Nagpur", "3 | 310, 4 | 645, 7 | 840, 9 | 499, 10 | 349",
        "All five orders of customer 1."),
       ("customer 2 lives in Nashik", "(not returned)", "Orders 1, 2 and 6 are not from Nagpur."),
       ("customer 3: city NULL", "(not returned)", "NULL is not 'Nagpur'.")],
      ["Find the ids of the Nagpur customers first.",
       "Keep orders whose customer_id is in that list.",
       "WHERE customer_id IN (SELECT customer_id FROM customers WHERE city = 'Nagpur')."],
      """
SELECT order_id, amount
FROM orders
WHERE customer_id IN (SELECT customer_id FROM customers WHERE city = 'Nagpur');
""",
      "The subquery lists the Nagpur customer ids; IN keeps the orders that belong to any of them. No join is needed "
      "because no customer column is returned.",
      "Writing customer_id = (SELECT customer_id ...): with two Nagpur customers SQLite silently uses only the first id.",
      ["E5", "E19", "M16"],
      [("h1", "INSERT INTO customers (customer_id, name, city, joined_on) VALUES (901, 'Test One', 'Nagpur', '2024-01-01'), "
              "(902, 'Test Two', 'Nagpur', '2024-01-01');"
              "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
              "(9001, 901, 1, 1, '2024-05-01 10:00:00', 300.0, 'delivered'), (9002, 902, 1, 1, '2024-05-02 10:00:00', 500.0, 'delivered');"),
       ("h2", "")]),

    P("E19", "Payments from one bank",
      "From the transactions table, return the txn_id and amount of every transaction whose sender is a user with bank "
      "'Narmada Gramin Bank' in the users table.",
      "upi", ["transactions", "users"],
      [("users 1 and 4 bank with Narmada Gramin Bank", "1 | 4958, 2 | 500, 11 | 500",
        "Transactions 1 and 2 were sent by user 4, and 11 by user 1."),
       ("txn 3 sent by user 5 (bank NULL)", "(not returned)", "A NULL bank is not the bank asked for."),
       ("txn 6 received by user 1", "(not returned)", "Only the sender's bank matters.")],
      ["Which user ids belong to that bank?",
       "Compare sender_id against that list.",
       "WHERE sender_id IN (SELECT user_id FROM users WHERE bank = 'Narmada Gramin Bank')."],
      """
SELECT txn_id, amount
FROM transactions
WHERE sender_id IN (SELECT user_id FROM users WHERE bank = 'Narmada Gramin Bank');
""",
      "The subquery returns the ids of that bank's users; the outer query keeps transactions sent by any of them.",
      "Matching receiver_id instead of sender_id: that finds money received by the bank's users.",
      ["E5", "E18", "M12"],
      [("h2", ""), ("h3", "")]),

    P("E20", "Customers who used a coupon",
      "From the customers table, return the customer_id and name of every customer who placed at least one order with "
      "a coupon_code that is not NULL.",
      "shop", ["customers", "orders"],
      [("customer 3: order 5005 with NEWUSER", "3 | Debolina Mukherjee", "One coupon order is enough."),
       ("customer 2: orders 5009, 5010 with FLAT100", "2 | Prasanta Panda", "Listed once."),
       ("customer 6: no orders", "(not returned)", "No orders at all.")],
      ["Collect the customer ids of coupon orders.",
       "Filter the orders inside the subquery with IS NOT NULL.",
       "WHERE customer_id IN (SELECT customer_id FROM orders WHERE coupon_code IS NOT NULL)."],
      """
SELECT customer_id, name
FROM customers
WHERE customer_id IN (SELECT customer_id FROM orders WHERE coupon_code IS NOT NULL);
""",
      "The subquery returns customers with a coupon order; IN keeps each such customer once.",
      "Writing coupon_code <> NULL: any comparison with NULL is unknown, so the subquery returns nothing.",
      ["E5", "E9", "M3"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    # ------------------------------------------------------------------ MEDIUM
    P("M1", "Above the department average",
      "From the employees table, return the name, dept_id and salary of every employee whose salary is greater than "
      "the average salary of employees in the same department. Employees with no department are not returned.",
      "hr", ["employees"],
      [("department 1 averages about 1941666.67", "Jignesh Desai | 1 | 3500000, Ketaki Jadhav | 1 | 2200000, Jignesh Trivedi | 1 | 2200000",
        "These three are above their department's average."),
       ("department 2 averages 1890625", "Anurag Tiwari | 2 | 3100000, Shwetha Kamath | 2 | 2200000",
        "Two people in Sales beat the Sales average."),
       ("Gurleen Gill, the only one in department 3", "(not returned)", "Her salary equals her department's average.")],
      ["Each employee is compared with a different average: the one of their own department.",
       "The inner query must know which department the outer row is in.",
       "WHERE e.salary > (SELECT AVG(x.salary) FROM employees x WHERE x.dept_id = e.dept_id)."],
      """
SELECT e.name, e.dept_id, e.salary
FROM employees e
WHERE e.salary > (SELECT AVG(x.salary) FROM employees x WHERE x.dept_id = e.dept_id);
""",
      "This is a correlated subquery: it refers to e.dept_id from the outer row, so it is evaluated for each employee. "
      "For an employee with no department, x.dept_id = NULL matches nothing, the average is NULL and the row is dropped.",
      "Using the same alias inside and outside (or no alias): WHERE dept_id = dept_id then compares the inner row with "
      "itself and gives the company-wide average.",
      ["M7", "M13", "M17"],
      [("h1", ""), ("h2", "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) "
                          "SELECT 9001, 'Exact Avg', 2, 101, AVG(salary), '2024-01-01', 'Pune' FROM employees WHERE dept_id = 2;"),
       ("h3", "")]),

    P("M2", "Restaurants above the overall average",
      "From the orders table, return each restaurant_id whose average order amount is greater than the average amount "
      "of all orders, together with that restaurant's average rounded to 2 decimals as avg_amount.",
      "food", ["orders"],
      [("all orders average 815", "1 | 1388, 4 | 1086.75", "Restaurants 1 and 4 average more than 815."),
       ("restaurant 2: 1179, 349, 349", "(not returned)", "Its average is about 625.67."),
       ("restaurant 3: 349, 840, 499, 480", "(not returned)", "Its average is 542.")],
      ["Group the orders by restaurant to get each restaurant's average.",
       "Filtering on an aggregate needs HAVING, and HAVING can hold a subquery too.",
       "HAVING AVG(amount) > (SELECT AVG(amount) FROM orders)."],
      """
SELECT restaurant_id, ROUND(AVG(amount), 2) AS avg_amount
FROM orders
GROUP BY restaurant_id
HAVING AVG(amount) > (SELECT AVG(amount) FROM orders);
""",
      "GROUP BY gives one average per restaurant. The scalar subquery in HAVING is the overall average, computed over "
      "all orders and not just one group.",
      "Comparing with the average of the restaurant averages: that weights a restaurant with 1 order the same as one "
      "with 100 orders.",
      ["E1", "M18", "H1"],
      [("h1", ""), ("h2", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) "
                          "SELECT 9001, 1, 9001, NULL, '2025-01-01 10:00:00', AVG(amount), 'delivered' FROM orders;"),
       ("h3", "")]),

    P("M3", "Latest order of each customer",
      "From the orders table, return the customer_id, order_id and order_date of each customer's latest order (the "
      "order with the customer's greatest order_date). If a customer has several orders on that date, return all of "
      "them.",
      "shop", ["orders"],
      [("customer 4: orders on 2024-04-21, 2024-10-02, 2024-10-12", "4 | 5007 | 2024-10-12", "2024-10-12 is the latest."),
       ("customer 2: orders on 2024-08-08, 2025-06-18, 2025-06-28", "2 | 5010 | 2025-06-28", "Order 5010 is the latest."),
       ("customer 3: one order", "3 | 5005 | 2024-10-02", "A single order is also the latest.")],
      ["For every order, ask: is this the newest date for this customer?",
       "A correlated subquery can find the newest date of the outer row's customer.",
       "WHERE o.order_date = (SELECT MAX(x.order_date) FROM orders x WHERE x.customer_id = o.customer_id)."],
      """
SELECT o.customer_id, o.order_id, o.order_date
FROM orders o
WHERE o.order_date = (SELECT MAX(x.order_date) FROM orders x WHERE x.customer_id = o.customer_id);
""",
      "The inner query finds the latest date for the customer of the current row; the outer query keeps the orders on "
      "that date. ISO dates compare correctly as text.",
      "Writing SELECT customer_id, order_id, MAX(order_date) ... GROUP BY customer_id: the order_id is not guaranteed "
      "to belong to the max row in most databases, and ties are hidden.",
      ["M16", "H10", "H8"],
      [("h1", ""), ("h2", "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) "
                          "SELECT 9001, customer_id, MAX(order_date), 'UPI', NULL FROM orders WHERE customer_id = 1;"),
       ("h3", "")]),

    P("M4", "Idle delivery partners (the NOT IN trap)",
      "From the delivery_partners table, return the partner_id and name of every partner who is not the partner_id of "
      "any order. Note that orders.partner_id is NULL for some orders.",
      "food", ["delivery_partners", "orders"],
      [("partner 4 Harjeet Grewal: no orders", "4 | Harjeet Grewal", "No order has partner_id 4."),
       ("partner 2: five orders", "(not returned)", "Partner 2 is busy."),
       ("orders 2, 3, 4, 12 have partner_id NULL", "(no effect with NOT EXISTS)",
        "With NOT IN those NULLs would make every test unknown and return no rows.")],
      ["Try NOT IN first and see what happens with the NULL partner ids.",
       "x NOT IN (1, 2, NULL) is never true: it is false or unknown.",
       "Use WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.partner_id = p.partner_id)."],
      """
SELECT partner_id, name
FROM delivery_partners p
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.partner_id = p.partner_id);
""",
      "NOT IN compares with every value in the list; a NULL in the list turns the result into unknown, so nothing is "
      "returned. NOT EXISTS only asks whether a matching row exists, and NULL partner ids never match, so it gives the "
      "right answer.",
      "Writing partner_id NOT IN (SELECT partner_id FROM orders): returns no rows at all because of the NULLs. If you "
      "must use NOT IN, add WHERE partner_id IS NOT NULL inside.",
      ["M5", "M20", "E7"],
      [("h1", ""), ("h2", "INSERT INTO delivery_partners (partner_id, name, vehicle) VALUES (901, 'Idle Rider', 'bike');"),
       ("h3", "")]),

    P("M5", "Employees who manage nobody",
      "From the employees table, return the emp_id and name of every employee whose emp_id is not the manager_id of "
      "any employee. The top boss has manager_id NULL.",
      "hr", ["employees"],
      [("111 Bhaskar Baruah: nobody reports to him", "111 | Bhaskar Baruah", "No row has manager_id 111."),
       ("102 Jignesh Desai: 104 and 106 report to him", "(not returned)", "He is a manager."),
       ("101 has manager_id NULL", "(no effect with NOT EXISTS)",
        "With NOT IN, that NULL in the list would wipe out the whole result.")],
      ["Look for employees whom no one reports to.",
       "The manager_id column has a NULL, so NOT IN would return nothing.",
       "WHERE NOT EXISTS (SELECT 1 FROM employees r WHERE r.manager_id = e.emp_id)."],
      """
SELECT emp_id, name
FROM employees e
WHERE NOT EXISTS (SELECT 1 FROM employees r WHERE r.manager_id = e.emp_id);
""",
      "The same table is used twice under two aliases. For each employee e, the inner query looks for someone r who "
      "reports to e; NOT EXISTS keeps e when there is no such person.",
      "Writing emp_id NOT IN (SELECT manager_id FROM employees): the CEO's NULL manager_id makes it return no rows.",
      ["M4", "M20", "H1"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M6", "Busier than the average train",
      "Count the bookings of each train_no in the bookings table. Return the train_no and its count as cnt for every "
      "train whose count is greater than the average of those counts (the average over trains that have at least one "
      "booking).",
      "trains", ["bookings"],
      [("counts: 41011 has 5, 41027 has 4, 41043 has 4, 41059 has 1; average 3.5",
        "41011 | 5, 41027 | 4, 41043 | 4", "Three trains beat 3.5."),
       ("41059: 1 booking", "(not returned)", "1 is below 3.5."),
       ("41065: no bookings", "(not returned)", "It is not in the bookings table, so it is not part of the average.")],
      ["You need an average of counts, which is an aggregate of an aggregate.",
       "Put the GROUP BY query in FROM as a derived table and average its column.",
       "WHERE cnt > (SELECT AVG(cnt) FROM (SELECT COUNT(*) AS cnt FROM bookings GROUP BY train_no) a)."],
      """
SELECT train_no, cnt
FROM (SELECT train_no, COUNT(*) AS cnt FROM bookings GROUP BY train_no) t
WHERE cnt > (SELECT AVG(cnt)
             FROM (SELECT COUNT(*) AS cnt FROM bookings GROUP BY train_no) a);
""",
      "A subquery in FROM (a derived table) behaves like a temporary table with one row per train. Averaging its cnt "
      "column gives the average count, and the outer query keeps trains above it. SQLite needs no alias on a derived "
      "table, but MySQL and Postgres do, so always give one.",
      "Writing AVG(COUNT(*)): aggregates cannot be nested directly, so SQLite raises an error.",
      ["M9", "M14", "H5"],
      [("h1", ""), ("h2", "DELETE FROM bookings; INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "
                          "('1', 41011, 'P1', 30, 'SL', '2025-01-01', 'CNF'), ('2', 41027, 'P2', 30, 'SL', '2025-01-01', 'CNF'), "
                          "('3', 41027, 'P3', 30, 'SL', '2025-01-01', 'CNF'), ('4', 41043, 'P4', 30, 'SL', '2025-01-01', 'CNF'), "
                          "('5', 41043, 'P5', 30, 'SL', '2025-01-01', 'CNF'), ('6', 41043, 'P6', 30, 'SL', '2025-01-01', 'CNF');"),
       ("h3", "")],
      mysql="MySQL requires an alias for every derived table (the t and a here)."),

    P("M7", "Above the college average CGPA",
      "From the students table, return the roll_no, name and cgpa of every student whose cgpa is greater than the "
      "average cgpa of students in the same college (students with a NULL cgpa are ignored by the average and never "
      "returned).",
      "placements", ["students"],
      [("college 3: 5.65, 8.25 and NULL; average 6.95", "22CS001 | Kalpesh Shah | 8.25", "8.25 beats 6.95."),
       ("college 1: NULL, 8.43, 8.47; average 8.45", "21CE002 | Tanushree Bose | 8.47", "8.47 is just above 8.45."),
       ("college 2: average 6.9025", "21CE001 | Srinivas Chowdary | 8.25, 21CE003 | Hetal Desai | 7.23",
        "Two students in college 2 beat their average.")],
      ["Each student needs the average of their own college.",
       "Correlate the inner query on college_id.",
       "WHERE s.cgpa > (SELECT AVG(x.cgpa) FROM students x WHERE x.college_id = s.college_id)."],
      """
SELECT s.roll_no, s.name, s.cgpa
FROM students s
WHERE s.cgpa > (SELECT AVG(x.cgpa) FROM students x WHERE x.college_id = s.college_id);
""",
      "The correlated subquery averages the cgpa of the outer student's college. AVG skips NULLs, and a NULL cgpa in "
      "the outer row makes the comparison unknown, so it is not returned.",
      "Treating NULL cgpa as 0 with COALESCE inside AVG: it drags the college average down and changes who is above it.",
      ["M1", "M13", "H8"],
      [("h1", ""), ("h2", "INSERT INTO students (roll_no, name, branch, cgpa, college_id) "
                          "SELECT 'ZZ9001', 'Exact Avg', 'CSE', AVG(cgpa), 1 FROM students WHERE college_id = 1;"),
       ("h3", "")]),

    P("M8", "Innings per player",
      "From the players table, return every player's name and, as innings, the number of rows that player has in the "
      "batting table (0 if none). Use a subquery in the SELECT list.",
      "cricket", ["players", "batting"],
      [("player 12 Amrendra Jha: 3 batting rows", "Amrendra Jha | 3", "Three innings."),
       ("player 5 Kundan Choudhary: 2 rows", "Kundan Choudhary | 2", "Two innings."),
       ("player 1 Leena D'Souza: no rows", "Leena D'Souza | 0", "COUNT over no rows is 0, so she still appears.")],
      ["Every player must appear, even with no innings.",
       "A subquery in the SELECT list runs once per player and returns one number.",
       "(SELECT COUNT(*) FROM batting b WHERE b.player_id = p.player_id) AS innings."],
      """
SELECT p.name,
       (SELECT COUNT(*) FROM batting b WHERE b.player_id = p.player_id) AS innings
FROM players p;
""",
      "A correlated scalar subquery in SELECT computes a value for each outer row. COUNT(*) of an empty set is 0, so "
      "players who never batted show 0 without needing a LEFT JOIN.",
      "Using an inner JOIN with GROUP BY: players with no innings disappear instead of showing 0.",
      ["M12", "H6", "E8"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M9", "Products that sell above average",
      "Total the qty sold for each product_id in the sales table. Return the product_id and that total as total_qty for "
      "every product whose total is greater than the average of those totals.",
      "kirana", ["sales"],
      [("totals: p7 10, p1 7, p3 7, p6 4, p5 2, p2 1; average about 5.17", "1 | 7, 3 | 7, 7 | 10",
        "Three products sold more than the average total."),
       ("product 6: 1 + 2 + 1 = 4", "(not returned)", "4 is below the average."),
       ("product 8: never sold", "(not returned)", "Products without sales are not in the totals.")],
      ["First you need one row per product with its total.",
       "Use that grouped query as a derived table, and average it in a second derived table.",
       "WHERE t.total_qty > (SELECT AVG(total_qty) FROM (SELECT SUM(qty) AS total_qty FROM sales GROUP BY product_id) a)."],
      """
SELECT t.product_id, t.total_qty
FROM (SELECT product_id, SUM(qty) AS total_qty FROM sales GROUP BY product_id) t
WHERE t.total_qty > (SELECT AVG(total_qty)
                     FROM (SELECT SUM(qty) AS total_qty FROM sales GROUP BY product_id) a);
""",
      "The derived table t has one total per product. The scalar subquery averages the same totals. Comparing them "
      "keeps the products that sell more than a typical product.",
      "Comparing each product's total with AVG(qty) of the sales lines: that is the average line size, not the average "
      "product total.",
      ["M6", "M14", "H9"],
      [("h1", ""), ("h2", "DELETE FROM sales; INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
                          "(1, 1, 1, '2025-01-01', 'cash'), (2, 2, 2, '2025-01-01', 'cash'), (3, 3, 3, '2025-01-01', 'cash');"),
       ("h3", "")],
      mysql="MySQL requires an alias for every derived table (the t and a here)."),

    P("M10", "Loans bigger than every balance",
      "From the loans table, return the loan_id, customer_id and amount of every loan whose amount is greater than "
      "every balance in the accounts table (that is, greater than the largest balance).",
      "banking", ["loans", "accounts"],
      [("largest account balance: 858658.82", "1 | 3 | 2500000, 4 | 1 | 2150000", "Only the two education loans are bigger."),
       ("loan 5: 580000", "(not returned)", "Smaller than the largest balance."),
       ("loan 2: 510000", "(not returned)", "Smaller as well.")],
      ["'Greater than every balance' means greater than the biggest one.",
       "SQLite has no > ALL (...), so compute the maximum instead.",
       "WHERE amount > (SELECT MAX(balance) FROM accounts)."],
      """
SELECT loan_id, customer_id, amount
FROM loans
WHERE amount > (SELECT MAX(balance) FROM accounts);
""",
      "x > ALL (list) is the same as x > MAX(list) when the list has no NULLs. SQLite does not support ALL / ANY, so "
      "the MAX form is the portable one. It compares one table with an aggregate of another table.",
      "Using MIN(balance): that means 'greater than at least one balance' (the ANY meaning), which is a very different "
      "question.",
      ["M15", "E15", "H4"],
      [("h1", ""), ("h2", "INSERT INTO accounts (account_no, customer_id, type, branch, balance, opened_on) "
                          "SELECT 'ZZ99999999', 1, 'savings', 'Salt Lake', MAX(amount), '2024-01-01' FROM loans;"),
       ("h3", "")],
      mysql="MySQL also allows WHERE amount > ALL (SELECT balance FROM accounts); note that ALL returns nothing if any "
            "balance is NULL, while MAX ignores NULLs."),

    P("M11", "Rated but never watched",
      "From the ratings table, return the user_id, title_id and stars of every rating for which the same user has no "
      "row for the same title in the watch_history table.",
      "streaming", ["ratings", "watch_history"],
      [("user 2 rated title 2 and watched title 2", "(not returned)", "There is a matching watch row."),
       ("user 1 rated title 3 but only watched title 5", "1 | 3 | 5", "No watch row for user 1 and title 3."),
       ("user 3 rated title 5, never watched it", "3 | 5 | 1", "No matching watch row.")],
      ["A match needs both the user and the title to be the same.",
       "Correlate the inner query on two columns.",
       "WHERE NOT EXISTS (SELECT 1 FROM watch_history w WHERE w.user_id = r.user_id AND w.title_id = r.title_id)."],
      """
SELECT r.user_id, r.title_id, r.stars
FROM ratings r
WHERE NOT EXISTS (SELECT 1 FROM watch_history w
                  WHERE w.user_id = r.user_id AND w.title_id = r.title_id);
""",
      "EXISTS subqueries can correlate on several columns at once. Here a rating is kept when no watch row exists with "
      "the same user and the same title.",
      "Correlating only on title_id: a rating is dropped if anybody watched the title, not the person who rated it.",
      ["E11", "E9", "H4"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M12", "Money received per user",
      "From the users table, return every user's name and, as received, the total amount of transactions with status "
      "'success' where that user is the receiver. Show 0 for users who received nothing.",
      "upi", ["users", "transactions"],
      [("user 1 received 7196, 9852, 3996, 2000 (all success)", "Subrat Sahoo | 23044", "The four amounts add up."),
       ("user 2 received 14937 (success) and 250 (failed)", "Chaitra Shetty | 14937", "The failed one is not counted."),
       ("user 6 received nothing", "Royston Rodrigues | 0", "COALESCE turns the NULL sum into 0.")],
      ["A subquery in SELECT can compute one number per user.",
       "SUM over no rows is NULL, not 0.",
       "COALESCE((SELECT SUM(t.amount) FROM transactions t WHERE t.receiver_id = u.user_id AND t.status = 'success'), 0)."],
      """
SELECT u.name,
       COALESCE((SELECT SUM(t.amount) FROM transactions t
                 WHERE t.receiver_id = u.user_id AND t.status = 'success'), 0) AS received
FROM users u;
""",
      "The correlated subquery sums the successful amounts received by each user. When there are none, SUM returns "
      "NULL, which COALESCE replaces with 0.",
      "Leaving out COALESCE: users who received nothing show NULL instead of 0.",
      ["M8", "H6", "E19"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    P("M13", "Older than their city's average",
      "From the patients table, return the name, city and age of every patient whose age is greater than the average "
      "age of patients from the same city. Patients with no city are not returned.",
      "hospital", ["patients"],
      [("Kochi patients aged 50, 81 and 11; average about 47.33", "Chaitra Kamath | Kochi | 50, Shashank Choudhary | Kochi | 81",
        "Two of the three Kochi patients are above the city average."),
       ("Rakesh Choudhary, the only patient from Kolkata", "(not returned)", "He equals his own city's average."),
       ("Lavanya Reddy: city NULL", "(not returned)", "city = NULL matches nothing, so there is no average.")],
      ["Compare each patient with the average of their own city.",
       "Correlate on city.",
       "WHERE p.age > (SELECT AVG(x.age) FROM patients x WHERE x.city = p.city)."],
      """
SELECT p.name, p.city, p.age
FROM patients p
WHERE p.age > (SELECT AVG(x.age) FROM patients x WHERE x.city = p.city);
""",
      "The inner average is recomputed for each patient's city. A patient alone in a city equals that average and is "
      "not 'greater', and a NULL city gets a NULL average.",
      "Using >= instead of >: every patient who is the only one in their city would be returned.",
      ["M1", "M7", "M17"],
      [("h1", "INSERT INTO patients (patient_id, name, gender, age, city) VALUES (901, 'A One', 'F', 40, 'Testpur'), "
              "(902, 'B Two', 'M', 60, 'Testpur');"),
       ("h2", "INSERT INTO patients (patient_id, name, gender, age, city) VALUES (901, 'A One', 'F', 40, 'Testpur'), "
              "(902, 'B Two', 'M', 60, 'Testpur'), (903, 'C Three', 'M', 50, 'Testpur');"),
       ("h3", "")]),

    P("M14", "Learners ahead of the average",
      "Count the lessons_done rows of each learner. Return the learner's name and the count as done for every learner "
      "whose count is greater than the average count (averaged over learners who finished at least one lesson).",
      "elearning", ["learners", "lessons_done"],
      [("counts: learner 1 has 4, 2 has 4, 3 has 3, 4 has 2, 5 has 2; average 3", "Anirban Ghosh | 4, Khushboo Jha | 4",
        "Only the two learners with 4 lessons beat 3."),
       ("learner 3: 3 lessons", "(not returned)", "3 equals the average, it is not greater."),
       ("learner 6: no lessons", "(not returned)", "Not in the counts, and not in the average.")],
      ["Build one row per learner with their count, as a derived table.",
       "Join it to learners for the name and compare with the average of the counts.",
       "WHERE t.done > (SELECT AVG(done) FROM (SELECT COUNT(*) AS done FROM lessons_done GROUP BY learner_id) a)."],
      """
SELECT l.name, t.done
FROM learners l
JOIN (SELECT learner_id, COUNT(*) AS done FROM lessons_done GROUP BY learner_id) t
  ON t.learner_id = l.learner_id
WHERE t.done > (SELECT AVG(done)
                FROM (SELECT COUNT(*) AS done FROM lessons_done GROUP BY learner_id) a);
""",
      "A derived table can be joined like any table. Here it carries each learner's count; a second derived table "
      "inside the scalar subquery gives the average count.",
      "Dividing COUNT(*) of lessons_done by COUNT(*) of learners: that includes learners with no lessons in the average, "
      "which the question excludes.",
      ["M6", "M9", "H5"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="MySQL requires an alias for every derived table (the t and a here).",
      equivalent={"L3 join: JOIN -> LEFT JOIN": "Learners with no lessons get done = NULL, and NULL > average is never "
                  "true, so the WHERE drops them just as the inner join does."}),

    P("M15", "Cheaper than every gadget",
      "From the products table, return the name, category and price of every product whose price is lower than the "
      "price of every product in the 'Electronics' category.",
      "shop", ["products"],
      [("cheapest Electronics product: 1349", "Non-stick Tawa | Kitchen | 899, Cotton Kurta | Apparel | 1169, Silk Dupatta | Apparel | 999, Kolhapuri Chappal | Footwear | 599",
        "These four cost less than 1349."),
       ("Steel Pressure Cooker 5L: 1874", "(not returned)", "More than 1349."),
       ("Running Shoes: 2399", "(not returned)", "More than 1349.")],
      ["'Lower than every Electronics price' means lower than the lowest one.",
       "SQLite has no < ALL (...), so use MIN.",
       "WHERE price < (SELECT MIN(price) FROM products WHERE category = 'Electronics')."],
      """
SELECT name, category, price
FROM products
WHERE price < (SELECT MIN(price) FROM products WHERE category = 'Electronics');
""",
      "x < ALL (list) is the same as x < MIN(list). The scalar subquery finds the cheapest Electronics price and the "
      "outer query keeps everything cheaper.",
      "Using MAX instead of MIN: that answers 'cheaper than at least one gadget' (the ANY meaning).",
      ["M10", "E17", "E3"],
      [("h1", "INSERT INTO products (product_id, name, category, brand, price, mrp) VALUES "
              "(9001, 'Test Radio', 'Electronics', 'Urja Electronics', 800.0, 900.0), "
              "(9002, 'Test Bowl', 'Kitchen', 'Neer Kitchenware', 800.0, 800.0);"),
       ("h2", ""), ("h3", "")],
      mysql="MySQL also allows WHERE price < ALL (SELECT price FROM products WHERE category = 'Electronics'); ALL "
            "returns nothing if any of those prices is NULL, while MIN ignores NULLs."),

    P("M16", "Each customer's most recent order",
      "Join customers to orders and return the customer name, order_time and amount of each customer's most recent "
      "order (greatest order_time). Customers with no orders are not returned.",
      "food", ["customers", "orders"],
      [("Navdeep Gill: last order at 2025-03-28 22:17:01", "Navdeep Gill | 2025-03-28 22:17:01 | 349", "Order 10 is his newest."),
       ("Chaitra Rai: orders in 2024-09, 2025-01, 2025-05", "Chaitra Rai | 2025-05-29 09:11:43 | 1388", "The May 2025 order is newest."),
       ("Srinivas Goud: no orders", "(not returned)", "There is no order to show.")],
      ["Join first so you have the name next to each order.",
       "Then keep only the order whose time is the newest for that customer.",
       "WHERE o.order_time = (SELECT MAX(x.order_time) FROM orders x WHERE x.customer_id = c.customer_id)."],
      """
SELECT c.name, o.order_time, o.amount
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_time = (SELECT MAX(x.order_time) FROM orders x WHERE x.customer_id = c.customer_id);
""",
      "The correlated subquery finds the latest order_time per customer, and the join supplies the customer's name. "
      "Timestamps in 'YYYY-MM-DD HH:MM:SS' form compare correctly as text.",
      "Using GROUP BY c.name with MAX(order_time) and a bare amount column: the amount is not guaranteed to come from "
      "the latest order outside SQLite, and two customers with the same name get merged.",
      ["M3", "H10", "E18"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={"L3 join: JOIN -> LEFT JOIN": "A customer with no orders gets o.order_time = NULL and the subquery's "
                  "MAX is NULL too; NULL = NULL is not true, so the WHERE removes that row either way."}),

    P("M17", "Older than the train average",
      "From the bookings table, return the pnr, train_no and age of every booking whose age is greater than the "
      "average age of bookings on the same train.",
      "trains", ["bookings"],
      [("train 41027: ages 77, 40, 51, 59; average 56.75", "4210000083 | 41027 | 77, 4210000520 | 41027 | 59",
        "Two passengers are above their train's average."),
       ("train 41043: ages 71, 6, 16, 19; average 28", "4210000179 | 41043 | 71", "Only the 71-year-old beats 28."),
       ("train 41059: one passenger, aged 8", "(not returned)", "A lone passenger equals the average.")],
      ["Every booking is compared with its own train's average age.",
       "Correlate on train_no.",
       "WHERE b.age > (SELECT AVG(x.age) FROM bookings x WHERE x.train_no = b.train_no)."],
      """
SELECT b.pnr, b.train_no, b.age
FROM bookings b
WHERE b.age > (SELECT AVG(x.age) FROM bookings x WHERE x.train_no = b.train_no);
""",
      "The inner average depends on the outer row's train, so it is a correlated subquery. NULL ages are skipped by AVG "
      "and never returned.",
      "Comparing with the average age over all trains: the question asks for the same train.",
      ["M1", "M13", "E4"],
      [("h1", ""), ("h2", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) "
                          "VALUES ('9999999901', 41011, 'Pair A', 30, 'SL', '2025-01-01', 'CNF'), "
                          "('9999999902', 41011, 'Pair B', 30, 'SL', '2025-01-01', 'CNF');"
                          "DELETE FROM bookings WHERE train_no = 41011 AND pnr NOT LIKE '99999999%';"),
       ("h3", "")]),

    P("M18", "Titles rated above the overall average",
      "From the ratings table, return each title_id whose average stars is greater than the average stars of all "
      "ratings, with that title's average rounded to 2 decimals as avg_stars.",
      "streaming", ["ratings"],
      [("all 10 ratings average 3.3", "1 | 3.33, 2 | 4.0, 3 | 4.5", "These three titles average above 3.3."),
       ("title 5: 1 and 4 stars", "(not returned)", "Average 2.5."),
       ("title 4: one rating of 1 star", "(not returned)", "Average 1.")],
      ["Group by title for each title's average.",
       "Compare it, in HAVING, with one overall average.",
       "HAVING AVG(stars) > (SELECT AVG(stars) FROM ratings)."],
      """
SELECT title_id, ROUND(AVG(stars), 2) AS avg_stars
FROM ratings
GROUP BY title_id
HAVING AVG(stars) > (SELECT AVG(stars) FROM ratings);
""",
      "HAVING filters the groups; the scalar subquery in it is the average over every rating. Compare the unrounded "
      "averages and round only for display.",
      "Comparing ROUND(AVG(stars), 2) with the rounded overall average: rounding first can let a title that is really "
      "below the average slip through.",
      ["M2", "E16", "H7"],
      [("h1", ""), ("h2", "INSERT INTO ratings (user_id, title_id, stars, rated_on) "
                          "SELECT 9001, 9001, AVG(stars), '2025-01-01' FROM ratings;"),
       ("h3", "")]),

    P("M19", "Companies with a big offer",
      "From the companies table, return the company_id and name of every company that made at least one offer whose "
      "ctc_lpa is greater than the average ctc_lpa of all offers.",
      "placements", ["companies", "offers"],
      [("average ctc of all offers: about 12.31", "4 | Neelkanth Infra", "It offered 27.2 and 15.1."),
       ("company 1: offers of 12.0, 12.2, 12.0", "(not returned)", "None is above 12.31."),
       ("company 3: 3.7 and NULL", "(not returned)", "A NULL ctc is not greater than anything.")],
      ["Per company, ask whether such an offer exists.",
       "Inside the EXISTS you can use another, uncorrelated, scalar subquery.",
       "WHERE EXISTS (SELECT 1 FROM offers o WHERE o.company_id = c.company_id AND o.ctc_lpa > (SELECT AVG(ctc_lpa) FROM offers))."],
      """
SELECT company_id, name
FROM companies c
WHERE EXISTS (SELECT 1 FROM offers o
              WHERE o.company_id = c.company_id
                AND o.ctc_lpa > (SELECT AVG(ctc_lpa) FROM offers));
""",
      "Subqueries nest: the EXISTS subquery is correlated to the company, and the innermost one is a plain scalar "
      "average of all offers. EXISTS keeps each company once.",
      "Joining companies to offers and filtering: a company with two big offers is listed twice unless you add DISTINCT.",
      ["E9", "M2", "H8"],
      [("h1", ""), ("h2", "DELETE FROM offers; INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) VALUES "
                          "('A1', 1, 10.0, '2025-01-01'), ('A2', 2, 20.0, '2025-01-01'), ('A3', 3, 30.0, '2025-01-01');"),
       ("h3", "")]),

    P("M20", "Teams that never won (the NOT IN trap again)",
      "From the teams table, return the team_id and name of every team that is not the winner of any match. Some "
      "matches have winner NULL (no result).",
      "cricket", ["teams", "matches"],
      [("winners in matches: 4, 2, 2, NULL, 4, 4", "1 | Konkan Waves, 3 | Kaveri Tuskers, 5 | Doaba Riders",
        "Teams 1, 3 and 5 never won."),
       ("team 2 won matches 2 and 3", "(not returned)", "It has wins."),
       ("match 4 has winner NULL", "(no effect with NOT EXISTS)", "With NOT IN this NULL would empty the result.")],
      ["Write it with NOT IN and check the result. Is it empty?",
       "The NULL winner of match 4 makes team_id NOT IN (...) unknown for every team.",
       "Use WHERE NOT EXISTS (SELECT 1 FROM matches m WHERE m.winner = t.team_id)."],
      """
SELECT team_id, name
FROM teams t
WHERE NOT EXISTS (SELECT 1 FROM matches m WHERE m.winner = t.team_id);
""",
      "team_id NOT IN (4, 2, NULL) means team_id <> 4 AND team_id <> 2 AND team_id <> NULL, and the last part is "
      "unknown, so no team passes. NOT EXISTS is not affected by NULLs.",
      "Using NOT IN (SELECT winner FROM matches) without filtering out NULL winners: it returns no rows.",
      ["M4", "M5", "E8"],
      [("h1", ""), ("h2", ""), ("h3", "")]),

    # ------------------------------------------------------------------ HARD
    P("H1", "Best paid department",
      "Join departments to employees and return the department name and its average salary rounded to 2 decimals as "
      "avg_salary, for the department or departments with the highest average salary. Ignore employees with no "
      "department.",
      "hr", ["departments", "employees"],
      [("averages: Engineering about 1941666.67, Sales 1890625, Finance 1300000", "Engineering | 1941666.67",
        "Engineering has the highest average."),
       ("Sales: 1890625", "(not returned)", "Second highest."),
       ("employee 101 has dept_id NULL", "(ignored)", "He belongs to no department, so he is in no average.")],
      ["Step 1: average salary per department.",
       "Step 2: the largest of those averages, from a derived table.",
       "HAVING AVG(e.salary) = (SELECT MAX(avg_sal) FROM (SELECT AVG(salary) AS avg_sal FROM employees WHERE dept_id IS NOT NULL GROUP BY dept_id) t)."],
      """
SELECT d.name, ROUND(AVG(e.salary), 2) AS avg_salary
FROM departments d
JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.name
HAVING AVG(e.salary) = (SELECT MAX(avg_sal)
                        FROM (SELECT AVG(salary) AS avg_sal
                              FROM employees
                              WHERE dept_id IS NOT NULL
                              GROUP BY dept_id) t);
""",
      "The derived table holds one average per department, and MAX picks the top one. HAVING keeps the departments "
      "whose average equals it, so ties all appear. The NULL-department filter stops a 'no department' group from "
      "setting the maximum.",
      "ORDER BY avg_salary DESC LIMIT 1: it hides a second department with the same top average.",
      ["E2", "M2", "H7"],
      [("h1", ""), ("h2", "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) "
                          "VALUES (9001, 'Rich Nobody', NULL, NULL, 99000000, '2024-01-01', 'Pune');"),
       ("h3", "")],
      mysql="MySQL requires the alias t on the derived table.",
      equivalent={"L3 join: JOIN -> LEFT JOIN": "A department with no employees forms a group whose AVG is NULL, and "
                  "NULL = maximum is never true in HAVING, so it is dropped as with the inner join."}),

    P("H2", "Finished every lesson",
      "From the learners table, return the learner_id and name of every learner who has finished every lesson_id that "
      "appears anywhere in the lessons_done table. Learners who finished nothing are not returned.",
      "elearning", ["learners", "lessons_done"],
      [("lessons in the table: 1, 2, 3, 4", "1 | Anirban Ghosh, 2 | Khushboo Jha", "Both finished all four lessons."),
       ("learner 3 finished 1, 2, 3", "(not returned)", "Lesson 4 is missing."),
       ("learner 6 finished nothing", "(not returned)", "Excluded by the question.")],
      ["Turn it around: a learner qualifies when there is no lesson they have not finished.",
       "That is a NOT EXISTS inside a NOT EXISTS.",
       "NOT EXISTS (SELECT 1 FROM (SELECT DISTINCT lesson_id FROM lessons_done) k WHERE NOT EXISTS (SELECT 1 FROM lessons_done d WHERE d.learner_id = l.learner_id AND d.lesson_id = k.lesson_id))."],
      """
SELECT l.learner_id, l.name
FROM learners l
WHERE NOT EXISTS (
        SELECT 1
        FROM (SELECT DISTINCT lesson_id FROM lessons_done) k
        WHERE NOT EXISTS (SELECT 1 FROM lessons_done d
                          WHERE d.learner_id = l.learner_id AND d.lesson_id = k.lesson_id))
  AND EXISTS (SELECT 1 FROM lessons_done d WHERE d.learner_id = l.learner_id);
""",
      "This is relational division with double negation: keep a learner if no lesson exists that the learner has not "
      "finished. The extra EXISTS removes learners who finished nothing (relevant only when the table is empty).",
      "Comparing COUNT(lesson_id) per learner with the number of lessons: a learner who finished the same lesson twice "
      "is counted as having finished more lessons than they did.",
      ["E12", "M14", "H4"],
      [("h1", "INSERT INTO lessons_done (learner_id, lesson_id, done_on) SELECT 1, lesson_id, '2025-01-01' FROM "
              "(SELECT DISTINCT lesson_id FROM lessons_done);"),
       ("h2", ""), ("h3", "INSERT INTO lessons_done (learner_id, lesson_id, done_on) SELECT 2, lesson_id, '2025-01-01' FROM "
                          "(SELECT DISTINCT lesson_id FROM lessons_done);")],
      equivalent={"L5 distinct: DISTINCT -> ": "The derived table k is only tested with NOT EXISTS; duplicate lesson ids "
                  "do not change whether a missing lesson exists, so DISTINCT is only for clarity."}),

    P("H3", "Second highest order amount",
      "From the orders table, return the second highest distinct amount as second_highest (NULL if there is no second "
      "distinct amount). Use a subquery, not LIMIT/OFFSET.",
      "food", ["orders"],
      [("highest amount: 1783", "1609", "1609 is the largest amount below 1783."),
       ("two orders of 1783", "still 1609", "Duplicates of the top amount are skipped because we look strictly below it."),
       ("every order has the same amount", "NULL", "MAX over no rows is NULL.")],
      ["Find the highest amount first.",
       "Then find the highest amount strictly below it.",
       "SELECT MAX(amount) FROM orders WHERE amount < (SELECT MAX(amount) FROM orders)."],
      """
SELECT MAX(amount) AS second_highest
FROM orders
WHERE amount < (SELECT MAX(amount) FROM orders);
""",
      "The inner query is the top amount; the outer MAX over amounts below it is the second distinct value. Because "
      "it is an aggregate without GROUP BY, it always returns one row, NULL when nothing qualifies.",
      "ORDER BY amount DESC LIMIT 1 OFFSET 1: with two orders tied at the top it returns the top amount again, and with "
      "one order it returns no row instead of NULL.",
      ["E1", "E14", "H7"],
      [("h1", ""), ("h2", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) "
                          "SELECT 9001, 1, 1, NULL, '2025-01-01 10:00:00', MAX(amount) + 5000, 'delivered' FROM orders;"
                          "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) "
                          "SELECT 9002, 1, 1, NULL, '2025-01-01 11:00:00', MAX(amount), 'delivered' FROM orders;"),
       ("h3", "")]),

    P("H4", "Loans always paid on time",
      "Return the loan_id and customer name of every loan that has at least one row in emi_payments and where every "
      "EMI was paid on or before its due_date (an EMI with paid_date NULL is unpaid and does not count as on time). "
      "Use the loans, customers and emi_payments tables.",
      "banking", ["loans", "customers", "emi_payments"],
      [("loan 4: paid 2024-02-09 (due 02-10) and 2024-03-10 (due 03-10)", "4 | Pallabi Kalita",
        "Paying on the due date counts as on time."),
       ("loan 1: 2024-01-20 paid for a 2024-01-08 due date", "(not returned)", "One late EMI is enough to exclude it."),
       ("loan 5: second EMI has paid_date NULL", "(not returned)", "Unpaid is not on time.")],
      ["Describe the bad case: an EMI that is unpaid or paid after the due date.",
       "Keep loans where no bad EMI exists, but at least one EMI exists.",
       "EXISTS (... emi_payments ...) AND NOT EXISTS (... WHERE p.paid_date IS NULL OR p.paid_date > p.due_date)."],
      """
SELECT l.loan_id, c.name
FROM loans l
JOIN customers c ON c.customer_id = l.customer_id
WHERE EXISTS (SELECT 1 FROM emi_payments p WHERE p.loan_id = l.loan_id)
  AND NOT EXISTS (SELECT 1 FROM emi_payments p
                  WHERE p.loan_id = l.loan_id
                    AND (p.paid_date IS NULL OR p.paid_date > p.due_date));
""",
      "'Every EMI is on time' is the same as 'no EMI is late or unpaid'. NOT EXISTS checks that, and the EXISTS stops "
      "loans with no EMIs from passing by default. The brackets around the OR keep it tied to the loan.",
      "Writing NOT EXISTS (... WHERE p.paid_date > p.due_date) only: unpaid EMIs have paid_date NULL, the comparison is "
      "unknown, and unpaid loans wrongly pass.",
      ["H2", "E10", "M11"],
      [("h1", "INSERT INTO emi_payments (loan_id, due_date, paid_date, amount) "
              "SELECT loan_id, '2030-01-01', '2030-01-01', 100.0 FROM loans;"),
       ("h2", "INSERT INTO loans (loan_id, customer_id, type, amount, interest_rate, tenure_months, start_date, status) "
              "VALUES (9001, 9999, 'personal', 100000.0, 10.0, 12, '2024-01-01', 'active');"
              "INSERT INTO emi_payments (loan_id, due_date, paid_date, amount) VALUES (9001, '2024-02-01', '2024-02-01', 9000.0);"),
       ("h3", "")]),

    P("H5", "Heavy watchers",
      "Total the minutes_watched of each user in watch_history. Join users and return the name and total for every "
      "user whose total is greater than the average of the per-user totals (over users who watched something).",
      "streaming", ["users", "watch_history"],
      [("totals: user 1 207, 2 134, 3 57, 4 361, 5 136; average 179", "Jignesh Mehta | 207, Barnali Bora | 361",
        "Two users watched more than 179 minutes."),
       ("user 5: 37 + 99 = 136", "(not returned)", "Below 179."),
       ("user 6: watched nothing", "(not returned)", "Not in the totals.")],
      ["Build a derived table: user_id and SUM(minutes_watched).",
       "Join it to users for the name.",
       "Compare total with (SELECT AVG(total) FROM (SELECT SUM(minutes_watched) AS total FROM watch_history GROUP BY user_id) a)."],
      """
SELECT u.name, t.total
FROM users u
JOIN (SELECT user_id, SUM(minutes_watched) AS total FROM watch_history GROUP BY user_id) t
  ON t.user_id = u.user_id
WHERE t.total > (SELECT AVG(total)
                 FROM (SELECT SUM(minutes_watched) AS total FROM watch_history GROUP BY user_id) a);
""",
      "The same grouped query appears twice: once joined for the per-user totals, once averaged for the threshold. "
      "(Topic 6 shows how a CTE removes this repetition.)",
      "Comparing with AVG(minutes_watched) of watch_history: that is the average session length, not the average total "
      "per user.",
      ["M6", "M14", "H9"],
      [("h1", ""), ("h2", "DELETE FROM watch_history; INSERT INTO watch_history (user_id, title_id, episode_id, watched_on, minutes_watched, device) VALUES "
                          "(1, 1, NULL, '2025-01-01', 100, 'tv'), (2, 1, NULL, '2025-01-01', 200, 'tv'), (3, 1, NULL, '2025-01-01', 300, 'tv');"),
       ("h3", "")],
      mysql="MySQL requires the aliases t and a on the derived tables.",
      equivalent={"L3 join: JOIN -> LEFT JOIN": "Users with no watch rows get a NULL total, and NULL > average is never "
                  "true, so they are dropped exactly as with the inner join."}),

    P("H6", "Receive more than they send",
      "For every user, compute received (total of 'success' transactions where they are the receiver) and sent (total "
      "of 'success' transactions where they are the sender), both 0 when there are none. Return the name, received and "
      "sent of users whose received is greater than sent.",
      "upi", ["users", "transactions"],
      [("user 1: received 23044, sent 500", "Subrat Sahoo | 23044 | 500", "Receives far more than sends."),
       ("user 5: received 34135, sent 43783", "(not returned)", "Sends more than receives."),
       ("user 6: received 0, sent 0", "(not returned)", "0 is not greater than 0.")],
      ["Two subqueries in SELECT give received and sent per user.",
       "You cannot use those column aliases in WHERE of the same query.",
       "Wrap the query in a derived table and filter WHERE received > sent outside."],
      """
SELECT name, received, sent
FROM (SELECT u.name,
             COALESCE((SELECT SUM(amount) FROM transactions t
                       WHERE t.receiver_id = u.user_id AND t.status = 'success'), 0) AS received,
             COALESCE((SELECT SUM(amount) FROM transactions t
                       WHERE t.sender_id = u.user_id AND t.status = 'success'), 0) AS sent
      FROM users u) x
WHERE received > sent;
""",
      "The inner query builds one row per user with two correlated scalar subqueries. Putting it in FROM lets the outer "
      "WHERE refer to received and sent by name. COALESCE makes users with no transactions compare as 0.",
      "Joining users to transactions twice (as sender and as receiver) and summing: each received row is repeated for "
      "every sent row, so both totals are inflated.",
      ["M12", "M8", "E19"],
      [("h1", ""), ("h2", "INSERT INTO users (user_id, name, bank, upi_id) VALUES (901, 'Even Steven', NULL, NULL), (902, 'Only Gets', NULL, NULL);"
                          "INSERT INTO transactions (txn_id, sender_id, receiver_id, amount, txn_time, status) VALUES "
                          "(9001, 901, 902, 700.0, '2025-01-01 10:00:00', 'success'), (9002, 902, 901, 700.0, '2025-01-02 10:00:00', 'success'), "
                          "(9003, 1, 902, 50.0, '2025-01-03 10:00:00', 'success');"),
       ("h3", "")]),

    P("H7", "Busiest doctor",
      "Join doctors to appointments and return the doctor name and the number of 'completed' appointments as completed, "
      "for the doctor or doctors with the most completed appointments.",
      "hospital", ["doctors", "appointments"],
      [("completed counts: Dr. Garima Chauhan 4, Dr. Tanvi Saxena 1, Dr. Bhaskar Bora 1", "Dr. Garima Chauhan | 4",
        "She has the most completed appointments."),
       ("Dr. Biswajit Behera: 2 no-shows, 1 cancelled", "(not returned)", "No completed appointments."),
       ("two doctors tied at the top", "both rows", "HAVING COUNT(*) = the maximum keeps ties.")],
      ["Count completed appointments per doctor.",
       "Find the largest of those counts with a derived table.",
       "HAVING COUNT(*) = (SELECT MAX(cnt) FROM (SELECT COUNT(*) AS cnt FROM appointments WHERE status = 'completed' GROUP BY doctor_id) t)."],
      """
SELECT d.name, COUNT(*) AS completed
FROM doctors d
JOIN appointments a ON a.doctor_id = d.doctor_id
WHERE a.status = 'completed'
GROUP BY d.doctor_id, d.name
HAVING COUNT(*) = (SELECT MAX(cnt)
                   FROM (SELECT COUNT(*) AS cnt
                         FROM appointments
                         WHERE status = 'completed'
                         GROUP BY doctor_id) t);
""",
      "A derived table gives a count per doctor, MAX picks the highest, and HAVING keeps every doctor whose count equals "
      "it. This is the standard tie-safe 'top group' pattern without window functions.",
      "ORDER BY completed DESC LIMIT 1: a tie for first place is silently dropped.",
      ["H1", "H3", "M18"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      mysql="MySQL requires the alias t on the derived table.",
      equivalent={"L3 join: JOIN -> LEFT JOIN": "WHERE a.status = 'completed' throws away the NULL rows that a LEFT JOIN "
                  "adds for doctors without appointments, so both joins give the same rows."}),

    P("H8", "Top offer in each college",
      "Return the college name as college, the student name as student and ctc_lpa for the highest ctc_lpa offer in each "
      "college (over offers of that college's students). Return every student offer that ties for the college's top "
      "ctc. Use the colleges, students and offers tables.",
      "placements", ["colleges", "students", "offers"],
      [("college 3: offers 27.2 (Kalpesh Shah), 15.1, NULL", "Brahmaputra Delta Institute of Technology | Kalpesh Shah | 27.2",
        "27.2 is the college's top offer."),
       ("college 1: Aswathy Menon has 12.0, 12.2, 12.0, 3.7; Manjunath Kamath has 12.0, 4.6", "Ganga Valley Engineering College | Aswathy Menon | 12.2",
        "Her 12.2 beats the other offers in college 1."),
       ("college 4: no students", "(not returned)", "There are no offers to rank.")],
      ["The top ctc must be found per college, through the students table.",
       "A correlated subquery can join offers to students and filter on the outer college.",
       "WHERE o.ctc_lpa = (SELECT MAX(o2.ctc_lpa) FROM offers o2 JOIN students s2 ON s2.roll_no = o2.roll_no WHERE s2.college_id = c.college_id)."],
      """
SELECT c.name AS college, s.name AS student, o.ctc_lpa
FROM colleges c
JOIN students s ON s.college_id = c.college_id
JOIN offers o ON o.roll_no = s.roll_no
WHERE o.ctc_lpa = (SELECT MAX(o2.ctc_lpa)
                   FROM offers o2
                   JOIN students s2 ON s2.roll_no = o2.roll_no
                   WHERE s2.college_id = c.college_id);
""",
      "The subquery is correlated to the outer college and itself contains a join. The outer query keeps the offers "
      "equal to that college's maximum, so ties all appear. NULL ctc offers never equal the maximum.",
      "Correlating on the student (s2.roll_no = s.roll_no) instead of the college: that gives each student's best "
      "offer, not each college's.",
      ["M3", "M7", "H10"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      equivalent={
          "L3 join: JOIN -> LEFT JOIN": "A college with no students gets s.roll_no = NULL, and the next inner join on "
              "o.roll_no = s.roll_no removes that row again.",
          "L4 join: JOIN -> LEFT JOIN": "A student with no offers gets ctc_lpa = NULL, which never equals the college "
              "maximum, so the WHERE removes it.",
          "L7 join: JOIN -> LEFT JOIN": "An offer with no matching student has s2.college_id = NULL, which fails "
              "s2.college_id = c.college_id, so the maximum is the same."}),

    P("H9", "Bills above the average bill",
      "A bill's total is the sum of qty times the product's price over its lines in sales. Return the bill_no and its "
      "total rounded to 2 decimals as bill_total for every bill whose total is greater than the average bill total. "
      "Only sales lines whose product exists in products count.",
      "kirana", ["sales", "products"],
      [("bill totals: 1001 254, 1002 308, 1003 3950, 1004 800, 1005 728; average 1208", "1003 | 3950",
        "Only bill 1003 (six packs of basmati rice) is above 1208."),
       ("bill 1004: 20 + 420 + 360 = 800", "(not returned)", "Below the average."),
       ("bill 1005: 50 + 650 + 28 = 728", "(not returned)", "Below the average.")],
      ["First get one row per bill with its total, joining sales to products.",
       "Then average those totals in a second derived table.",
       "WHERE total > (SELECT AVG(total) FROM (SELECT SUM(s.qty * p.price) AS total ... GROUP BY s.bill_no) a)."],
      """
SELECT bill_no, ROUND(total, 2) AS bill_total
FROM (SELECT s.bill_no, SUM(s.qty * p.price) AS total
      FROM sales s
      JOIN products p ON p.product_id = s.product_id
      GROUP BY s.bill_no) b
WHERE total > (SELECT AVG(total)
               FROM (SELECT SUM(s.qty * p.price) AS total
                     FROM sales s
                     JOIN products p ON p.product_id = s.product_id
                     GROUP BY s.bill_no) a);
""",
      "The derived table b computes the bill totals; the scalar subquery averages the same totals. Using the same "
      "inner join in both makes sure both sides count the same lines.",
      "Averaging qty * price over sales lines: that is the average line value, which is much smaller than the average "
      "bill.",
      ["M9", "H5", "E3"],
      [("h1", ""), ("h2", "DELETE FROM sales; INSERT INTO products (product_id, name, category, price) VALUES (901, 'Test Item', 'Misc', 10.0);"
                          "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
                          "(1, 901, 1, '2025-01-01', 'cash'), (2, 901, 2, '2025-01-01', 'cash'), (3, 901, 3, '2025-01-01', 'cash');"),
       ("h3", "")],
      mysql="MySQL requires the aliases b and a on the derived tables.",
      equivalent={
          "L4 join: JOIN -> LEFT JOIN": "A sales line with no product adds qty * NULL = NULL, which SUM skips; a bill made "
              "only of such lines gets a NULL total, which AVG skips and NULL > average drops. Same result as the inner join.",
          "L9 join: JOIN -> LEFT JOIN": "Same reason: unmatched lines contribute NULL, which SUM and AVG ignore, so the "
              "average bill total is unchanged."}),

    P("H10", "Top scorer of each match",
      "Join batting to players and return the match_id, player name and runs of the top scorer or scorers of each "
      "match. Order by match_id, then name.",
      "cricket", ["batting", "players"],
      [("match 1: player 12 made 50, player 5 made 42", "1 | Amrendra Jha | 50", "50 is the top score in match 1."),
       ("match 4: 30 (Anirban Chatterjee) and 20", "4 | Anirban Chatterjee | 30", "30 is the top in match 4."),
       ("two players both top-score in one match", "both rows, ordered by name", "Ties are kept and sorted by name.")],
      ["For each innings, find the highest runs in the same match.",
       "Keep the innings that equal it.",
       "WHERE b.runs = (SELECT MAX(x.runs) FROM batting x WHERE x.match_id = b.match_id), then ORDER BY b.match_id, p.name."],
      """
SELECT b.match_id, p.name, b.runs
FROM batting b
JOIN players p ON p.player_id = b.player_id
WHERE b.runs = (SELECT MAX(x.runs) FROM batting x WHERE x.match_id = b.match_id)
ORDER BY b.match_id, p.name;
""",
      "The correlated subquery finds the best score of the current row's match, and the outer query keeps the innings "
      "matching it. Sorting by match_id and then name makes the order unique even with ties.",
      "Grouping by match_id and selecting p.name with MAX(runs): the name is not guaranteed to belong to the top scorer, "
      "and only one name per match is shown.",
      ["M3", "M16", "H8"],
      [("h1", ""), ("h2", "INSERT INTO batting (match_id, player_id, runs, balls) "
                          "SELECT match_id, 9999, MAX(runs) + 100, 50 FROM batting WHERE match_id = (SELECT MIN(match_id) FROM batting);"),
       ("h3", "")],
      ordered=True),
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


MORE_CHECKS = {
    "H9": ("h1", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
                 "(2001, 999, 2, '2024-10-05', 'cash'), (2002, 1, 1, '2024-10-06', 'UPI'), (2002, 998, 1, '2024-10-06', 'UPI');"),
    "H10": ("h1", "INSERT INTO players (player_id, name, team_id, role) VALUES (901, 'Aarav Joshi', 1, 'batter'); "
                  "INSERT INTO batting (match_id, player_id, runs, balls) VALUES (1, 901, 50, 40);"),
}

SALES_B = ("the WHERE tests the bill total, and that total is SUM(s.qty * p.price) over columns of the joined products "
           "table: a line whose product is unknown adds NULL, so a bill with some unknown lines keeps the same total and a "
           "bill of only unknown lines (the hidden rows have both) gets a NULL total that the WHERE drops")

MORE_EQUIVALENT = {
    "H1": {"L1 round: ROUND(AVG(e.salary), 2) -> (AVG(e.salary))": TOL},
    "H8": {"all joins: JOIN -> LEFT JOIN": "the WHERE compares o.ctc_lpa with the college's best offer, and o.ctc_lpa is "
                                           "NULL on every row the LEFT JOINs add (a college with no students, a student "
                                           "with no offers), so those rows are dropped either way"},
    "H9": {"L4 join: JOIN -> LEFT JOIN": SALES_B + "; the average (L9 join) skips that NULL total",
           "L9 join: JOIN -> LEFT JOIN": "the average is AVG of the same bill totals, built from the joined products "
                                         "table's price; a bill of only unknown products has a NULL total, which AVG "
                                         "skips, and a bill with some unknown lines keeps the same total",
           "all joins: JOIN -> LEFT JOIN": SALES_B + ", and the average skips that NULL total",
           "L1 round: ROUND(total, 2) -> (total)": "qty is a whole number and every price has at most two decimals, so a "
                                                   "bill total already has at most two decimals and ROUND changes nothing"},
}
