"""PostgreSQL and Pandas model answers for the Strings & CASE topic."""

ANSWERS = {
    "E1": {
        "postgres": """SELECT user_id, name, UPPER(bank) AS bank_upper
FROM users;
""",
        "pandas": """def solve(users):
    return users.assign(bank_upper=users.bank.str.upper())[["user_id", "name", "bank_upper"]]
""",
    },
    "E2": {
        "postgres": """SELECT pnr, TRIM(passenger) AS passenger, LENGTH(TRIM(passenger)) AS name_length
FROM bookings
WHERE LENGTH(TRIM(passenger)) > 13;
""",
        "pandas": """def solve(bookings):
    name = bookings.passenger.str.strip()
    df = bookings.assign(passenger=name, name_length=name.str.len())
    return df[df.name_length > 13][["pnr", "passenger", "name_length"]]
""",
    },
    "E3": {
        "postgres": """SELECT doctor_id, SUBSTR(name, 5) AS short_name, department
FROM doctors;
""",
        "pandas": """def solve(doctors):
    return doctors.assign(short_name=doctors.name.str[4:])[["doctor_id", "short_name", "department"]]
""",
    },
    "E4": {
        "postgres": """SELECT user_id,
       SPLIT_PART(TRIM(upi_id), '@', 1) AS handle,
       SUBSTR(TRIM(upi_id), STRPOS(TRIM(upi_id), '@') + 1) AS bank_code
FROM users
WHERE upi_id IS NOT NULL;
""",
        "pandas": """def solve(users):
    u = users[users.upi_id.notna()]
    parts = u.upi_id.str.strip().str.partition("@")
    return pd.DataFrame({"user_id": u.user_id, "handle": parts[0], "bank_code": parts[2]})
""",
    },
    "E5": {
        "postgres": """SELECT customer_id, SPLIT_PART(TRIM(name), ' ', 1) AS first_name
FROM customers;
""",
        "pandas": """def solve(customers):
    first = customers.name.str.strip().str.partition(" ")[0]
    return customers.assign(first_name=first)[["customer_id", "first_name"]]
""",
    },
    "E6": {
        "postgres": """SELECT product_id, LOWER(REPLACE(TRIM(name), ' ', '-')) AS slug
FROM products;
""",
        "pandas": """def solve(products):
    slug = products.name.str.strip().str.replace(" ", "-").str.lower()
    return products.assign(slug=slug)[["product_id", "slug"]]
""",
    },
    "E7": {
        "postgres": """SELECT customer_id,
       name || ' (' || COALESCE(TRIM(city), 'city unknown') || ')' AS label
FROM customers;
""",
        "pandas": """def solve(customers):
    city = customers.city.str.strip().fillna("city unknown")
    return customers.assign(label=customers.name + " (" + city + ")")[["customer_id", "label"]]
""",
    },
    "E8": {
        "postgres": """SELECT emp_id, name,
       CASE WHEN salary IS NULL THEN 'unknown'
            WHEN salary >= 3000000 THEN 'high'
            WHEN salary >= 1500000 THEN 'mid'
            ELSE 'low' END AS band
FROM employees;
""",
        "pandas": """import numpy as np

def solve(employees):
    s = employees.salary
    band = np.select([s.isna(), s >= 3000000, s >= 1500000], ["unknown", "high", "mid"], "low")
    return employees.assign(band=band)[["emp_id", "name", "band"]]
""",
    },
    "E9": {
        "postgres": """SELECT pnr, passenger,
       CASE status WHEN 'CNF' THEN 'Confirmed'
                   WHEN 'RAC' THEN 'RAC'
                   WHEN 'WL' THEN 'Waitlisted'
                   ELSE 'Other' END AS status_text
FROM bookings;
""",
        "pandas": """def solve(bookings):
    names = {"CNF": "Confirmed", "RAC": "RAC", "WL": "Waitlisted"}
    text = bookings.status.map(names).fillna("Other")
    return bookings.assign(status_text=text)[["pnr", "passenger", "status_text"]]
""",
    },
    "E10": {
        "postgres": """SELECT player_id, name,
       CASE role WHEN 'batter' THEN 'BAT'
                 WHEN 'bowler' THEN 'BOWL'
                 WHEN 'all-rounder' THEN 'AR'
                 ELSE 'OTHER' END AS role_code
FROM players;
""",
        "pandas": """def solve(players):
    codes = {"batter": "BAT", "bowler": "BOWL", "all-rounder": "AR"}
    code = players.role.map(codes).fillna("OTHER")
    return players.assign(role_code=code)[["player_id", "name", "role_code"]]
""",
    },
    "E11": {
        "postgres": """SELECT user_id, title_id, watched_on,
       CASE WHEN device IN ('tv', 'laptop') THEN 'big screen'
            WHEN device IN ('mobile', 'tablet') THEN 'small screen'
            ELSE 'unknown' END AS screen
FROM watch_history;
""",
        "pandas": """import numpy as np

def solve(watch_history):
    d = watch_history.device
    screen = np.select([d.isin(["tv", "laptop"]), d.isin(["mobile", "tablet"])],
                       ["big screen", "small screen"], "unknown")
    return watch_history.assign(screen=screen)[["user_id", "title_id", "watched_on", "screen"]]
""",
    },
    "E12": {
        "postgres": """SELECT roll_no,
       '20' || LEFT(roll_no, 2) AS batch,
       SUBSTR(roll_no, 3, 2) AS branch_code
FROM students;
""",
        "pandas": """def solve(students):
    r = students.roll_no
    return pd.DataFrame({"roll_no": r, "batch": "20" + r.str[:2], "branch_code": r.str[2:4]})
""",
    },
    "E13": {
        "postgres": """SELECT customer_id, 'XXXXXX' || RIGHT(account_no, 4) AS masked, type
FROM accounts;
""",
        "pandas": """def solve(accounts):
    masked = "XXXXXX" + accounts.account_no.str[-4:]
    return accounts.assign(masked=masked)[["customer_id", "masked", "type"]]
""",
    },
    "E14": {
        "postgres": """SELECT patient_id, name,
       CASE gender WHEN 'M' THEN 'Male'
                   WHEN 'F' THEN 'Female'
                   ELSE 'Not given' END AS gender_label
FROM patients;
""",
        "pandas": """def solve(patients):
    label = patients.gender.map({"M": "Male", "F": "Female"}).fillna("Not given")
    return patients.assign(gender_label=label)[["patient_id", "name", "gender_label"]]
""",
    },
    "E15": {
        "postgres": """SELECT learner_id, name
FROM learners
WHERE LOWER(TRIM(state)) = 'odisha';
""",
        "pandas": """def solve(learners):
    return learners[learners.state.str.strip().str.lower() == "odisha"][["learner_id", "name"]]
""",
    },
    "E16": {
        "postgres": """SELECT COUNT(*) AS total,
       COUNT(*) FILTER (WHERE status = 'delivered') AS delivered,
       COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled
FROM orders;
""",
        "pandas": """def solve(orders):
    return pd.DataFrame({"total": [len(orders)],
                         "delivered": [(orders.status == "delivered").sum()],
                         "cancelled": [(orders.status == "cancelled").sum()]})
""",
    },
    "E17": {
        "postgres": """SELECT order_id, COALESCE(UPPER(TRIM(coupon_code)), 'NONE') AS coupon
FROM orders;
""",
        "pandas": """def solve(orders):
    coupon = orders.coupon_code.str.strip().str.upper().fillna("NONE")
    return orders.assign(coupon=coupon)[["order_id", "coupon"]]
""",
    },
    "E18": {
        "postgres": """SELECT product_id, name,
       CASE WHEN price < 50 THEN 'budget'
            WHEN price < 200 THEN 'regular'
            ELSE 'premium' END AS band
FROM products;
""",
        "pandas": """import numpy as np

def solve(products):
    p = products.price
    band = np.select([p < 50, p < 200], ["budget", "regular"], "premium")
    return products.assign(band=band)[["product_id", "name", "band"]]
""",
    },
    "E19": {
        "postgres": """SELECT episode_id, title_id,
       'S' || LPAD(season::text, 2, '0') || 'E' || LPAD(episode_no::text, 2, '0') AS code
FROM episodes;
""",
        "pandas": """def solve(episodes):
    s = episodes.season.astype(int).astype(str).str.zfill(2)
    e = episodes.episode_no.astype(int).astype(str).str.zfill(2)
    return episodes.assign(code="S" + s + "E" + e)[["episode_id", "title_id", "code"]]
""",
    },
    "E20": {
        "postgres": """SELECT emp_id, LOWER(REPLACE(TRIM(name), ' ', '.')) || '@staff.example' AS email
FROM employees;
""",
        "pandas": """def solve(employees):
    email = employees.name.str.strip().str.replace(" ", ".").str.lower() + "@staff.example"
    return employees.assign(email=email)[["emp_id", "email"]]
""",
    },
    "M1": {
        "postgres": """SELECT LOWER(SUBSTR(TRIM(upi_id), STRPOS(TRIM(upi_id), '@') + 1)) AS bank_code,
       COUNT(*) AS users
FROM users
WHERE upi_id IS NOT NULL
GROUP BY 1;
""",
        "pandas": """def solve(users):
    u = users[users.upi_id.notna()]
    code = u.upi_id.str.strip().str.partition("@")[2].str.lower()
    return code.value_counts().rename_axis("bank_code").reset_index(name="users")
""",
    },
    "M2": {
        "postgres": """SELECT COALESCE(LOWER(TRIM(city)), 'unknown') AS city,
       COUNT(*) AS customers
FROM customers
GROUP BY 1;
""",
        "pandas": """def solve(customers):
    city = customers.city.str.strip().str.lower().fillna("unknown")
    return city.value_counts().rename_axis("city").reset_index(name="customers")
""",
    },
    "M3": {
        "postgres": """SELECT customer_id,
       COUNT(*) FILTER (WHERE payment_mode = 'UPI') AS upi,
       COUNT(*) FILTER (WHERE payment_mode = 'card') AS card,
       COUNT(*) FILTER (WHERE payment_mode = 'COD') AS cod
FROM orders
GROUP BY customer_id;
""",
        "pandas": """def solve(orders):
    m = orders.payment_mode
    flags = orders.assign(upi=m == "UPI", card=m == "card", cod=m == "COD")
    return flags.groupby("customer_id", dropna=False)[["upi", "card", "cod"]].sum().reset_index()
""",
    },
    "M4": {
        "postgres": """SELECT t.train_no, t.name,
       COUNT(*) FILTER (WHERE b.status = 'CNF') AS cnf,
       COUNT(*) FILTER (WHERE b.status = 'RAC') AS rac,
       COUNT(*) FILTER (WHERE b.status = 'WL') AS wl
FROM trains t
LEFT JOIN bookings b ON b.train_no = t.train_no
GROUP BY t.train_no, t.name;
""",
        "pandas": """def solve(trains, bookings):
    m = trains.merge(bookings[["train_no", "status"]], on="train_no", how="left")
    s = m.status
    m = m.assign(cnf=s == "CNF", rac=s == "RAC", wl=s == "WL")
    return m.groupby(["train_no", "name"], dropna=False)[["cnf", "rac", "wl"]].sum().reset_index()
""",
    },
    "M5": {
        "postgres": """SELECT d.doctor_id, d.name,
       COUNT(*) FILTER (WHERE a.status = 'completed') AS completed,
       COUNT(*) FILTER (WHERE a.status = 'cancelled') AS cancelled,
       COUNT(*) FILTER (WHERE a.status = 'no-show') AS no_show,
       COALESCE(SUM(a.fee) FILTER (WHERE a.status = 'completed'), 0) AS completed_fees
FROM doctors d
LEFT JOIN appointments a ON a.doctor_id = d.doctor_id
GROUP BY d.doctor_id, d.name;
""",
        "pandas": """def solve(doctors, appointments):
    m = doctors.merge(appointments, on="doctor_id", how="left")
    s = m.status
    m = m.assign(completed=s == "completed", cancelled=s == "cancelled", no_show=s == "no-show",
                 completed_fees=m.fee.where(s == "completed"))
    cols = ["completed", "cancelled", "no_show", "completed_fees"]
    return m.groupby(["doctor_id", "name"], dropna=False)[cols].sum().reset_index()
""",
    },
    "M6": {
        "postgres": """SELECT p.name,
       COALESCE(SUM(s.qty) FILTER (WHERE LOWER(s.payment_mode) = 'cash'), 0) AS cash_qty,
       COALESCE(SUM(s.qty) FILTER (WHERE LOWER(s.payment_mode) = 'card'), 0) AS card_qty,
       COALESCE(SUM(s.qty) FILTER (WHERE LOWER(s.payment_mode) = 'upi'), 0) AS upi_qty
FROM products p
JOIN sales s ON s.product_id = p.product_id
GROUP BY p.product_id, p.name;
""",
        "pandas": """def solve(products, sales):
    m = products.merge(sales, on="product_id", how="inner")
    mode = m.payment_mode.str.lower()
    m = m.assign(cash_qty=m.qty.where(mode == "cash", 0),
                 card_qty=m.qty.where(mode == "card", 0),
                 upi_qty=m.qty.where(mode == "upi", 0))
    out = m.groupby(["product_id", "name"], dropna=False)[["cash_qty", "card_qty", "upi_qty"]].sum()
    return out.reset_index().drop(columns="product_id")
""",
    },
    "M7": {
        "postgres": """SELECT r.city,
       COUNT(*) FILTER (WHERE EXTRACT(YEAR FROM o.order_time) = 2024) AS orders_2024,
       COUNT(*) FILTER (WHERE EXTRACT(YEAR FROM o.order_time) = 2025) AS orders_2025
FROM restaurants r
JOIN orders o ON o.restaurant_id = r.restaurant_id
GROUP BY r.city;
""",
        "pandas": """def solve(restaurants, orders):
    m = restaurants[["restaurant_id", "city"]].merge(orders, on="restaurant_id", how="inner")
    year = m.order_time.str[:4]
    m = m.assign(orders_2024=year == "2024", orders_2025=year == "2025")
    return m.groupby("city", dropna=False)[["orders_2024", "orders_2025"]].sum().reset_index()
""",
    },
    "M8": {
        "postgres": """SELECT pnr, passenger, class
FROM bookings
WHERE travel_date = DATE '2024-10-31'
ORDER BY CASE class WHEN '1A' THEN 1 WHEN '2A' THEN 2 WHEN '3A' THEN 3 WHEN 'SL' THEN 4 ELSE 5 END,
         pnr;
""",
        "pandas": """def solve(bookings):
    b = bookings[bookings.travel_date == "2024-10-31"]
    rank = b["class"].map({"1A": 1, "2A": 2, "3A": 3, "SL": 4}).fillna(5)
    b = b.assign(rank=rank).sort_values(["rank", "pnr"], kind="stable")
    return b[["pnr", "passenger", "class"]]
""",
    },
    "M9": {
        "postgres": """SELECT category, COUNT(*) AS products,
       COUNT(*) FILTER (WHERE price > 1500) AS costly
FROM products
GROUP BY category;
""",
        "pandas": """def solve(products):
    p = products.assign(costly=products.price > 1500)
    return (p.groupby("category", dropna=False)
             .agg(products=("product_id", "size"), costly=("costly", "sum"))
             .reset_index())
""",
    },
    "M10": {
        "postgres": """SELECT d.name AS department,
       STRING_AGG(e.name, ', ' ORDER BY e.salary DESC NULLS LAST, e.name) AS team
FROM departments d
JOIN employees e ON e.dept_id = d.dept_id
GROUP BY d.dept_id, d.name;
""",
        "pandas": """def solve(departments, employees):
    d = departments.rename(columns={"name": "department"})
    m = d.merge(employees, on="dept_id", how="inner")
    m = m.sort_values(["salary", "name"], ascending=[False, True], kind="stable")
    out = m.groupby(["dept_id", "department"])["name"].agg(", ".join).reset_index(name="team")
    return out[["department", "team"]]
""",
    },
    "M11": {
        "postgres": """SELECT o.roll_no,
       STRING_AGG(c.name, ', ' ORDER BY o.offer_date NULLS FIRST, c.name) AS companies
FROM offers o
JOIN companies c ON c.company_id = o.company_id
GROUP BY o.roll_no;
""",
        "pandas": """def solve(offers, companies):
    m = offers.merge(companies, on="company_id", how="inner")
    m = m.sort_values(["offer_date", "name"], na_position="first", kind="stable")
    return m.groupby("roll_no", dropna=False)["name"].agg(", ".join).reset_index(name="companies")
""",
    },
    "M12": {
        "postgres": """WITH t AS (
  SELECT team1 AS team_id FROM matches
  UNION ALL
  SELECT team2 FROM matches
)
SELECT tm.name, COUNT(t.team_id) AS played
FROM teams tm
LEFT JOIN t ON t.team_id = tm.team_id
GROUP BY tm.team_id, tm.name;
""",
        "pandas": """def solve(teams, matches):
    played = pd.concat([matches.team1, matches.team2]).value_counts()
    return teams.assign(played=teams.team_id.map(played).fillna(0))[["name", "played"]]
""",
    },
    "M13": {
        "postgres": """SELECT CASE WHEN credit_score IS NULL THEN 'no score'
            WHEN credit_score >= 800 THEN 'excellent'
            WHEN credit_score >= 700 THEN 'good'
            ELSE 'fair' END AS band,
       COUNT(*) AS customers
FROM customers
GROUP BY 1;
""",
        "pandas": """import numpy as np

def solve(customers):
    s = customers.credit_score
    band = pd.Series(np.select([s.isna(), s >= 800, s >= 700], ["no score", "excellent", "good"], "fair"))
    return band.value_counts().rename_axis("band").reset_index(name="customers")
""",
    },
    "M14": {
        "postgres": """SELECT user_id,
       'Hi ' || SPLIT_PART(TRIM(name), ' ', 1)
       || ' (' || COALESCE(UPPER(plan), 'NO PLAN') || ')' AS greeting
FROM users;
""",
        "pandas": """def solve(users):
    first = users.name.str.strip().str.partition(" ")[0]
    plan = users.plan.str.upper().fillna("NO PLAN")
    return users.assign(greeting="Hi " + first + " (" + plan + ")")[["user_id", "greeting"]]
""",
    },
    "M15": {
        "postgres": """SELECT user_id,
       UPPER(LEFT(TRIM(name), 1) || LEFT(SPLIT_PART(TRIM(name), ' ', 2), 1)) AS initials
FROM users;
""",
        "pandas": """def solve(users):
    parts = users.name.str.strip().str.partition(" ")
    initials = (parts[0].str[:1] + parts[2].str[:1]).str.upper()
    return users.assign(initials=initials)[["user_id", "initials"]]
""",
    },
    "M16": {
        "postgres": """SELECT learner_id,
       MIN(done_on) FILTER (WHERE lesson_id = 1) AS lesson_1,
       MIN(done_on) FILTER (WHERE lesson_id = 2) AS lesson_2,
       MIN(done_on) FILTER (WHERE lesson_id = 3) AS lesson_3
FROM lessons_done
GROUP BY learner_id;
""",
        "pandas": """def solve(lessons_done):
    wide = lessons_done.pivot_table(index="learner_id", columns="lesson_id",
                                    values="done_on", aggfunc="min")
    learners = lessons_done.learner_id.drop_duplicates()
    return wide.reindex(index=learners, columns=[1, 2, 3]).reset_index()
""",
    },
    "M17": {
        "postgres": """WITH spend AS (
  SELECT patient_id, bill_amount AS amount FROM admissions
  UNION ALL
  SELECT patient_id, amount FROM pharmacy_bills
)
SELECT patient_id, COALESCE(SUM(amount), 0) AS total_spend
FROM spend
GROUP BY patient_id;
""",
        "pandas": """def solve(admissions, pharmacy_bills):
    spend = pd.concat([admissions[["patient_id", "bill_amount"]].rename(columns={"bill_amount": "amount"}),
                       pharmacy_bills[["patient_id", "amount"]]])
    return spend.groupby("patient_id", dropna=False)["amount"].sum().reset_index(name="total_spend")
""",
    },
    "M18": {
        "postgres": """SELECT s.bill_no, SUM(s.qty * p.price) AS total,
       CASE WHEN SUM(s.qty * p.price) >= 1000 THEN 'big' ELSE 'small' END AS size
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY s.bill_no;
""",
        "pandas": """import numpy as np

def solve(sales, products):
    m = sales.merge(products, on="product_id", how="inner")
    t = m.assign(total=m.qty * m.price).groupby("bill_no", dropna=False)["total"].sum().reset_index()
    return t.assign(size=np.where(t.total >= 1000, "big", "small"))
""",
    },
    "M19": {
        "postgres": """SELECT t.name,
       COUNT(*) FILTER (WHERE r.stars >= 4) AS good,
       COUNT(*) FILTER (WHERE r.stars = 3) AS okay,
       COUNT(*) FILTER (WHERE r.stars <= 2) AS poor
FROM titles t
LEFT JOIN ratings r ON r.title_id = t.title_id
GROUP BY t.title_id, t.name;
""",
        "pandas": """def solve(titles, ratings):
    m = titles[["title_id", "name"]].merge(ratings, on="title_id", how="left")
    s = m.stars
    m = m.assign(good=s >= 4, okay=s == 3, poor=s <= 2)
    out = m.groupby(["title_id", "name"], dropna=False)[["good", "okay", "poor"]].sum().reset_index()
    return out.drop(columns="title_id")
""",
    },
    "M20": {
        "postgres": """SELECT loan_id, status, amount
FROM loans
ORDER BY CASE status WHEN 'defaulted' THEN 1 WHEN 'active' THEN 2 WHEN 'closed' THEN 3 ELSE 4 END,
         amount DESC NULLS LAST, loan_id;
""",
        "pandas": """def solve(loans):
    rank = loans.status.map({"defaulted": 1, "active": 2, "closed": 3}).fillna(4)
    out = loans.assign(rank=rank).sort_values(["rank", "amount", "loan_id"],
                                              ascending=[True, False, True], kind="stable")
    return out[["loan_id", "status", "amount"]]
""",
    },
    "H1": {
        "postgres": """SELECT u.user_id, TRIM(u.name) AS name,
       COUNT(*) FILTER (WHERE t.status = 'success' AND t.amount < 1000) AS small,
       COUNT(*) FILTER (WHERE t.status = 'success' AND t.amount >= 1000 AND t.amount < 10000) AS medium,
       COUNT(*) FILTER (WHERE t.status = 'success' AND t.amount >= 10000) AS large,
       COUNT(*) FILTER (WHERE t.status = 'failed') AS failed
FROM users u
LEFT JOIN transactions t ON t.sender_id = u.user_id
GROUP BY u.user_id;
""",
        "pandas": """def solve(users, transactions):
    m = users.merge(transactions, left_on="user_id", right_on="sender_id", how="left")
    ok, a = m.status == "success", m.amount
    m = m.assign(name=m.name.str.strip(), small=ok & (a < 1000), medium=ok & (a >= 1000) & (a < 10000),
                 large=ok & (a >= 10000), failed=m.status == "failed")
    cols = ["small", "medium", "large", "failed"]
    return m.groupby(["user_id", "name"], dropna=False)[cols].sum().reset_index()
""",
    },
    "H2": {
        "postgres": """WITH c AS (
  SELECT customer_id,
         COALESCE(UPPER(LEFT(TRIM(city), 1)) || LOWER(SUBSTR(TRIM(city), 2)), 'Unknown') AS city
  FROM customers
)
SELECT c.city,
       COUNT(*) FILTER (WHERE EXTRACT(QUARTER FROM o.order_date) = 1) AS q1,
       COUNT(*) FILTER (WHERE EXTRACT(QUARTER FROM o.order_date) = 2) AS q2,
       COUNT(*) FILTER (WHERE EXTRACT(QUARTER FROM o.order_date) = 3) AS q3,
       COUNT(*) FILTER (WHERE EXTRACT(QUARTER FROM o.order_date) = 4) AS q4
FROM orders o
JOIN c ON c.customer_id = o.customer_id
WHERE EXTRACT(YEAR FROM o.order_date) = 2024
GROUP BY c.city;
""",
        "pandas": """def solve(customers, orders):
    o = orders[orders.order_date.str[:4] == "2024"]
    m = o.merge(customers, on="customer_id", how="inner")
    city = m.city.str.strip().str.capitalize().fillna("Unknown")
    quarter = pd.to_datetime(m.order_date).dt.quarter
    return pd.crosstab(city, quarter).reindex(columns=[1, 2, 3, 4], fill_value=0).reset_index()
""",
    },
    "H3": {
        "postgres": """WITH l AS (
  SELECT emp_id, LOWER(SPLIT_PART(TRIM(name), ' ', 1)) AS login
  FROM employees
)
SELECT emp_id,
       CASE WHEN COUNT(*) OVER (PARTITION BY login) > 1 THEN login || emp_id ELSE login END AS login
FROM l;
""",
        "pandas": """import numpy as np

def solve(employees):
    login = employees.name.str.strip().str.partition(" ")[0].str.lower()
    n = login.groupby(login).transform("size")
    out = np.where(n > 1, login + employees.emp_id.astype(str), login)
    return pd.DataFrame({"emp_id": employees.emp_id, "login": out})
""",
    },
    "H4": {
        "postgres": """SELECT c.customer_id, c.name,
       COUNT(o.order_id) AS orders,
       COUNT(*) FILTER (WHERE o.status = 'delivered') AS delivered,
       COUNT(*) FILTER (WHERE o.status = 'cancelled') AS cancelled,
       ROUND(100.0 * COUNT(*) FILTER (WHERE o.status = 'delivered')
             / NULLIF(COUNT(o.order_id), 0), 2) AS delivered_pct
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name;
""",
        "pandas": """def solve(customers, orders):
    m = customers.merge(orders[["order_id", "customer_id", "status"]], on="customer_id", how="left")
    m = m.assign(delivered=m.status == "delivered", cancelled=m.status == "cancelled")
    g = (m.groupby(["customer_id", "name"], dropna=False)
          .agg(orders=("order_id", "count"), delivered=("delivered", "sum"), cancelled=("cancelled", "sum"))
          .reset_index())
    return g.assign(delivered_pct=(100 * g.delivered / g.orders).round(2))
""",
    },
    "H5": {
        "postgres": """WITH p AS (
  SELECT SPLIT_PART(TRIM(passenger), ' ', 1) AS first_name,
         SUBSTR(TRIM(passenger), STRPOS(TRIM(passenger), ' ') + 1) AS surname
  FROM bookings
)
SELECT surname, COUNT(*) AS bookings,
       STRING_AGG(first_name, ', ' ORDER BY first_name) AS first_names
FROM p
GROUP BY surname
HAVING COUNT(*) >= 2;
""",
        "pandas": """def solve(bookings):
    parts = bookings.passenger.str.strip().str.partition(" ")
    p = pd.DataFrame({"first_name": parts[0], "surname": parts[2]}).sort_values("first_name")
    g = (p.groupby("surname")
          .agg(bookings=("first_name", "size"), first_names=("first_name", ", ".join))
          .reset_index())
    return g[g.bookings >= 2]
""",
    },
    "H6": {
        "postgres": """SELECT t.name,
       COALESCE(SUM(b.runs) FILTER (WHERE EXTRACT(YEAR FROM m.match_date) = 2024), 0) AS runs_2024,
       COALESCE(SUM(b.runs) FILTER (WHERE EXTRACT(YEAR FROM m.match_date) = 2025), 0) AS runs_2025
FROM teams t
LEFT JOIN players p ON p.team_id = t.team_id
LEFT JOIN batting b ON b.player_id = p.player_id
LEFT JOIN matches m ON m.match_id = b.match_id
GROUP BY t.team_id, t.name;
""",
        "pandas": """def solve(teams, players, batting, matches):
    m = (teams[["team_id", "name"]]
         .merge(players[["player_id", "team_id"]], on="team_id", how="left")
         .merge(batting, on="player_id", how="left")
         .merge(matches[["match_id", "match_date"]], on="match_id", how="left"))
    year = m.match_date.str[:4]
    m = m.assign(runs_2024=m.runs.where(year == "2024", 0), runs_2025=m.runs.where(year == "2025", 0))
    out = m.groupby(["team_id", "name"], dropna=False)[["runs_2024", "runs_2025"]].sum().reset_index()
    return out.drop(columns="team_id")
""",
    },
    "H7": {
        "postgres": """SELECT col.name,
       COUNT(*) FILTER (WHERE o.ctc_lpa IS NULL) AS undisclosed,
       COUNT(*) FILTER (WHERE o.ctc_lpa < 5) AS low,
       COUNT(*) FILTER (WHERE o.ctc_lpa >= 5 AND o.ctc_lpa < 15) AS mid,
       COUNT(*) FILTER (WHERE o.ctc_lpa >= 15) AS high
FROM colleges col
JOIN students s ON s.college_id = col.college_id
JOIN offers o ON o.roll_no = s.roll_no
GROUP BY col.college_id, col.name;
""",
        "pandas": """def solve(colleges, students, offers):
    m = (students[["roll_no", "college_id"]]
         .merge(offers, on="roll_no", how="inner")
         .merge(colleges[["college_id", "name"]], on="college_id", how="inner"))
    c = m.ctc_lpa
    m = m.assign(undisclosed=c.isna(), low=c < 5, mid=(c >= 5) & (c < 15), high=c >= 15)
    cols = ["undisclosed", "low", "mid", "high"]
    out = m.groupby(["college_id", "name"], dropna=False)[cols].sum().reset_index()
    return out.drop(columns="college_id")
""",
        "pandas_not_caught": {
            'merge: how="inner" -> how="left" at 202': "Only differs for an offer whose student has no college or an "
            "unknown college_id; no run of the shared placements rows has such an offer.",
        },
    },
    "H8": {
        "postgres": """WITH c AS (
  SELECT loan_id,
         COUNT(*) FILTER (WHERE paid_date <= due_date) AS on_time,
         COUNT(*) FILTER (WHERE paid_date > due_date) AS late,
         COUNT(*) FILTER (WHERE paid_date IS NULL) AS unpaid
  FROM emi_payments
  GROUP BY loan_id
)
SELECT loan_id, on_time, late, unpaid,
       CASE WHEN unpaid > 0 THEN 'risk' WHEN late > 0 THEN 'watch' ELSE 'clean' END AS health
FROM c;
""",
        "pandas": """import numpy as np

def solve(emi_payments):
    paid, due = pd.to_datetime(emi_payments.paid_date), pd.to_datetime(emi_payments.due_date)
    e = emi_payments.assign(on_time=paid <= due, late=paid > due, unpaid=paid.isna())
    g = e.groupby("loan_id", dropna=False)[["on_time", "late", "unpaid"]].sum().reset_index()
    health = np.select([g.unpaid > 0, g.late > 0], ["risk", "watch"], "clean")
    return g.assign(health=health)
""",
    },
    "H9": {
        "postgres": """WITH a AS (
  SELECT user_id, 'watch' AS kind, watched_on AS day FROM watch_history
  UNION ALL
  SELECT user_id, 'rating', rated_on FROM ratings
  UNION ALL
  SELECT user_id, 'sub', start_date FROM subscriptions
)
SELECT u.user_id, u.name,
       COUNT(*) FILTER (WHERE a.kind = 'watch') AS watches,
       COUNT(*) FILTER (WHERE a.kind = 'rating') AS ratings,
       COUNT(*) FILTER (WHERE a.kind = 'sub') AS subs,
       MIN(a.day) AS first_activity
FROM users u
LEFT JOIN a ON a.user_id = u.user_id
GROUP BY u.user_id, u.name;
""",
        "pandas": """def solve(users, watch_history, ratings, subscriptions):
    a = pd.concat([
        watch_history[["user_id", "watched_on"]].set_axis(["user_id", "day"], axis=1).assign(kind="watch"),
        ratings[["user_id", "rated_on"]].set_axis(["user_id", "day"], axis=1).assign(kind="rating"),
        subscriptions[["user_id", "start_date"]].set_axis(["user_id", "day"], axis=1).assign(kind="sub"),
    ])
    m = users[["user_id", "name"]].merge(a, on="user_id", how="left")
    m = m.assign(watches=m.kind == "watch", ratings=m.kind == "rating", subs=m.kind == "sub")
    return (m.groupby(["user_id", "name"], dropna=False)
             .agg(watches=("watches", "sum"), ratings=("ratings", "sum"), subs=("subs", "sum"),
                  first_activity=("day", "min"))
             .reset_index())
""",
    },
    "H10": {
        "postgres": """SELECT UPPER(TRIM(branch)) AS branch,
       COUNT(*) AS students,
       ROUND(AVG(cgpa), 2) AS avg_cgpa,
       STRING_AGG(roll_no, ',' ORDER BY roll_no) AS rolls
FROM students
GROUP BY 1
ORDER BY students DESC, branch NULLS FIRST;
""",
        "round_ok": {"tolerance": 0.01, "reason": "An average exactly halfway (8.145) is exact in PostgreSQL NUMERIC and "
                     "rounds up, while SQLite holds it as the double 8.1449999... and rounds down."},
        "pandas": """def solve(students):
    s = students.assign(branch=students.branch.str.strip().str.upper()).sort_values("roll_no")
    g = (s.groupby("branch", dropna=False)
          .agg(students=("roll_no", "size"), avg_cgpa=("cgpa", "mean"), rolls=("roll_no", ",".join))
          .reset_index())
    g["avg_cgpa"] = g.avg_cgpa.round(2)
    return g.sort_values(["students", "branch"], ascending=[False, True], na_position="first", kind="stable")
""",
    },
}
