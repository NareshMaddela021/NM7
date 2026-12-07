"""PostgreSQL and Pandas model answers for the ctes topic (CTEs incl. recursive)."""

ANSWERS = {
    "E1": {
        "postgres": """WITH delivered AS (
  SELECT order_id, amount
  FROM orders
  WHERE status = 'delivered'
)
SELECT order_id, amount
FROM delivered
WHERE amount > 500;""",
        "pandas": """def solve(orders):
    delivered = orders[orders.status == 'delivered'][['order_id', 'amount']]
    return delivered[delivered.amount > 500]
""",
    },
    "E2": {
        "postgres": """WITH bill_totals AS (
  SELECT s.bill_no, SUM(s.qty * p.price) AS total
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.bill_no
)
SELECT bill_no, total
FROM bill_totals
WHERE total > 500;""",
        "pandas": """def solve(sales, products):
    lines = sales.merge(products, on='product_id')
    lines['total'] = lines.qty * lines.price
    bill_totals = lines.groupby('bill_no')['total'].sum().reset_index()
    return bill_totals[bill_totals.total > 500]
""",
    },
    "E3": {
        "postgres": """WITH doctor_load AS (
  SELECT doctor_id, COUNT(*) AS appt_count
  FROM appointments
  GROUP BY doctor_id
)
SELECT doctor_id, appt_count
FROM doctor_load
WHERE appt_count >= 3;""",
        "pandas": """def solve(appointments):
    load = appointments.groupby('doctor_id').size().reset_index(name='appt_count')
    return load[load.appt_count >= 3]
""",
    },
    "E4": {
        "postgres": """WITH RECURSIVE nums(n) AS (
  SELECT 1
  UNION ALL
  SELECT n + 1 FROM nums
  WHERE n < (SELECT MAX(qty) FROM sales)
)
SELECT n FROM nums;""",
        "pandas": """def solve(sales):
    top = int(sales.qty.max())
    return pd.DataFrame({'n': range(1, top + 1)})
""",
    },
    "E5": {
        "postgres": """WITH train_ages AS (
  SELECT train_no, AVG(age) AS avg_age
  FROM bookings
  GROUP BY train_no
)
SELECT train_no, ROUND(avg_age, 2) AS avg_age
FROM train_ages
WHERE avg_age > 40;""",
        "pandas": """def solve(bookings):
    ages = bookings.groupby('train_no')['age'].mean().reset_index(name='avg_age')
    ages = ages[ages.avg_age > 40]
    return ages.assign(avg_age=ages.avg_age.round(2))
""",
    },
    "E6": {
        "postgres": """WITH player_runs AS (
  SELECT player_id, SUM(runs) AS total_runs
  FROM batting
  GROUP BY player_id
)
SELECT player_id, total_runs
FROM player_runs
WHERE total_runs >= 50;""",
        "pandas": """def solve(batting):
    runs = batting.groupby('player_id')['runs'].sum().reset_index(name='total_runs')
    return runs[runs.total_runs >= 50]
""",
    },
    "E7": {
        "postgres": """WITH ok AS (
  SELECT sender_id, amount
  FROM transactions
  WHERE status = 'success'
)
SELECT sender_id, COUNT(*) AS txn_count
FROM ok
GROUP BY sender_id;""",
        "pandas": """def solve(transactions):
    ok = transactions[transactions.status == 'success']
    return ok.groupby('sender_id').size().reset_index(name='txn_count')
""",
    },
    "E8": {
        "postgres": """WITH best AS (
  SELECT roll_no, MAX(ctc_lpa) AS best_ctc
  FROM offers
  GROUP BY roll_no
)
SELECT roll_no, best_ctc
FROM best
WHERE best_ctc >= 12;""",
        "pandas": """def solve(offers):
    best = offers.groupby('roll_no')['ctc_lpa'].max().reset_index(name='best_ctc')
    return best[best.best_ctc >= 12]
""",
    },
    "E9": {
        "postgres": """WITH device_minutes AS (
  SELECT device, SUM(minutes_watched) AS total_minutes
  FROM watch_history
  WHERE device IS NOT NULL
  GROUP BY device
)
SELECT device, total_minutes
FROM device_minutes;""",
        "pandas": """def solve(watch_history):
    known = watch_history.dropna(subset=['device'])
    return known.groupby('device')['minutes_watched'].sum().reset_index(name='total_minutes')
""",
    },
    "E10": {
        "postgres": """WITH holdings AS (
  SELECT customer_id, SUM(balance) AS total_balance
  FROM accounts
  GROUP BY customer_id
)
SELECT customer_id, ROUND(total_balance, 2) AS total_balance
FROM holdings
WHERE total_balance > 500000;""",
        "pandas": """def solve(accounts):
    holdings = accounts.groupby('customer_id')['balance'].sum().reset_index(name='total_balance')
    holdings = holdings[holdings.total_balance > 500000]
    return holdings.assign(total_balance=holdings.total_balance.round(2))
""",
    },
    "E11": {
        "postgres": """WITH completed AS (
  SELECT doctor_id, fee
  FROM appointments
  WHERE status = 'completed'
)
SELECT doctor_id, SUM(fee) AS total_fees
FROM completed
GROUP BY doctor_id;""",
        "pandas": """def solve(appointments):
    completed = appointments[appointments.status == 'completed']
    return completed.groupby('doctor_id')['fee'].sum().reset_index(name='total_fees')
""",
    },
    "E12": {
        "postgres": """WITH progress AS (
  SELECT learner_id, COUNT(*) AS lessons
  FROM lessons_done
  GROUP BY learner_id
)
SELECT learner_id, lessons
FROM progress
WHERE lessons >= 3;""",
        "pandas": """def solve(lessons_done):
    progress = lessons_done.groupby('learner_id').size().reset_index(name='lessons')
    return progress[progress.lessons >= 3]
""",
    },
    "E13": {
        "postgres": """WITH order_totals AS (
  SELECT order_id, SUM(qty * price) AS total
  FROM order_items
  GROUP BY order_id
)
SELECT order_id, total
FROM order_totals
WHERE total > 2000;""",
        "pandas": """def solve(order_items):
    items = order_items.assign(total=order_items.qty * order_items.price)
    totals = items.groupby('order_id')['total'].sum().reset_index()
    return totals[totals.total > 2000]
""",
    },
    "E14": {
        "postgres": """WITH RECURSIVE days(d) AS (
  SELECT MIN(sale_date) FROM sales
  UNION ALL
  SELECT d + 1 FROM days
  WHERE d < (SELECT MAX(sale_date) FROM sales)
)
SELECT d AS sale_date FROM days;""",
        "pandas": """def solve(sales):
    days = pd.date_range(sales.sale_date.min(), sales.sale_date.max())
    return pd.DataFrame({'sale_date': days.strftime('%Y-%m-%d')})
""",
    },
    "E15": {
        "postgres": """WITH avg_cgpa AS (
  SELECT AVG(cgpa) AS a FROM students
)
SELECT s.roll_no, s.name, s.cgpa
FROM students s
CROSS JOIN avg_cgpa
WHERE s.cgpa > avg_cgpa.a;""",
        "pandas": """def solve(students):
    avg_cgpa = students.cgpa.mean()
    return students[students.cgpa > avg_cgpa][['roll_no', 'name', 'cgpa']]
""",
    },
    "E16": {
        "postgres": """WITH counts AS (
  SELECT restaurant_id, COUNT(*) AS order_count
  FROM orders
  GROUP BY restaurant_id
)
SELECT r.name, c.order_count
FROM counts c
JOIN restaurants r ON r.restaurant_id = c.restaurant_id;""",
        "pandas": """def solve(orders, restaurants):
    counts = orders.groupby('restaurant_id').size().reset_index(name='order_count')
    return counts.merge(restaurants, on='restaurant_id')[['name', 'order_count']]
""",
    },
    "E17": {
        "postgres": """WITH RECURSIVE up(emp_id, name, manager_id, step) AS (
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
ORDER BY step;""",
        "pandas": """def solve(employees):
    cur = employees[employees.emp_id == 111]
    steps = []
    for step in range(21):
        if cur.empty:
            break
        steps.append(cur.assign(step=step))
        cur = employees[employees.emp_id.isin(cur.manager_id)]
    return pd.concat(steps)[['step', 'emp_id', 'name']]
""",
    },
    "E18": {
        "postgres": """WITH decided AS (
  SELECT winner
  FROM matches
  WHERE winner IS NOT NULL
)
SELECT t.name, COUNT(*) AS wins
FROM decided d
JOIN teams t ON t.team_id = d.winner
GROUP BY t.team_id, t.name;""",
        "pandas": """def solve(matches, teams):
    decided = matches.dropna(subset=['winner'])
    wins = decided.merge(teams, left_on='winner', right_on='team_id')
    return wins.groupby(['team_id', 'name']).size().reset_index(name='wins')[['name', 'wins']]
""",
    },
    "E19": {
        "postgres": """WITH confirmed AS (
  SELECT class
  FROM bookings
  WHERE status = 'CNF'
)
SELECT class, COUNT(*) AS seats
FROM confirmed
GROUP BY class;""",
        "pandas": """def solve(bookings):
    confirmed = bookings[bookings.status == 'CNF']
    return confirmed.groupby('class').size().reset_index(name='seats')
""",
    },
    "E20": {
        "postgres": """WITH movies AS (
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
GROUP BY title_id, name;""",
        "pandas": """def solve(titles, watch_history):
    movies = titles[titles.type == 'movie'][['title_id', 'name']]
    views = movies.merge(watch_history, on='title_id')
    out = views.groupby(['title_id', 'name'])['minutes_watched'].sum().reset_index()
    return out[['name', 'minutes_watched']]
""",
    },
    "M1": {
        "postgres": """WITH spend AS (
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
WHERE s.total > (SELECT a FROM avg_spend);""",
        "pandas": """def solve(orders, customers):
    delivered = orders[orders.status == 'delivered']
    spend = delivered.groupby('customer_id')['amount'].sum().reset_index(name='total')
    above = spend[spend.total > spend.total.mean()]
    return above.merge(customers, on='customer_id')[['name', 'total']]
""",
    },
    "M2": {
        "postgres": """WITH RECURSIVE days(d) AS (
  SELECT MIN(sale_date) FROM sales
  UNION ALL
  SELECT d + 1 FROM days
  WHERE d < (SELECT MAX(sale_date) FROM sales)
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
ORDER BY days.d;""",
        "pandas": """def solve(sales, products):
    lines = sales.merge(products, on='product_id')
    lines['revenue'] = lines.qty * lines.price
    daily = lines.groupby('sale_date')['revenue'].sum()
    days = pd.date_range(sales.sale_date.min(), sales.sale_date.max()).strftime('%Y-%m-%d')
    out = daily.reindex(days, fill_value=0).rename_axis('sale_date').reset_index()
    return out
""",
    },
    "M3": {
        "postgres": """WITH RECURSIVE team(emp_id, name, depth) AS (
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
FROM team;""",
        "pandas": """def solve(employees):
    cur = employees[employees.manager_id == 102]
    team = []
    for depth in range(20):
        if cur.empty:
            break
        team.append(cur)
        cur = employees[employees.manager_id.isin(cur.emp_id)]
    return pd.concat(team)[['emp_id', 'name']]
""",
    },
    "M4": {
        "postgres": """WITH RECURSIVE org(emp_id, name, level) AS (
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
FROM org;""",
        "pandas": """def solve(employees):
    cur = employees[employees.manager_id.isna()]
    levels = []
    for level in range(1, 21):
        if cur.empty:
            break
        levels.append(cur.assign(level=level))
        cur = employees[employees.manager_id.isin(cur.emp_id)]
    return pd.concat(levels)[['emp_id', 'name', 'level']]
""",
    },
    "M5": {
        "postgres": """WITH order_totals AS (
  SELECT order_id, SUM(qty * price) AS total
  FROM order_items
  GROUP BY order_id
)
SELECT order_id, total
FROM order_totals
WHERE total = (SELECT MAX(total) FROM order_totals);""",
        "pandas": """def solve(order_items):
    items = order_items.assign(total=order_items.qty * order_items.price)
    totals = items.groupby('order_id')['total'].sum().reset_index()
    return totals[totals.total == totals.total.max()]
""",
    },
    "M6": {
        "postgres": """WITH late AS (
  SELECT loan_id, COUNT(*) AS late_count
  FROM emi_payments
  WHERE paid_date IS NULL OR paid_date > due_date
  GROUP BY loan_id
)
SELECT c.name, l.loan_id, late.late_count
FROM late
JOIN loans l ON l.loan_id = late.loan_id
JOIN customers c ON c.customer_id = l.customer_id;""",
        "pandas": """def solve(emi_payments, loans, customers):
    is_late = emi_payments.paid_date.isna() | (emi_payments.paid_date > emi_payments.due_date)
    late = emi_payments[is_late].groupby('loan_id').size().reset_index(name='late_count')
    out = late.merge(loans, on='loan_id').merge(customers, on='customer_id')
    return out[['name', 'loan_id', 'late_count']]
""",
    },
    "M7": {
        "postgres": """WITH sent AS (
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
LEFT JOIN received r ON r.user_id = u.user_id;""",
        "pandas": """def solve(users, transactions):
    ok = transactions[transactions.status == 'success']
    sent = ok.groupby('sender_id')['amount'].sum().rename('sent')
    received = ok.groupby('receiver_id')['amount'].sum().rename('received')
    out = users.merge(sent, left_on='user_id', right_index=True, how='left')
    out = out.merge(received, left_on='user_id', right_index=True, how='left')
    return out[['name', 'sent', 'received']].fillna(0)
""",
    },
    "M8": {
        "postgres": """WITH title_avg AS (
  SELECT title_id, AVG(stars) AS avg_stars
  FROM ratings
  GROUP BY title_id
)
SELECT t.name, ROUND(ta.avg_stars, 2) AS avg_stars
FROM title_avg ta
JOIN titles t ON t.title_id = ta.title_id
WHERE ta.avg_stars > (SELECT AVG(avg_stars) FROM title_avg);""",
        "pandas": """def solve(ratings, titles):
    title_avg = ratings.groupby('title_id')['stars'].mean().reset_index(name='avg_stars')
    above = title_avg[title_avg.avg_stars > title_avg.avg_stars.mean()]
    out = above.merge(titles, on='title_id')
    return out.assign(avg_stars=out.avg_stars.round(2))[['name', 'avg_stars']]
""",
    },
    "M9": {
        "postgres": """WITH college_offers AS (
  SELECT s.college_id, COUNT(*) AS offer_count
  FROM offers o
  JOIN students s ON s.roll_no = o.roll_no
  GROUP BY s.college_id
)
SELECT c.name, COALESCE(co.offer_count, 0) AS offer_count
FROM colleges c
LEFT JOIN college_offers co ON co.college_id = c.college_id;""",
        "pandas": """def solve(offers, students, colleges):
    joined = offers.merge(students, on='roll_no')
    counts = joined.groupby('college_id').size().reset_index(name='offer_count')
    out = colleges.merge(counts, on='college_id', how='left')
    return out[['name', 'offer_count']].fillna(0)
""",
    },
    "M10": {
        "postgres": """WITH fees AS (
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
LEFT JOIN pharmacy ph ON ph.patient_id = p.patient_id;""",
        "pandas": """def solve(patients, appointments, pharmacy_bills):
    done = appointments[appointments.status == 'completed']
    fees = done.groupby('patient_id')['fee'].sum()
    pharmacy = pharmacy_bills.groupby('patient_id')['amount'].sum()
    ids = patients.patient_id
    total = fees.reindex(ids, fill_value=0).values + pharmacy.reindex(ids, fill_value=0).values
    return pd.DataFrame({'name': patients.name, 'total_spend': total})
""",
    },
    "M11": {
        "postgres": """WITH RECURSIVE days(d) AS (
  SELECT DATE '2024-06-01'
  UNION ALL
  SELECT d + 1 FROM days
  WHERE d < DATE '2024-06-30'
),
daily AS (
  SELECT done_on, COUNT(*) AS lessons
  FROM lessons_done
  GROUP BY done_on
)
SELECT days.d AS day, COALESCE(daily.lessons, 0) AS lessons
FROM days
LEFT JOIN daily ON daily.done_on = days.d
ORDER BY days.d;""",
        "pandas": """def solve(lessons_done):
    days = pd.date_range('2024-06-01', '2024-06-30').strftime('%Y-%m-%d')
    daily = lessons_done.groupby('done_on').size()
    return daily.reindex(days, fill_value=0).rename_axis('day').reset_index(name='lessons')
""",
    },
    "M12": {
        "postgres": """WITH player_runs AS (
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
JOIN teams t ON t.team_id = pr.team_id;""",
        "pandas": """def solve(batting, players, teams):
    joined = batting.merge(players, on='player_id')
    runs = joined.groupby(['player_id', 'team_id', 'name'])['runs'].sum().reset_index()
    top = runs[runs.runs == runs.groupby('team_id')['runs'].transform('max')]
    out = top.merge(teams, on='team_id', suffixes=('_player', '_team'))
    return out[['name_team', 'name_player', 'runs']]
""",
    },
    "M13": {
        "postgres": """WITH per_train AS (
  SELECT train_no, COUNT(*) AS booking_count
  FROM bookings
  GROUP BY train_no
)
SELECT t.name, pt.booking_count
FROM per_train pt
JOIN trains t ON t.train_no = pt.train_no
WHERE pt.booking_count > (SELECT AVG(booking_count) FROM per_train);""",
        "pandas": """def solve(bookings, trains):
    per_train = bookings.groupby('train_no').size().reset_index(name='booking_count')
    busy = per_train[per_train.booking_count > per_train.booking_count.mean()]
    return busy.merge(trains, on='train_no')[['name', 'booking_count']]
""",
    },
    "M14": {
        "postgres": """WITH RECURSIVE nums(n) AS (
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
ORDER BY nums.n;""",
        "pandas": """def solve(sales):
    nums = range(1, int(sales.qty.max()) + 1)
    per_qty = sales.groupby('qty').size()
    return per_qty.reindex(nums, fill_value=0).rename_axis('qty').reset_index(name='lines')
""",
    },
    "M15": {
        "postgres": """WITH RECURSIVE months(m) AS (
  SELECT date_trunc('month', MIN(txn_time)) FROM transactions
  UNION ALL
  SELECT m + INTERVAL '1 month' FROM months
  WHERE m < (SELECT date_trunc('month', MAX(txn_time)) FROM transactions)
),
monthly AS (
  SELECT to_char(txn_time, 'YYYY-MM') AS ym, COUNT(*) AS txns
  FROM transactions
  WHERE status = 'success'
  GROUP BY ym
)
SELECT to_char(months.m, 'YYYY-MM') AS month, COALESCE(monthly.txns, 0) AS txns
FROM months
LEFT JOIN monthly ON monthly.ym = to_char(months.m, 'YYYY-MM')
ORDER BY month;""",
        "pandas": """def solve(transactions):
    times = pd.to_datetime(transactions.txn_time)
    months = pd.period_range(times.min(), times.max(), freq='M').astype(str)
    ok = transactions[transactions.status == 'success']
    monthly = ok.groupby(ok.txn_time.str[:7]).size()
    return monthly.reindex(months, fill_value=0).rename_axis('month').reset_index(name='txns')
""",
    },
    "M16": {
        "postgres": """WITH revenue AS (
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
LEFT JOIN returned rt ON rt.product_id = r.product_id;""",
        "pandas": """def solve(order_items, returns, products):
    items = order_items.assign(revenue=order_items.qty * order_items.price)
    revenue = items.groupby('product_id')['revenue'].sum().reset_index()
    returned = returns.groupby('product_id').size().rename('returns')
    out = revenue.merge(products, on='product_id')
    out = out.merge(returned, left_on='product_id', right_index=True, how='left')
    return out.assign(returns=out.returns.fillna(0))[['name', 'revenue', 'returns']]
""",
    },
    "M17": {
        "postgres": """WITH RECURSIVE org(emp_id, level) AS (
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
ORDER BY level;""",
        "pandas": """def solve(employees):
    cur = employees[employees.manager_id.isna()]
    rows = []
    for level in range(1, 21):
        if cur.empty:
            break
        rows.append({'level': level, 'headcount': len(cur)})
        cur = employees[employees.manager_id.isin(cur.emp_id)]
    return pd.DataFrame(rows)
""",
    },
    "M18": {
        "postgres": """WITH borrowed AS (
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
LEFT JOIN acct a ON a.customer_id = b.customer_id;""",
        "pandas": """def solve(loans, accounts, customers):
    borrowed = loans.groupby('customer_id')['amount'].sum().reset_index(name='total_loans')
    borrowed = borrowed[borrowed.total_loans > 1000000]
    acct = accounts.groupby('customer_id').size().rename('accounts')
    out = borrowed.merge(customers, on='customer_id')
    out = out.merge(acct, left_on='customer_id', right_index=True, how='left')
    return out.assign(accounts=out.accounts.fillna(0))[['name', 'total_loans', 'accounts']]
""",
    },
    "M19": {
        "postgres": """WITH watched AS (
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
LEFT JOIN rated r ON r.user_id = w.user_id;""",
        "pandas": """def solve(watch_history, ratings, users):
    watched = watch_history.groupby('user_id')['minutes_watched'].sum().reset_index(name='minutes')
    rated = ratings.groupby('user_id').size().rename('ratings')
    out = watched.merge(users, on='user_id')
    out = out.merge(rated, left_on='user_id', right_index=True, how='left')
    return out.assign(ratings=out.ratings.fillna(0))[['name', 'minutes', 'ratings']]
""",
    },
    "M20": {
        "postgres": """WITH done AS (
  SELECT partner_id, COUNT(*) AS deliveries, AVG(amount) AS avg_amount
  FROM orders
  WHERE status = 'delivered'
  GROUP BY partner_id
)
SELECT dp.name, COALESCE(d.deliveries, 0) AS deliveries, ROUND(d.avg_amount, 2) AS avg_amount
FROM delivery_partners dp
LEFT JOIN done d ON d.partner_id = dp.partner_id;""",
        "pandas": """def solve(orders, delivery_partners):
    delivered = orders[orders.status == 'delivered']
    done = delivered.groupby('partner_id')['amount'].agg(deliveries='size', avg_amount='mean').reset_index()
    out = delivery_partners.merge(done, on='partner_id', how='left')
    return pd.DataFrame({'name': out.name, 'deliveries': out.deliveries.fillna(0),
                         'avg_amount': out.avg_amount.round(2)})
""",
        "round_ok": {"tolerance": 0.01, "reason": "pandas rounds a half to even; SQLite rounds it up."},
    },
    "H1": {
        "postgres": """WITH RECURSIVE paths(emp_id, path, depth) AS (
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
ORDER BY emp_id;""",
        "pandas": """def solve(employees):
    cur = employees[employees.manager_id.isna()].assign(path=lambda d: d.name)[['emp_id', 'path']]
    paths = []
    for depth in range(20):
        if cur.empty:
            break
        paths.append(cur)
        nxt = employees.merge(cur.rename(columns={'emp_id': 'manager_id'}), on='manager_id')
        cur = nxt.assign(path=nxt.path + ' > ' + nxt.name)[['emp_id', 'path']]
    return pd.concat(paths).sort_values('emp_id')
""",
    },
    "H2": {
        "postgres": """WITH RECURSIVE below(boss_id, emp_id, depth) AS (
  SELECT manager_id, emp_id, 1
  FROM employees
  WHERE manager_id IS NOT NULL
  UNION ALL
  SELECT b.boss_id, e.emp_id, b.depth + 1
  FROM employees e
  JOIN below b ON e.manager_id = b.emp_id
  WHERE b.depth < 20
)
SELECT m.emp_id, m.name, COUNT(*) AS total_reports
FROM below b
JOIN employees m ON m.emp_id = b.boss_id
GROUP BY m.emp_id, m.name
ORDER BY total_reports DESC, m.emp_id;""",
        "pandas": """def solve(employees):
    cur = employees.dropna(subset=['manager_id'])
    cur = pd.DataFrame({'boss_id': cur.manager_id, 'emp_id': cur.emp_id})
    pairs = []
    for depth in range(20):
        if cur.empty:
            break
        pairs.append(cur)
        nxt = employees.merge(cur.rename(columns={'emp_id': 'manager_id'}), on='manager_id')
        cur = nxt[['boss_id', 'emp_id']]
    counts = pd.concat(pairs).groupby('boss_id').size().reset_index(name='total_reports')
    out = counts.merge(employees, left_on='boss_id', right_on='emp_id')
    out = out.sort_values(['total_reports', 'emp_id'], ascending=[False, True])
    return out[['emp_id', 'name', 'total_reports']]
""",
    },
    "H3": {
        "postgres": """WITH RECURSIVE daily AS (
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
  SELECT r.d + 1,
         r.total + COALESCE((SELECT revenue FROM daily WHERE sale_date = r.d + 1), 0)
  FROM running r
  WHERE r.d < (SELECT MAX(sale_date) FROM daily)
)
SELECT d AS sale_date, total AS running_revenue
FROM running
ORDER BY d;""",
        "pandas": """def solve(sales, products):
    lines = sales.merge(products, on='product_id')
    lines['revenue'] = lines.qty * lines.price
    daily = lines.groupby('sale_date')['revenue'].sum()
    days = pd.date_range(daily.index.min(), daily.index.max()).strftime('%Y-%m-%d')
    running = daily.reindex(days, fill_value=0).cumsum()
    return running.rename_axis('sale_date').reset_index(name='running_revenue')
""",
        "pg_checks": {
            2: "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) SELECT 99001, 999, 1, MIN(sale_date) - 1, 'cash' FROM sales;",
        },
    },
    "H4": {
        "postgres": """WITH RECURSIVE team(head_id, emp_id, salary, depth) AS (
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
ORDER BY team_salary DESC, h.name;""",
        "pandas": """def solve(employees):
    tops = employees[employees.manager_id.isna()].emp_id
    heads = employees[employees.manager_id.isin(tops)]
    cur = pd.DataFrame({'head_id': heads.emp_id, 'emp_id': heads.emp_id, 'salary': heads.salary})
    members = []
    for depth in range(20):
        if cur.empty:
            break
        members.append(cur)
        nxt = employees.merge(cur[['head_id', 'emp_id']].rename(columns={'emp_id': 'manager_id'}), on='manager_id')
        cur = nxt[['head_id', 'emp_id', 'salary']]
    team = pd.concat(members).groupby('head_id')['salary'].agg(team_size='size', team_salary='sum').reset_index()
    out = team.merge(employees[['emp_id', 'name']], left_on='head_id', right_on='emp_id')
    out = out.sort_values(['team_salary', 'name'], ascending=[False, True])
    return out[['name', 'team_size', 'team_salary']]
""",
    },
    "H5": {
        "postgres": """WITH RECURSIVE days(d) AS (
  SELECT DATE '2025-05-01'
  UNION ALL
  SELECT d + 1 FROM days
  WHERE d < DATE '2025-05-31'
)
SELECT days.d AS day, COUNT(a.admission_id) AS in_hospital
FROM days
LEFT JOIN admissions a
  ON a.admit_date <= days.d
 AND (a.discharge_date IS NULL OR a.discharge_date > days.d)
GROUP BY days.d
ORDER BY days.d;""",
        "pandas": """def solve(admissions):
    days = pd.DataFrame({'day': pd.date_range('2025-05-01', '2025-05-31').strftime('%Y-%m-%d')})
    pairs = days.merge(admissions, how='cross')
    stays = pairs[(pairs.admit_date <= pairs.day)
                  & (pairs.discharge_date.isna() | (pairs.discharge_date > pairs.day))]
    counts = stays.groupby('day').size()
    return counts.reindex(days.day, fill_value=0).reset_index(name='in_hospital')
""",
    },
    "H6": {
        "postgres": """WITH RECURSIVE months(m) AS (
  SELECT date_trunc('month', MIN(order_time)) FROM orders
  UNION ALL
  SELECT m + INTERVAL '1 month' FROM months
  WHERE m < (SELECT date_trunc('month', MAX(order_time)) FROM orders)
),
delivered_months AS (
  SELECT DISTINCT to_char(order_time, 'YYYY-MM') AS ym
  FROM orders
  WHERE status = 'delivered'
)
SELECT to_char(m, 'YYYY-MM') AS month
FROM months
WHERE to_char(m, 'YYYY-MM') NOT IN (SELECT ym FROM delivered_months)
ORDER BY month;""",
        "pandas": """def solve(orders):
    times = pd.to_datetime(orders.order_time)
    months = pd.Series(pd.period_range(times.min(), times.max(), freq='M').astype(str))
    delivered = orders[orders.status == 'delivered'].order_time.str[:7]
    return months[~months.isin(delivered)].to_frame('month')
""",
    },
    "H7": {
        "postgres": """WITH RECURSIVE schedule(loan_id, start_date, tenure, n) AS (
  SELECT loan_id, start_date, tenure_months, 1
  FROM loans
  WHERE tenure_months <= 12
  UNION ALL
  SELECT loan_id, start_date, tenure, n + 1
  FROM schedule
  WHERE n < tenure
)
SELECT s.loan_id, s.n AS installment_no,
       d.due_date, e.paid_date
FROM schedule s
-- like SQLite, a day past the month's end rolls over (31 Jan + 1 month = 2 Mar)
CROSS JOIN LATERAL (
  SELECT (date_trunc('month', s.start_date) + s.n * INTERVAL '1 month')::date
         + (EXTRACT(DAY FROM s.start_date)::int - 1) AS due_date
) d
LEFT JOIN emi_payments e
  ON e.loan_id = s.loan_id AND e.due_date = d.due_date
ORDER BY s.loan_id, s.n;""",
        "pandas_note": "A due date past the end of a month rolls over into the next month (31 Jan + 1 month = 2 Mar), as in the SQLite answer.",
        "pandas": """def solve(loans, emi_payments):
    short = loans[loans.tenure_months <= 12]
    start = pd.to_datetime(short.start_date)
    first = start.dt.to_period('M').dt.to_timestamp()
    parts = []
    for n in range(1, 13):
        has = short.tenure_months >= n
        # like SQLite, a day past the month's end rolls over (31 Jan + 1 month = 2 Mar)
        due = first[has] + pd.DateOffset(months=n) + pd.to_timedelta(start[has].dt.day - 1, unit='D')
        parts.append(pd.DataFrame({'loan_id': short.loan_id[has], 'installment_no': n,
                                   'due_date': due.dt.strftime('%Y-%m-%d')}))
    schedule = pd.concat(parts)
    out = schedule.merge(emi_payments[['loan_id', 'due_date', 'paid_date']], on=['loan_id', 'due_date'], how='left')
    out = out.sort_values(['loan_id', 'installment_no'])
    return out[['loan_id', 'installment_no', 'due_date', 'paid_date']]
""",
    },
    "H8": {
        "postgres": """WITH RECURSIVE active AS (
  SELECT DISTINCT learner_id, done_on AS d
  FROM lessons_done
),
streak(learner_id, d, len) AS (
  SELECT a.learner_id, a.d, 1
  FROM active a
  WHERE NOT EXISTS (
    SELECT 1 FROM active b
    WHERE b.learner_id = a.learner_id AND b.d = a.d - 1
  )
  UNION ALL
  SELECT s.learner_id, a.d, s.len + 1
  FROM streak s
  JOIN active a ON a.learner_id = s.learner_id AND a.d = s.d + 1
  WHERE s.len < 1000
)
SELECT learner_id, MAX(len) AS longest_streak
FROM streak
GROUP BY learner_id;""",
        "pandas": """def solve(lessons_done):
    active = lessons_done.assign(d=pd.to_datetime(lessons_done.done_on)).sort_values(['learner_id', 'd'])
    gap = active.groupby('learner_id')['d'].diff().dt.days
    active['run'] = (gap > 1).cumsum()
    runs = active.groupby(['learner_id', 'run'])['d'].nunique()
    return runs.groupby('learner_id').max().reset_index(name='longest_streak')
""",
    },
    "H9": {
        "postgres": """WITH appearances AS (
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
ORDER BY win_pct DESC, t.name;""",
        "pandas": """def solve(matches, teams):
    appearances = pd.concat([
        matches[['team1', 'winner']].rename(columns={'team1': 'team_id'}),
        matches[['team2', 'winner']].rename(columns={'team2': 'team_id'}),
    ])
    appearances['won'] = (appearances.winner == appearances.team_id).astype(int)
    record = appearances.groupby('team_id')['won'].agg(played='size', won='sum').reset_index()
    out = record.merge(teams, on='team_id')
    out['win_pct'] = (100.0 * out.won / out.played).round(2)
    out = out.sort_values(['win_pct', 'name'], ascending=[False, True])
    return out[['name', 'played', 'won', 'win_pct']]
""",
    },
    "H10": {
        "postgres": """WITH best AS (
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
WHERE sb.best_ctc > ca.avg_best;""",
        "pandas": """def solve(offers, students):
    best = offers.groupby('roll_no')['ctc_lpa'].max().reset_index(name='best_ctc')
    sb = students.merge(best, on='roll_no')
    sb['avg_best'] = sb.groupby('college_id')['best_ctc'].transform('mean')
    above = sb[sb.best_ctc > sb.avg_best]
    return above.assign(college_avg=above.avg_best.round(2))[['name', 'best_ctc', 'college_avg']]
""",
    },
}
