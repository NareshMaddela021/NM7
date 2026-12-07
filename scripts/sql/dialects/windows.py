"""PostgreSQL and Pandas model answers for the Window functions topic (windows)."""

ANSWERS = {
    "E1": {
        "postgres": """SELECT emp_id, name, salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC NULLS LAST, emp_id) AS rn
FROM employees
ORDER BY rn;""",
        "pandas": """def solve(employees):
    df = employees.sort_values(['salary', 'emp_id'], ascending=[False, True])
    df['rn'] = range(1, len(df) + 1)
    return df[['emp_id', 'name', 'salary', 'rn']]
""",
    },
    "E2": {
        "postgres": """SELECT name, price,
       RANK() OVER (ORDER BY price DESC NULLS LAST) AS price_rank
FROM products
ORDER BY price_rank, name;""",
        "pandas": """def solve(products):
    df = products.copy()
    df['price_rank'] = df['price'].rank(method='min', ascending=False, na_option='bottom')
    return df.sort_values(['price_rank', 'name'])[['name', 'price', 'price_rank']]
""",
    },
    "E3": {
        "postgres": """SELECT match_id, player_id, runs,
       DENSE_RANK() OVER (ORDER BY runs DESC NULLS LAST) AS run_rank
FROM batting
ORDER BY run_rank, match_id, player_id;""",
        "pandas": """def solve(batting):
    df = batting.copy()
    df['run_rank'] = df['runs'].rank(method='dense', ascending=False, na_option='bottom')
    return df.sort_values(['run_rank', 'match_id', 'player_id'])[['match_id', 'player_id', 'runs', 'run_rank']]
""",
    },
    "E4": {
        "postgres": """SELECT pnr, train_no, travel_date,
       ROW_NUMBER() OVER (PARTITION BY train_no ORDER BY travel_date, pnr) AS seq
FROM bookings
ORDER BY train_no, seq;""",
        "pandas": """def solve(bookings):
    df = bookings.sort_values(['train_no', 'travel_date', 'pnr'])
    df['seq'] = df.groupby('train_no').cumcount() + 1
    return df[['pnr', 'train_no', 'travel_date', 'seq']]
""",
    },
    "E5": {
        "postgres": """SELECT order_id, order_time, amount,
       SUM(amount) OVER (ORDER BY order_time, order_id) AS running_total
FROM orders
ORDER BY order_time, order_id;""",
        "pandas": """def solve(orders):
    df = orders.sort_values(['order_time', 'order_id'])
    df['running_total'] = df['amount'].cumsum()
    return df[['order_id', 'order_time', 'amount', 'running_total']]
""",
    },
    "E6": {
        "postgres": """SELECT txn_id, txn_time, amount,
       LAG(amount) OVER (ORDER BY txn_time, txn_id) AS prev_amount
FROM transactions
ORDER BY txn_time, txn_id;""",
        "pandas": """def solve(transactions):
    df = transactions.sort_values(['txn_time', 'txn_id'])
    df['prev_amount'] = df['amount'].shift()
    return df[['txn_id', 'txn_time', 'amount', 'prev_amount']]
""",
    },
    "E7": {
        "postgres": """SELECT patient_id, name, age,
       ROUND(AVG(age) OVER (), 2) AS avg_age
FROM patients
ORDER BY patient_id;""",
        "pandas": """def solve(patients):
    df = patients.sort_values('patient_id')
    df['avg_age'] = round(df['age'].mean(), 2)
    return df[['patient_id', 'name', 'age', 'avg_age']]
""",
    },
    "E8": {
        "postgres": """SELECT roll_no, college_id, cgpa,
       ROUND(AVG(cgpa) OVER w, 2) AS college_avg
FROM students
WINDOW w AS (PARTITION BY college_id)
ORDER BY college_id, roll_no;""",
        "pandas": """def solve(students):
    df = students.sort_values(['college_id', 'roll_no'])
    df['college_avg'] = df.groupby('college_id')['cgpa'].transform('mean').round(2)
    return df[['roll_no', 'college_id', 'cgpa', 'college_avg']]
""",
        "round_ok": {"tolerance": 0.01, "reason": "One hidden average is exactly 7.215; SQLite's float gives 7.21, exact decimals 7.22."},
    },
    "E9": {
        "postgres": """SELECT user_id, title_id, stars,
       COUNT(*) OVER (PARTITION BY title_id) AS title_ratings
FROM ratings
ORDER BY title_id, user_id;""",
        "pandas": """def solve(ratings):
    df = ratings.sort_values(['title_id', 'user_id'])
    df['title_ratings'] = df.groupby('title_id')['user_id'].transform('size')
    return df[['user_id', 'title_id', 'stars', 'title_ratings']]
""",
    },
    "E10": {
        "postgres": """SELECT account_no, balance,
       NTILE(4) OVER (ORDER BY balance DESC, account_no) AS quartile
FROM accounts
ORDER BY balance DESC, account_no;""",
        "pandas": """import numpy as np

def solve(accounts):
    df = accounts.sort_values(['balance', 'account_no'], ascending=[False, True])
    # NTILE: split the sorted rows into 4 parts, the first parts one row longer when it does not divide evenly
    parts = np.array_split(np.arange(len(df)), 4)
    df['quartile'] = np.concatenate([np.full(len(p), i + 1) for i, p in enumerate(parts)])
    return df[['account_no', 'balance', 'quartile']]
""",
    },
    "E11": {
        "postgres": """SELECT category, name, price,
       RANK() OVER (PARTITION BY category ORDER BY price DESC) AS cat_rank
FROM products
ORDER BY category, cat_rank, name;""",
        "pandas": """def solve(products):
    df = products.copy()
    df['cat_rank'] = df.groupby('category')['price'].rank(method='min', ascending=False)
    return df.sort_values(['category', 'cat_rank', 'name'])[['category', 'name', 'price', 'cat_rank']]
""",
    },
    "E12": {
        "postgres": """SELECT emp_id, name, salary,
       DENSE_RANK() OVER (ORDER BY salary DESC NULLS LAST) AS salary_level
FROM employees
ORDER BY salary_level, emp_id;""",
        "pandas": """def solve(employees):
    df = employees.copy()
    df['salary_level'] = df['salary'].rank(method='dense', ascending=False, na_option='bottom')
    return df.sort_values(['salary_level', 'emp_id'])[['emp_id', 'name', 'salary', 'salary_level']]
""",
    },
    "E13": {
        "postgres": """SELECT bill_no, product_id, qty,
       ROW_NUMBER() OVER (PARTITION BY bill_no ORDER BY product_id) AS line_no
FROM sales
ORDER BY bill_no, line_no;""",
        "pandas": """def solve(sales):
    df = sales.sort_values(['bill_no', 'product_id'], kind='stable')
    df['line_no'] = df.groupby('bill_no').cumcount() + 1
    return df[['bill_no', 'product_id', 'qty', 'line_no']]
""",
    },
    "E14": {
        "postgres": """SELECT player_id, match_id, runs,
       LAG(runs) OVER (PARTITION BY player_id ORDER BY match_id) AS prev_runs
FROM batting
ORDER BY player_id, match_id;""",
        "pandas": """def solve(batting):
    df = batting.sort_values(['player_id', 'match_id'])
    df['prev_runs'] = df.groupby('player_id')['runs'].shift()
    return df[['player_id', 'match_id', 'runs', 'prev_runs']]
""",
    },
    "E15": {
        "postgres": """SELECT pnr, train_no, age,
       MAX(age) OVER (PARTITION BY train_no) AS oldest_on_train
FROM bookings
ORDER BY train_no, pnr;""",
        "pandas": """def solve(bookings):
    df = bookings.sort_values(['train_no', 'pnr'])
    df['oldest_on_train'] = df.groupby('train_no')['age'].transform('max')
    return df[['pnr', 'train_no', 'age', 'oldest_on_train']]
""",
    },
    "E16": {
        "postgres": """SELECT user_id, title_id, watched_on,
       FIRST_VALUE(watched_on) OVER (PARTITION BY user_id ORDER BY watched_on) AS first_watch
FROM watch_history
ORDER BY user_id, watched_on, title_id;""",
        "pandas": """def solve(watch_history):
    df = watch_history.sort_values(['user_id', 'watched_on', 'title_id'])
    df['first_watch'] = df.groupby('user_id')['watched_on'].transform('first')
    return df[['user_id', 'title_id', 'watched_on', 'first_watch']]
""",
    },
    "E17": {
        "postgres": """SELECT txn_id, amount,
       ROUND(100.0 * amount / SUM(amount) OVER (), 2) AS pct_of_total
FROM transactions
ORDER BY txn_id;""",
        "pandas": """def solve(transactions):
    df = transactions.sort_values('txn_id')
    df['pct_of_total'] = (100 * df['amount'] / df['amount'].sum()).round(2)
    return df[['txn_id', 'amount', 'pct_of_total']]
""",
    },
    "E18": {
        "postgres": """SELECT loan_id, due_date,
       ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY due_date) AS installment_no
FROM emi_payments
ORDER BY loan_id, installment_no;""",
        "pandas": """def solve(emi_payments):
    df = emi_payments.sort_values(['loan_id', 'due_date'])
    df['installment_no'] = df.groupby('loan_id').cumcount() + 1
    return df[['loan_id', 'due_date', 'installment_no']]
""",
    },
    "E19": {
        "postgres": """SELECT learner_id, lesson_id, done_on,
       LEAD(done_on) OVER (PARTITION BY learner_id ORDER BY done_on, lesson_id) AS next_done_on
FROM lessons_done
ORDER BY learner_id, done_on, lesson_id;""",
        "pandas": """def solve(lessons_done):
    df = lessons_done.sort_values(['learner_id', 'done_on', 'lesson_id'])
    df['next_done_on'] = df.groupby('learner_id')['done_on'].shift(-1)
    return df[['learner_id', 'lesson_id', 'done_on', 'next_done_on']]
""",
    },
    "E20": {
        "postgres": """SELECT bill_id, patient_id, bill_date,
       LAG(bill_date) OVER (PARTITION BY patient_id ORDER BY bill_date, bill_id) AS prev_bill_date
FROM pharmacy_bills
ORDER BY patient_id, bill_date, bill_id;""",
        "pandas": """def solve(pharmacy_bills):
    df = pharmacy_bills.sort_values(['patient_id', 'bill_date', 'bill_id'])
    df['prev_bill_date'] = df.groupby('patient_id')['bill_date'].shift()
    return df[['bill_id', 'patient_id', 'bill_date', 'prev_bill_date']]
""",
    },
    "M1": {
        "postgres": """WITH ranked AS (
  SELECT d.name AS department, e.name, e.salary, e.emp_id,
         ROW_NUMBER() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC NULLS LAST, e.emp_id) AS rn
  FROM employees e
  JOIN departments d ON d.dept_id = e.dept_id
)
SELECT department, name, salary
FROM ranked
WHERE rn <= 2
ORDER BY department, salary DESC NULLS LAST, emp_id;""",
        "pandas": """def solve(employees, departments):
    depts = departments.rename(columns={'name': 'department'})
    df = employees.merge(depts, on='dept_id', how='inner')
    df = df.sort_values(['salary', 'emp_id'], ascending=[False, True])
    top = df.groupby('dept_id').head(2)
    top = top.sort_values(['department', 'salary', 'emp_id'], ascending=[True, False, True])
    return top[['department', 'name', 'salary']]
""",
    },
    "M2": {
        "postgres": """SELECT emp_id, name, salary,
       SUM(salary) OVER (ORDER BY salary DESC NULLS LAST) AS paid_at_least_this
FROM employees
ORDER BY salary DESC NULLS LAST, emp_id;""",
        "pandas": """def solve(employees):
    df = employees.sort_values(['salary', 'emp_id'], ascending=[False, True])
    df['paid_at_least_this'] = df['salary'].fillna(0).cumsum()
    # people on the same salary all get the total up to the last of them
    df['paid_at_least_this'] = df.groupby('salary', dropna=False)['paid_at_least_this'].transform('max')
    return df[['emp_id', 'name', 'salary', 'paid_at_least_this']]
""",
    },
    "M3": {
        "postgres": """SELECT DISTINCT ON (customer_id) customer_id, order_id, order_time, amount
FROM orders
ORDER BY customer_id, order_time DESC, order_id DESC;""",
        "pandas": """def solve(orders):
    df = orders.sort_values(['order_time', 'order_id'], ascending=False)
    latest = df.drop_duplicates('customer_id', keep='first')
    return latest.sort_values('customer_id')[['customer_id', 'order_id', 'order_time', 'amount']]
""",
    },
    "M4": {
        "postgres": """WITH daily AS (
  SELECT txn_time::date AS day, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY txn_time::date
)
SELECT day, total,
       total - LAG(total) OVER (ORDER BY day) AS change
FROM daily
ORDER BY day;""",
        "pandas": """def solve(transactions):
    ok = transactions[transactions['status'] == 'success']
    daily = ok.groupby(ok['txn_time'].str[:10])['amount'].sum().reset_index()
    daily['change'] = daily['amount'].diff()
    return daily
""",
    },
    "M5": {
        "postgres": """SELECT learner_id, lesson_id, done_on,
       done_on - LAG(done_on) OVER (PARTITION BY learner_id ORDER BY done_on, lesson_id) AS gap_days
FROM lessons_done
ORDER BY learner_id, done_on, lesson_id;""",
        "pandas": """def solve(lessons_done):
    df = lessons_done.sort_values(['learner_id', 'done_on', 'lesson_id'])
    d = pd.to_datetime(df['done_on'])
    df['gap_days'] = (d - d.groupby(df['learner_id']).shift()).dt.days
    return df[['learner_id', 'lesson_id', 'done_on', 'gap_days']]
""",
    },
    "M6": {
        "postgres": """SELECT b.player_id, m.match_date, b.runs,
       SUM(b.runs) OVER (PARTITION BY b.player_id ORDER BY m.match_date, m.match_id) AS career_runs
FROM batting b
JOIN matches m ON m.match_id = b.match_id
ORDER BY b.player_id, m.match_date, m.match_id;""",
        "pandas": """def solve(batting, matches):
    df = batting.merge(matches, on='match_id', how='inner')
    df = df.sort_values(['player_id', 'match_date', 'match_id'])
    df['career_runs'] = df.groupby('player_id')['runs'].cumsum()
    # an innings with no runs recorded keeps the total so far
    df['career_runs'] = df.groupby('player_id')['career_runs'].ffill()
    return df[['player_id', 'match_date', 'runs', 'career_runs']]
""",
    },
    "M7": {
        "postgres": """SELECT customer_id, account_no, balance,
       ROUND(100.0 * balance / NULLIF(SUM(balance) OVER (PARTITION BY customer_id), 0), 2) AS pct_of_customer
FROM accounts
ORDER BY customer_id, account_no;""",
        "pandas": """def solve(accounts):
    df = accounts.sort_values(['customer_id', 'account_no'])
    total = df.groupby('customer_id')['balance'].transform('sum')
    df['pct_of_customer'] = (100 * df['balance'] / total).round(2)
    return df[['customer_id', 'account_no', 'balance', 'pct_of_customer']]
""",
    },
    "M8": {
        "postgres": """SELECT user_id, watched_on, minutes_watched,
       ROUND(AVG(minutes_watched) OVER (PARTITION BY user_id
                                        ORDER BY watched_on, title_id, episode_id NULLS FIRST, minutes_watched
                                        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg
FROM watch_history
ORDER BY user_id, watched_on, title_id, episode_id NULLS FIRST, minutes_watched;""",
        "pandas": """def solve(watch_history):
    keys = ['user_id', 'watched_on', 'title_id', 'episode_id', 'minutes_watched']
    df = watch_history.sort_values(keys, na_position='first')
    df['moving_avg'] = (df.groupby('user_id')['minutes_watched']
                          .transform(lambda s: s.rolling(3, min_periods=1).mean())
                          .round(2))
    return df[['user_id', 'watched_on', 'minutes_watched', 'moving_avg']]
""",
    },
    "M9": {
        "postgres": """SELECT DISTINCT ON (o.roll_no) o.roll_no, c.name AS company, o.ctc_lpa
FROM offers o
JOIN companies c ON c.company_id = o.company_id
ORDER BY o.roll_no, o.ctc_lpa DESC NULLS LAST, o.offer_date;""",
        "pandas": """def solve(offers, companies):
    df = offers.merge(companies.rename(columns={'name': 'company'}), on='company_id', how='inner')
    df = df.sort_values(['ctc_lpa', 'offer_date'], ascending=[False, True])
    best = df.drop_duplicates('roll_no', keep='first')
    return best.sort_values('roll_no')[['roll_no', 'company', 'ctc_lpa']]
""",
    },
    "M10": {
        "postgres": """SELECT customer_id, order_id, order_date,
       ROW_NUMBER() OVER w AS order_no,
       order_date - LAG(order_date) OVER w AS days_since_prev
FROM orders
WINDOW w AS (PARTITION BY customer_id ORDER BY order_date, order_id)
ORDER BY customer_id, order_no;""",
        "pandas": """def solve(orders):
    df = orders.sort_values(['customer_id', 'order_date', 'order_id'])
    d = pd.to_datetime(df['order_date'])
    df['order_no'] = df.groupby('customer_id').cumcount() + 1
    df['days_since_prev'] = (d - d.groupby(df['customer_id']).shift()).dt.days
    return df[['customer_id', 'order_id', 'order_date', 'order_no', 'days_since_prev']]
""",
    },
    "M11": {
        "postgres": """SELECT travel_date, COUNT(*) AS bookings,
       SUM(COUNT(*)) OVER (ORDER BY travel_date) AS cumulative_bookings
FROM bookings
GROUP BY travel_date
ORDER BY travel_date;""",
        "pandas": """def solve(bookings):
    daily = bookings.groupby('travel_date').size().reset_index(name='bookings')
    daily['cumulative_bookings'] = daily['bookings'].cumsum()
    return daily
""",
    },
    "M12": {
        "postgres": """SELECT d.name, SUM(a.fee) AS earned,
       DENSE_RANK() OVER (ORDER BY SUM(a.fee) DESC NULLS LAST) AS fee_rank
FROM appointments a
JOIN doctors d ON d.doctor_id = a.doctor_id
WHERE a.status = 'completed'
GROUP BY d.doctor_id, d.name
ORDER BY fee_rank, d.name;""",
        "pandas": """def solve(appointments, doctors):
    done = appointments[appointments['status'] == 'completed']
    per = done.groupby('doctor_id')['fee'].sum(min_count=1).reset_index(name='earned')
    per = per.merge(doctors, on='doctor_id', how='inner')
    per['fee_rank'] = per['earned'].rank(method='dense', ascending=False, na_option='bottom')
    return per.sort_values(['fee_rank', 'name'])[['name', 'earned', 'fee_rank']]
""",
    },
    "M13": {
        "postgres": """SELECT emp_id, name, dept_id, salary,
       ROUND(salary - AVG(salary) OVER (PARTITION BY dept_id), 2) AS diff_from_dept_avg
FROM employees
WHERE dept_id IS NOT NULL
ORDER BY dept_id, emp_id;""",
        "pandas": """def solve(employees):
    df = employees[employees['dept_id'].notna()].sort_values(['dept_id', 'emp_id'])
    dept_avg = df.groupby('dept_id')['salary'].transform('mean')
    df['diff_from_dept_avg'] = (df['salary'] - dept_avg).round(2)
    return df[['emp_id', 'name', 'dept_id', 'salary', 'diff_from_dept_avg']]
""",
    },
    "M14": {
        "postgres": """WITH daily AS (
  SELECT s.sale_date, SUM(s.qty * p.price) AS revenue
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.sale_date
)
SELECT sale_date, revenue,
       ROUND(AVG(revenue) OVER (ORDER BY sale_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS avg_3_days
FROM daily
ORDER BY sale_date;""",
        "pandas": """def solve(sales, products):
    df = sales.merge(products, on='product_id', how='inner')
    df['revenue'] = df['qty'] * df['price']
    daily = df.groupby('sale_date')['revenue'].sum(min_count=1).reset_index()
    daily['avg_3_days'] = daily['revenue'].rolling(3, min_periods=1).mean().round(2)
    return daily
""",
    },
    "M15": {
        "postgres": """SELECT r.name, SUM(o.amount) AS revenue,
       ROUND(100.0 * SUM(o.amount) / SUM(SUM(o.amount)) OVER (), 2) AS pct_share
FROM orders o
JOIN restaurants r ON r.restaurant_id = o.restaurant_id
WHERE o.status = 'delivered'
GROUP BY r.restaurant_id, r.name
ORDER BY revenue DESC, r.name;""",
        "pandas": """def solve(orders, restaurants):
    done = orders[orders['status'] == 'delivered']
    per = done.groupby('restaurant_id')['amount'].sum().reset_index(name='revenue')
    per = per.merge(restaurants, on='restaurant_id', how='inner')
    per['pct_share'] = (100 * per['revenue'] / per['revenue'].sum()).round(2)
    per = per.sort_values(['revenue', 'name'], ascending=[False, True])
    return per[['name', 'revenue', 'pct_share']]
""",
    },
    "M16": {
        "postgres": """WITH ranked AS (
  SELECT sender_id, txn_id, amount,
         RANK() OVER (PARTITION BY sender_id ORDER BY amount DESC) AS rnk
  FROM transactions
  WHERE status = 'success'
)
SELECT sender_id, txn_id, amount
FROM ranked
WHERE rnk = 1
ORDER BY sender_id, txn_id;""",
        "pandas": """def solve(transactions):
    df = transactions[transactions['status'] == 'success'].copy()
    df['rnk'] = df.groupby('sender_id')['amount'].rank(method='min', ascending=False)
    return df[df['rnk'] == 1].sort_values(['sender_id', 'txn_id'])[['sender_id', 'txn_id', 'amount']]
""",
    },
    "M17": {
        "postgres": """WITH totals AS (
  SELECT user_id, SUM(minutes_watched) AS total_minutes
  FROM watch_history
  GROUP BY user_id
)
SELECT user_id, total_minutes,
       NTILE(3) OVER (ORDER BY total_minutes DESC, user_id) AS bucket
FROM totals
ORDER BY bucket, total_minutes DESC, user_id;""",
        "pandas": """import numpy as np

def solve(watch_history):
    totals = watch_history.groupby('user_id')['minutes_watched'].sum().reset_index(name='total_minutes')
    totals = totals.sort_values(['total_minutes', 'user_id'], ascending=[False, True])
    # NTILE(3): three parts in this order, the first ones one row longer when it does not divide evenly
    parts = np.array_split(np.arange(len(totals)), 3)
    totals['bucket'] = np.concatenate([np.full(len(p), i + 1) for i, p in enumerate(parts)])
    return totals
""",
    },
    "M18": {
        "postgres": """WITH ranked AS (
  SELECT b.match_id, p.name, b.runs,
         RANK() OVER (PARTITION BY b.match_id ORDER BY b.runs DESC NULLS LAST) AS rnk
  FROM batting b
  JOIN players p ON p.player_id = b.player_id
)
SELECT match_id, name, runs
FROM ranked
WHERE rnk = 1
ORDER BY match_id, name;""",
        "pandas": """def solve(batting, players):
    df = batting.merge(players, on='player_id', how='inner')
    df['rnk'] = df.groupby('match_id')['runs'].rank(method='min', ascending=False, na_option='bottom')
    return df[df['rnk'] == 1].sort_values(['match_id', 'name'])[['match_id', 'name', 'runs']]
""",
    },
    "M19": {
        "postgres": """SELECT loan_id, due_date, paid_date, amount,
       SUM(amount) OVER (PARTITION BY loan_id ORDER BY due_date) AS paid_so_far
FROM emi_payments
WHERE paid_date IS NOT NULL
ORDER BY loan_id, due_date;""",
        "pandas": """def solve(emi_payments):
    df = emi_payments[emi_payments['paid_date'].notna()].sort_values(['loan_id', 'due_date'])
    df['paid_so_far'] = df.groupby('loan_id')['amount'].cumsum()
    return df[['loan_id', 'due_date', 'paid_date', 'amount', 'paid_so_far']]
""",
    },
    "M20": {
        "postgres": """SELECT c.name, COUNT(DISTINCT o.roll_no) AS placed,
       RANK() OVER (ORDER BY COUNT(DISTINCT o.roll_no) DESC) AS college_rank
FROM offers o
JOIN students s ON s.roll_no = o.roll_no
JOIN colleges c ON c.college_id = s.college_id
GROUP BY c.college_id, c.name
ORDER BY college_rank, c.name;""",
        "pandas": """def solve(offers, students, colleges):
    df = offers.merge(students[['roll_no', 'college_id']], on='roll_no')
    placed = df.groupby('college_id')['roll_no'].nunique().reset_index(name='placed')
    per = placed.merge(colleges, on='college_id', how='inner')
    per['college_rank'] = per['placed'].rank(method='min', ascending=False)
    return per.sort_values(['college_rank', 'name'])[['name', 'placed', 'college_rank']]
""",
    },
    "H1": {
        "postgres": """SELECT DISTINCT b.player_id,
       FIRST_VALUE(b.runs) OVER w AS first_runs,
       LAST_VALUE(b.runs) OVER w AS latest_runs
FROM batting b
JOIN matches m ON m.match_id = b.match_id
WINDOW w AS (PARTITION BY b.player_id ORDER BY m.match_date, m.match_id
             ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
ORDER BY b.player_id;""",
        "pandas": """def solve(batting, matches):
    df = batting.merge(matches, on='match_id', how='inner')
    df = df.sort_values(['player_id', 'match_date', 'match_id'])
    first = df.drop_duplicates('player_id', keep='first').set_index('player_id')['runs']
    latest = df.drop_duplicates('player_id', keep='last').set_index('player_id')['runs']
    return pd.DataFrame({'first_runs': first, 'latest_runs': latest}).reset_index()
""",
    },
    "H2": {
        "postgres": """WITH spend AS (
  SELECT o.customer_id, SUM(oi.qty * oi.price) AS total
  FROM orders o
  JOIN order_items oi ON oi.order_id = o.order_id
  GROUP BY o.customer_id
),
running AS (
  SELECT customer_id, total,
         SUM(total) OVER (ORDER BY total DESC, customer_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum,
         SUM(total) OVER () AS grand
  FROM spend
)
SELECT customer_id, total, ROUND(100.0 * cum / grand, 2) AS cum_pct
FROM running
WHERE cum - total < 0.8 * grand
ORDER BY total DESC, customer_id;""",
        "pandas": """def solve(orders, order_items):
    df = orders.merge(order_items, on='order_id', how='inner')
    df['line'] = df['qty'] * df['price']
    spend = df.groupby('customer_id')['line'].sum().reset_index(name='total')
    spend = spend.sort_values(['total', 'customer_id'], ascending=[False, True])
    grand = spend['total'].sum()
    spend['cum'] = spend['total'].cumsum()
    spend['cum_pct'] = (100 * spend['cum'] / grand).round(2)
    return spend[spend['cum'] - spend['total'] < 0.8 * grand][['customer_id', 'total', 'cum_pct']]
""",
        "pandas_equivalent": {
            "merge: how='inner' -> how=\"left\"": "an order with no items only adds a customer with total 0; amounts are "
            "never negative, so that customer sorts last with the whole grand total before them and is never kept",
        },
    },
    "H3": {
        "postgres": """WITH days AS (
  SELECT DISTINCT learner_id, done_on
  FROM lessons_done
),
grp AS (
  SELECT learner_id, done_on,
         done_on - (ROW_NUMBER() OVER (PARTITION BY learner_id ORDER BY done_on))::int AS island
  FROM days
),
streaks AS (
  SELECT learner_id, COUNT(*) AS streak_len
  FROM grp
  GROUP BY learner_id, island
)
SELECT learner_id, MAX(streak_len) AS longest_streak
FROM streaks
GROUP BY learner_id
ORDER BY longest_streak DESC, learner_id;""",
        "pandas": """def solve(lessons_done):
    days = lessons_done[['learner_id', 'done_on']].drop_duplicates()
    days = days.sort_values(['learner_id', 'done_on'])
    # consecutive days minus their position in the run give the same island date
    step = pd.to_timedelta(days.groupby('learner_id').cumcount(), unit='D')
    days['island'] = pd.to_datetime(days['done_on']) - step
    streaks = days.groupby(['learner_id', 'island']).size()
    best = streaks.groupby('learner_id').max().reset_index(name='longest_streak')
    return best.sort_values(['longest_streak', 'learner_id'], ascending=[False, True])
""",
    },
    "H4": {
        "postgres": """SELECT txn_id, sender_id, txn_time, amount
FROM (
  SELECT txn_id, sender_id, txn_time, amount,
         COUNT(*) OVER (PARTITION BY sender_id ORDER BY txn_time
                        RANGE BETWEEN INTERVAL '30 days' PRECEDING AND CURRENT ROW) AS in_window
  FROM transactions
  WHERE status = 'success'
) t
WHERE in_window >= 2
ORDER BY txn_id;""",
        "pandas": """def solve(transactions):
    ok = transactions[transactions['status'] == 'success'].copy()
    ok['t'] = pd.to_datetime(ok['txn_time'])
    pairs = ok.merge(ok, on='sender_id', suffixes=('', '_other'))
    gap = pairs['t'] - pairs['t_other']
    near = pairs[(pairs['txn_id'] != pairs['txn_id_other'])
                 & gap.between(pd.Timedelta(0), pd.Timedelta(days=30))]
    out = ok[ok['txn_id'].isin(near['txn_id'])]
    return out.sort_values('txn_id')[['txn_id', 'sender_id', 'txn_time', 'amount']]
""",
        "pandas_not_caught": {
            "date: days=30 -> days=31": "no sender has two successful transactions between 30 and 31 days apart in any run",
            "date: days=30 -> days=29": "no sender has two successful transactions between 29 and 30 days apart in any run",
        },
    },
    "H5": {
        "postgres": """WITH flagged AS (
  SELECT loan_id, due_date, paid_date,
         LAG(paid_date IS NULL, 1, false) OVER w AS prev_missed,
         LAG(due_date) OVER w AS prev_due
  FROM emi_payments
  WINDOW w AS (PARTITION BY loan_id ORDER BY due_date)
)
SELECT loan_id, prev_due AS first_missed, due_date AS second_missed
FROM flagged
WHERE paid_date IS NULL AND prev_missed
ORDER BY loan_id, due_date;""",
        "pandas": """def solve(emi_payments):
    df = emi_payments.sort_values(['loan_id', 'due_date'])
    df['missed'] = df['paid_date'].isna()
    g = df.groupby('loan_id')
    df['prev_missed'] = g['missed'].shift(fill_value=False)
    df['first_missed'] = g['due_date'].shift()
    out = df[df['missed'] & df['prev_missed']]
    return out[['loan_id', 'first_missed', 'due_date']]
""",
    },
    "H6": {
        "postgres": """WITH seq AS (
  SELECT customer_id, amount,
         LAG(amount) OVER (PARTITION BY customer_id ORDER BY order_time, order_id) AS prev_amount
  FROM orders
  WHERE status = 'delivered'
)
SELECT c.name, COUNT(*) AS delivered_orders
FROM seq s
JOIN customers c ON c.customer_id = s.customer_id
GROUP BY s.customer_id, c.name
HAVING COUNT(*) >= 2
   AND COUNT(*) FILTER (WHERE s.amount <= s.prev_amount) = 0
ORDER BY c.name;""",
        "pandas": """def solve(orders, customers):
    d = orders[orders['status'] == 'delivered'].sort_values(['customer_id', 'order_time', 'order_id'])
    d['prev'] = d.groupby('customer_id')['amount'].shift()
    d['not_up'] = d['amount'] <= d['prev']
    per = d.groupby('customer_id').agg(delivered_orders=('order_id', 'size'), not_up=('not_up', 'sum')).reset_index()
    per = per[(per['delivered_orders'] >= 2) & (per['not_up'] == 0)]
    out = per.merge(customers, on='customer_id', how='inner')
    return out.sort_values('name')[['name', 'delivered_orders']]
""",
    },
    "H7": {
        "postgres": """WITH prev AS (
  SELECT patient_id, admission_id, admit_date,
         LAG(admit_date) OVER (PARTITION BY patient_id ORDER BY admit_date, admission_id) AS prev_admit
  FROM admissions
)
SELECT patient_id, admission_id, prev_admit, admit_date,
       admit_date - prev_admit AS days_since_prev
FROM prev
WHERE admit_date - prev_admit <= 60
ORDER BY patient_id, admission_id;""",
        "pandas": """def solve(admissions):
    df = admissions.sort_values(['patient_id', 'admit_date', 'admission_id'])
    df['prev_admit'] = df.groupby('patient_id')['admit_date'].shift()
    df['days_since_prev'] = (pd.to_datetime(df['admit_date']) - pd.to_datetime(df['prev_admit'])).dt.days
    out = df[df['days_since_prev'] <= 60].sort_values(['patient_id', 'admission_id'])
    return out[['patient_id', 'admission_id', 'prev_admit', 'admit_date', 'days_since_prev']]
""",
    },
    "H8": {
        "postgres": """WITH s AS (
  SELECT user_id, plan, start_date, amount,
         LAG(plan) OVER w AS prev_plan,
         LAG(amount) OVER w AS prev_amount
  FROM subscriptions
  WINDOW w AS (PARTITION BY user_id ORDER BY start_date)
)
SELECT user_id, prev_plan, plan AS new_plan, start_date
FROM s
WHERE amount > prev_amount
ORDER BY user_id, start_date;""",
        "pandas": """def solve(subscriptions):
    df = subscriptions.sort_values(['user_id', 'start_date'])
    g = df.groupby('user_id')
    df['prev_plan'] = g['plan'].shift()
    df['prev_amount'] = g['amount'].shift()
    out = df[df['amount'] > df['prev_amount']]
    return out[['user_id', 'prev_plan', 'plan', 'start_date']]
""",
    },
    "H9": {
        "postgres": """SELECT s.college_id,
       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY o.ctc_lpa))::numeric, 2) AS median_ctc
FROM offers o
JOIN students s ON s.roll_no = o.roll_no
WHERE o.ctc_lpa IS NOT NULL
GROUP BY s.college_id
ORDER BY s.college_id;""",
        "pandas": """def solve(offers, students):
    df = offers.merge(students, on='roll_no', how='inner').dropna(subset=['ctc_lpa'])
    return df.groupby('college_id', dropna=False)['ctc_lpa'].median().round(2).reset_index()
""",
    },
    "H10": {
        "postgres": """WITH ranked AS (
  SELECT train_no, passenger, age,
         DENSE_RANK() OVER (PARTITION BY train_no ORDER BY age DESC) AS age_rank
  FROM bookings
  WHERE age IS NOT NULL
)
SELECT t.name, r.passenger, r.age
FROM ranked r
JOIN trains t ON t.train_no = r.train_no
WHERE r.age_rank = 2
ORDER BY t.name, r.passenger;""",
        "pandas": """def solve(bookings, trains):
    b = bookings[bookings['age'].notna()].copy()
    b['age_rank'] = b.groupby('train_no')['age'].rank(method='dense', ascending=False)
    out = b[b['age_rank'] == 2].merge(trains, on='train_no', how='inner')
    return out.sort_values(['name', 'passenger'])[['name', 'passenger', 'age']]
""",
    },
}
