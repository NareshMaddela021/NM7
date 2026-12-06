"""PostgreSQL and Pandas model answers for the Joins topic (built by scripts/sql/build_dialects.py)."""

ANSWERS = {
    "E1": {
        "postgres": """SELECT e.name AS employee, d.name AS department
FROM employees e
JOIN departments d ON d.dept_id = e.dept_id;""",
        "pandas": """def solve(employees, departments):
    df = employees.merge(departments, on="dept_id", how="inner", suffixes=("", "_dept"))
    return df[["name", "name_dept"]]
""",
    },
    "E2": {
        "postgres": """SELECT o.order_id, c.name AS customer, o.amount
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
ORDER BY o.order_id;""",
        "pandas": """def solve(orders, customers):
    df = orders.merge(customers, on="customer_id", how="inner")
    return df.sort_values("order_id")[["order_id", "name", "amount"]]
""",
    },
    "E3": {
        "postgres": """SELECT oi.order_id, p.name AS product, oi.qty
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id;""",
        "pandas": """def solve(order_items, products):
    df = order_items.merge(products, on="product_id", how="inner")
    return df[["order_id", "name", "qty"]]
""",
    },
    "E4": {
        "postgres": """SELECT o.roll_no, co.name AS company, o.ctc_lpa
FROM offers o
JOIN companies co ON co.company_id = o.company_id;""",
        "pandas": """def solve(offers, companies):
    df = offers.merge(companies, on="company_id", how="inner")
    return df[["roll_no", "name", "ctc_lpa"]]
""",
    },
    "E5": {
        "postgres": """SELECT p.name AS player, t.name AS team
FROM players p
JOIN teams t ON t.team_id = p.team_id;""",
        "pandas": """def solve(players, teams):
    df = players.merge(teams, on="team_id", how="inner", suffixes=("", "_team"))
    return df[["name", "name_team"]]
""",
    },
    "E6": {
        "postgres": """SELECT b.pnr, b.passenger, t.name AS train
FROM bookings b
JOIN trains t ON t.train_no = b.train_no;""",
        "pandas": """def solve(bookings, trains):
    df = bookings.merge(trains, on="train_no", how="inner")
    return df[["pnr", "passenger", "name"]]
""",
    },
    "E7": {
        "postgres": """SELECT s.bill_no, p.name AS product, s.qty
FROM sales s
JOIN products p ON p.product_id = s.product_id;""",
        "pandas": """def solve(sales, products):
    df = sales.merge(products, on="product_id", how="inner")
    return df[["bill_no", "name", "qty"]]
""",
    },
    "E8": {
        "postgres": """SELECT a.appt_id, d.name AS doctor, a.appt_date
FROM appointments a
JOIN doctors d ON d.doctor_id = a.doctor_id;""",
        "pandas": """def solve(appointments, doctors):
    df = appointments.merge(doctors, on="doctor_id", how="inner")
    return df[["appt_id", "name", "appt_date"]]
""",
    },
    "E9": {
        "postgres": """SELECT t.name AS title, e.season, e.episode_no
FROM episodes e
JOIN titles t ON t.title_id = e.title_id;""",
        "pandas": """def solve(episodes, titles):
    df = episodes.merge(titles, on="title_id", how="inner")
    return df[["name", "season", "episode_no"]]
""",
    },
    "E10": {
        "postgres": """SELECT l.loan_id, c.name AS customer, l.amount
FROM loans l
JOIN customers c ON c.customer_id = l.customer_id;""",
        "pandas": """def solve(loans, customers):
    df = loans.merge(customers, on="customer_id", how="inner")
    return df[["loan_id", "name", "amount"]]
""",
    },
    "E11": {
        "postgres": """SELECT e.name AS employee, d.name AS department
FROM employees e
LEFT JOIN departments d ON d.dept_id = e.dept_id;""",
        "pandas": """def solve(employees, departments):
    df = employees.merge(departments, on="dept_id", how="left", suffixes=("", "_dept"))
    return df[["name", "name_dept"]]
""",
    },
    "E12": {
        "postgres": """SELECT c.name
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_id IS NULL;""",
        "pandas": """def solve(customers, orders):
    df = customers.merge(orders, on="customer_id", how="left", indicator=True)
    return df[df["_merge"] == "left_only"][["name"]]
""",
    },
    "E13": {
        "postgres": """SELECT p.name
FROM products p
LEFT JOIN order_items oi ON oi.product_id = p.product_id
WHERE oi.order_id IS NULL;""",
        "pandas": """def solve(products, order_items):
    df = products.merge(order_items, on="product_id", how="left", indicator=True)
    return df[df["_merge"] == "left_only"][["name"]]
""",
    },
    "E14": {
        "postgres": """SELECT l.name
FROM learners l
LEFT JOIN lessons_done d ON d.learner_id = l.learner_id
WHERE d.learner_id IS NULL;""",
        "pandas": """def solve(learners, lessons_done):
    df = learners.merge(lessons_done, on="learner_id", how="left", indicator=True)
    return df[df["_merge"] == "left_only"][["name"]]
""",
    },
    "E15": {
        "postgres": """SELECT s.roll_no, s.name
FROM students s
LEFT JOIN offers o ON o.roll_no = s.roll_no
WHERE o.roll_no IS NULL;""",
        "pandas": """def solve(students, offers):
    df = students.merge(offers, on="roll_no", how="left", indicator=True)
    return df[df["_merge"] == "left_only"][["roll_no", "name"]]
""",
    },
    "E16": {
        "postgres": """SELECT d.name
FROM doctors d
LEFT JOIN appointments a ON a.doctor_id = d.doctor_id
WHERE a.appt_id IS NULL;""",
        "pandas": """def solve(doctors, appointments):
    df = doctors.merge(appointments, on="doctor_id", how="left", indicator=True)
    return df[df["_merge"] == "left_only"][["name"]]
""",
    },
    "E17": {
        "postgres": """SELECT t.txn_id, u.name AS sender, t.amount
FROM transactions t
JOIN users u ON u.user_id = t.sender_id
ORDER BY t.txn_id;""",
        "pandas": """def solve(transactions, users):
    df = transactions.merge(users, left_on="sender_id", right_on="user_id", how="inner")
    return df.sort_values("txn_id")[["txn_id", "name", "amount"]]
""",
    },
    "E18": {
        "postgres": """SELECT u.name AS user_name, t.name AS title
FROM users u
CROSS JOIN titles t
WHERE u.plan = 'premium' AND t.type = 'movie';""",
        "pandas": """def solve(users, titles):
    premium = users[users["plan"] == "premium"]
    movies = titles[titles["type"] == "movie"]
    df = premium.merge(movies, how="cross", suffixes=("", "_title"))
    return df[["name", "name_title"]]
""",
    },
    "E19": {
        "postgres": """SELECT e.name AS employee, m.name AS manager
FROM employees e
JOIN employees m ON m.emp_id = e.manager_id;""",
        "pandas": """def solve(employees):
    df = employees.merge(employees, left_on="manager_id", right_on="emp_id", how="inner", suffixes=("", "_m"))
    return df[["name", "name_m"]]
""",
    },
    "E20": {
        "postgres": """SELECT t.txn_id, s.name AS sender, r.name AS receiver, t.amount
FROM transactions t
JOIN users s ON s.user_id = t.sender_id
JOIN users r ON r.user_id = t.receiver_id
ORDER BY t.txn_id;""",
        "pandas": """def solve(transactions, users):
    names = users[["user_id", "name"]]
    df = (transactions
          .merge(names.rename(columns={"user_id": "sender_id", "name": "sender"}), on="sender_id")
          .merge(names.rename(columns={"user_id": "receiver_id", "name": "receiver"}), on="receiver_id"))
    return df.sort_values("txn_id")[["txn_id", "sender", "receiver", "amount"]]
""",
    },
    "M1": {
        "postgres": """SELECT e.name AS employee, m.name AS manager
FROM employees e
LEFT JOIN employees m ON m.emp_id = e.manager_id;""",
        "pandas": """def solve(employees):
    df = employees.merge(employees, left_on="manager_id", right_on="emp_id", how="left", suffixes=("", "_m"))
    return df[["name", "name_m"]]
""",
    },
    "M2": {
        "postgres": """SELECT e.name AS employee, e.join_date, m.name AS manager, m.join_date AS manager_join_date
FROM employees e
JOIN employees m ON m.emp_id = e.manager_id
WHERE e.join_date < m.join_date;""",
        "pandas": """def solve(employees):
    df = employees.merge(employees, left_on="manager_id", right_on="emp_id", suffixes=("", "_m"))
    df = df[df["join_date"] < df["join_date_m"]]
    return df[["name", "join_date", "name_m", "join_date_m"]]
""",
    },
    "M3": {
        "postgres": """SELECT o.order_id, c.name AS customer, r.name AS restaurant, o.amount
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN restaurants r ON r.restaurant_id = o.restaurant_id
WHERE o.status = 'delivered'
ORDER BY o.order_id;""",
        "pandas": """def solve(orders, customers, restaurants):
    delivered = orders[orders["status"] == "delivered"]
    df = (delivered
          .merge(customers[["customer_id", "name"]], on="customer_id")
          .merge(restaurants[["restaurant_id", "name"]], on="restaurant_id", suffixes=("", "_rest")))
    return df.sort_values("order_id")[["order_id", "name", "name_rest", "amount"]]
""",
    },
    "M4": {
        "postgres": """SELECT c.name AS customer, o.order_id, p.name AS product
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.coupon_code = 'FLAT100';""",
        "pandas": """def solve(orders, customers, order_items, products):
    flat = orders[orders["coupon_code"] == "FLAT100"]
    df = (flat
          .merge(customers[["customer_id", "name"]], on="customer_id")
          .merge(order_items, on="order_id")
          .merge(products[["product_id", "name"]], on="product_id", suffixes=("", "_product")))
    return df[["name", "order_id", "name_product"]]
""",
    },
    "M5": {
        "postgres": """SELECT c.name, COUNT(o.order_id) AS delivered_orders
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status = 'delivered'
GROUP BY c.customer_id, c.name;""",
        "pandas": """def solve(customers, orders):
    delivered = orders[orders["status"] == "delivered"]
    df = customers.merge(delivered, on="customer_id", how="left")
    return df.groupby(["customer_id", "name"])["order_id"].count().reset_index()[["name", "order_id"]]
""",
    },
    "M6": {
        "postgres": """SELECT co.name AS company, COUNT(o.company_id) AS offers
FROM companies co
LEFT JOIN offers o ON o.company_id = co.company_id
GROUP BY co.company_id, co.name;""",
        "pandas": """def solve(companies, offers):
    counts = offers.groupby("company_id").size().rename("offers").reset_index()
    df = companies.merge(counts, on="company_id", how="left").fillna({"offers": 0})
    return df[["name", "offers"]]
""",
    },
    "M7": {
        "postgres": """SELECT c.category, m.payment_mode, COUNT(s.product_id) AS lines
FROM (SELECT DISTINCT category FROM products WHERE category IS NOT NULL) c
CROSS JOIN (SELECT DISTINCT payment_mode FROM sales WHERE payment_mode IS NOT NULL) m
JOIN products p ON p.category = c.category
LEFT JOIN sales s ON s.product_id = p.product_id AND s.payment_mode = m.payment_mode
GROUP BY c.category, m.payment_mode;""",
        "pandas": """def solve(products, sales):
    cats = products[["category"]].dropna().drop_duplicates()
    modes = sales[["payment_mode"]].dropna().drop_duplicates()
    grid = cats.merge(modes, how="cross")
    lines = (sales.merge(products, on="product_id")
             .groupby(["category", "payment_mode"]).size().rename("lines").reset_index())
    return grid.merge(lines, on=["category", "payment_mode"], how="left").fillna({"lines": 0})
""",
    },
    "M8": {
        "postgres": """SELECT u.name
FROM users u
LEFT JOIN transactions t ON t.sender_id = u.user_id AND t.status = 'success'
WHERE t.txn_id IS NULL;""",
        "pandas": """def solve(users, transactions):
    ok = transactions[transactions["status"] == "success"]
    df = users.merge(ok, left_on="user_id", right_on="sender_id", how="left", indicator=True)
    return df[df["_merge"] == "left_only"][["name"]]
""",
    },
    "M9": {
        "postgres": """SELECT u.name
FROM users u
LEFT JOIN watch_history w ON w.user_id = u.user_id AND EXTRACT(YEAR FROM w.watched_on) = 2025
WHERE w.user_id IS NULL;""",
        "pandas": """def solve(users, watch_history):
    w2025 = watch_history[watch_history["watched_on"].str[:4] == "2025"]
    df = users.merge(w2025, on="user_id", how="left", indicator=True)
    return df[df["_merge"] == "left_only"][["name"]]
""",
    },
    "M10": {
        "postgres": """SELECT u.name AS user_name, t.name AS title, r.stars
FROM ratings r
JOIN users u ON u.user_id = r.user_id
JOIN titles t ON t.title_id = r.title_id
WHERE r.stars >= 4;""",
        "pandas": """def solve(ratings, users, titles):
    good = ratings[ratings["stars"] >= 4]
    df = (good
          .merge(users[["user_id", "name"]], on="user_id")
          .merge(titles[["title_id", "name"]], on="title_id", suffixes=("", "_title")))
    return df[["name", "name_title", "stars"]]
""",
    },
    "M11": {
        "postgres": """SELECT m.match_id, t1.name AS team1, t2.name AS team2, w.name AS winner
FROM matches m
JOIN teams t1 ON t1.team_id = m.team1
JOIN teams t2 ON t2.team_id = m.team2
LEFT JOIN teams w ON w.team_id = m.winner;""",
        "pandas": """def solve(matches, teams):
    t = teams[["team_id", "name"]]
    df = (matches
          .merge(t.rename(columns={"team_id": "team1", "name": "team1_name"}), on="team1")
          .merge(t.rename(columns={"team_id": "team2", "name": "team2_name"}), on="team2")
          .merge(t.rename(columns={"team_id": "winner", "name": "winner_name"}), on="winner", how="left"))
    return df[["match_id", "team1_name", "team2_name", "winner_name"]]
""",
    },
    "M12": {
        "postgres": """SELECT p.name AS player, t.name AS team, b.match_id, b.runs
FROM batting b
JOIN players p ON p.player_id = b.player_id
JOIN teams t ON t.team_id = p.team_id
WHERE b.runs >= 30;""",
        "pandas": """def solve(batting, players, teams):
    big = batting[batting["runs"] >= 30]
    df = (big
          .merge(players, on="player_id")
          .merge(teams, on="team_id", suffixes=("", "_team")))
    return df[["name", "name_team", "match_id", "runs"]]
""",
    },
    "M13": {
        "postgres": """SELECT DISTINCT c.customer_id, c.name
FROM customers c
JOIN accounts a ON a.customer_id = c.customer_id
LEFT JOIN loans l ON l.customer_id = c.customer_id
WHERE l.loan_id IS NULL;""",
        "pandas": """def solve(customers, accounts, loans):
    df = (customers
          .merge(accounts, on="customer_id")
          .merge(loans, on="customer_id", how="left", indicator=True))
    return df[df["_merge"] == "left_only"][["customer_id", "name"]].drop_duplicates()
""",
    },
    "M14": {
        "postgres": """SELECT c.name AS customer, l.loan_id, e.due_date, e.paid_date
FROM emi_payments e
JOIN loans l ON l.loan_id = e.loan_id
JOIN customers c ON c.customer_id = l.customer_id
WHERE e.paid_date > e.due_date
ORDER BY l.loan_id, e.due_date;""",
        "pandas": """def solve(emi_payments, loans, customers):
    late = emi_payments[emi_payments["paid_date"] > emi_payments["due_date"]]
    df = (late
          .merge(loans[["loan_id", "customer_id"]], on="loan_id")
          .merge(customers, on="customer_id"))
    return df.sort_values(["loan_id", "due_date"])[["name", "loan_id", "due_date", "paid_date"]]
""",
    },
    "M15": {
        "postgres": """SELECT c.name AS customer, COUNT(DISTINCT o.order_id) AS orders, COUNT(*) AS item_lines
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY c.customer_id, c.name;""",
        "pandas": """def solve(customers, orders, order_items):
    df = customers.merge(orders, on="customer_id").merge(order_items, on="order_id")
    out = df.groupby(["customer_id", "name"]).agg(orders=("order_id", "nunique"), item_lines=("order_id", "size"))
    return out.reset_index()[["name", "orders", "item_lines"]]
""",
    },
    "M16": {
        "postgres": """SELECT DISTINCT p.name
FROM sales a
JOIN products cp ON cp.product_id = a.product_id
JOIN sales b ON b.bill_no = a.bill_no AND b.product_id <> a.product_id
JOIN products p ON p.product_id = b.product_id
WHERE cp.name = 'Curd 400g';""",
        "pandas": """def solve(sales, products):
    curd_ids = products.loc[products["name"] == "Curd 400g", "product_id"]
    curd = sales.loc[sales["product_id"].isin(curd_ids), ["bill_no", "product_id"]]
    same_bill = curd.merge(sales, on="bill_no", suffixes=("_curd", ""))
    others = same_bill[same_bill["product_id"] != same_bill["product_id_curd"]]
    return others.merge(products, on="product_id")[["name"]].drop_duplicates()
""",
    },
    "M17": {
        "postgres": """SELECT a.passenger AS passenger_1, b.passenger AS passenger_2, t.name AS train, a.travel_date
FROM bookings a
JOIN bookings b ON b.train_no = a.train_no AND b.travel_date = a.travel_date AND b.class = a.class AND a.pnr < b.pnr
JOIN trains t ON t.train_no = a.train_no;""",
        "pandas": """def solve(bookings, trains):
    keys = ["train_no", "travel_date", "class"]
    b = bookings.dropna(subset=keys)
    pairs = b.merge(b, on=keys, suffixes=("_1", "_2"))
    pairs = pairs[pairs["pnr_1"] < pairs["pnr_2"]]
    df = pairs.merge(trains, on="train_no")
    return df[["passenger_1", "passenger_2", "name", "travel_date"]]
""",
    },
    "M18": {
        "postgres": """SELECT a.name AS employee_1, b.name AS employee_2, a.city
FROM employees a
JOIN employees b ON b.city = a.city AND a.emp_id < b.emp_id;""",
        "pandas": """def solve(employees):
    e = employees.dropna(subset=["city"])
    pairs = e.merge(e, on="city", suffixes=("_1", "_2"))
    pairs = pairs[pairs["emp_id_1"] < pairs["emp_id_2"]]
    return pairs[["name_1", "name_2", "city"]]
""",
    },
    "M19": {
        "postgres": """SELECT DISTINCT l.learner_id, l.name
FROM learners l
JOIN lessons_done a ON a.learner_id = l.learner_id AND a.lesson_id = 2
LEFT JOIN lessons_done b ON b.learner_id = l.learner_id AND b.lesson_id = 3
WHERE b.learner_id IS NULL;""",
        "pandas": """def solve(learners, lessons_done):
    done2 = lessons_done[lessons_done["lesson_id"] == 2]
    done3 = lessons_done[lessons_done["lesson_id"] == 3]
    df = (learners
          .merge(done2, on="learner_id")
          .merge(done3, on="learner_id", how="left", suffixes=("", "_3"), indicator=True))
    return df[df["_merge"] == "left_only"][["learner_id", "name"]].drop_duplicates()
""",
    },
    "M20": {
        "postgres": """SELECT s.name AS student, c.name AS college, co.name AS company, o.ctc_lpa
FROM offers o
JOIN students s ON s.roll_no = o.roll_no
JOIN colleges c ON c.college_id = s.college_id
JOIN companies co ON co.company_id = o.company_id
WHERE c.tier = 1;""",
        "pandas": """def solve(offers, students, colleges, companies):
    df = (offers
          .merge(students[["roll_no", "name", "college_id"]], on="roll_no")
          .merge(colleges.rename(columns={"name": "college"}), on="college_id")
          .merge(companies.rename(columns={"name": "company"}), on="company_id"))
    df = df[df["tier"] == 1]
    return df[["name", "college", "company", "ctc_lpa"]]
""",
    },
    "H1": {
        "postgres": """SELECT e.name AS employee, m.name AS manager, g.name AS skip_manager
FROM employees e
JOIN employees m ON m.emp_id = e.manager_id
LEFT JOIN employees g ON g.emp_id = m.manager_id;""",
        "pandas": """def solve(employees):
    emp = employees[["emp_id", "name", "manager_id"]]
    df = emp.merge(emp, left_on="manager_id", right_on="emp_id", suffixes=("", "_m"))
    skip = emp[["emp_id", "name"]].rename(columns={"emp_id": "manager_id_m", "name": "skip"})
    df = df.merge(skip, on="manager_id_m", how="left")
    return df[["name", "name_m", "skip"]]
""",
    },
    "H2": {
        "postgres": """SELECT d.name AS department, COUNT(e.emp_id) AS cross_dept_reports
FROM departments d
LEFT JOIN (employees e JOIN employees m ON m.emp_id = e.manager_id AND m.dept_id <> e.dept_id)
  ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.name;""",
        "pandas": """def solve(departments, employees):
    pairs = employees.merge(employees, left_on="manager_id", right_on="emp_id", suffixes=("", "_m"))
    cross = pairs[pairs["dept_id_m"].notna() & (pairs["dept_id_m"] != pairs["dept_id"])]
    counts = cross.groupby("dept_id").size().rename("cross_dept_reports").reset_index()
    df = departments.merge(counts, on="dept_id", how="left").fillna({"cross_dept_reports": 0})
    return df[["name", "cross_dept_reports"]]
""",
    },
    "H3": {
        "postgres": """SELECT DISTINCT a.name AS user_a, b.name AS user_b
FROM transactions t1
JOIN transactions t2 ON t2.sender_id = t1.receiver_id AND t2.receiver_id = t1.sender_id
JOIN users a ON a.user_id = t1.sender_id
JOIN users b ON b.user_id = t1.receiver_id
WHERE t1.status = 'success' AND t2.status = 'success' AND t1.sender_id < t1.receiver_id;""",
        "pandas": """def solve(transactions, users):
    paid = transactions.loc[transactions["status"] == "success", ["sender_id", "receiver_id"]]
    back = paid.rename(columns={"sender_id": "receiver_id", "receiver_id": "sender_id"})
    both = paid.merge(back, on=["sender_id", "receiver_id"])
    both = both[both["sender_id"] < both["receiver_id"]]
    names = users[["user_id", "name"]]
    df = (both
          .merge(names.rename(columns={"user_id": "sender_id", "name": "user_a"}), on="sender_id")
          .merge(names.rename(columns={"user_id": "receiver_id", "name": "user_b"}), on="receiver_id"))
    return df[["user_a", "user_b"]].drop_duplicates()
""",
    },
    "H4": {
        "postgres": """SELECT u.name, COUNT(DISTINCT s.txn_id) AS sent, COUNT(DISTINCT r.txn_id) AS received
FROM users u
LEFT JOIN transactions s ON s.sender_id = u.user_id AND s.status = 'success'
LEFT JOIN transactions r ON r.receiver_id = u.user_id AND r.status = 'success'
GROUP BY u.user_id, u.name;""",
        "pandas": """def solve(users, transactions):
    ok = transactions[transactions["status"] == "success"]
    sent = ok.groupby("sender_id").size().rename("sent")
    received = ok.groupby("receiver_id").size().rename("received")
    df = (users
          .merge(sent, left_on="user_id", right_index=True, how="left")
          .merge(received, left_on="user_id", right_index=True, how="left"))
    return df[["name", "sent", "received"]].fillna(0)
""",
    },
    "H5": {
        "postgres": """SELECT c.name AS customer, p.name AS product, r.return_date, oi.qty * oi.price AS refund
FROM returns r
JOIN order_items oi ON oi.order_id = r.order_id AND oi.product_id = r.product_id
JOIN orders o ON o.order_id = r.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN products p ON p.product_id = r.product_id;""",
        "pandas": """def solve(returns, order_items, orders, customers, products):
    df = returns.merge(order_items, on=["order_id", "product_id"])
    df["refund"] = df["qty"] * df["price"]
    df = (df
          .merge(orders[["order_id", "customer_id"]], on="order_id")
          .merge(customers[["customer_id", "name"]], on="customer_id")
          .merge(products[["product_id", "name"]], on="product_id", suffixes=("", "_product")))
    return df[["name", "name_product", "return_date", "refund"]]
""",
    },
    "H6": {
        "postgres": """WITH bought AS (
  SELECT o.customer_id, oi.product_id
  FROM orders o
  JOIN order_items oi ON oi.order_id = o.order_id
)
SELECT DISTINCT c.name AS customer, p.name AS product
FROM carts ca
JOIN customers c ON c.customer_id = ca.customer_id
JOIN products p ON p.product_id = ca.product_id
LEFT JOIN bought b ON b.customer_id = ca.customer_id AND b.product_id = ca.product_id
WHERE b.customer_id IS NULL;""",
        "pandas": """def solve(carts, customers, products, orders, order_items):
    bought = orders.merge(order_items, on="order_id")[["customer_id", "product_id"]]
    df = (carts
          .merge(customers[["customer_id", "name"]], on="customer_id")
          .merge(products[["product_id", "name"]], on="product_id", suffixes=("", "_product"))
          .merge(bought, on=["customer_id", "product_id"], how="left", indicator=True))
    return df[df["_merge"] == "left_only"][["name", "name_product"]].drop_duplicates()
""",
    },
    "H7": {
        "postgres": """SELECT DISTINCT u.name AS user_name, t.name AS title
FROM watch_history w
JOIN users u ON u.user_id = w.user_id
JOIN titles t ON t.title_id = w.title_id
LEFT JOIN ratings r ON r.user_id = w.user_id AND r.title_id = w.title_id
WHERE r.user_id IS NULL;""",
        "pandas": """def solve(watch_history, users, titles, ratings):
    df = (watch_history
          .merge(users[["user_id", "name"]], on="user_id")
          .merge(titles[["title_id", "name"]], on="title_id", suffixes=("", "_title"))
          .merge(ratings[["user_id", "title_id"]], on=["user_id", "title_id"], how="left", indicator=True))
    return df[df["_merge"] == "left_only"][["name", "name_title"]].drop_duplicates()
""",
    },
    "H8": {
        "postgres": """SELECT p.name AS player, b.match_id, opp.name AS opponent
FROM batting b
JOIN players p ON p.player_id = b.player_id
JOIN matches m ON m.match_id = b.match_id
JOIN teams opp ON opp.team_id = CASE WHEN p.team_id = m.team1 THEN m.team2 ELSE m.team1 END
WHERE p.team_id IN (m.team1, m.team2);""",
        "pandas": """import numpy as np

def solve(batting, players, matches, teams):
    df = batting.merge(players, on="player_id").merge(matches, on="match_id")
    df = df[(df["team_id"] == df["team1"]) | (df["team_id"] == df["team2"])].copy()
    df["opp_id"] = np.where(df["team_id"] == df["team1"], df["team2"], df["team1"])
    df = df.merge(teams, left_on="opp_id", right_on="team_id", suffixes=("", "_opp"))
    return df[["name", "match_id", "name_opp"]]
""",
    },
    "H9": {
        "postgres": """SELECT d.name AS doctor, COUNT(DISTINCT ad.patient_id) AS later_admitted
FROM doctors d
LEFT JOIN appointments a ON a.doctor_id = d.doctor_id AND a.status = 'completed'
LEFT JOIN admissions ad ON ad.patient_id = a.patient_id AND ad.admit_date > a.appt_date
GROUP BY d.doctor_id, d.name;""",
        "pandas": """def solve(doctors, appointments, admissions):
    done = appointments[appointments["status"] == "completed"]
    pairs = done.merge(admissions, on="patient_id")
    pairs = pairs[pairs["admit_date"] > pairs["appt_date"]]
    counts = pairs.groupby("doctor_id")["patient_id"].nunique().rename("later_admitted").reset_index()
    df = doctors.merge(counts, on="doctor_id", how="left").fillna({"later_admitted": 0})
    return df[["name", "later_admitted"]]
""",
    },
    "H10": {
        "postgres": """SELECT c.name AS customer, COUNT(DISTINCT l.loan_id) AS loans, COUNT(e.loan_id) AS missed_emis
FROM customers c
LEFT JOIN loans l ON l.customer_id = c.customer_id
LEFT JOIN emi_payments e ON e.loan_id = l.loan_id AND e.paid_date IS NULL
GROUP BY c.customer_id, c.name;""",
        "pandas": """def solve(customers, loans, emi_payments):
    n_loans = loans.groupby("customer_id").size().rename("loans")
    unpaid = emi_payments[emi_payments["paid_date"].isna()].merge(loans, on="loan_id")
    n_missed = unpaid.groupby("customer_id").size().rename("missed_emis")
    df = (customers
          .merge(n_loans, left_on="customer_id", right_index=True, how="left")
          .merge(n_missed, left_on="customer_id", right_index=True, how="left"))
    return df[["name", "loans", "missed_emis"]].fillna(0)
""",
    },
}
