"""PostgreSQL and Pandas model answers for the Filtering & NULL topic."""

ANSWERS = {
    "E1": {
        "postgres": "SELECT name, salary\nFROM employees\nWHERE salary > 2000000;",
        "pandas": "def solve(employees):\n    return employees.loc[employees.salary > 2000000, ['name', 'salary']]",
    },
    "E2": {
        "postgres": "SELECT pnr, passenger\nFROM bookings\nWHERE status = 'WL';",
        "pandas": "def solve(bookings):\n    return bookings.loc[bookings.status == 'WL', ['pnr', 'passenger']]",
    },
    "E3": {
        "postgres": "SELECT order_id, amount\nFROM orders\nWHERE status = 'delivered' AND amount >= 500;",
        "pandas": "def solve(orders):\n    mask = (orders.status == 'delivered') & (orders.amount >= 500)\n    return orders.loc[mask, ['order_id', 'amount']]",
    },
    "E4": {
        "postgres": "SELECT name, price\nFROM products\nWHERE category = 'Dairy' OR category = 'Oil';",
        "pandas": "def solve(products):\n    mask = (products.category == 'Dairy') | (products.category == 'Oil')\n    return products.loc[mask, ['name', 'price']]",
    },
    "E5": {
        "postgres": "SELECT roll_no, name\nFROM students\nWHERE cgpa IS NULL;",
        "pandas": "def solve(students):\n    return students.loc[students.cgpa.isna(), ['roll_no', 'name']]",
    },
    "E6": {
        "postgres": "SELECT name, city\nFROM users\nWHERE city IS NOT NULL;",
        "pandas": "def solve(users):\n    return users.loc[users.city.notna(), ['name', 'city']]",
    },
    "E7": {
        "postgres": "SELECT txn_id, amount\nFROM transactions\nWHERE status IN ('failed', 'pending');",
        "pandas": "def solve(transactions):\n    mask = transactions.status.isin(['failed', 'pending'])\n    return transactions.loc[mask, ['txn_id', 'amount']]",
    },
    "E8": {
        "postgres": "SELECT name, age\nFROM patients\nWHERE age BETWEEN 34 AND 50;",
        "pandas": "def solve(patients):\n    return patients.loc[patients.age.between(34, 50), ['name', 'age']]",
    },
    "E9": {
        "postgres": "SELECT name, role\nFROM players\nWHERE name LIKE 'A%';",
        "pandas": "def solve(players):\n    return players.loc[players.name.str.startswith('A'), ['name', 'role']]",
    },
    "E10": {
        "postgres": "SELECT loan_id, type, status\nFROM loans\nWHERE status <> 'closed';",
        "pandas": "def solve(loans):\n    return loans.loc[loans.status != 'closed', ['loan_id', 'type', 'status']]",
    },
    "E11": {
        "postgres": "SELECT order_id, order_date\nFROM orders\nWHERE coupon_code IS NULL;",
        "pandas": "def solve(orders):\n    return orders.loc[orders.coupon_code.isna(), ['order_id', 'order_date']]",
    },
    "E12": {
        "postgres": "SELECT name, signup_date\nFROM learners\nWHERE signup_date BETWEEN '2024-04-01' AND '2024-04-30';",
        "pandas": "def solve(learners):\n    mask = learners.signup_date.between('2024-04-01', '2024-04-30')\n    return learners.loc[mask, ['name', 'signup_date']]",
    },
    "E13": {
        "postgres": "SELECT passenger, age\nFROM bookings\nWHERE age < 18;",
        "pandas": "def solve(bookings):\n    return bookings.loc[bookings.age < 18, ['passenger', 'age']]",
    },
    "E14": {
        "postgres": "SELECT emp_id, name\nFROM employees\nWHERE manager_id IS NULL;",
        "pandas": "def solve(employees):\n    return employees.loc[employees.manager_id.isna(), ['emp_id', 'name']]",
    },
    "E15": {
        "postgres": "SELECT bill_no, product_id, qty\nFROM sales\nWHERE sale_date = '2025-03-03' AND payment_mode = 'cash';",
        "pandas": "def solve(sales):\n    mask = (sales.sale_date == '2025-03-03') & (sales.payment_mode == 'cash')\n    return sales.loc[mask, ['bill_no', 'product_id', 'qty']]",
    },
    "E16": {
        "postgres": "SELECT name, duration_min\nFROM titles\nWHERE type = 'movie' AND duration_min > 120;",
        "pandas": "def solve(titles):\n    mask = (titles.type == 'movie') & (titles.duration_min > 120)\n    return titles.loc[mask, ['name', 'duration_min']]",
    },
    "E17": {
        "postgres": "SELECT name, upi_id\nFROM users\nWHERE upi_id LIKE '%@narmada';",
        "pandas": "def solve(users):\n    return users.loc[users.upi_id.str.endswith('@narmada'), ['name', 'upi_id']]",
    },
    "E18": {
        "postgres": "SELECT appt_id, status\nFROM appointments\nWHERE fee = 0;",
        "pandas": "def solve(appointments):\n    return appointments.loc[appointments.fee == 0, ['appt_id', 'status']]",
    },
    "E19": {
        "postgres": "SELECT roll_no, company_id, ctc_lpa\nFROM offers\nWHERE ctc_lpa >= 12;",
        "pandas": "def solve(offers):\n    return offers.loc[offers.ctc_lpa >= 12, ['roll_no', 'company_id', 'ctc_lpa']]",
    },
    "E20": {
        "postgres": "SELECT customer_id, name, COALESCE(city, 'Unknown') AS city\nFROM customers;",
        "pandas": "def solve(customers):\n    return customers.assign(city=customers.city.fillna('Unknown'))[['customer_id', 'name', 'city']]",
    },
    "M1": {
        "postgres": "SELECT name, dept_id, salary\nFROM employees\nWHERE (dept_id = 1 OR dept_id = 2) AND salary >= 2200000;",
        "pandas": "def solve(employees):\n    e = employees\n    mask = ((e.dept_id == 1) | (e.dept_id == 2)) & (e.salary >= 2200000)\n    return e.loc[mask, ['name', 'dept_id', 'salary']]",
    },
    "M2": {
        "postgres": "SELECT pnr, passenger, age\nFROM bookings\nWHERE travel_date = '2024-10-31' AND (age >= 60 OR age < 12);",
        "pandas": "def solve(bookings):\n    b = bookings\n    mask = (b.travel_date == '2024-10-31') & ((b.age >= 60) | (b.age < 12))\n    return b.loc[mask, ['pnr', 'passenger', 'age']]",
    },
    "M3": {
        "postgres": "SELECT user_id, name\nFROM users\nWHERE bank NOT IN ('Narmada Gramin Bank', 'Sahyadri Bank') OR bank IS NULL;",
        "pandas": "def solve(users):\n    mask = ~users.bank.isin(['Narmada Gramin Bank', 'Sahyadri Bank']) | users.bank.isna()\n    return users.loc[mask, ['user_id', 'name']]",
        "pandas_note": "In pandas isin() is False for a missing bank, so ~isin() already keeps NULL banks; the isna() part just says it out loud.",
    },
    "M4": {
        "postgres": "SELECT roll_no, name, cgpa\nFROM students\nWHERE college_id IN (1, 2) AND cgpa BETWEEN 7.0 AND 8.3;",
        "pandas": "def solve(students):\n    s = students\n    mask = s.college_id.isin([1, 2]) & s.cgpa.between(7.0, 8.3)\n    return s.loc[mask, ['roll_no', 'name', 'cgpa']]",
    },
    "M5": {
        "postgres": "SELECT name, price, mrp\nFROM products\nWHERE category IN ('Kitchen', 'Footwear') AND price < mrp;",
        "pandas": "def solve(products):\n    p = products\n    mask = p.category.isin(['Kitchen', 'Footwear']) & (p.price < p.mrp)\n    return p.loc[mask, ['name', 'price', 'mrp']]",
    },
    "M6": {
        "postgres": "SELECT user_id, title_id, watched_on, COALESCE(device, 'unknown') AS device\nFROM watch_history\nWHERE watched_on BETWEEN '2025-01-01' AND '2025-12-31';",
        "pandas": "def solve(watch_history):\n    w = watch_history[watch_history.watched_on.between('2025-01-01', '2025-12-31')]\n    w = w.assign(device=w.device.fillna('unknown'))\n    return w[['user_id', 'title_id', 'watched_on', 'device']]",
    },
    "M7": {
        "postgres": "SELECT loan_id, due_date, paid_date\nFROM emi_payments\nWHERE paid_date > due_date OR paid_date IS NULL;",
        "pandas": "def solve(emi_payments):\n    e = emi_payments\n    mask = (e.paid_date > e.due_date) | e.paid_date.isna()\n    return e.loc[mask, ['loan_id', 'due_date', 'paid_date']]",
    },
    "M8": {
        "postgres": "SELECT name, city\nFROM patients\nWHERE city <> 'Kochi' OR city IS NULL;",
        "pandas": "def solve(patients):\n    mask = (patients.city != 'Kochi') | patients.city.isna()\n    return patients.loc[mask, ['name', 'city']]",
    },
    "M9": {
        "postgres": "SELECT name, price\nFROM products\nWHERE (name LIKE '%Rice%' OR name LIKE '%Oil%') AND price <= 200;",
        "pandas": "def solve(products):\n    p = products\n    mask = p.name.str.contains('Rice|Oil') & (p.price <= 200)\n    return p.loc[mask, ['name', 'price']]",
    },
    "M10": {
        "postgres": "SELECT match_id, match_date, venue\nFROM matches\nWHERE winner IS NULL\n   OR (venue = 'Sandstone Oval' AND match_date BETWEEN '2025-01-01' AND '2025-12-31');",
        "pandas": "def solve(matches):\n    m = matches\n    in_2025 = m.match_date.between('2025-01-01', '2025-12-31')\n    mask = m.winner.isna() | ((m.venue == 'Sandstone Oval') & in_2025)\n    return m.loc[mask, ['match_id', 'match_date', 'venue']]",
    },
    "M11": {
        "postgres": "SELECT order_id, order_time, amount\nFROM orders\nWHERE order_time::date BETWEEN '2024-08-01' AND '2024-08-31';",
        "pandas": "def solve(orders):\n    month = pd.to_datetime(orders.order_time).dt.strftime('%Y-%m')\n    return orders.loc[month == '2024-08', ['order_id', 'order_time', 'amount']]",
    },
    "M12": {
        "postgres": "SELECT learner_id, lesson_id, done_on\nFROM lessons_done\nWHERE lesson_id IN (1, 2) AND to_char(done_on, 'YYYY-MM') = '2024-05';",
        "pandas": "def solve(lessons_done):\n    d = lessons_done\n    mask = d.lesson_id.isin([1, 2]) & (d.done_on.str[:7] == '2024-05')\n    return d.loc[mask, ['learner_id', 'lesson_id', 'done_on']]",
    },
    "M13": {
        "postgres": "SELECT txn_id, amount, status\nFROM transactions\nWHERE amount BETWEEN 500 AND 5000 AND status <> 'success';",
        "pandas": "def solve(transactions):\n    t = transactions\n    mask = t.amount.between(500, 5000) & (t.status != 'success')\n    return t.loc[mask, ['txn_id', 'amount', 'status']]",
    },
    "M14": {
        "postgres": "SELECT name, COALESCE(city, 'Unknown') AS city\nFROM employees\nWHERE city NOT IN ('Mumbai', 'Kolkata') OR city IS NULL;",
        "pandas": "def solve(employees):\n    e = employees[~employees.city.isin(['Mumbai', 'Kolkata'])]\n    return e.assign(city=e.city.fillna('Unknown'))[['name', 'city']]",
    },
    "M15": {
        "postgres": "SELECT name, signup_date\nFROM users\nWHERE plan = 'premium' AND EXTRACT(YEAR FROM signup_date) = 2024;",
        "pandas": "def solve(users):\n    mask = (users.plan == 'premium') & users.signup_date.str.startswith('2024-')\n    return users.loc[mask, ['name', 'signup_date']]",
    },
    "M16": {
        "postgres": "SELECT order_id, payment_mode, coupon_code\nFROM orders\nWHERE coupon_code IS NOT NULL AND payment_mode IN ('UPI', 'card');",
        "pandas": "def solve(orders):\n    o = orders\n    mask = o.coupon_code.notna() & o.payment_mode.isin(['UPI', 'card'])\n    return o.loc[mask, ['order_id', 'payment_mode', 'coupon_code']]",
    },
    "M17": {
        "postgres": "SELECT pnr, passenger, class\nFROM bookings\nWHERE class IN ('2A', '3A') AND passenger LIKE '_a%';",
        "pandas": "def solve(bookings):\n    b = bookings\n    mask = b['class'].isin(['2A', '3A']) & (b.passenger.str[1] == 'a')\n    return b.loc[mask, ['pnr', 'passenger', 'class']]",
    },
    "M18": {
        "postgres": "SELECT roll_no, company_id, ctc_lpa\nFROM offers\nWHERE ctc_lpa IS NULL OR ctc_lpa < 5;",
        "pandas": "def solve(offers):\n    mask = offers.ctc_lpa.isna() | (offers.ctc_lpa < 5)\n    return offers.loc[mask, ['roll_no', 'company_id', 'ctc_lpa']]",
    },
    "M19": {
        "postgres": "SELECT appt_id, appt_date, status\nFROM appointments\nWHERE appt_date BETWEEN '2024-07-01' AND '2024-07-31' AND status <> 'cancelled';",
        "pandas": "def solve(appointments):\n    a = appointments\n    mask = a.appt_date.between('2024-07-01', '2024-07-31') & (a.status != 'cancelled')\n    return a.loc[mask, ['appt_id', 'appt_date', 'status']]",
    },
    "M20": {
        "postgres": "SELECT account_no, balance, opened_on\nFROM accounts\nWHERE balance = 0 OR opened_on < '2021-01-01';",
        "pandas": "def solve(accounts):\n    a = accounts\n    mask = (a.balance == 0) | (a.opened_on < '2021-01-01')\n    return a.loc[mask, ['account_no', 'balance', 'opened_on']]",
    },
    "H1": {
        "postgres": "SELECT learner_id, name\nFROM learners\nWHERE LOWER(TRIM(state)) = 'odisha';",
        "pandas": "def solve(learners):\n    mask = learners.state.str.strip().str.lower() == 'odisha'\n    return learners.loc[mask, ['learner_id', 'name']]",
    },
    "H2": {
        "postgres": "SELECT roll_no, name, cgpa\nFROM students\nWHERE UPPER(TRIM(branch)) = 'CSE' AND (cgpa >= 8.25 OR cgpa IS NULL);",
        "pandas": "def solve(students):\n    s = students\n    cse = s.branch.str.strip().str.upper() == 'CSE'\n    mask = cse & ((s.cgpa >= 8.25) | s.cgpa.isna())\n    return s.loc[mask, ['roll_no', 'name', 'cgpa']]",
    },
    "H3": {
        "postgres": "SELECT emp_id, name\nFROM employees\nWHERE emp_id NOT IN (SELECT manager_id FROM employees WHERE manager_id IS NOT NULL);",
        "pandas": "def solve(employees):\n    managers = employees.manager_id.dropna()\n    return employees.loc[~employees.emp_id.isin(managers), ['emp_id', 'name']]",
    },
    "H4": {
        "postgres": "SELECT order_id, order_date, coupon_code\nFROM orders\nWHERE UPPER(TRIM(coupon_code)) IN ('DIWALI10', 'FLAT100')\n  AND order_date BETWEEN '2024-10-01' AND '2024-11-30';",
        "pandas": "def solve(orders):\n    o = orders\n    code = o.coupon_code.str.strip().str.upper()\n    mask = code.isin(['DIWALI10', 'FLAT100']) & o.order_date.between('2024-10-01', '2024-11-30')\n    return o.loc[mask, ['order_id', 'order_date', 'coupon_code']]",
    },
    "H5": {
        "postgres": "SELECT customer_id, name\nFROM customers\nWHERE LOWER(TRIM(city)) IN ('chennai', 'coimbatore', 'madurai');",
        "pandas": "def solve(customers):\n    city = customers.city.str.strip().str.lower()\n    return customers.loc[city.isin(['chennai', 'coimbatore', 'madurai']), ['customer_id', 'name']]",
    },
    "H6": {
        "postgres": "SELECT user_id, plan\nFROM subscriptions\nWHERE start_date <= '2025-01-01'\n  AND (end_date IS NULL OR end_date >= '2025-01-01');",
        "pandas": "def solve(subscriptions):\n    s = subscriptions\n    day = '2025-01-01'\n    mask = (s.start_date <= day) & (s.end_date.isna() | (s.end_date >= day))\n    return s.loc[mask, ['user_id', 'plan']]",
    },
    "H7": {
        "postgres": "SELECT loan_id, due_date, paid_date, paid_date - due_date AS days_late\nFROM emi_payments\nWHERE paid_date - due_date > 7;",
        "pandas": "def solve(emi_payments):\n    e = emi_payments.copy()\n    e['days_late'] = (pd.to_datetime(e.paid_date) - pd.to_datetime(e.due_date)).dt.days\n    return e.loc[e.days_late > 7, ['loan_id', 'due_date', 'paid_date', 'days_late']]",
    },
    "H8": {
        "postgres": "SELECT bill_id, bill_date, amount\nFROM pharmacy_bills\nWHERE EXTRACT(DAY FROM bill_date + 1) = 1;",
        "pandas": "def solve(pharmacy_bills):\n    p = pharmacy_bills\n    mask = pd.to_datetime(p.bill_date).dt.is_month_end\n    return p.loc[mask, ['bill_id', 'bill_date', 'amount']]",
    },
    "H9": {
        "postgres": "SELECT match_id, player_id, runs, balls, ROUND(runs * 100.0 / balls, 2) AS strike_rate\nFROM batting\nWHERE balls > 0 AND runs * 100.0 / balls >= 120\nORDER BY strike_rate DESC, match_id, player_id;",
        "pandas": "def solve(batting):\n    b = batting[batting.balls > 0].copy()\n    b['strike_rate'] = (b.runs * 100 / b.balls).round(2)\n    b = b[b.runs * 100 / b.balls >= 120]\n    b = b.sort_values(['strike_rate', 'match_id', 'player_id'], ascending=[False, True, True])\n    return b[['match_id', 'player_id', 'runs', 'balls', 'strike_rate']]",
    },
    "H10": {
        "postgres": "SELECT pnr, passenger, travel_date, status\nFROM bookings\nWHERE EXTRACT(DOW FROM travel_date) IN (0, 6) AND status <> 'CNF';",
        "pandas": "def solve(bookings):\n    b = bookings\n    weekend = pd.to_datetime(b.travel_date).dt.dayofweek >= 5\n    mask = weekend & (b.status != 'CNF')\n    return b.loc[mask, ['pnr', 'passenger', 'travel_date', 'status']]",
    },
}
