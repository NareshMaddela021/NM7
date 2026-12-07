"""PostgreSQL and Pandas model answers for the Aggregates & GROUP BY topic."""

ANSWERS = {
    "E1": {
        "postgres": """SELECT COUNT(*) AS total_orders,
       COUNT(partner_id) AS with_partner
FROM orders;""",
        "pandas": """def solve(orders):
    return pd.DataFrame({
        "total_orders": [len(orders)],
        "with_partner": [orders["partner_id"].count()],
    })
""",
    },
    "E2": {
        "postgres": """SELECT COUNT(DISTINCT customer_id) AS buyers
FROM orders;""",
        "pandas": """def solve(orders):
    return pd.DataFrame({"buyers": [orders["customer_id"].nunique()]})
""",
    },
    "E3": {
        "postgres": """SELECT SUM(qty) AS units,
       COUNT(DISTINCT bill_no) AS bills
FROM sales;""",
        "pandas": """def solve(sales):
    return pd.DataFrame({
        "units": [sales["qty"].sum()],
        "bills": [sales["bill_no"].nunique()],
    })
""",
    },
    "E4": {
        "postgres": """SELECT MIN(salary) AS lowest,
       MAX(salary) AS highest
FROM employees;""",
        "pandas": """def solve(employees):
    return pd.DataFrame({
        "lowest": [employees["salary"].min()],
        "highest": [employees["salary"].max()],
    })
""",
    },
    "E5": {
        "postgres": """SELECT ROUND(AVG(ctc_lpa), 2) AS avg_ctc
FROM offers;""",
        "pandas": """def solve(offers):
    return pd.DataFrame({"avg_ctc": [round(offers["ctc_lpa"].mean(), 2)]})
""",
    },
    "E6": {
        "postgres": """SELECT class, COUNT(*) AS bookings
FROM bookings
GROUP BY class;""",
        "pandas": """def solve(bookings):
    return bookings.groupby("class", dropna=False).size().reset_index(name="bookings")
""",
    },
    "E7": {
        "postgres": """SELECT COUNT(*) AS txns,
       SUM(amount) AS total
FROM transactions
WHERE status = 'success';""",
        "pandas": """def solve(transactions):
    ok = transactions[transactions["status"] == "success"]
    return pd.DataFrame({
        "txns": [len(ok)],
        "total": [ok["amount"].sum() if len(ok) else None],
    })
""",
    },
    "E8": {
        "postgres": """SELECT player_id, SUM(runs) AS total_runs
FROM batting
GROUP BY player_id;""",
        "pandas": """def solve(batting):
    return batting.groupby("player_id", as_index=False)["runs"].sum()
""",
    },
    "E9": {
        "postgres": """SELECT stars, COUNT(*) AS ratings
FROM ratings
GROUP BY stars;""",
        "pandas": """def solve(ratings):
    return ratings.groupby("stars", dropna=False).size().reset_index(name="ratings")
""",
    },
    "E10": {
        "postgres": """SELECT status, SUM(fee) AS total_fee
FROM appointments
GROUP BY status;""",
        "pandas": """def solve(appointments):
    return appointments.groupby("status", dropna=False)["fee"].sum(min_count=1).reset_index()
""",
    },
    "E11": {
        "postgres": """SELECT learner_id, COUNT(*) AS lessons
FROM lessons_done
GROUP BY learner_id;""",
        "pandas": """def solve(lessons_done):
    return lessons_done.groupby("learner_id").size().reset_index(name="lessons")
""",
    },
    "E12": {
        "postgres": """SELECT type,
       COUNT(*) AS accounts,
       ROUND(SUM(balance), 2) AS total_balance
FROM accounts
GROUP BY type;""",
        "pandas": """def solve(accounts):
    out = accounts.groupby("type", dropna=False).agg(
        accounts=("account_no", "size"),
        total_balance=("balance", "sum"),
    ).reset_index()
    out["total_balance"] = out["total_balance"].round(2)
    return out
""",
    },
    "E13": {
        "postgres": """SELECT status, ROUND(AVG(amount), 2) AS avg_amount
FROM orders
GROUP BY status;""",
        "pandas": """def solve(orders):
    out = orders.groupby("status", dropna=False)["amount"].mean().round(2)
    return out.reset_index()
""",
    },
    "E14": {
        "postgres": """SELECT payment_mode, COUNT(*) AS orders
FROM orders
GROUP BY payment_mode;""",
        "pandas": """def solve(orders):
    return orders.groupby("payment_mode", dropna=False).size().reset_index(name="orders")
""",
    },
    "E15": {
        "postgres": """SELECT dept_id, COUNT(*) AS headcount
FROM employees
GROUP BY dept_id;""",
        "pandas": """def solve(employees):
    return employees.groupby("dept_id", dropna=False).size().reset_index(name="headcount")
""",
    },
    "E16": {
        "postgres": """SELECT category,
       COUNT(*) AS products,
       ROUND(AVG(price), 2) AS avg_price
FROM products
GROUP BY category;""",
        "pandas": """def solve(products):
    out = products.groupby("category", dropna=False).agg(
        products=("product_id", "size"),
        avg_price=("price", "mean"),
    ).reset_index()
    out["avg_price"] = out["avg_price"].round(2)
    return out
""",
    },
    "E17": {
        "postgres": """SELECT doctor_id, status, COUNT(*) AS appointments
FROM appointments
GROUP BY doctor_id, status;""",
        "pandas": """def solve(appointments):
    return (appointments.groupby(["doctor_id", "status"], dropna=False)
            .size().reset_index(name="appointments"))
""",
    },
    "E18": {
        "postgres": """SELECT company_id, COUNT(*) AS offers, MAX(ctc_lpa) AS best_ctc
FROM offers
GROUP BY company_id;""",
        "pandas": """def solve(offers):
    return offers.groupby("company_id", dropna=False).agg(
        offers=("roll_no", "size"),
        best_ctc=("ctc_lpa", "max"),
    ).reset_index()
""",
    },
    "E19": {
        "postgres": """SELECT device, SUM(minutes_watched) AS minutes
FROM watch_history
GROUP BY device;""",
        "pandas": """def solve(watch_history):
    return (watch_history.groupby("device", dropna=False)["minutes_watched"]
            .sum(min_count=1).reset_index())
""",
    },
    "E20": {
        "postgres": """SELECT sender_id, COUNT(*) AS txns
FROM transactions
GROUP BY sender_id
HAVING COUNT(*) > 2;""",
        "pandas": """def solve(transactions):
    out = transactions.groupby("sender_id").size().reset_index(name="txns")
    return out[out["txns"] > 2]
""",
    },
    "M1": {
        "postgres": """SELECT customer_id, SUM(amount) AS delivered_spend
FROM orders
WHERE status = 'delivered'
GROUP BY customer_id
HAVING SUM(amount) > 1000;""",
        "pandas": """def solve(orders):
    done = orders[orders["status"] == "delivered"]
    out = done.groupby("customer_id", as_index=False)["amount"].sum()
    return out[out["amount"] > 1000]
""",
    },
    "M2": {
        "postgres": """SELECT payment_mode,
       COUNT(*) AS orders,
       COUNT(*) FILTER (WHERE coupon_code IS NOT NULL) AS with_coupon
FROM orders
GROUP BY payment_mode;""",
        "pandas": """def solve(orders):
    return orders.assign(coupon=orders["coupon_code"].notna()).groupby(
        "payment_mode", dropna=False).agg(
        orders=("order_id", "size"),
        with_coupon=("coupon", "sum"),
    ).reset_index()
""",
    },
    "M3": {
        "postgres": """SELECT doctor_id,
       COUNT(*) FILTER (WHERE status = 'completed') AS completed,
       COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled,
       COUNT(*) FILTER (WHERE status = 'no-show') AS no_show
FROM appointments
GROUP BY doctor_id;""",
        "pandas": """def solve(appointments):
    counts = pd.crosstab(appointments["doctor_id"], appointments["status"])
    counts = counts.reindex(columns=["completed", "cancelled", "no-show"], fill_value=0)
    return counts.reset_index()
""",
    },
    "M4": {
        "postgres": """SELECT train_no,
       COUNT(*) AS bookings,
       ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'CNF') / COUNT(*), 2) AS cnf_pct
FROM bookings
GROUP BY train_no;""",
        "pandas": """def solve(bookings):
    out = bookings.assign(cnf=bookings["status"] == "CNF").groupby("train_no").agg(
        bookings=("pnr", "size"),
        cnf=("cnf", "sum"),
    ).reset_index()
    out["cnf_pct"] = (100.0 * out["cnf"] / out["bookings"]).round(2)
    return out[["train_no", "bookings", "cnf_pct"]]
""",
    },
    "M5": {
        "postgres": """SELECT d.name, ROUND(AVG(e.salary), 2) AS avg_salary
FROM employees e
JOIN departments d ON d.dept_id = e.dept_id
GROUP BY d.dept_id, d.name
HAVING AVG(e.salary) > 1500000;""",
        "pandas": """def solve(employees, departments):
    df = employees.merge(departments, on="dept_id", suffixes=("", "_dept"))
    out = df.groupby(["dept_id", "name_dept"], as_index=False)["salary"].mean()
    out = out[out["salary"] > 1500000]
    return out.assign(salary=out["salary"].round(2))[["name_dept", "salary"]]
""",
    },
    "M6": {
        "postgres": """SELECT r.name, COALESCE(SUM(o.amount), 0) AS revenue
FROM restaurants r
LEFT JOIN orders o
  ON o.restaurant_id = r.restaurant_id AND o.status = 'delivered'
GROUP BY r.restaurant_id, r.name;""",
        "pandas": """def solve(restaurants, orders):
    done = orders[orders["status"] == "delivered"]
    df = restaurants.merge(done, on="restaurant_id", how="left")
    out = df.groupby(["restaurant_id", "name"], as_index=False)["amount"].sum()
    return out[["name", "amount"]]
""",
    },
    "M7": {
        "postgres": """SELECT c.name, COUNT(*) AS loans, SUM(l.amount) AS total_amount
FROM customers c
JOIN loans l ON l.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
HAVING COUNT(*) >= 2;""",
        "pandas": """def solve(customers, loans):
    df = customers.merge(loans, on="customer_id")
    out = df.groupby(["customer_id", "name"], as_index=False).agg(
        loans=("loan_id", "size"),
        total_amount=("amount", "sum"),
    )
    return out[out["loans"] >= 2][["name", "loans", "total_amount"]]
""",
    },
    "M8": {
        "postgres": """SELECT t.genre, COUNT(*) AS ratings, ROUND(AVG(r.stars), 2) AS avg_stars
FROM ratings r
JOIN titles t ON t.title_id = r.title_id
GROUP BY t.genre;""",
        "pandas": """def solve(ratings, titles):
    df = ratings.merge(titles, on="title_id")
    out = df.groupby("genre", dropna=False).agg(
        ratings=("stars", "size"),
        avg_stars=("stars", "mean"),
    ).reset_index()
    out["avg_stars"] = out["avg_stars"].round(2)
    return out
""",
    },
    "M9": {
        "postgres": """SELECT p.category, SUM(s.qty * p.price) AS revenue
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY p.category;""",
        "pandas": """def solve(sales, products):
    df = sales.merge(products, on="product_id")
    df["revenue"] = df["qty"] * df["price"]
    return df.groupby("category", dropna=False)["revenue"].sum().reset_index()
""",
    },
    "M10": {
        "postgres": """SELECT t.name, SUM(b.runs) AS team_runs
FROM batting b
JOIN players p ON p.player_id = b.player_id
JOIN teams t ON t.team_id = p.team_id
GROUP BY t.team_id, t.name;""",
        "pandas": """def solve(batting, players, teams):
    df = (batting.merge(players[["player_id", "team_id"]], on="player_id")
          .merge(teams, on="team_id"))
    out = df.groupby(["team_id", "name"], as_index=False)["runs"].sum()
    return out[["name", "runs"]]
""",
    },
    "M11": {
        "postgres": """SELECT c.name,
       COUNT(*) AS students,
       COUNT(s.cgpa) AS with_cgpa,
       ROUND(AVG(s.cgpa), 2) AS avg_cgpa
FROM colleges c
JOIN students s ON s.college_id = c.college_id
GROUP BY c.college_id, c.name;""",
        "pandas": """def solve(colleges, students):
    df = colleges.merge(students, on="college_id", suffixes=("", "_student"))
    g = df.groupby(["college_id", "name"])["cgpa"]
    out = pd.DataFrame({
        "students": g.size(),
        "with_cgpa": g.count(),
        "avg_cgpa": g.mean().round(2),
    }).reset_index()
    return out[["name", "students", "with_cgpa", "avg_cgpa"]]
""",
        "round_ok": {"tolerance": 0.01, "reason": "Two hidden averages are exactly 7.215 and 7.885; SQLite's floating point rounds them to 7.21 and 7.89, exact decimals give 7.22 and 7.89 (PostgreSQL) or 7.22 and 7.88 (pandas)."},
    },
    "M12": {
        "postgres": """SELECT to_char(done_on, 'YYYY-MM') AS month,
       COUNT(*) AS lessons,
       COUNT(DISTINCT learner_id) AS active_learners
FROM lessons_done
GROUP BY month;""",
        "pandas": """def solve(lessons_done):
    df = lessons_done.assign(month=lessons_done["done_on"].str[:7])
    return df.groupby("month").agg(
        lessons=("learner_id", "size"),
        active_learners=("learner_id", "nunique"),
    ).reset_index()
""",
    },
    "M13": {
        "postgres": """SELECT p.category, SUM(oi.qty) AS units, SUM(oi.qty * oi.price) AS revenue
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category;""",
        "pandas": """def solve(order_items, products):
    df = order_items.merge(products[["product_id", "category"]], on="product_id")
    df["revenue"] = df["qty"] * df["price"]
    return df.groupby("category", dropna=False).agg(
        units=("qty", "sum"),
        revenue=("revenue", "sum"),
    ).reset_index()
""",
    },
    "M14": {
        "postgres": """SELECT ward,
       COUNT(*) AS admissions,
       ROUND(AVG(discharge_date - admit_date), 2) AS avg_stay_days
FROM admissions
GROUP BY ward;""",
        "pandas": """def solve(admissions):
    stay = (pd.to_datetime(admissions["discharge_date"])
            - pd.to_datetime(admissions["admit_date"])).dt.days
    out = admissions.assign(stay=stay).groupby("ward", dropna=False).agg(
        admissions=("admission_id", "size"),
        avg_stay_days=("stay", "mean"),
    ).reset_index()
    out["avg_stay_days"] = out["avg_stay_days"].round(2)
    return out
""",
    },
    "M15": {
        "postgres": """SELECT class,
       ROUND(AVG(age), 2) AS avg_age,
       COUNT(*) - COUNT(age) AS unknown_age
FROM bookings
GROUP BY class;""",
        "pandas": """def solve(bookings):
    g = bookings.groupby("class", dropna=False)["age"]
    return pd.DataFrame({
        "avg_age": g.mean().round(2),
        "unknown_age": g.size() - g.count(),
    }).reset_index()
""",
    },
    "M16": {
        "postgres": """SELECT user_id, SUM(minutes_watched) AS minutes
FROM watch_history
WHERE EXTRACT(YEAR FROM watched_on) = 2025
GROUP BY user_id
HAVING SUM(minutes_watched) > 60;""",
        "pandas": """def solve(watch_history):
    w = watch_history[watch_history["watched_on"].str[:4] == "2025"]
    out = w.groupby("user_id", as_index=False)["minutes_watched"].sum()
    return out[out["minutes_watched"] > 60]
""",
    },
    "M17": {
        "postgres": """SELECT loan_id,
       COUNT(paid_date) AS paid,
       COUNT(*) - COUNT(paid_date) AS unpaid,
       COUNT(*) FILTER (WHERE paid_date > due_date) AS late
FROM emi_payments
GROUP BY loan_id;""",
        "pandas": """def solve(emi_payments):
    late = pd.to_datetime(emi_payments["paid_date"]) > pd.to_datetime(emi_payments["due_date"])
    g = emi_payments.assign(late=late).groupby("loan_id")
    return pd.DataFrame({
        "paid": g["paid_date"].count(),
        "unpaid": g.size() - g["paid_date"].count(),
        "late": g["late"].sum(),
    }).reset_index()
""",
    },
    "M18": {
        "postgres": """SELECT player_id,
       SUM(runs) AS runs,
       SUM(balls) AS balls,
       ROUND(100.0 * SUM(runs) / SUM(balls), 2) AS strike_rate
FROM batting
GROUP BY player_id
HAVING SUM(balls) >= 30;""",
        "pandas": """def solve(batting):
    out = batting.groupby("player_id", as_index=False)[["runs", "balls"]].sum()
    out = out[out["balls"] >= 30]
    return out.assign(strike_rate=(100.0 * out["runs"] / out["balls"]).round(2))
""",
    },
    "M19": {
        "postgres": """SELECT d.name,
       COUNT(*) AS headcount,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2) AS pct_of_company
FROM employees e
JOIN departments d ON d.dept_id = e.dept_id
GROUP BY d.dept_id, d.name;""",
        "pandas": """def solve(employees, departments):
    df = employees.merge(departments, on="dept_id", suffixes=("", "_dept"))
    out = df.groupby(["dept_id", "name_dept"]).size().reset_index(name="headcount")
    out["pct_of_company"] = (100.0 * out["headcount"] / len(employees)).round(2)
    return out[["name_dept", "headcount", "pct_of_company"]]
""",
    },
    "M20": {
        "postgres": """SELECT c.city, COUNT(DISTINCT o.restaurant_id) AS restaurants
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE c.city IS NOT NULL
GROUP BY c.city;""",
        "pandas": """def solve(customers, orders):
    df = customers[customers["city"].notna()].merge(orders, on="customer_id")
    return df.groupby("city")["restaurant_id"].nunique().reset_index()
""",
    },
    "H1": {
        "postgres": """WITH ok AS (
  SELECT * FROM transactions WHERE status = 'success'
), sent AS (
  SELECT sender_id AS user_id, SUM(amount) AS amt FROM ok GROUP BY sender_id
), recv AS (
  SELECT receiver_id AS user_id, SUM(amount) AS amt FROM ok GROUP BY receiver_id
)
SELECT u.name,
       COALESCE(s.amt, 0) AS sent,
       COALESCE(r.amt, 0) AS received,
       COALESCE(r.amt, 0) - COALESCE(s.amt, 0) AS net
FROM users u
LEFT JOIN sent s ON s.user_id = u.user_id
LEFT JOIN recv r ON r.user_id = u.user_id;""",
        "pandas": """def solve(users, transactions):
    ok = transactions[transactions["status"] == "success"]
    sent = ok.groupby("sender_id")["amount"].sum()
    received = ok.groupby("receiver_id")["amount"].sum()
    out = users[["name"]].copy()
    out["sent"] = users["user_id"].map(sent).fillna(0)
    out["received"] = users["user_id"].map(received).fillna(0)
    out["net"] = out["received"] - out["sent"]
    return out
""",
    },
    "H2": {
        "postgres": """SELECT p.name,
       COUNT(*) AS lines_sold,
       COUNT(r.order_id) AS lines_returned,
       ROUND(100.0 * COUNT(r.order_id) / COUNT(*), 2) AS return_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
LEFT JOIN (SELECT DISTINCT order_id, product_id FROM returns) r
  ON r.order_id = oi.order_id AND r.product_id = oi.product_id
GROUP BY p.product_id, p.name;""",
        "pandas": """def solve(order_items, products, returns):
    ret = returns[["order_id", "product_id"]].drop_duplicates().assign(returned=1)
    df = (order_items.merge(products[["product_id", "name"]], on="product_id")
          .merge(ret, on=["order_id", "product_id"], how="left"))
    out = df.groupby(["product_id", "name"]).agg(
        lines_sold=("order_id", "size"),
        lines_returned=("returned", "count"),
    ).reset_index()
    out["return_pct"] = (100.0 * out["lines_returned"] / out["lines_sold"]).round(2)
    return out[["name", "lines_sold", "lines_returned", "return_pct"]]
""",
    },
    "H3": {
        "postgres": """SELECT r.name,
       COUNT(*) AS orders,
       COUNT(*) FILTER (WHERE o.status = 'cancelled') AS cancelled,
       ROUND(100.0 * COUNT(*) FILTER (WHERE o.status = 'cancelled') / COUNT(*), 2) AS cancel_pct
FROM restaurants r
JOIN orders o ON o.restaurant_id = r.restaurant_id
GROUP BY r.restaurant_id, r.name
HAVING 100.0 * COUNT(*) FILTER (WHERE o.status = 'cancelled') / COUNT(*) >= 25;""",
        "pandas": """def solve(restaurants, orders):
    df = restaurants.merge(orders, on="restaurant_id")
    df["cancelled"] = df["status"] == "cancelled"
    out = df.groupby(["restaurant_id", "name"]).agg(
        orders=("order_id", "size"),
        cancelled=("cancelled", "sum"),
    ).reset_index()
    pct = 100.0 * out["cancelled"] / out["orders"]
    out = out.assign(cancel_pct=pct.round(2))[pct >= 25]
    return out[["name", "orders", "cancelled", "cancel_pct"]]
""",
    },
    "H4": {
        "postgres": """WITH a AS (
  SELECT patient_id, SUM(fee) AS amt FROM appointments
  WHERE status = 'completed' GROUP BY patient_id
), ad AS (
  SELECT patient_id, SUM(bill_amount) AS amt FROM admissions GROUP BY patient_id
), ph AS (
  SELECT patient_id, SUM(amount) AS amt FROM pharmacy_bills GROUP BY patient_id
)
SELECT p.patient_id, p.name,
       COALESCE(a.amt, 0) + COALESCE(ad.amt, 0) + COALESCE(ph.amt, 0) AS total_spend
FROM patients p
LEFT JOIN a ON a.patient_id = p.patient_id
LEFT JOIN ad ON ad.patient_id = p.patient_id
LEFT JOIN ph ON ph.patient_id = p.patient_id;""",
        "pandas": """def solve(patients, appointments, admissions, pharmacy_bills):
    done = appointments[appointments["status"] == "completed"]
    parts = [
        done.groupby("patient_id")["fee"].sum(),
        admissions.groupby("patient_id")["bill_amount"].sum(),
        pharmacy_bills.groupby("patient_id")["amount"].sum(),
    ]
    out = patients[["patient_id", "name"]].copy()
    out["total_spend"] = sum(out["patient_id"].map(s).fillna(0) for s in parts)
    return out
""",
    },
    "H5": {
        "postgres": """SELECT c.name,
       COUNT(DISTINCT s.roll_no) AS students,
       COUNT(DISTINCT o.roll_no) AS placed,
       ROUND(100.0 * COUNT(DISTINCT o.roll_no) / COUNT(DISTINCT s.roll_no), 2) AS placed_pct
FROM colleges c
JOIN students s ON s.college_id = c.college_id
LEFT JOIN offers o ON o.roll_no = s.roll_no
GROUP BY c.college_id, c.name;""",
        "pandas": """def solve(colleges, students, offers):
    s = students.assign(placed=students["roll_no"].isin(offers["roll_no"]))
    df = colleges.merge(s, on="college_id", suffixes=("", "_student"))
    out = df.groupby(["college_id", "name"]).agg(
        students=("roll_no", "size"),
        placed=("placed", "sum"),
    ).reset_index()
    out["placed_pct"] = (100.0 * out["placed"] / out["students"]).round(2)
    return out[["name", "students", "placed", "placed_pct"]]
""",
    },
    "H6": {
        "postgres": """SELECT s.sale_date,
       COUNT(DISTINCT s.bill_no) AS bills,
       SUM(s.qty * p.price) AS revenue,
       ROUND(SUM(s.qty * p.price) / COUNT(DISTINCT s.bill_no), 2) AS avg_bill
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY s.sale_date
ORDER BY s.sale_date;""",
        "pandas": """def solve(sales, products):
    df = sales.merge(products, on="product_id")
    df["value"] = df["qty"] * df["price"]
    out = df.groupby("sale_date").agg(
        bills=("bill_no", "nunique"),
        revenue=("value", "sum"),
    ).reset_index()
    out["avg_bill"] = (out["revenue"] / out["bills"]).round(2)
    return out.sort_values("sale_date")
""",
    },
    "H7": {
        "postgres": """WITH g AS (
  SELECT DISTINCT w.user_id, t.genre
  FROM watch_history w
  JOIN titles t ON t.title_id = w.title_id
)
SELECT u.name, STRING_AGG(g.genre, ', ' ORDER BY g.genre) AS genres
FROM users u
JOIN g ON g.user_id = u.user_id
GROUP BY u.user_id, u.name;""",
        "pandas": """def solve(users, watch_history, titles):
    g = (watch_history.merge(titles[["title_id", "genre"]], on="title_id")
         [["user_id", "genre"]].drop_duplicates().sort_values("genre"))
    lists = g.groupby("user_id")["genre"].agg(", ".join).reset_index()
    return users.merge(lists, on="user_id")[["name", "genre"]]
""",
    },
    "H8": {
        "postgres": """SELECT CASE WHEN c.credit_score IS NULL THEN 'unknown'
            WHEN c.credit_score >= 800 THEN '800+'
            WHEN c.credit_score >= 700 THEN '700-799'
            ELSE 'below 700' END AS band,
       COUNT(DISTINCT c.customer_id) AS customers,
       COUNT(DISTINCT l.customer_id) AS with_loan
FROM customers c
LEFT JOIN loans l ON l.customer_id = c.customer_id
GROUP BY band;""",
        "pandas": """import numpy as np

def solve(customers, loans):
    score = customers["credit_score"]
    band = np.select(
        [score.isna(), score >= 800, score >= 700],
        ["unknown", "800+", "700-799"],
        default="below 700",
    )
    df = customers.assign(band=band, has_loan=customers["customer_id"].isin(loans["customer_id"]))
    return df.groupby("band").agg(
        customers=("customer_id", "size"),
        with_loan=("has_loan", "sum"),
    ).reset_index()
""",
    },
    "H9": {
        "postgres": """WITH done AS (
  SELECT learner_id, COUNT(DISTINCT lesson_id) AS n
  FROM lessons_done GROUP BY learner_id
)
SELECT to_char(l.signup_date, 'YYYY-MM') AS month,
       COUNT(*) AS signups,
       COUNT(*) FILTER (WHERE d.n >= 3) AS finished_3,
       ROUND(100.0 * COUNT(*) FILTER (WHERE d.n >= 3) / COUNT(*), 2) AS pct
FROM learners l
LEFT JOIN done d ON d.learner_id = l.learner_id
GROUP BY month;""",
        "pandas": """def solve(learners, lessons_done):
    n = lessons_done.groupby("learner_id")["lesson_id"].nunique()
    df = learners.assign(
        month=learners["signup_date"].str[:7],
        finished=learners["learner_id"].map(n).fillna(0) >= 3,
    )
    out = df.groupby("month").agg(
        signups=("learner_id", "size"),
        finished_3=("finished", "sum"),
    ).reset_index()
    out["pct"] = (100.0 * out["finished_3"] / out["signups"]).round(2)
    return out
""",
    },
    "H10": {
        "postgres": """SELECT t.name,
       COUNT(b.pnr) AS bookings,
       COUNT(*) FILTER (WHERE b.status = 'WL') AS waitlisted,
       ROUND(100.0 * COUNT(*) FILTER (WHERE b.status = 'WL') / NULLIF(COUNT(b.pnr), 0), 2) AS wl_pct
FROM trains t
LEFT JOIN bookings b ON b.train_no = t.train_no
GROUP BY t.train_no, t.name;""",
        "pandas": """import numpy as np

def solve(trains, bookings):
    df = trains.merge(bookings, on="train_no", how="left")
    df["wl"] = df["status"] == "WL"
    out = df.groupby(["train_no", "name"]).agg(
        bookings=("pnr", "count"),
        waitlisted=("wl", "sum"),
    ).reset_index()
    out["wl_pct"] = (100.0 * out["waitlisted"] / out["bookings"].replace(0, np.nan)).round(2)
    return out[["name", "bookings", "waitlisted", "wl_pct"]]
""",
    },
}
