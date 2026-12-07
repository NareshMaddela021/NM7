"""PostgreSQL and Pandas model answers for the Interview mix topic."""

ANSWERS = {
    "E1": {
        "postgres": """SELECT (SELECT MAX(salary) FROM employees
        WHERE salary < (SELECT MAX(salary) FROM employees)) AS second_salary;""",
        "pandas": """def solve(employees):
    s = employees["salary"]
    below = s[s < s.max()]
    return pd.DataFrame({"second_salary": [below.max()]})
""",
    },
    "E2": {
        "postgres": """SELECT p.patient_id, p.name
FROM patients p
WHERE NOT EXISTS (SELECT 1 FROM appointments a WHERE a.patient_id = p.patient_id);""",
        "pandas": """def solve(patients, appointments):
    seen = patients["patient_id"].isin(appointments["patient_id"])
    return patients.loc[~seen, ["patient_id", "name"]]
""",
    },
    "E3": {
        "postgres": """SELECT e.name, e.salary, m.name AS manager, m.salary AS manager_salary
FROM employees e
JOIN employees m ON m.emp_id = e.manager_id
WHERE e.salary * 100 >= m.salary * 65;""",
        "pandas": """def solve(employees):
    m = employees.merge(employees, left_on="manager_id", right_on="emp_id", suffixes=("", "_m"))
    m = m[m["salary"] * 100 >= m["salary_m"] * 65]
    return m[["name", "salary", "name_m", "salary_m"]]
""",
    },
    "E4": {
        "postgres": """SELECT roll_no, company_id, COUNT(*) AS offers
FROM offers
GROUP BY roll_no, company_id
HAVING COUNT(*) > 1;""",
        "pandas": """def solve(offers):
    c = offers.groupby(["roll_no", "company_id"]).size().reset_index(name="offers")
    return c[c["offers"] > 1]
""",
    },
    "E5": {
        "postgres": """SELECT to_char(order_time, 'YYYY-MM') AS month, SUM(amount) AS revenue
FROM orders
WHERE status = 'delivered'
GROUP BY month
ORDER BY month;""",
        "pandas": """def solve(orders):
    d = orders[orders["status"] == "delivered"]
    d = d.assign(month=d["order_time"].str[:7])
    return d.groupby("month")["amount"].sum().reset_index().sort_values("month")
""",
    },
    "E6": {
        "postgres": """SELECT bill_id, patient_id, amount,
       DENSE_RANK() OVER (ORDER BY amount DESC) AS size_rank
FROM pharmacy_bills;""",
        "pandas": """def solve(pharmacy_bills):
    b = pharmacy_bills.copy()
    b["size_rank"] = b["amount"].rank(method="dense", ascending=False)
    return b[["bill_id", "patient_id", "amount", "size_rank"]]
""",
    },
    "E7": {
        "postgres": """SELECT loan_id, due_date,
       CASE WHEN paid_date IS NULL THEN 'unpaid'
            WHEN paid_date > due_date THEN 'late'
            ELSE 'on time' END AS label
FROM emi_payments;""",
        "pandas": """import numpy as np

def solve(emi_payments):
    e = emi_payments
    label = np.select([e["paid_date"].isna(), e["paid_date"] > e["due_date"]],
                      ["unpaid", "late"], "on time")
    return e.assign(label=label)[["loan_id", "due_date", "label"]]
""",
    },
    "E8": {
        "postgres": """SELECT admission_id, patient_id,
       discharge_date - admit_date AS nights
FROM admissions
WHERE discharge_date IS NOT NULL;""",
        "pandas": """def solve(admissions):
    a = admissions[admissions["discharge_date"].notna()].copy()
    a["nights"] = (pd.to_datetime(a["discharge_date"]) - pd.to_datetime(a["admit_date"])).dt.days
    return a[["admission_id", "patient_id", "nights"]]
""",
    },
    "E9": {
        "postgres": """SELECT t.name, COUNT(m.match_id) AS wins
FROM teams t
LEFT JOIN matches m ON m.winner = t.team_id
GROUP BY t.team_id, t.name;""",
        "pandas": """def solve(teams, matches):
    wins = matches["winner"].value_counts()
    t = teams.assign(wins=teams["team_id"].map(wins).fillna(0))
    return t[["name", "wins"]]
""",
    },
    "E10": {
        "postgres": """SELECT l.name, MIN(d.done_on) AS first_lesson
FROM learners l
JOIN lessons_done d ON d.learner_id = l.learner_id
GROUP BY l.learner_id, l.name;""",
        "pandas": """def solve(learners, lessons_done):
    first = lessons_done.groupby("learner_id")["done_on"].min().reset_index()
    return learners.merge(first, on="learner_id")[["name", "done_on"]]
""",
    },
    "E11": {
        "postgres": """SELECT u.user_id, u.name
FROM users u
LEFT JOIN watch_history w ON w.user_id = u.user_id
WHERE w.user_id IS NULL;""",
        "pandas": """def solve(users, watch_history):
    watched = users["user_id"].isin(watch_history["user_id"])
    return users.loc[~watched, ["user_id", "name"]]
""",
    },
    "E12": {
        "postgres": """SELECT c.name, COUNT(*) AS orders
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
HAVING COUNT(*) >= 3;""",
        "pandas": """def solve(customers, orders):
    n = orders.groupby("customer_id").size().reset_index(name="orders")
    c = customers.merge(n, on="customer_id")
    return c.loc[c["orders"] >= 3, ["name", "orders"]]
""",
    },
    "E13": {
        "postgres": """SELECT match_id, match_date,
       match_date - LAG(match_date) OVER (ORDER BY match_date, match_id) AS days_since_last
FROM matches
ORDER BY match_date, match_id;""",
        "pandas": """def solve(matches):
    m = matches.sort_values(["match_date", "match_id"])
    d = pd.to_datetime(m["match_date"])
    m = m.assign(days_since_last=(d - d.shift()).dt.days)
    return m[["match_id", "match_date", "days_since_last"]]
""",
    },
    "E14": {
        "postgres": """SELECT (SELECT DISTINCT ctc_lpa
        FROM offers
        WHERE ctc_lpa IS NOT NULL
        ORDER BY ctc_lpa DESC
        LIMIT 1 OFFSET 2) AS third_ctc;""",
        "pandas": """def solve(offers):
    top = offers["ctc_lpa"].dropna().drop_duplicates().nlargest(3)
    third = top.iloc[2] if len(top) == 3 else None
    return pd.DataFrame({"third_ctc": [third]})
""",
    },
    "E15": {
        "postgres": """SELECT split_part(name, ' ', 1) AS first_name, COUNT(*) AS people
FROM employees
GROUP BY first_name
HAVING COUNT(*) > 1;""",
        "pandas": """def solve(employees):
    first = employees["name"].str.split(" ").str[0]
    c = first.value_counts().reset_index()
    return c[c["count"] > 1]
""",
    },
    "E16": {
        "postgres": """SELECT payment_mode,
       COUNT(DISTINCT bill_no) AS bills,
       ROUND(100.0 * COUNT(DISTINCT bill_no) / (SELECT COUNT(DISTINCT bill_no) FROM sales), 2) AS pct
FROM sales
GROUP BY payment_mode;""",
        "pandas": """def solve(sales):
    b = sales.groupby("payment_mode", dropna=False)["bill_no"].nunique().reset_index(name="bills")
    b["pct"] = (100 * b["bills"] / sales["bill_no"].nunique()).round(2)
    return b
""",
    },
    "E17": {
        "postgres": """SELECT u.name, MAX(w.watched_on) AS last_watched
FROM users u
JOIN watch_history w ON w.user_id = u.user_id
GROUP BY u.user_id, u.name;""",
        "pandas": """def solve(users, watch_history):
    last = watch_history.groupby("user_id")["watched_on"].max().reset_index()
    return users.merge(last, on="user_id")[["name", "watched_on"]]
""",
    },
    "E18": {
        "postgres": """SELECT train_no,
       COUNT(*) FILTER (WHERE status = 'CNF') AS cnf,
       COUNT(*) FILTER (WHERE status = 'RAC') AS rac,
       COUNT(*) FILTER (WHERE status = 'WL') AS wl
FROM bookings
GROUP BY train_no;""",
        "pandas": """def solve(bookings):
    s = bookings["status"]
    b = bookings.assign(cnf=s.eq("CNF"), rac=s.eq("RAC"), wl=s.eq("WL"))
    return b.groupby("train_no", dropna=False)[["cnf", "rac", "wl"]].sum().reset_index()
""",
    },
    "E19": {
        "postgres": """SELECT to_char(order_time, 'YYYY-MM') AS month, COUNT(*) AS orders
FROM orders
GROUP BY month
ORDER BY orders DESC, month
LIMIT 1;""",
        "pandas": """def solve(orders):
    c = orders.groupby(orders["order_time"].str[:7]).size().reset_index(name="orders")
    return c.sort_values(["orders", "order_time"], ascending=[False, True]).head(1)
""",
    },
    "E20": {
        "postgres": """UPDATE matches
SET team1 = team2, team2 = team1
WHERE venue = 'Sandstone Oval';""",
        "pandas": """def solve(matches):
    m = matches.copy()
    at = m["venue"] == "Sandstone Oval"
    m.loc[at, ["team1", "team2"]] = m.loc[at, ["team2", "team1"]].values
    return m.sort_values("match_id")[["match_id", "team1", "team2"]]
""",
        "pandas_note": "Return match_id, team1 and team2 of every match after the swap, ordered by match_id.",
    },
    "M1": {
        "postgres": """WITH r AS (
  SELECT dept_id, salary,
         DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC NULLS LAST) AS rnk
  FROM employees
  WHERE dept_id IS NOT NULL
)
SELECT DISTINCT d.name AS department, r.salary
FROM r
JOIN departments d ON d.dept_id = r.dept_id
WHERE r.rnk = 2;""",
        "pandas": """def solve(employees, departments):
    e = employees.copy()
    e["rnk"] = e.groupby("dept_id")["salary"].rank(method="dense", ascending=False)
    r = e[e["rnk"] == 2].merge(departments, on="dept_id", suffixes=("", "_dept"))
    return r[["name_dept", "salary"]].drop_duplicates()
""",
    },
    "M2": {
        "postgres": """UPDATE employees e
SET salary = salary + 100000
WHERE dept_id IS NOT NULL
  AND salary < (SELECT AVG(e2.salary) FROM employees e2 WHERE e2.dept_id = e.dept_id);""",
        "pandas": """def solve(employees):
    e = employees.copy()
    dept_avg = e.groupby("dept_id")["salary"].transform("mean")
    e.loc[e["salary"] < dept_avg, "salary"] += 100000
    return e.sort_values("emp_id")[["emp_id", "salary"]]
""",
        "pandas_note": "Return emp_id and salary of every employee after the raise, ordered by emp_id.",
    },
    "M3": {
        "postgres": """DELETE FROM offers o
WHERE EXISTS (SELECT 1 FROM offers o2
              WHERE o2.roll_no = o.roll_no
                AND o2.company_id = o.company_id
                AND o2.offer_date > o.offer_date);""",
        "pandas": """def solve(offers):
    latest = offers.groupby(["roll_no", "company_id"])["offer_date"].transform("max")
    kept = offers[~(offers["offer_date"] < latest)]
    return kept.sort_values(["roll_no", "company_id", "offer_date"])
""",
        "pandas_note": "Return roll_no, company_id, ctc_lpa and offer_date of the offers left after the delete, ordered by roll_no, company_id and offer_date.",
    },
    "M4": {
        "postgres": """SELECT c.customer_id, c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o
                  WHERE o.customer_id = c.customer_id AND o.status = 'delivered');""",
        "pandas": """def solve(customers, orders):
    got = orders.loc[orders["status"] == "delivered", "customer_id"]
    return customers.loc[~customers["customer_id"].isin(got), ["customer_id", "name"]]
""",
    },
    "M5": {
        "postgres": """SELECT DISTINCT l.name
FROM lessons_done a
JOIN lessons_done b ON b.learner_id = a.learner_id AND b.done_on = a.done_on + 1
JOIN learners l ON l.learner_id = a.learner_id;""",
        "pandas": """def solve(lessons_done, learners):
    d = lessons_done.assign(day=pd.to_datetime(lessons_done["done_on"]))
    prev = d.assign(day=d["day"] - pd.Timedelta(days=1))
    pairs = d.merge(prev, on=["learner_id", "day"]).merge(learners, on="learner_id")
    return pairs[["name"]].drop_duplicates()
""",
    },
    "M6": {
        "postgres": """WITH t AS (
  SELECT p.category, p.name, SUM(s.qty) AS units,
         RANK() OVER (PARTITION BY p.category ORDER BY SUM(s.qty) DESC) AS rnk
  FROM products p
  JOIN sales s ON s.product_id = p.product_id
  WHERE p.category IS NOT NULL
  GROUP BY p.product_id, p.category, p.name
)
SELECT category, name, units
FROM t
WHERE rnk <= 2;""",
        "pandas": """def solve(products, sales):
    s = sales.merge(products, on="product_id")
    s = s[s["category"].notna()]
    u = s.groupby(["product_id", "category", "name"])["qty"].sum().reset_index(name="units")
    u["rnk"] = u.groupby("category")["units"].rank(method="min", ascending=False)
    return u.loc[u["rnk"] <= 2, ["category", "name", "units"]]
""",
    },
    "M7": {
        "postgres": """SELECT ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY amount))::numeric, 2) AS median_amount
FROM orders;""",
        "pandas": """def solve(orders):
    return pd.DataFrame({"median_amount": [round(orders["amount"].median(), 2)]})
""",
    },
    "M8": {
        "postgres": """WITH d AS (
  SELECT s.sale_date, SUM(s.qty * p.price) AS revenue
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.sale_date
)
SELECT sale_date, revenue,
       SUM(revenue) OVER (ORDER BY sale_date) AS running_revenue
FROM d
ORDER BY sale_date;""",
        "pandas": """def solve(sales, products):
    s = sales.merge(products, on="product_id")
    s = s.assign(revenue=s["qty"] * s["price"])
    d = s.groupby("sale_date")["revenue"].sum().reset_index().sort_values("sale_date")
    d["running_revenue"] = d["revenue"].cumsum()
    return d
""",
    },
    "M9": {
        "postgres": """WITH m AS (
  SELECT to_char(txn_time, 'YYYY-MM') AS month, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY month
)
SELECT month, total,
       total - LAG(total) OVER (ORDER BY month) AS change
FROM m
ORDER BY month;""",
        "pandas": """def solve(transactions):
    t = transactions[transactions["status"] == "success"]
    t = t.assign(month=t["txn_time"].str[:7])
    m = t.groupby("month")["amount"].sum().reset_index(name="total").sort_values("month")
    m["change"] = m["total"] - m["total"].shift()
    return m
""",
    },
    "M10": {
        "postgres": """SELECT DISTINCT t.sender_id, t.receiver_id
FROM transactions t
WHERE t.status = 'success'
  AND NOT EXISTS (SELECT 1 FROM transactions r
                  WHERE r.sender_id = t.receiver_id
                    AND r.receiver_id = t.sender_id
                    AND r.status = 'success');""",
        "pandas": """def solve(transactions):
    s = transactions[transactions["status"] == "success"]
    pairs = s[["sender_id", "receiver_id"]].drop_duplicates()
    back = pairs.rename(columns={"sender_id": "receiver_id", "receiver_id": "sender_id"})
    m = pairs.merge(back, how="left", indicator=True)
    return m.loc[m["_merge"] == "left_only", ["sender_id", "receiver_id"]]
""",
    },
    "M11": {
        "postgres": """WITH c AS (
  SELECT user_id, device, COUNT(*) AS views,
         RANK() OVER (PARTITION BY user_id ORDER BY COUNT(*) DESC) AS rnk
  FROM watch_history
  WHERE device IS NOT NULL
  GROUP BY user_id, device
)
SELECT user_id, device, views
FROM c
WHERE rnk = 1;""",
        "pandas": """def solve(watch_history):
    w = watch_history[watch_history["device"].notna()]
    c = w.groupby(["user_id", "device"]).size().reset_index(name="views")
    top = c.groupby("user_id")["views"].transform("max")
    return c[c["views"] == top]
""",
    },
    "M12": {
        "postgres": """WITH r AS (
  SELECT customer_id, order_id, order_date,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS rn
  FROM orders
)
SELECT customer_id, order_id, order_date
FROM r
WHERE rn = 2;""",
        "pandas": """def solve(orders):
    o = orders.sort_values(["order_date", "order_id"])
    o = o.assign(rn=o.groupby("customer_id").cumcount() + 1)
    return o.loc[o["rn"] == 2, ["customer_id", "order_id", "order_date"]]
""",
    },
    "M13": {
        "postgres": """SELECT lesson_id,
       COUNT(DISTINCT learner_id) AS learners,
       ROUND(100.0 * COUNT(DISTINCT learner_id) /
             (SELECT COUNT(DISTINCT learner_id) FROM lessons_done WHERE lesson_id = 1), 2) AS pct_of_lesson1
FROM lessons_done
WHERE lesson_id BETWEEN 1 AND 4
GROUP BY lesson_id
ORDER BY lesson_id;""",
        "pandas": """def solve(lessons_done):
    d = lessons_done[lessons_done["lesson_id"].between(1, 4)]
    c = d.groupby("lesson_id")["learner_id"].nunique().reset_index(name="learners")
    base = d.loc[d["lesson_id"] == 1, "learner_id"].nunique()
    c["pct_of_lesson1"] = (100 * c["learners"] / base).round(2)
    return c.sort_values("lesson_id")
""",
    },
    "M14": {
        "postgres": """WITH r AS (
  SELECT customer_id, order_time::date AS day,
         LAG(order_time::date) OVER (PARTITION BY customer_id ORDER BY order_time, order_id) AS prev_day
  FROM orders
)
SELECT DISTINCT c.name
FROM r
JOIN customers c ON c.customer_id = r.customer_id
WHERE r.day - r.prev_day <= 7;""",
        "pandas": """def solve(orders, customers):
    o = orders.sort_values(["order_time", "order_id"])
    day = pd.to_datetime(o["order_time"].str[:10])
    gap = (day - day.groupby(o["customer_id"]).shift()).dt.days
    hit = o.loc[gap <= 7, ["customer_id"]].merge(customers, on="customer_id")
    return hit[["name"]].drop_duplicates()
""",
    },
    "M15": {
        "postgres": """INSERT INTO accounts (account_no, customer_id, type, branch, balance, opened_on)
SELECT 'SB' || lpad(c.customer_id::text, 8, '0'), c.customer_id, 'savings', 'Online', 0, DATE '2025-07-01'
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM accounts a WHERE a.customer_id = c.customer_id);""",
        "pandas": """def solve(customers, accounts):
    new = customers.loc[~customers["customer_id"].isin(accounts["customer_id"]), ["customer_id"]]
    new = new.assign(account_no="SB" + new["customer_id"].astype(str).str.zfill(8),
                     type="savings", branch="Online", balance=0.0, opened_on="2025-07-01")
    cols = ["account_no", "customer_id", "type", "branch", "balance", "opened_on"]
    return pd.concat([accounts, new])[cols].sort_values(["customer_id", "account_no"])
""",
        "pandas_note": "Return account_no, customer_id, type, branch, balance and opened_on of every account after the insert, ordered by customer_id and account_no.",
    },
    "M16": {
        "postgres": """WITH f AS (
  SELECT customer_id, coupon_code,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS rn
  FROM orders
)
SELECT c.name, f.coupon_code
FROM f
JOIN customers c ON c.customer_id = f.customer_id
WHERE f.rn = 1 AND f.coupon_code IS NOT NULL;""",
        "pandas": """def solve(orders, customers):
    first = orders.sort_values(["order_date", "order_id"]).drop_duplicates("customer_id", keep="first")
    first = first[first["coupon_code"].notna()].merge(customers, on="customer_id")
    return first[["name", "coupon_code"]]
""",
    },
    "M17": {
        "postgres": """SELECT p.name, COUNT(*) AS appointments,
       COUNT(*) FILTER (WHERE a.status = 'no-show') AS no_shows
FROM appointments a
JOIN patients p ON p.patient_id = a.patient_id
GROUP BY p.patient_id, p.name
HAVING 2 * COUNT(*) FILTER (WHERE a.status = 'no-show') >= COUNT(*);""",
        "pandas": """def solve(appointments, patients):
    a = appointments.merge(patients, on="patient_id")
    a = a.assign(no_show=a["status"].eq("no-show"))
    g = a.groupby(["patient_id", "name"]).agg(appointments=("no_show", "size"),
                                              no_shows=("no_show", "sum")).reset_index()
    return g.loc[2 * g["no_shows"] >= g["appointments"], ["name", "appointments", "no_shows"]]
""",
    },
    "M18": {
        "postgres": """WITH p AS (
  SELECT pl.team_id, pl.name, SUM(b.runs) AS runs,
         RANK() OVER (PARTITION BY pl.team_id ORDER BY SUM(b.runs) DESC) AS rnk
  FROM players pl
  JOIN batting b ON b.player_id = pl.player_id
  GROUP BY pl.player_id, pl.team_id, pl.name
)
SELECT t.name AS team, p.name AS player, p.runs
FROM p
JOIN teams t ON t.team_id = p.team_id
WHERE p.rnk = 1;""",
        "pandas": """def solve(players, batting, teams):
    b = batting.merge(players, on="player_id")
    r = b.groupby(["player_id", "team_id", "name"])["runs"].sum().reset_index()
    r = r[r["runs"] == r.groupby("team_id")["runs"].transform("max")]
    r = r.merge(teams, on="team_id", suffixes=("", "_team"))
    return r[["name_team", "name", "runs"]]
""",
    },
    "M19": {
        "postgres": """SELECT loan_id, COUNT(*) AS emis,
       ROUND(100.0 * COUNT(*) FILTER (WHERE paid_date <= due_date) / COUNT(*), 2) AS on_time_pct
FROM emi_payments
GROUP BY loan_id;""",
        "pandas": """def solve(emi_payments):
    e = emi_payments.assign(on_time=emi_payments["paid_date"] <= emi_payments["due_date"])
    g = e.groupby("loan_id").agg(emis=("on_time", "size"), on_time=("on_time", "mean")).reset_index()
    g["on_time_pct"] = (100 * g["on_time"]).round(2)
    return g[["loan_id", "emis", "on_time_pct"]]
""",
    },
    "M20": {
        "postgres": """WITH c AS (
  SELECT train_no, travel_date, COUNT(*) AS bookings,
         RANK() OVER (PARTITION BY train_no ORDER BY COUNT(*) DESC) AS rnk
  FROM bookings
  GROUP BY train_no, travel_date
)
SELECT train_no, travel_date, bookings
FROM c
WHERE rnk = 1;""",
        "pandas": """def solve(bookings):
    c = bookings.groupby(["train_no", "travel_date"]).size().reset_index(name="bookings")
    top = c.groupby("train_no")["bookings"].transform("max")
    return c[c["bookings"] == top]
""",
    },
    "H1": {
        "postgres": """WITH r AS (
  SELECT dept_id, salary,
         DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC NULLS LAST) AS rnk
  FROM employees
)
SELECT d.name AS department,
       (SELECT DISTINCT r.salary FROM r WHERE r.dept_id = d.dept_id AND r.rnk = 3) AS third_salary
FROM departments d
ORDER BY d.name, d.dept_id;""",
        "pandas": """def solve(departments, employees):
    e = employees.drop_duplicates(["dept_id", "salary"])
    e = e.assign(rnk=e.groupby("dept_id")["salary"].rank(ascending=False))
    third = e.loc[e["rnk"] == 3, ["dept_id", "salary"]]
    r = departments.merge(third, on="dept_id", how="left")
    return r.sort_values(["name", "dept_id"])[["name", "salary"]]
""",
    },
    "H2": {
        "postgres": """WITH days AS (
  SELECT DISTINCT learner_id, done_on FROM lessons_done
), g AS (
  SELECT learner_id,
         done_on - (ROW_NUMBER() OVER (PARTITION BY learner_id ORDER BY done_on))::int AS grp
  FROM days
), s AS (
  SELECT learner_id, COUNT(*) AS streak
  FROM g
  GROUP BY learner_id, grp
)
SELECT l.name, MAX(s.streak) AS longest_streak
FROM s
JOIN learners l ON l.learner_id = s.learner_id
GROUP BY l.learner_id, l.name;""",
        "pandas": """def solve(lessons_done, learners):
    d = lessons_done[["learner_id", "done_on"]].drop_duplicates()
    d = d.assign(day=pd.to_datetime(d["done_on"])).sort_values(["learner_id", "day"])
    d["grp"] = d["day"] - pd.to_timedelta(d.groupby("learner_id").cumcount(), unit="D")
    s = d.groupby(["learner_id", "grp"]).size().groupby("learner_id").max()
    s = s.reset_index(name="longest_streak")
    return s.merge(learners, on="learner_id")[["name", "longest_streak"]]
""",
    },
    "H3": {
        "postgres": """WITH c AS (
  SELECT learner_id,
         to_char(signup_date, 'YYYY-MM') AS cohort,
         to_char(signup_date + INTERVAL '1 month', 'YYYY-MM') AS next_month
  FROM learners
  WHERE signup_date IS NOT NULL
), k AS (
  SELECT c.cohort,
         EXISTS (SELECT 1 FROM lessons_done d
                 WHERE d.learner_id = c.learner_id
                   AND to_char(d.done_on, 'YYYY-MM') = c.next_month) AS kept
  FROM c
)
SELECT cohort, COUNT(*) AS signups,
       COUNT(*) FILTER (WHERE kept) AS retained,
       ROUND(100.0 * COUNT(*) FILTER (WHERE kept) / COUNT(*), 2) AS retained_pct
FROM k
GROUP BY cohort
ORDER BY cohort;""",
        "pandas": """def solve(learners, lessons_done):
    l = learners[learners["signup_date"].notna()]
    signup = pd.to_datetime(l["signup_date"])
    l = l.assign(cohort=l["signup_date"].str[:7],
                 month=(signup.dt.to_period("M") + 1).astype(str))
    active = lessons_done.assign(month=lessons_done["done_on"].str[:7])
    active = active[["learner_id", "month"]].drop_duplicates()
    m = l.merge(active, on=["learner_id", "month"], how="left", indicator=True)
    m["kept"] = m["_merge"] == "both"
    g = m.groupby("cohort").agg(signups=("kept", "size"), retained=("kept", "sum")).reset_index()
    g["retained_pct"] = (100 * g["retained"] / g["signups"]).round(2)
    return g.sort_values("cohort")
""",
    },
    "H4": {
        "postgres": """WITH m AS (
  SELECT to_char(o.order_date, 'YYYY-MM') AS month, SUM(i.qty * i.price) AS revenue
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
ORDER BY month;""",
        "pandas": """import numpy as np

def solve(orders, order_items):
    m = orders.merge(order_items, on="order_id")
    m = m.assign(month=m["order_date"].str[:7], revenue=m["qty"] * m["price"])
    r = m.groupby("month")["revenue"].sum().reset_index().sort_values("month")
    prev = r["revenue"].shift()
    r["growth_pct"] = (100 * (r["revenue"] - prev) / prev.replace(0, np.nan)).round(2)
    return r
""",
    },
    "H5": {
        "postgres": """WITH w AS (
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
       COUNT(*) FILTER (WHERE w.titles >= 2) AS two_plus_titles,
       COUNT(r.user_id) AS rated_watched
FROM users u
LEFT JOIN w ON w.user_id = u.user_id
LEFT JOIN r ON r.user_id = u.user_id
GROUP BY u.plan
ORDER BY u.plan;""",
        "pandas": """def solve(users, watch_history, ratings):
    titles = watch_history.groupby("user_id")["title_id"].nunique()
    rated = ratings.merge(watch_history, on=["user_id", "title_id"])["user_id"]
    ids = users["user_id"]
    u = users.assign(watched=ids.isin(titles.index),
                     two_plus=ids.map(titles).fillna(0) >= 2,
                     rated=ids.isin(rated))
    g = u.groupby("plan", dropna=False).agg(users=("user_id", "size"), watched=("watched", "sum"),
                                            two_plus_titles=("two_plus", "sum"),
                                            rated_watched=("rated", "sum")).reset_index()
    return g.sort_values("plan")
""",
    },
    "H6": {
        "postgres": """DELETE FROM bookings b
WHERE EXISTS (SELECT 1 FROM bookings b2
              WHERE b2.train_no = b.train_no
                AND b2.travel_date = b.travel_date
                AND lower(trim(b2.passenger)) = lower(trim(b.passenger))
                AND b2.pnr < b.pnr);""",
        "pandas": """def solve(bookings):
    b = bookings.assign(who=bookings["passenger"].str.strip().str.lower()).sort_values("pnr")
    repeat = b.duplicated(["train_no", "travel_date", "who"], keep="first")
    return b.loc[~repeat, ["pnr", "passenger", "train_no", "travel_date"]]
""",
        "pandas_note": "Return pnr, passenger, train_no and travel_date of the bookings left after the delete, ordered by pnr.",
    },
    "H7": {
        "postgres": """WITH r AS (
  SELECT emp_id, name, manager_id, salary,
         RANK() OVER (PARTITION BY manager_id ORDER BY salary DESC NULLS LAST) AS rnk,
         COUNT(*) OVER (PARTITION BY manager_id, salary) AS same_pay,
         COUNT(*) OVER (PARTITION BY manager_id) AS team
  FROM employees
  WHERE manager_id IS NOT NULL
)
SELECT r.name, r.salary, m.name AS manager
FROM r
JOIN employees m ON m.emp_id = r.manager_id
WHERE r.rnk = 1 AND r.same_pay = 1 AND r.team >= 2;""",
        "pandas": """def solve(employees):
    r = employees[employees["manager_id"].notna()]
    team = r.groupby("manager_id")["salary"]
    r = r.assign(top=team.transform("max"), team=team.transform("size"),
                 same_pay=r.groupby(["manager_id", "salary"])["salary"].transform("size"))
    r = r[(r["salary"] == r["top"]) & (r["same_pay"] == 1) & (r["team"] >= 2)]
    m = r.merge(employees, left_on="manager_id", right_on="emp_id", suffixes=("", "_m"))
    return m[["name", "salary", "name_m"]]
""",
    },
    "H8": {
        "postgres": """WITH last AS (
  SELECT user_id, plan, end_date,
         ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY start_date DESC NULLS LAST) AS rn
  FROM subscriptions
)
SELECT u.name, l.plan, l.end_date,
       DATE '2025-06-30' - l.end_date AS days_lapsed
FROM last l
JOIN users u ON u.user_id = l.user_id
WHERE l.rn = 1 AND l.end_date < DATE '2025-06-30';""",
        "pandas": """def solve(subscriptions, users):
    last = subscriptions.sort_values("start_date", ascending=False).drop_duplicates("user_id")
    last = last[last["end_date"] < "2025-06-30"].merge(users, on="user_id", suffixes=("", "_user"))
    last["days_lapsed"] = (pd.Timestamp("2025-06-30") - pd.to_datetime(last["end_date"])).dt.days
    return last[["name", "plan", "end_date", "days_lapsed"]]
""",
    },
    "H9": {
        "postgres": """WITH s AS (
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
WHERE a.sender_id < a.receiver_id;""",
        "pandas": """def solve(transactions):
    t = transactions[transactions["status"] == "success"]
    s = t.groupby(["sender_id", "receiver_id"])["amount"].sum().reset_index()
    m = s.merge(s, left_on=["sender_id", "receiver_id"], right_on=["receiver_id", "sender_id"],
                suffixes=("", "_back"))
    m = m[m["sender_id"] < m["receiver_id"]]
    m = m.assign(net=m["amount"] - m["amount_back"])
    return m[["sender_id", "receiver_id", "amount", "amount_back", "net"]]
""",
    },
    "H10": {
        "postgres": """WITH pairs AS (
  SELECT a.product_id AS p1, b.product_id AS p2, COUNT(DISTINCT a.bill_no) AS bills
  FROM sales a
  JOIN sales b ON b.bill_no = a.bill_no AND a.product_id < b.product_id
  GROUP BY a.product_id, b.product_id
)
SELECT x.name AS product_1, y.name AS product_2, pairs.bills
FROM pairs
JOIN products x ON x.product_id = pairs.p1
JOIN products y ON y.product_id = pairs.p2
WHERE pairs.bills = (SELECT MAX(bills) FROM pairs);""",
        "pandas": """def solve(sales, products):
    s = sales[["bill_no", "product_id"]].drop_duplicates()
    p = s.merge(s, on="bill_no", suffixes=("_1", "_2"))
    p = p[p["product_id_1"] < p["product_id_2"]]
    c = p.groupby(["product_id_1", "product_id_2"]).size().reset_index(name="bills")
    c = c[c["bills"] == c["bills"].max()]
    names = products[["product_id", "name"]]
    c = c.merge(names.rename(columns={"product_id": "product_id_1", "name": "product_1"}))
    c = c.merge(names.rename(columns={"product_id": "product_id_2", "name": "product_2"}))
    return c[["product_1", "product_2", "bills"]]
""",
    },
}
