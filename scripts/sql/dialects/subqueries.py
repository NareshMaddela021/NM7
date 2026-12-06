"""PostgreSQL and Pandas model answers for the Subqueries topic."""

ANSWERS = {
    "E1": {
        "postgres": """SELECT order_id, amount
FROM orders
WHERE amount > (SELECT AVG(amount) FROM orders);""",
        "pandas": """def solve(orders):
    avg = orders["amount"].mean()
    return orders.loc[orders["amount"] > avg, ["order_id", "amount"]]
""",
    },
    "E2": {
        "postgres": """SELECT name, salary
FROM employees
WHERE salary = (SELECT MAX(salary) FROM employees);""",
        "pandas": """def solve(employees):
    top = employees["salary"].max()
    return employees.loc[employees["salary"] == top, ["name", "salary"]]
""",
    },
    "E3": {
        "postgres": """SELECT name, price
FROM products
WHERE price > (SELECT AVG(price) FROM products);""",
        "pandas": """def solve(products):
    avg = products["price"].mean()
    return products.loc[products["price"] > avg, ["name", "price"]]
""",
    },
    "E4": {
        "postgres": """SELECT pnr, passenger, age
FROM bookings
WHERE age = (SELECT MAX(age) FROM bookings);""",
        "pandas": """def solve(bookings):
    oldest = bookings["age"].max()
    return bookings.loc[bookings["age"] == oldest, ["pnr", "passenger", "age"]]
""",
    },
    "E5": {
        "postgres": """SELECT user_id, name
FROM users
WHERE user_id IN (SELECT sender_id FROM transactions);""",
        "pandas": """def solve(users, transactions):
    sent = users["user_id"].isin(transactions["sender_id"])
    return users.loc[sent, ["user_id", "name"]]
""",
    },
    "E6": {
        "postgres": """SELECT roll_no, name
FROM students s
WHERE NOT EXISTS (SELECT 1 FROM offers o WHERE o.roll_no = s.roll_no);""",
        "pandas": """def solve(students, offers):
    has_offer = students["roll_no"].isin(offers["roll_no"])
    return students.loc[~has_offer, ["roll_no", "name"]]
""",
    },
    "E7": {
        "postgres": """SELECT product_id, name
FROM products p
WHERE NOT EXISTS (SELECT 1 FROM order_items oi WHERE oi.product_id = p.product_id);""",
        "pandas": """def solve(products, order_items):
    ordered = products["product_id"].isin(order_items["product_id"])
    return products.loc[~ordered, ["product_id", "name"]]
""",
    },
    "E8": {
        "postgres": """SELECT player_id, name
FROM players p
WHERE NOT EXISTS (SELECT 1 FROM batting b WHERE b.player_id = p.player_id);""",
        "pandas": """def solve(players, batting):
    batted = players["player_id"].isin(batting["player_id"])
    return players.loc[~batted, ["player_id", "name"]]
""",
    },
    "E9": {
        "postgres": """SELECT patient_id, name
FROM patients p
WHERE EXISTS (SELECT 1 FROM admissions a WHERE a.patient_id = p.patient_id);""",
        "pandas": """def solve(patients, admissions):
    admitted = patients["patient_id"].isin(admissions["patient_id"])
    return patients.loc[admitted, ["patient_id", "name"]]
""",
    },
    "E10": {
        "postgres": """SELECT customer_id, name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM accounts a WHERE a.customer_id = c.customer_id);""",
        "pandas": """def solve(customers, accounts):
    has_account = customers["customer_id"].isin(accounts["customer_id"])
    return customers.loc[~has_account, ["customer_id", "name"]]
""",
    },
    "E11": {
        "postgres": """SELECT title_id, name
FROM titles t
WHERE NOT EXISTS (SELECT 1 FROM watch_history w WHERE w.title_id = t.title_id);""",
        "pandas": """def solve(titles, watch_history):
    watched = titles["title_id"].isin(watch_history["title_id"])
    return titles.loc[~watched, ["title_id", "name"]]
""",
    },
    "E12": {
        "postgres": """SELECT learner_id, name
FROM learners l
WHERE NOT EXISTS (SELECT 1 FROM lessons_done d WHERE d.learner_id = l.learner_id);""",
        "pandas": """def solve(learners, lessons_done):
    did_any = learners["learner_id"].isin(lessons_done["learner_id"])
    return learners.loc[~did_any, ["learner_id", "name"]]
""",
    },
    "E13": {
        "postgres": """SELECT appt_id, fee
FROM appointments
WHERE fee > (SELECT AVG(fee) FROM appointments);""",
        "pandas": """def solve(appointments):
    avg = appointments["fee"].mean()
    return appointments.loc[appointments["fee"] > avg, ["appt_id", "fee"]]
""",
    },
    "E14": {
        "postgres": """SELECT match_id, player_id, runs
FROM batting
WHERE runs = (SELECT MAX(runs) FROM batting);""",
        "pandas": """def solve(batting):
    top = batting["runs"].max()
    return batting.loc[batting["runs"] == top, ["match_id", "player_id", "runs"]]
""",
    },
    "E15": {
        "postgres": """SELECT loan_id, type, amount
FROM loans
WHERE amount < (SELECT AVG(amount) FROM loans);""",
        "pandas": """def solve(loans):
    avg = loans["amount"].mean()
    return loans.loc[loans["amount"] < avg, ["loan_id", "type", "amount"]]
""",
    },
    "E16": {
        "postgres": """SELECT name, duration_min
FROM titles
WHERE type = 'movie'
  AND duration_min > (SELECT AVG(duration_min) FROM titles WHERE type = 'movie');""",
        "pandas": """def solve(titles):
    movies = titles[titles["type"] == "movie"]
    avg = movies["duration_min"].mean()
    return movies.loc[movies["duration_min"] > avg, ["name", "duration_min"]]
""",
    },
    "E17": {
        "postgres": """SELECT product_id, name
FROM products
WHERE category = (SELECT category FROM products WHERE product_id = 3)
  AND product_id <> 3;""",
        "pandas": """def solve(products):
    cat = products.loc[products["product_id"] == 3, "category"]
    same = products["category"].isin(cat) & (products["product_id"] != 3)
    return products.loc[same, ["product_id", "name"]]
""",
    },
    "E18": {
        "postgres": """SELECT order_id, amount
FROM orders
WHERE customer_id IN (SELECT customer_id FROM customers WHERE city = 'Nagpur');""",
        "pandas": """def solve(orders, customers):
    nagpur = customers.loc[customers["city"] == "Nagpur", "customer_id"]
    return orders.loc[orders["customer_id"].isin(nagpur), ["order_id", "amount"]]
""",
    },
    "E19": {
        "postgres": """SELECT txn_id, amount
FROM transactions
WHERE sender_id IN (SELECT user_id FROM users WHERE bank = 'Narmada Gramin Bank');""",
        "pandas": """def solve(transactions, users):
    bank_users = users.loc[users["bank"] == "Narmada Gramin Bank", "user_id"]
    return transactions.loc[transactions["sender_id"].isin(bank_users), ["txn_id", "amount"]]
""",
    },
    "E20": {
        "postgres": """SELECT customer_id, name
FROM customers
WHERE customer_id IN (SELECT customer_id FROM orders WHERE coupon_code IS NOT NULL);""",
        "pandas": """def solve(customers, orders):
    with_coupon = orders.loc[orders["coupon_code"].notna(), "customer_id"]
    return customers.loc[customers["customer_id"].isin(with_coupon), ["customer_id", "name"]]
""",
    },
    "M1": {
        "postgres": """SELECT e.name, e.dept_id, e.salary
FROM employees e
WHERE e.salary > (SELECT AVG(x.salary) FROM employees x WHERE x.dept_id = e.dept_id);""",
        "pandas": """def solve(employees):
    dept_avg = employees.groupby("dept_id")["salary"].transform("mean")
    return employees.loc[employees["salary"] > dept_avg, ["name", "dept_id", "salary"]]
""",
    },
    "M2": {
        "postgres": """SELECT restaurant_id, ROUND(AVG(amount), 2) AS avg_amount
FROM orders
GROUP BY restaurant_id
HAVING AVG(amount) > (SELECT AVG(amount) FROM orders);""",
        "pandas": """def solve(orders):
    avg = orders.groupby("restaurant_id")["amount"].mean().reset_index()
    above = avg[avg["amount"] > orders["amount"].mean()]
    return above.assign(avg_amount=above["amount"].round(2))[["restaurant_id", "avg_amount"]]
""",
    },
    "M3": {
        "postgres": """SELECT o.customer_id, o.order_id, o.order_date
FROM orders o
WHERE o.order_date = (SELECT MAX(x.order_date) FROM orders x WHERE x.customer_id = o.customer_id);""",
        "pandas": """def solve(orders):
    latest = orders.groupby("customer_id")["order_date"].transform("max")
    return orders.loc[orders["order_date"] == latest, ["customer_id", "order_id", "order_date"]]
""",
        "pg_checks": {2: "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) SELECT 9001, customer_id, MAX(order_date), 'UPI', NULL FROM orders WHERE customer_id = 1 GROUP BY customer_id;"},
    },
    "M4": {
        "postgres": """SELECT partner_id, name
FROM delivery_partners p
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.partner_id = p.partner_id);""",
        "pandas": """def solve(delivery_partners, orders):
    busy = delivery_partners["partner_id"].isin(orders["partner_id"])
    return delivery_partners.loc[~busy, ["partner_id", "name"]]
""",
    },
    "M5": {
        "postgres": """SELECT emp_id, name
FROM employees e
WHERE NOT EXISTS (SELECT 1 FROM employees r WHERE r.manager_id = e.emp_id);""",
        "pandas": """def solve(employees):
    manages = employees["emp_id"].isin(employees["manager_id"])
    return employees.loc[~manages, ["emp_id", "name"]]
""",
    },
    "M6": {
        "postgres": """WITH t AS (SELECT train_no, COUNT(*) AS cnt FROM bookings GROUP BY train_no)
SELECT train_no, cnt
FROM t
WHERE cnt > (SELECT AVG(cnt) FROM t);""",
        "pandas": """def solve(bookings):
    t = bookings.groupby("train_no").size().reset_index(name="cnt")
    return t[t["cnt"] > t["cnt"].mean()]
""",
    },
    "M7": {
        "postgres": """SELECT s.roll_no, s.name, s.cgpa
FROM students s
WHERE s.cgpa > (SELECT AVG(x.cgpa) FROM students x WHERE x.college_id = s.college_id);""",
        "pandas": """def solve(students):
    college_avg = students.groupby("college_id")["cgpa"].transform("mean")
    return students.loc[students["cgpa"] > college_avg, ["roll_no", "name", "cgpa"]]
""",
    },
    "M8": {
        "postgres": """SELECT p.name,
       (SELECT COUNT(*) FROM batting b WHERE b.player_id = p.player_id) AS innings
FROM players p;""",
        "pandas": """def solve(players, batting):
    innings = batting.groupby("player_id").size()
    out = players[["name"]].copy()
    out["innings"] = players["player_id"].map(innings).fillna(0)
    return out
""",
    },
    "M9": {
        "postgres": """WITH t AS (SELECT product_id, SUM(qty) AS total_qty FROM sales GROUP BY product_id)
SELECT product_id, total_qty
FROM t
WHERE total_qty > (SELECT AVG(total_qty) FROM t);""",
        "pandas": """def solve(sales):
    t = sales.groupby("product_id")["qty"].sum().reset_index(name="total_qty")
    return t[t["total_qty"] > t["total_qty"].mean()]
""",
    },
    "M10": {
        "postgres": """SELECT loan_id, customer_id, amount
FROM loans
WHERE amount > (SELECT MAX(balance) FROM accounts);""",
        "pandas": """def solve(loans, accounts):
    top_balance = accounts["balance"].max()
    return loans.loc[loans["amount"] > top_balance, ["loan_id", "customer_id", "amount"]]
""",
    },
    "M11": {
        "postgres": """SELECT r.user_id, r.title_id, r.stars
FROM ratings r
WHERE NOT EXISTS (SELECT 1 FROM watch_history w
                  WHERE w.user_id = r.user_id AND w.title_id = r.title_id);""",
        "pandas": """def solve(ratings, watch_history):
    m = ratings.merge(watch_history[["user_id", "title_id"]], on=["user_id", "title_id"],
                      how="left", indicator=True)
    return m.loc[m["_merge"] == "left_only", ["user_id", "title_id", "stars"]]
""",
    },
    "M12": {
        "postgres": """SELECT u.name,
       COALESCE((SELECT SUM(t.amount) FROM transactions t
                 WHERE t.receiver_id = u.user_id AND t.status = 'success'), 0) AS received
FROM users u;""",
        "pandas": """def solve(users, transactions):
    ok = transactions[transactions["status"] == "success"]
    received = ok.groupby("receiver_id")["amount"].sum()
    out = users[["name"]].copy()
    out["received"] = users["user_id"].map(received).fillna(0)
    return out
""",
    },
    "M13": {
        "postgres": """SELECT p.name, p.city, p.age
FROM patients p
WHERE p.age > (SELECT AVG(x.age) FROM patients x WHERE x.city = p.city);""",
        "pandas": """def solve(patients):
    city_avg = patients.groupby("city")["age"].transform("mean")
    return patients.loc[patients["age"] > city_avg, ["name", "city", "age"]]
""",
    },
    "M14": {
        "postgres": """WITH t AS (SELECT learner_id, COUNT(*) AS done FROM lessons_done GROUP BY learner_id)
SELECT l.name, t.done
FROM learners l
JOIN t ON t.learner_id = l.learner_id
WHERE t.done > (SELECT AVG(done) FROM t);""",
        "pandas": """def solve(learners, lessons_done):
    t = lessons_done.groupby("learner_id").size().reset_index(name="done")
    t = t[t["done"] > t["done"].mean()]
    return learners.merge(t, on="learner_id", how="inner")[["name", "done"]]
""",
    },
    "M15": {
        "postgres": """SELECT name, category, price
FROM products
WHERE price < (SELECT MIN(price) FROM products WHERE category = 'Electronics');""",
        "pandas": """def solve(products):
    cheapest_gadget = products.loc[products["category"] == "Electronics", "price"].min()
    return products.loc[products["price"] < cheapest_gadget, ["name", "category", "price"]]
""",
    },
    "M16": {
        "postgres": """SELECT c.name, o.order_time, o.amount
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_time = (SELECT MAX(x.order_time) FROM orders x WHERE x.customer_id = c.customer_id);""",
        "pandas": """def solve(customers, orders):
    latest = orders.groupby("customer_id")["order_time"].transform("max")
    recent = orders[orders["order_time"] == latest]
    m = customers.merge(recent, on="customer_id", how="inner")
    return m[["name", "order_time", "amount"]]
""",
    },
    "M17": {
        "postgres": """SELECT b.pnr, b.train_no, b.age
FROM bookings b
WHERE b.age > (SELECT AVG(x.age) FROM bookings x WHERE x.train_no = b.train_no);""",
        "pandas": """def solve(bookings):
    train_avg = bookings.groupby("train_no")["age"].transform("mean")
    return bookings.loc[bookings["age"] > train_avg, ["pnr", "train_no", "age"]]
""",
    },
    "M18": {
        "postgres": """SELECT title_id, ROUND(AVG(stars), 2) AS avg_stars
FROM ratings
GROUP BY title_id
HAVING AVG(stars) > (SELECT AVG(stars) FROM ratings);""",
        "pandas": """def solve(ratings):
    avg = ratings.groupby("title_id")["stars"].mean().reset_index()
    above = avg[avg["stars"] > ratings["stars"].mean()]
    return above.assign(avg_stars=above["stars"].round(2))[["title_id", "avg_stars"]]
""",
        "pg_checks": {2: "ALTER TABLE ratings ALTER COLUMN stars TYPE NUMERIC; INSERT INTO ratings (user_id, title_id, stars, rated_on) SELECT 9001, 9001, AVG(stars), '2025-01-01' FROM ratings;"},
    },
    "M19": {
        "postgres": """SELECT company_id, name
FROM companies c
WHERE EXISTS (SELECT 1 FROM offers o
              WHERE o.company_id = c.company_id
                AND o.ctc_lpa > (SELECT AVG(ctc_lpa) FROM offers));""",
        "pandas": """def solve(companies, offers):
    big = offers.loc[offers["ctc_lpa"] > offers["ctc_lpa"].mean(), "company_id"]
    return companies.loc[companies["company_id"].isin(big), ["company_id", "name"]]
""",
    },
    "M20": {
        "postgres": """SELECT team_id, name
FROM teams t
WHERE NOT EXISTS (SELECT 1 FROM matches m WHERE m.winner = t.team_id);""",
        "pandas": """def solve(teams, matches):
    won = teams["team_id"].isin(matches["winner"])
    return teams.loc[~won, ["team_id", "name"]]
""",
    },
    "H1": {
        "postgres": """SELECT d.name, ROUND(AVG(e.salary), 2) AS avg_salary
FROM departments d
JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.name
HAVING AVG(e.salary) = (SELECT MAX(avg_sal)
                        FROM (SELECT AVG(salary) AS avg_sal
                              FROM employees
                              WHERE dept_id IS NOT NULL
                              GROUP BY dept_id) t);""",
        "pandas": """def solve(departments, employees):
    avg = employees.groupby("dept_id")["salary"].mean().reset_index(name="avg_salary")
    best = avg[avg["avg_salary"] == avg["avg_salary"].max()]
    m = departments.merge(best, on="dept_id", how="inner")
    return m.assign(avg_salary=m["avg_salary"].round(2))[["name", "avg_salary"]]
""",
    },
    "H2": {
        "postgres": """SELECT l.learner_id, l.name
FROM learners l
JOIN lessons_done d ON d.learner_id = l.learner_id
GROUP BY l.learner_id, l.name
HAVING COUNT(DISTINCT d.lesson_id) = (SELECT COUNT(DISTINCT lesson_id) FROM lessons_done);""",
        "pandas": """def solve(learners, lessons_done):
    all_lessons = lessons_done["lesson_id"].nunique()
    done = lessons_done.groupby("learner_id")["lesson_id"].nunique()
    finished = done[done == all_lessons].index
    return learners.loc[learners["learner_id"].isin(finished), ["learner_id", "name"]]
""",
    },
    "H3": {
        "postgres": """SELECT MAX(amount) AS second_highest
FROM orders
WHERE amount < (SELECT MAX(amount) FROM orders);""",
        "pandas": """def solve(orders):
    top = orders["amount"].max()
    second = orders.loc[orders["amount"] < top, "amount"].max()
    return pd.DataFrame({"second_highest": [second]})
""",
    },
    "H4": {
        "postgres": """SELECT l.loan_id, c.name
FROM loans l
JOIN customers c ON c.customer_id = l.customer_id
WHERE EXISTS (SELECT 1 FROM emi_payments p WHERE p.loan_id = l.loan_id)
  AND NOT EXISTS (SELECT 1 FROM emi_payments p
                  WHERE p.loan_id = l.loan_id
                    AND (p.paid_date IS NULL OR p.paid_date > p.due_date));""",
        "pandas": """def solve(loans, customers, emi_payments):
    p = emi_payments
    late = p.loc[p["paid_date"].isna() | (p["paid_date"] > p["due_date"]), "loan_id"]
    ok = loans[loans["loan_id"].isin(p["loan_id"]) & ~loans["loan_id"].isin(late)]
    return ok.merge(customers, on="customer_id", how="inner")[["loan_id", "name"]]
""",
    },
    "H5": {
        "postgres": """WITH t AS (SELECT user_id, SUM(minutes_watched) AS total FROM watch_history GROUP BY user_id)
SELECT u.name, t.total
FROM users u
JOIN t ON t.user_id = u.user_id
WHERE t.total > (SELECT AVG(total) FROM t);""",
        "pandas": """def solve(users, watch_history):
    t = watch_history.groupby("user_id")["minutes_watched"].sum().reset_index(name="total")
    t = t[t["total"] > t["total"].mean()]
    return users.merge(t, on="user_id", how="inner")[["name", "total"]]
""",
    },
    "H6": {
        "postgres": """SELECT name, received, sent
FROM (SELECT u.name,
             COALESCE((SELECT SUM(amount) FROM transactions t
                       WHERE t.receiver_id = u.user_id AND t.status = 'success'), 0) AS received,
             COALESCE((SELECT SUM(amount) FROM transactions t
                       WHERE t.sender_id = u.user_id AND t.status = 'success'), 0) AS sent
      FROM users u) x
WHERE received > sent;""",
        "pandas": """def solve(users, transactions):
    ok = transactions[transactions["status"] == "success"]
    out = users[["name"]].copy()
    out["received"] = users["user_id"].map(ok.groupby("receiver_id")["amount"].sum()).fillna(0)
    out["sent"] = users["user_id"].map(ok.groupby("sender_id")["amount"].sum()).fillna(0)
    return out[out["received"] > out["sent"]]
""",
    },
    "H7": {
        "postgres": """SELECT d.name, COUNT(*) AS completed
FROM doctors d
JOIN appointments a ON a.doctor_id = d.doctor_id
WHERE a.status = 'completed'
GROUP BY d.doctor_id, d.name
HAVING COUNT(*) = (SELECT MAX(cnt)
                   FROM (SELECT COUNT(*) AS cnt
                         FROM appointments
                         WHERE status = 'completed'
                         GROUP BY doctor_id) t);""",
        "pandas": """def solve(doctors, appointments):
    done = appointments[appointments["status"] == "completed"]
    cnt = done.groupby("doctor_id", dropna=False).size().reset_index(name="completed")
    top = cnt[cnt["completed"] == cnt["completed"].max()]
    return doctors.merge(top, on="doctor_id", how="inner")[["name", "completed"]]
""",
    },
    "H8": {
        "postgres": """SELECT c.name AS college, s.name AS student, o.ctc_lpa
FROM colleges c
JOIN students s ON s.college_id = c.college_id
JOIN offers o ON o.roll_no = s.roll_no
WHERE o.ctc_lpa = (SELECT MAX(o2.ctc_lpa)
                   FROM offers o2
                   JOIN students s2 ON s2.roll_no = o2.roll_no
                   WHERE s2.college_id = c.college_id);""",
        "pandas": """def solve(colleges, students, offers):
    so = students.merge(offers, on="roll_no", how="inner")
    so = so[so["ctc_lpa"] == so.groupby("college_id")["ctc_lpa"].transform("max")]
    m = so.merge(colleges, on="college_id", how="inner", suffixes=("_student", "_college"))
    return m[["name_college", "name_student", "ctc_lpa"]]
""",
        "pandas_equivalent": {
            'merge: how="inner" -> how="left" at 85': "students without an offer get a NaN ctc_lpa, which never equals the college maximum, so the filter drops them",
        },
        "pandas_not_caught": {
            'merge: how="inner" -> how="left" at 225': "needs a student whose college_id is missing from colleges and holds that college's top offer; the shared rows have none",
        },
    },
    "H9": {
        "postgres": """WITH b AS (SELECT s.bill_no, SUM(s.qty * p.price) AS total
           FROM sales s
           JOIN products p ON p.product_id = s.product_id
           GROUP BY s.bill_no)
SELECT bill_no, ROUND(total, 2) AS bill_total
FROM b
WHERE total > (SELECT AVG(total) FROM b);""",
        "pandas": """def solve(sales, products):
    s = sales.merge(products, on="product_id", how="inner")
    s["line"] = s["qty"] * s["price"]
    b = s.groupby("bill_no")["line"].sum().reset_index(name="total")
    b = b[b["total"] > b["total"].mean()]
    return b.assign(bill_total=b["total"].round(2))[["bill_no", "bill_total"]]
""",
    },
    "H10": {
        "postgres": """SELECT b.match_id, p.name, b.runs
FROM batting b
JOIN players p ON p.player_id = b.player_id
WHERE b.runs = (SELECT MAX(x.runs) FROM batting x WHERE x.match_id = b.match_id)
ORDER BY b.match_id, p.name;""",
        "pandas": """def solve(batting, players):
    top = batting[batting["runs"] == batting.groupby("match_id")["runs"].transform("max")]
    m = top.merge(players, on="player_id", how="inner")
    return m.sort_values(["match_id", "name"], kind="stable")[["match_id", "name", "runs"]]
""",
        "pg_checks": {2: "INSERT INTO batting (match_id, player_id, runs, balls) SELECT match_id, 9999, MAX(runs) + 100, 50 FROM batting WHERE match_id = (SELECT MIN(match_id) FROM batting) GROUP BY match_id;"},
    },
}
