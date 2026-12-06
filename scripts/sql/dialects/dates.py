"""PostgreSQL and Pandas model answers for the dates topic (Dates & reports)."""

ANSWERS = {
    "E1": {
        "postgres": """SELECT order_id, order_time::date AS order_day
FROM orders
WHERE status = 'delivered';""",
        "pandas": """def solve(orders):
    d = orders[orders['status'] == 'delivered']
    return pd.DataFrame({'order_id': d['order_id'],
                         'order_day': pd.to_datetime(d['order_time']).dt.strftime('%Y-%m-%d')})
""",
    },
    "E2": {
        "postgres": """SELECT txn_id, amount, to_char(txn_time, 'YYYY-MM') AS txn_month
FROM transactions
WHERE amount >= 10000;""",
        "pandas": """def solve(transactions):
    t = transactions[transactions['amount'] >= 10000]
    return pd.DataFrame({'txn_id': t['txn_id'], 'amount': t['amount'],
                         'txn_month': pd.to_datetime(t['txn_time']).dt.strftime('%Y-%m')})
""",
    },
    "E3": {
        "postgres": """SELECT appt_id, appt_date, EXTRACT(DOW FROM appt_date) AS weekday
FROM appointments
WHERE status = 'completed';""",
        "pandas": """def solve(appointments):
    a = appointments[appointments['status'] == 'completed']
    return pd.DataFrame({'appt_id': a['appt_id'], 'appt_date': a['appt_date'],
                         'weekday': pd.to_datetime(a['appt_date']).dt.strftime('%w')})
""",
    },
    "E4": {
        "postgres": """SELECT admission_id, ward, discharge_date - admit_date AS stay_days
FROM admissions
WHERE discharge_date IS NOT NULL;""",
        "pandas": """def solve(admissions):
    a = admissions[admissions['discharge_date'].notna()]
    days = (pd.to_datetime(a['discharge_date']) - pd.to_datetime(a['admit_date'])).dt.days
    return pd.DataFrame({'admission_id': a['admission_id'], 'ward': a['ward'], 'stay_days': days})
""",
    },
    "E5": {
        "postgres": """SELECT sale_date, COUNT(DISTINCT bill_no) AS bills
FROM sales
GROUP BY sale_date
ORDER BY sale_date;""",
        "pandas": """def solve(sales):
    out = sales.groupby('sale_date')['bill_no'].nunique().reset_index(name='bills')
    return out.sort_values('sale_date')
""",
    },
    "E6": {
        "postgres": """SELECT pnr, passenger
FROM bookings
WHERE travel_date >= DATE '2024-10-01' AND travel_date < DATE '2024-11-01';""",
        "pandas": """def solve(bookings):
    month = pd.to_datetime(bookings['travel_date']).dt.strftime('%Y-%m')
    return bookings.loc[month == '2024-10', ['pnr', 'passenger']]
""",
    },
    "E7": {
        "postgres": """SELECT to_char(join_date, 'YYYY') AS join_year, COUNT(*) AS joined
FROM employees
GROUP BY join_year
ORDER BY join_year NULLS FIRST;""",
        "pandas": """def solve(employees):
    year = pd.to_datetime(employees['join_date']).dt.strftime('%Y')
    out = employees.groupby(year, dropna=False).size().reset_index(name='joined')
    out.columns = ['join_year', 'joined']
    return out.sort_values('join_year', na_position='first')
""",
    },
    "E8": {
        "postgres": """SELECT to_char(signup_date, 'YYYY-MM') AS signup_month, COUNT(*) AS learners
FROM learners
GROUP BY signup_month
ORDER BY signup_month NULLS FIRST;""",
        "pandas": """def solve(learners):
    month = pd.to_datetime(learners['signup_date']).dt.strftime('%Y-%m')
    out = learners.groupby(month, dropna=False).size().reset_index(name='learners')
    out.columns = ['signup_month', 'learners']
    return out.sort_values('signup_month', na_position='first')
""",
    },
    "E9": {
        "postgres": """SELECT order_id, order_date, order_date + 7 AS deliver_by
FROM orders
WHERE payment_mode = 'COD';""",
        "pandas": """def solve(orders):
    o = orders[orders['payment_mode'] == 'COD']
    return pd.DataFrame({'order_id': o['order_id'], 'order_date': o['order_date'],
                         'deliver_by': pd.to_datetime(o['order_date']) + pd.Timedelta(days=7)})
""",
    },
    "E10": {
        "postgres": """SELECT account_no, opened_on, DATE '2025-06-30' - opened_on AS age_days
FROM accounts
WHERE type = 'savings';""",
        "pandas": """def solve(accounts):
    a = accounts[accounts['type'] == 'savings']
    age = (pd.Timestamp('2025-06-30') - pd.to_datetime(a['opened_on'])).dt.days
    return pd.DataFrame({'account_no': a['account_no'], 'opened_on': a['opened_on'], 'age_days': age})
""",
    },
    "E11": {
        "postgres": """SELECT user_id, name, signup_date, date_trunc('month', signup_date)::date AS month_start
FROM users;""",
        "pandas": """def solve(users):
    start = pd.to_datetime(users['signup_date']).dt.to_period('M').dt.to_timestamp()
    return users[['user_id', 'name', 'signup_date']].assign(month_start=start)
""",
    },
    "E12": {
        "postgres": """SELECT roll_no, company_id, offer_date
FROM offers
WHERE EXTRACT(MONTH FROM offer_date) = 12;""",
        "pandas": """def solve(offers):
    dec = pd.to_datetime(offers['offer_date']).dt.month == 12
    return offers.loc[dec, ['roll_no', 'company_id', 'offer_date']]
""",
    },
    "E13": {
        "postgres": """SELECT match_id, match_date, venue
FROM matches
WHERE EXTRACT(YEAR FROM match_date) = 2025;""",
        "pandas": """def solve(matches):
    y2025 = pd.to_datetime(matches['match_date']).dt.year == 2025
    return matches.loc[y2025, ['match_id', 'match_date', 'venue']]
""",
    },
    "E14": {
        "postgres": """SELECT order_id, order_time,
       (date_trunc('month', order_time) + INTERVAL '1 month - 1 day')::date AS month_end
FROM orders
WHERE status = 'cancelled';""",
        "pandas": """def solve(orders):
    o = orders[orders['status'] == 'cancelled']
    end = pd.to_datetime(o['order_time']).dt.normalize() + pd.offsets.MonthEnd(0)
    return pd.DataFrame({'order_id': o['order_id'], 'order_time': o['order_time'], 'month_end': end})
""",
    },
    "E15": {
        "postgres": """SELECT MIN(txn_time)::date AS first_day,
       MAX(txn_time)::date AS last_day,
       MAX(txn_time)::date - MIN(txn_time)::date AS days_between
FROM transactions;""",
        "pandas": """def solve(transactions):
    day = pd.to_datetime(transactions['txn_time']).dt.normalize()
    first, last = day.min(), day.max()
    return pd.DataFrame({'first_day': [first], 'last_day': [last], 'days_between': [(last - first).days]})
""",
    },
    "E16": {
        "postgres": """SELECT EXTRACT(DOW FROM travel_date) AS weekday, COUNT(*) AS bookings
FROM bookings
GROUP BY weekday
ORDER BY weekday;""",
        "pandas": """def solve(bookings):
    weekday = pd.to_datetime(bookings['travel_date']).dt.strftime('%w').rename('weekday')
    out = bookings.groupby(weekday).size().reset_index(name='bookings')
    return out.sort_values('weekday')
""",
    },
    "E17": {
        "postgres": """SELECT SUM(qty) AS units
FROM sales
WHERE sale_date BETWEEN DATE '2025-03-01' AND DATE '2025-03-03';""",
        "pandas": """def solve(sales):
    s = sales[sales['sale_date'].between('2025-03-01', '2025-03-03')]
    return pd.DataFrame({'units': [s['qty'].sum(min_count=1)]})
""",
    },
    "E18": {
        "postgres": """-- like SQLite, 29 Feb rolls over to 1 Mar in a year without one
SELECT name, join_date,
       (date_trunc('month', join_date) + INTERVAL '1 year')::date
         + (EXTRACT(DAY FROM join_date)::int - 1) AS first_anniversary
FROM employees
WHERE dept_id = 1;""",
        "pandas": """def solve(employees):
    e = employees[employees['dept_id'] == 1]
    d = pd.to_datetime(e['join_date'])
    # like SQLite, 29 Feb rolls over to 1 Mar in a year without one
    nxt = d.dt.to_period('M').dt.to_timestamp() + pd.DateOffset(years=1) + pd.to_timedelta(d.dt.day - 1, unit='D')
    return pd.DataFrame({'name': e['name'], 'join_date': e['join_date'], 'first_anniversary': nxt})
""",
    },
    "E19": {
        "postgres": """SELECT learner_id, MIN(done_on) AS first_lesson, MAX(done_on) AS last_lesson
FROM lessons_done
GROUP BY learner_id;""",
        "pandas": """def solve(lessons_done):
    return (lessons_done.groupby('learner_id')['done_on']
            .agg(first_lesson='min', last_lesson='max').reset_index())
""",
    },
    "E20": {
        "postgres": """SELECT to_char(bill_date, 'YYYY-MM') AS month, SUM(amount) AS total
FROM pharmacy_bills
GROUP BY month
ORDER BY month;""",
        "pandas": """def solve(pharmacy_bills):
    month = pd.to_datetime(pharmacy_bills['bill_date']).dt.strftime('%Y-%m').rename('month')
    out = pharmacy_bills.groupby(month)['amount'].sum().reset_index(name='total')
    return out.sort_values('month')
""",
    },
    "M1": {
        "postgres": """SELECT customer_id, product_id, added_on
FROM carts
WHERE added_on >= DATE '2025-03-01' AND added_on < DATE '2025-04-01';""",
        "pandas": """def solve(carts):
    day = pd.to_datetime(carts['added_on']).dt.normalize()
    mask = (day >= '2025-03-01') & (day <= '2025-03-31')
    return carts.loc[mask, ['customer_id', 'product_id', 'added_on']]
""",
    },
    "M2": {
        "postgres": """SELECT status, COUNT(*) AS orders, SUM(amount) AS amount
FROM orders
WHERE order_time::date BETWEEN DATE '2025-01-21' AND DATE '2025-01-27'
GROUP BY status
ORDER BY status;""",
        "pandas": """def solve(orders):
    day = pd.to_datetime(orders['order_time']).dt.normalize()
    o = orders[(day >= '2025-01-21') & (day <= '2025-01-27')]
    out = o.groupby('status').agg(orders=('order_id', 'size'), amount=('amount', 'sum')).reset_index()
    return out.sort_values('status')
""",
    },
    "M3": {
        "postgres": """SELECT to_char(txn_time, 'YYYY-MM') AS month, COUNT(*) AS txns, SUM(amount) AS total
FROM transactions
WHERE status = 'success'
GROUP BY month
ORDER BY month;""",
        "pandas": """def solve(transactions):
    t = transactions[transactions['status'] == 'success']
    t = t.assign(month=pd.to_datetime(t['txn_time']).dt.strftime('%Y-%m'))
    out = t.groupby('month').agg(txns=('txn_id', 'size'), total=('amount', 'sum')).reset_index()
    return out.sort_values('month')
""",
    },
    "M4": {
        "postgres": """SELECT date_trunc('week', s.sale_date)::date AS week_start,
       SUM(s.qty * p.price) AS revenue
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY week_start
ORDER BY week_start;""",
        "pandas": """def solve(sales, products):
    s = sales.merge(products, on='product_id')
    day = pd.to_datetime(s['sale_date'])
    s['week_start'] = day - pd.to_timedelta(day.dt.dayofweek, unit='D')
    s['revenue'] = s['qty'] * s['price']
    return s.groupby('week_start')['revenue'].sum().reset_index().sort_values('week_start')
""",
    },
    "M5": {
        "postgres": """SELECT ward, COUNT(*) AS stays,
       ROUND(AVG(discharge_date - admit_date), 2) AS avg_days
FROM admissions
WHERE discharge_date IS NOT NULL
GROUP BY ward
ORDER BY ward;""",
        "pandas": """def solve(admissions):
    a = admissions[admissions['discharge_date'].notna()].copy()
    a['days'] = (pd.to_datetime(a['discharge_date']) - pd.to_datetime(a['admit_date'])).dt.days
    out = a.groupby('ward').agg(stays=('days', 'size'), avg_days=('days', 'mean')).reset_index()
    out['avg_days'] = out['avg_days'].round(2)
    return out.sort_values('ward')
""",
    },
    "M6": {
        "postgres": """SELECT loan_id, due_date, amount, DATE '2024-09-30' - due_date AS days_overdue
FROM emi_payments
WHERE paid_date IS NULL AND due_date <= DATE '2024-09-30'
ORDER BY due_date, loan_id;""",
        "pandas": """def solve(emi_payments):
    e = emi_payments[emi_payments['paid_date'].isna() & (emi_payments['due_date'] <= '2024-09-30')]
    e = e.assign(days_overdue=(pd.Timestamp('2024-09-30') - pd.to_datetime(e['due_date'])).dt.days)
    return e.sort_values(['due_date', 'loan_id'])[['loan_id', 'due_date', 'amount', 'days_overdue']]
""",
    },
    "M7": {
        "postgres": """SELECT l.name, MIN(d.done_on) AS first_day, MAX(d.done_on) AS last_day,
       MAX(d.done_on) - MIN(d.done_on) AS span_days
FROM learners l
JOIN lessons_done d ON d.learner_id = l.learner_id
GROUP BY l.learner_id, l.name;""",
        "pandas": """def solve(learners, lessons_done):
    m = learners.merge(lessons_done, on='learner_id')
    out = m.groupby(['learner_id', 'name'])['done_on'].agg(first_day='min', last_day='max').reset_index()
    out['span_days'] = (pd.to_datetime(out['last_day']) - pd.to_datetime(out['first_day'])).dt.days
    return out[['name', 'first_day', 'last_day', 'span_days']]
""",
    },
    "M8": {
        "postgres": """SELECT to_char(watched_on, 'YYYY-MM') AS month, COUNT(DISTINCT user_id) AS active_users
FROM watch_history
GROUP BY month
ORDER BY month;""",
        "pandas": """def solve(watch_history):
    month = pd.to_datetime(watch_history['watched_on']).dt.strftime('%Y-%m').rename('month')
    out = watch_history.groupby(month)['user_id'].nunique().reset_index(name='active_users')
    return out.sort_values('month')
""",
    },
    "M9": {
        "postgres": """SELECT to_char(travel_date, 'YYYY-MM') AS month,
       COUNT(*) FILTER (WHERE status = 'CNF') AS confirmed,
       COUNT(*) FILTER (WHERE status IS DISTINCT FROM 'CNF') AS not_confirmed
FROM bookings
GROUP BY month
ORDER BY month;""",
        "pandas": """def solve(bookings):
    b = bookings.assign(month=pd.to_datetime(bookings['travel_date']).dt.strftime('%Y-%m'),
                        cnf=bookings['status'] == 'CNF')
    out = b.groupby('month').agg(confirmed=('cnf', 'sum'), total=('cnf', 'size')).reset_index()
    out['not_confirmed'] = out['total'] - out['confirmed']
    return out.sort_values('month')[['month', 'confirmed', 'not_confirmed']]
""",
    },
    "M10": {
        "postgres": """SELECT to_char(join_date - INTERVAL '3 months', 'YYYY') AS fy_start, COUNT(*) AS joined
FROM employees
GROUP BY fy_start
ORDER BY fy_start NULLS FIRST;""",
        "pandas": """def solve(employees):
    fy = (pd.to_datetime(employees['join_date']) - pd.DateOffset(months=3)).dt.strftime('%Y')
    out = employees.groupby(fy, dropna=False).size().reset_index(name='joined')
    out.columns = ['fy_start', 'joined']
    return out.sort_values('fy_start', na_position='first')
""",
    },
    "M11": {
        "postgres": """SELECT roll_no, COUNT(*) AS offers, MIN(offer_date) AS first_offer,
       MAX(offer_date) - MIN(offer_date) AS days_between
FROM offers
GROUP BY roll_no
HAVING COUNT(*) >= 2;""",
        "pandas": """def solve(offers):
    out = offers.groupby('roll_no')['offer_date'].agg(offers='size', first_offer='min', last='max').reset_index()
    out = out[out['offers'] >= 2]
    out['days_between'] = (pd.to_datetime(out['last']) - pd.to_datetime(out['first_offer'])).dt.days
    return out[['roll_no', 'offers', 'first_offer', 'days_between']]
""",
    },
    "M12": {
        "postgres": """SELECT to_char(m.match_date, 'YYYY-MM') AS month, SUM(b.runs) AS runs
FROM batting b
JOIN matches m ON m.match_id = b.match_id
GROUP BY month
ORDER BY month;""",
        "pandas": """def solve(batting, matches):
    m = batting.merge(matches, on='match_id')
    m['month'] = pd.to_datetime(m['match_date']).dt.strftime('%Y-%m')
    return m.groupby('month')['runs'].sum().reset_index().sort_values('month')
""",
    },
    "M13": {
        "postgres": """SELECT r.order_id, r.product_id, o.order_date, r.return_date,
       r.return_date - o.order_date AS days_after
FROM returns r
JOIN orders o ON o.order_id = r.order_id
WHERE r.return_date - o.order_date <= 7;""",
        "pandas": """def solve(returns, orders):
    m = returns.merge(orders, on='order_id')
    m['days_after'] = (pd.to_datetime(m['return_date']) - pd.to_datetime(m['order_date'])).dt.days
    m = m[m['days_after'] <= 7]
    return m[['order_id', 'product_id', 'order_date', 'return_date', 'days_after']]
""",
    },
    "M14": {
        "postgres": """SELECT c.name, MAX(o.order_time)::date AS last_order
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
HAVING MAX(o.order_time)::date < DATE '2025-06-30' - 90;""",
        "pandas": """def solve(customers, orders):
    o = orders.assign(day=pd.to_datetime(orders['order_time']).dt.normalize())
    last = o.groupby('customer_id')['day'].max().reset_index(name='last_order')
    last = last[last['last_order'] < pd.Timestamp('2025-06-30') - pd.Timedelta(days=90)]
    return customers.merge(last, on='customer_id')[['name', 'last_order']]
""",
    },
    "M15": {
        "postgres": """SELECT user_id, plan, start_date, end_date
FROM subscriptions
WHERE start_date <= DATE '2025-01-01'
  AND (end_date IS NULL OR end_date >= DATE '2025-01-01');""",
        "pandas": """def solve(subscriptions):
    s = subscriptions
    live = (s['start_date'] <= '2025-01-01') & (s['end_date'].isna() | (s['end_date'] >= '2025-01-01'))
    return s.loc[live, ['user_id', 'plan', 'start_date', 'end_date']]
""",
    },
    "M16": {
        "postgres": """SELECT loan_id, start_date, tenure_months,
       (start_date + make_interval(months => tenure_months))::date AS last_emi
FROM loans
WHERE status = 'active'
ORDER BY last_emi, loan_id;""",
        "pandas": """def solve(loans):
    l = loans[loans['status'] == 'active'].copy()
    l['last_emi'] = [pd.Timestamp(d) + pd.DateOffset(months=int(n))
                     for d, n in zip(l['start_date'], l['tenure_months'])]
    l = l.sort_values(['last_emi', 'loan_id'])
    return l[['loan_id', 'start_date', 'tenure_months', 'last_emi']]
""",
    },
    "M17": {
        "postgres": """SELECT EXTRACT(DOW FROM appt_date) AS dow, to_char(appt_date, 'Dy') AS day_name,
       COUNT(*) AS appointments
FROM appointments
GROUP BY dow, day_name
ORDER BY dow;""",
        "pandas": """def solve(appointments):
    day = pd.to_datetime(appointments['appt_date'])
    a = appointments.assign(dow=day.dt.strftime('%w'), day_name=day.dt.strftime('%a'))
    out = a.groupby(['dow', 'day_name']).size().reset_index(name='appointments')
    return out.sort_values('dow')
""",
    },
    "M18": {
        "postgres": """SELECT u.name, MIN(t.txn_time)::date AS first_sent, MAX(t.txn_time)::date AS last_sent,
       COUNT(*) AS sent
FROM users u
JOIN transactions t ON t.sender_id = u.user_id AND t.status = 'success'
GROUP BY u.user_id, u.name;""",
        "pandas": """def solve(users, transactions):
    t = transactions[transactions['status'] == 'success']
    t = t.assign(day=pd.to_datetime(t['txn_time']).dt.normalize())
    m = users.merge(t, left_on='user_id', right_on='sender_id')
    out = m.groupby(['user_id', 'name'])['day'].agg(first_sent='min', last_sent='max', sent='size')
    return out.reset_index()[['name', 'first_sent', 'last_sent', 'sent']]
""",
    },
    "M19": {
        "postgres": """SELECT CASE WHEN EXTRACT(DOW FROM s.sale_date) IN (0, 6) THEN 'weekend' ELSE 'weekday' END AS day_type,
       COUNT(DISTINCT s.bill_no) AS bills,
       SUM(s.qty * p.price) AS revenue
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY day_type
ORDER BY day_type;""",
        "pandas": """import numpy as np

def solve(sales, products):
    s = sales.merge(products, on='product_id')
    weekend = pd.to_datetime(s['sale_date']).dt.dayofweek.isin([5, 6])
    s = s.assign(day_type=np.where(weekend, 'weekend', 'weekday'), revenue=s['qty'] * s['price'])
    out = s.groupby('day_type').agg(bills=('bill_no', 'nunique'), revenue=('revenue', 'sum')).reset_index()
    return out.sort_values('day_type')
""",
    },
    "M20": {
        "postgres": """SELECT l.name, COUNT(*) AS lessons
FROM learners l
JOIN lessons_done d
  ON d.learner_id = l.learner_id
 AND date_trunc('month', d.done_on) = date_trunc('month', l.signup_date)
GROUP BY l.learner_id, l.name;""",
        "pandas": """def solve(learners, lessons_done):
    m = learners.merge(lessons_done, on='learner_id')
    same = m['done_on'].str[:7] == m['signup_date'].str[:7]
    return m[same].groupby(['learner_id', 'name']).size().reset_index(name='lessons')[['name', 'lessons']]
""",
    },
    "H1": {
        "postgres": """WITH m AS (
  SELECT date_trunc('month', txn_time) AS month, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY 1
)
SELECT to_char(cur.month, 'YYYY-MM') AS month, cur.total,
       prev.total AS prev_total, cur.total - prev.total AS change
FROM m cur
LEFT JOIN m prev ON prev.month = cur.month - INTERVAL '1 month'
ORDER BY cur.month;""",
        "pandas": """def solve(transactions):
    t = transactions[transactions['status'] == 'success']
    month = pd.to_datetime(t['txn_time']).dt.to_period('M').rename('month')
    m = t.groupby(month)['amount'].sum().reset_index(name='total')
    prev = m.assign(month=m['month'] + 1).rename(columns={'total': 'prev_total'})
    out = m.merge(prev, on='month', how='left').sort_values('month')
    out['change'] = out['total'] - out['prev_total']
    out['month'] = out['month'].dt.strftime('%Y-%m')
    return out
""",
    },
    "H2": {
        "postgres": """SELECT to_char(l.signup_date, 'YYYY-MM') AS signup_month,
       COUNT(DISTINCT l.learner_id) AS signed_up,
       COUNT(DISTINCT d.learner_id) AS retained
FROM learners l
LEFT JOIN lessons_done d
  ON d.learner_id = l.learner_id
 AND date_trunc('month', d.done_on) = date_trunc('month', l.signup_date) + INTERVAL '1 month'
GROUP BY signup_month
ORDER BY signup_month;""",
        "pandas": """def solve(learners, lessons_done):
    l = learners.assign(month=pd.to_datetime(learners['signup_date']).dt.to_period('M'))
    d = lessons_done.assign(month=pd.to_datetime(lessons_done['done_on']).dt.to_period('M') - 1)
    d = d[['learner_id', 'month']].drop_duplicates().assign(kept=1)
    m = l.merge(d, on=['learner_id', 'month'], how='left')
    out = m.groupby(m['month'].dt.strftime('%Y-%m')).agg(signed_up=('learner_id', 'nunique'),
                                                         retained=('kept', 'sum')).reset_index()
    return out.sort_values('month')
""",
    },
    "H3": {
        "postgres": """SELECT to_char(o.order_date - INTERVAL '3 months', 'YYYY') || '-'
         || to_char(o.order_date + INTERVAL '9 months', 'YY') AS fy,
       COUNT(DISTINCT o.order_id) AS orders,
       SUM(oi.qty * oi.price) AS revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY fy
ORDER BY fy;""",
        "pandas": """def solve(orders, order_items):
    m = orders.merge(order_items, on='order_id')
    start = (pd.to_datetime(m['order_date']) - pd.DateOffset(months=3)).dt.year
    m['fy'] = start.astype(str) + '-' + (start + 1).astype(str).str[-2:]
    m['revenue'] = m['qty'] * m['price']
    out = m.groupby('fy').agg(orders=('order_id', 'nunique'), revenue=('revenue', 'sum')).reset_index()
    return out.sort_values('fy')
""",
    },
    "H4": {
        "postgres": """WITH d AS (
  SELECT customer_id, order_time::date AS day,
         LAG(order_time::date) OVER (PARTITION BY customer_id ORDER BY order_time) AS prev_day
  FROM orders
)
SELECT c.name, MAX(d.day - d.prev_day) AS longest_gap
FROM d
JOIN customers c ON c.customer_id = d.customer_id
WHERE d.prev_day IS NOT NULL
GROUP BY c.customer_id, c.name
ORDER BY longest_gap DESC, c.customer_id;""",
        "pandas": """def solve(orders, customers):
    o = orders.sort_values('order_time', kind='stable').copy()
    o['day'] = pd.to_datetime(o['order_time']).dt.normalize()
    o['gap'] = o.groupby('customer_id')['day'].diff().dt.days
    gaps = o.dropna(subset=['gap']).groupby('customer_id')['gap'].max().reset_index(name='longest_gap')
    out = customers.merge(gaps, on='customer_id')
    out = out.sort_values(['longest_gap', 'customer_id'], ascending=[False, True])
    return out[['name', 'longest_gap']]
""",
    },
    "H5": {
        "postgres": """SELECT loan_id,
       COUNT(*) FILTER (WHERE paid_date <= due_date) AS on_time,
       COUNT(*) FILTER (WHERE paid_date > due_date) AS late,
       COUNT(*) FILTER (WHERE paid_date IS NULL AND due_date <= DATE '2024-12-31') AS overdue,
       COALESCE(SUM(paid_date - due_date) FILTER (WHERE paid_date > due_date), 0) AS days_late
FROM emi_payments
GROUP BY loan_id
ORDER BY loan_id;""",
        "pandas": """def solve(emi_payments):
    e = emi_payments.copy()
    days = (pd.to_datetime(e['paid_date']) - pd.to_datetime(e['due_date'])).dt.days
    e['on_time'] = days <= 0
    e['late'] = days > 0
    e['overdue'] = e['paid_date'].isna() & (e['due_date'] <= '2024-12-31')
    e['days_late'] = days.where(e['late'], 0)
    out = e.groupby('loan_id')[['on_time', 'late', 'overdue', 'days_late']].sum().reset_index()
    return out.sort_values('loan_id')
""",
    },
    "H6": {
        "postgres": """SELECT to_char(m.month, 'YYYY-MM') AS month, COUNT(a.appt_id) AS completed
FROM generate_series(DATE '2024-07-01', DATE '2025-02-01', INTERVAL '1 month') AS m(month)
LEFT JOIN appointments a
  ON date_trunc('month', a.appt_date) = m.month AND a.status = 'completed'
GROUP BY m.month
ORDER BY m.month;""",
        "pandas": """def solve(appointments):
    months = pd.period_range('2024-07', '2025-02', freq='M').strftime('%Y-%m')
    a = appointments[appointments['status'] == 'completed']
    counts = a.groupby(a['appt_date'].str[:7]).size()
    out = counts.reindex(months, fill_value=0).rename_axis('month').reset_index(name='completed')
    return out
""",
    },
    "H7": {
        "postgres": """WITH a AS (
  SELECT DISTINCT to_char(watched_on, 'YYYY-MM') AS month, user_id FROM watch_history
),
f AS (
  SELECT user_id, to_char(MIN(watched_on), 'YYYY-MM') AS first_month
  FROM watch_history
  GROUP BY user_id
)
SELECT a.month, COUNT(*) AS active_users,
       COUNT(*) FILTER (WHERE a.month = f.first_month) AS new_users
FROM a
JOIN f ON f.user_id = a.user_id
GROUP BY a.month
ORDER BY a.month;""",
        "pandas": """def solve(watch_history):
    w = watch_history.assign(month=pd.to_datetime(watch_history['watched_on']).dt.strftime('%Y-%m'))
    w['first_month'] = w.groupby('user_id')['month'].transform('min')
    a = w.drop_duplicates(['month', 'user_id'])
    a = a.assign(new=a['month'] == a['first_month'])
    out = a.groupby('month').agg(active_users=('user_id', 'size'), new_users=('new', 'sum')).reset_index()
    return out.sort_values('month')
""",
    },
    "H8": {
        "postgres": """SELECT p.name, MIN(m.match_date) AS first_match, MAX(m.match_date) AS last_match, COUNT(*) AS innings
FROM batting b
JOIN matches m ON m.match_id = b.match_id
JOIN players p ON p.player_id = b.player_id
GROUP BY p.player_id, p.name
HAVING COUNT(DISTINCT EXTRACT(YEAR FROM m.match_date)) >= 2
ORDER BY first_match, p.player_id;""",
        "pandas": """def solve(batting, matches, players):
    m = batting.merge(matches, on='match_id').merge(players, on='player_id')
    m['year'] = m['match_date'].str[:4]
    out = m.groupby(['player_id', 'name']).agg(first_match=('match_date', 'min'), last_match=('match_date', 'max'),
                                              innings=('match_id', 'size'), years=('year', 'nunique')).reset_index()
    out = out[out['years'] >= 2].sort_values(['first_match', 'player_id'])
    return out[['name', 'first_match', 'last_match', 'innings']]
""",
    },
    "H9": {
        "postgres": """SELECT name, join_date,
       EXTRACT(YEAR FROM age(DATE '2025-06-30', join_date)) AS years_done
FROM employees
WHERE join_date IS NOT NULL
ORDER BY years_done DESC, emp_id;""",
        "pandas": """def solve(employees):
    e = employees[employees['join_date'].notna()].copy()
    joined = pd.to_datetime(e['join_date'])
    before = joined.dt.strftime('%m-%d') > '06-30'
    e['years_done'] = 2025 - joined.dt.year - before.astype(int)
    e = e.sort_values(['years_done', 'emp_id'], ascending=[False, True])
    return e[['name', 'join_date', 'years_done']]
""",
    },
    "H10": {
        "postgres": """SELECT u.name, COALESCE(SUM(t.amount), 0) AS received
FROM users u
LEFT JOIN transactions t
  ON t.receiver_id = u.user_id
 AND t.status = 'success'
 AND t.txn_time >= DATE '2025-01-01' AND t.txn_time < DATE '2025-04-01'
GROUP BY u.user_id, u.name
ORDER BY received DESC, u.user_id;""",
        "pandas": """def solve(users, transactions):
    t = transactions
    day = t['txn_time'].str[:10]
    t = t[(t['status'] == 'success') & (day >= '2025-01-01') & (day <= '2025-03-31')]
    got = t.groupby('receiver_id')['amount'].sum().reset_index(name='received')
    out = users.merge(got, left_on='user_id', right_on='receiver_id', how='left')
    out['received'] = out['received'].fillna(0)
    out = out.sort_values(['received', 'user_id'], ascending=[False, True])
    return out[['name', 'received']]
""",
    },
}
