"""PostgreSQL and Pandas model answers for the Select basics topic."""


def A(pg, py, **kw):
    d = {"postgres": pg.strip() + "\n", "pandas": py.strip() + "\n"}
    d.update(kw)
    return d


ANSWERS = {
    "E1": A("""
SELECT name, city
FROM employees;
""", """
def solve(employees):
    return employees[["name", "city"]]
"""),
    "E2": A("""
SELECT pnr, passenger, class
FROM bookings;
""", """
def solve(bookings):
    return bookings[["pnr", "passenger", "class"]]
"""),
    "E3": A("""
SELECT name, price, ROUND(price * 1.18, 2) AS price_with_gst
FROM products;
""", """
def solve(products):
    out = products[["name", "price"]].copy()
    out["price_with_gst"] = (out["price"] * 1.18).round(2)
    return out
"""),
    "E4": A("""
SELECT account_no, ROUND(balance / 1000.0, 2) AS balance_thousands
FROM accounts;
""", """
def solve(accounts):
    out = accounts[["account_no"]].copy()
    out["balance_thousands"] = (accounts["balance"] / 1000).round(2)
    return out
"""),
    "E5": A("""
SELECT DISTINCT venue
FROM matches;
""", """
def solve(matches):
    return matches[["venue"]].drop_duplicates()
"""),
    "E6": A("""
SELECT DISTINCT payment_mode
FROM orders;
""", """
def solve(orders):
    return orders[["payment_mode"]].drop_duplicates()
"""),
    "E7": A("""
SELECT name, age
FROM patients
ORDER BY age DESC NULLS LAST, patient_id;
""", """
def solve(patients):
    out = patients.sort_values(["age", "patient_id"], ascending=[False, True])
    return out[["name", "age"]]
"""),
    "E8": A("""
SELECT roll_no, name
FROM students
ORDER BY name, roll_no;
""", """
def solve(students):
    return students.sort_values(["name", "roll_no"])[["roll_no", "name"]]
"""),
    "E9": A("""
SELECT txn_id, amount
FROM transactions
ORDER BY amount DESC, txn_id
LIMIT 3;
""", """
def solve(transactions):
    out = transactions.sort_values(["amount", "txn_id"], ascending=[False, True]).head(3)
    return out[["txn_id", "amount"]]
"""),
    "E10": A("""
SELECT name AS show_name, release_year AS year
FROM titles;
""", """
def solve(titles):
    return titles[["name", "release_year"]].rename(columns={"name": "show_name", "release_year": "year"})
"""),
    "E11": A("""
SELECT name, signup_date
FROM learners
WHERE signup_date >= DATE '2024-04-21';
""", """
def solve(learners):
    return learners.loc[learners["signup_date"] >= "2024-04-21", ["name", "signup_date"]]
"""),
    "E12": A("""
SELECT order_id, amount, ROUND(amount * 0.05, 2) AS platform_fee
FROM orders;
""", """
def solve(orders):
    out = orders[["order_id", "amount"]].copy()
    out["platform_fee"] = (out["amount"] * 0.05).round(2)
    return out
"""),
    "E13": A("""
SELECT name, ROUND(salary / 12.0, 2) AS monthly_salary
FROM employees;
""", """
def solve(employees):
    out = employees[["name"]].copy()
    out["monthly_salary"] = (employees["salary"] / 12).round(2)
    return out
"""),
    "E14": A("""
SELECT train_no, from_station || ' to ' || to_station AS route
FROM trains;
""", """
def solve(trains):
    out = trains[["train_no"]].copy()
    out["route"] = trains["from_station"] + " to " + trains["to_station"]
    return out
"""),
    "E15": A("""
SELECT name, mrp - price AS discount
FROM products;
""", """
def solve(products):
    out = products[["name"]].copy()
    out["discount"] = products["mrp"] - products["price"]
    return out
"""),
    "E16": A("""
SELECT DISTINCT city
FROM users;
""", """
def solve(users):
    return users[["city"]].drop_duplicates()
"""),
    "E17": A("""
SELECT match_id, match_date, venue
FROM matches
ORDER BY match_date DESC, match_id
LIMIT 2;
""", """
def solve(matches):
    out = matches.sort_values(["match_date", "match_id"], ascending=[False, True]).head(2)
    return out[["match_id", "match_date", "venue"]]
"""),
    "E18": A("""
SELECT loan_id, amount, interest_rate, ROUND(amount * interest_rate / 100, 2) AS yearly_interest
FROM loans;
""", """
def solve(loans):
    out = loans[["loan_id", "amount", "interest_rate"]].copy()
    out["yearly_interest"] = (out["amount"] * out["interest_rate"] / 100).round(2)
    return out
"""),
    "E19": A("""
SELECT user_id, name || ' <' || upi_id || '>' AS contact
FROM users;
""", """
def solve(users):
    out = users[["user_id"]].copy()
    out["contact"] = users["name"] + " <" + users["upi_id"] + ">"
    return out
"""),
    "E20": A("""
SELECT learner_id, lesson_id, done_on
FROM lessons_done
ORDER BY done_on, learner_id, lesson_id
LIMIT 5;
""", """
def solve(lessons_done):
    out = lessons_done.sort_values(["done_on", "learner_id", "lesson_id"]).head(5)
    return out[["learner_id", "lesson_id", "done_on"]]
"""),
    "M1": A("""
SELECT name, salary
FROM employees
ORDER BY salary DESC NULLS LAST, emp_id
LIMIT 3;
""", """
def solve(employees):
    out = employees.sort_values(["salary", "emp_id"], ascending=[False, True]).head(3)
    return out[["name", "salary"]]
"""),
    "M2": A("""
SELECT name, category, price
FROM products
ORDER BY category NULLS FIRST, price DESC NULLS LAST, product_id;
""", """
def solve(products):
    out = products.sort_values(["price", "product_id"], ascending=[False, True])
    out = out.sort_values("category", na_position="first", kind="stable")
    return out[["name", "category", "price"]]
"""),
    "M3": A("""
SELECT pnr, passenger, travel_date
FROM bookings
ORDER BY travel_date, pnr
LIMIT 3 OFFSET 3;
""", """
def solve(bookings):
    out = bookings.sort_values(["travel_date", "pnr"]).iloc[3:6]
    return out[["pnr", "passenger", "travel_date"]]
"""),
    "M4": A("""
SELECT DISTINCT customer_id, payment_mode
FROM orders;
""", """
def solve(orders):
    return orders[["customer_id", "payment_mode"]].drop_duplicates()
"""),
    "M5": A("""
SELECT order_id, amount, ROUND(amount * 1.18, 2) AS amount_with_gst
FROM orders
ORDER BY amount DESC, order_id
LIMIT 5;
""", """
def solve(orders):
    out = orders.sort_values(["amount", "order_id"], ascending=[False, True]).head(5)
    out = out[["order_id", "amount"]].copy()
    out["amount_with_gst"] = (out["amount"] * 1.18).round(2)
    return out
"""),
    "M6": A("""
SELECT name || ' (' || city || ')' AS customer, credit_score
FROM customers
ORDER BY credit_score DESC NULLS LAST, customer_id;
""", """
def solve(customers):
    out = customers.sort_values(["credit_score", "customer_id"], ascending=[False, True])
    out["customer"] = out["name"] + " (" + out["city"] + ")"
    return out[["customer", "credit_score"]]
"""),
    "M7": A("""
SELECT match_id, player_id, runs, balls, ROUND(runs * 100.0 / balls, 2) AS strike_rate
FROM batting
ORDER BY strike_rate DESC NULLS LAST, match_id, player_id
LIMIT 5;
""", """
def solve(batting):
    out = batting[["match_id", "player_id", "runs", "balls"]].copy()
    out["strike_rate"] = (out["runs"] * 100 / out["balls"]).round(2)
    out = out.sort_values(["strike_rate", "match_id", "player_id"], ascending=[False, True, True])
    return out.head(5)
"""),
    "M8": A("""
SELECT name, ROUND(duration_min / 60.0, 2) AS hours
FROM titles
WHERE type = 'movie'
ORDER BY duration_min DESC, title_id;
""", """
def solve(titles):
    movies = titles[titles["type"] == "movie"]
    movies = movies.sort_values(["duration_min", "title_id"], ascending=[False, True])
    out = movies[["name"]].copy()
    out["hours"] = (movies["duration_min"] / 60).round(2)
    return out
"""),
    "M9": A("""
SELECT roll_no, company_id, ctc_lpa, ROUND(ctc_lpa * 100000 / 12, 2) AS monthly_rupees
FROM offers;
""", """
def solve(offers):
    out = offers[["roll_no", "company_id", "ctc_lpa"]].copy()
    out["monthly_rupees"] = (out["ctc_lpa"] * 100000 / 12).round(2)
    return out
"""),
    "M10": A("""
SELECT DISTINCT department
FROM doctors
ORDER BY department;
""", """
def solve(doctors):
    return doctors[["department"]].drop_duplicates().sort_values("department")
"""),
    "M11": A("""
SELECT txn_id, amount
FROM transactions
WHERE status = 'success'
ORDER BY amount DESC, txn_id
LIMIT 1 OFFSET 1;
""", """
def solve(transactions):
    ok = transactions[transactions["status"] == "success"]
    ok = ok.sort_values(["amount", "txn_id"], ascending=[False, True])
    return ok[["txn_id", "amount"]].iloc[1:2]
"""),
    "M12": A("""
SELECT name, signup_date
FROM learners
ORDER BY signup_date DESC, learner_id
LIMIT 3 OFFSET 2;
""", """
def solve(learners):
    out = learners.sort_values(["signup_date", "learner_id"], ascending=[False, True])
    return out[["name", "signup_date"]].iloc[2:5]
"""),
    "M13": A("""
SELECT DISTINCT train_no, class
FROM bookings
ORDER BY train_no, class;
""", """
def solve(bookings):
    return bookings[["train_no", "class"]].drop_duplicates().sort_values(["train_no", "class"])
"""),
    "M14": A("""
SELECT name, price, mrp, ROUND((mrp - price) * 100.0 / mrp, 2) AS discount_pct
FROM products
ORDER BY discount_pct DESC, product_id;
""", """
def solve(products):
    out = products.copy()
    out["discount_pct"] = ((out["mrp"] - out["price"]) * 100 / out["mrp"]).round(2)
    out = out.sort_values(["discount_pct", "product_id"], ascending=[False, True])
    return out[["name", "price", "mrp", "discount_pct"]]
"""),
    "M15": A("""
SELECT name, ROUND(salary / 100000.0, 2) AS salary_lakh
FROM employees
WHERE salary > 2000000
ORDER BY salary DESC, emp_id;
""", """
def solve(employees):
    rich = employees[employees["salary"] > 2000000]
    rich = rich.sort_values(["salary", "emp_id"], ascending=[False, True])
    out = rich[["name"]].copy()
    out["salary_lakh"] = (rich["salary"] / 100000).round(2)
    return out
""", round_ok={"tolerance": 0.01, "reason": "pandas rounds a half to even (23.125 to 23.12); SQLite rounds it up."}),
    "M16": A("""
SELECT user_id, plan, amount, amount * 12 AS yearly_cost
FROM subscriptions
ORDER BY yearly_cost DESC, user_id, start_date;
""", """
def solve(subscriptions):
    out = subscriptions.copy()
    out["yearly_cost"] = out["amount"] * 12
    out = out.sort_values(["yearly_cost", "user_id", "start_date"], ascending=[False, True, True])
    return out[["user_id", "plan", "amount", "yearly_cost"]]
"""),
    "M17": A("""
SELECT account_no, balance
FROM accounts
ORDER BY balance, account_no
LIMIT 3;
""", """
def solve(accounts):
    return accounts.sort_values(["balance", "account_no"]).head(3)[["account_no", "balance"]]
"""),
    "M18": A("""
SELECT customer_id, name || ' from ' || city AS intro
FROM customers
ORDER BY customer_id;
""", """
def solve(customers):
    out = customers.sort_values("customer_id")
    out["intro"] = out["name"] + " from " + out["city"]
    return out[["customer_id", "intro"]]
"""),
    "M19": A("""
SELECT name, team_id, role
FROM players
ORDER BY team_id NULLS FIRST, role NULLS FIRST, player_id;
""", """
def solve(players):
    return players.sort_values(["team_id", "role", "player_id"], na_position="first")[["name", "team_id", "role"]]
"""),
    "M20": A("""
SELECT appt_id, fee, ROUND(fee * 0.9, 2) AS fee_after_discount
FROM appointments
WHERE status = 'completed'
ORDER BY fee DESC NULLS LAST, appt_id;
""", """
def solve(appointments):
    done = appointments[appointments["status"] == "completed"]
    done = done.sort_values(["fee", "appt_id"], ascending=[False, True])
    out = done[["appt_id", "fee"]].copy()
    out["fee_after_discount"] = (out["fee"] * 0.9).round(2)
    return out
"""),
    "H1": A("""
SELECT name, salary, join_date
FROM employees
ORDER BY salary DESC NULLS LAST, join_date, emp_id
LIMIT 4 OFFSET 4;
""", """
def solve(employees):
    out = employees.sort_values(["salary", "join_date", "emp_id"], ascending=[False, True, True])
    return out[["name", "salary", "join_date"]].iloc[4:8]
"""),
    "H2": A("""
SELECT DISTINCT bill_no, sale_date, payment_mode
FROM sales
ORDER BY sale_date, bill_no, payment_mode;
""", """
def solve(sales):
    bills = sales[["bill_no", "sale_date", "payment_mode"]].drop_duplicates()
    return bills.sort_values(["sale_date", "bill_no", "payment_mode"])
"""),
    "H3": A("""
SELECT roll_no,
       name || ' (' || branch || ', ' || cgpa || ')' AS label,
       ROUND(cgpa * 9.5, 2) AS percent
FROM students
ORDER BY cgpa DESC NULLS LAST, roll_no
LIMIT 5;
""", """
def solve(students):
    top = students.sort_values(["cgpa", "roll_no"], ascending=[False, True]).head(5)
    out = top[["roll_no"]].copy()
    out["label"] = top["name"] + " (" + top["branch"] + ", " + top["cgpa"].astype(str) + ")"
    out["percent"] = (top["cgpa"] * 9.5).round(2)
    return out
""", round_ok={"tolerance": 0.01, "reason": "SQLite rounds the float product (9.17 x 9.5 to 87.11); exact decimals give 87.12."}),
    "H4": A("""
SELECT loan_id, amount,
       ROUND(amount * interest_rate / 100 * tenure_months / 12, 2) AS total_interest,
       ROUND(amount + amount * interest_rate / 100 * tenure_months / 12, 2) AS total_payable
FROM loans
ORDER BY total_payable DESC, loan_id
LIMIT 3;
""", """
def solve(loans):
    out = loans[["loan_id", "amount"]].copy()
    interest = loans["amount"] * loans["interest_rate"] / 100 * loans["tenure_months"] / 12
    out["total_interest"] = interest.round(2)
    out["total_payable"] = (loans["amount"] + interest).round(2)
    out = out.sort_values(["total_payable", "loan_id"], ascending=[False, True])
    return out.head(3)
"""),
    "H5": A("""
SELECT title_id, name || ' (' || release_year || ')' AS label
FROM titles
ORDER BY release_year DESC, name, title_id
LIMIT 3;
""", """
def solve(titles):
    top = titles.sort_values(["release_year", "name", "title_id"], ascending=[False, True, True]).head(3)
    out = top[["title_id"]].copy()
    out["label"] = top["name"] + " (" + top["release_year"].astype(str) + ")"
    return out
"""),
    "H6": A("""
SELECT txn_id, sender_id || ' -> ' || receiver_id AS flow, amount
FROM transactions
ORDER BY txn_time DESC, txn_id
LIMIT 5;
""", """
def solve(transactions):
    top = transactions.sort_values(["txn_time", "txn_id"], ascending=[False, True]).head(5)
    out = top[["txn_id"]].copy()
    out["flow"] = top["sender_id"].astype(str) + " -> " + top["receiver_id"].astype(str)
    out["amount"] = top["amount"]
    return out
"""),
    "H7": A("""
SELECT pnr, passenger, class, age
FROM bookings
ORDER BY class, age DESC NULLS LAST, pnr
LIMIT 5 OFFSET 2;
""", """
def solve(bookings):
    out = bookings.sort_values(["class", "age", "pnr"], ascending=[True, False, True])
    return out[["pnr", "passenger", "class", "age"]].iloc[2:7]
"""),
    "H8": A("""
SELECT order_id, product_id, qty * price AS line_total, ROUND(qty * price * 1.18, 2) AS total_with_gst
FROM order_items
ORDER BY line_total DESC, order_id, product_id
LIMIT 4;
""", """
def solve(order_items):
    out = order_items[["order_id", "product_id"]].copy()
    out["line_total"] = order_items["qty"] * order_items["price"]
    out["total_with_gst"] = (out["line_total"] * 1.18).round(2)
    out = out.sort_values(["line_total", "order_id", "product_id"], ascending=[False, True, True])
    return out.head(4)
"""),
    "H9": A("""
SELECT DISTINCT FLOOR(amount / 500) * 500 AS band_start
FROM orders
ORDER BY band_start;
""", """
def solve(orders):
    bands = (orders["amount"] // 500 * 500).drop_duplicates().sort_values()
    return bands.to_frame("band_start")
"""),
    "H10": A("""
SELECT DISTINCT amount
FROM pharmacy_bills
ORDER BY amount DESC
LIMIT 3 OFFSET 1;
""", """
def solve(pharmacy_bills):
    amounts = pharmacy_bills["amount"].drop_duplicates().sort_values(ascending=False)
    return amounts.iloc[1:4].to_frame("amount")
"""),
}
