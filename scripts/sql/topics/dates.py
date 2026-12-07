"""SQL Practice topic 8: Dates and reports (date(), strftime, julianday, modifiers, monthly/weekly reports,
month-over-month, first/last activity, retention, overdue items, inclusive range traps, Indian financial year)."""


def P(code, title, text, dataset, tables, examples, hints, answer, how, mistake, similar, checks, **opt):
    d = {"code": code, "title": title, "text": text, "dataset": dataset, "tables": tables, "examples": examples,
         "hints": hints, "answer": answer.strip() + "\n", "how": how, "commonMistake": mistake, "similar": similar,
         "checks": checks}
    d.update(opt)
    return d


FOOD_ORD = "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
UPI_TXN = "INSERT INTO transactions (txn_id, sender_id, receiver_id, amount, txn_time, status) VALUES "
KIR_SALE = "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
SHOP_CART = "INSERT INTO carts (customer_id, product_id, added_on) VALUES "
EMI = "INSERT INTO emi_payments (loan_id, due_date, paid_date, amount) VALUES "
SUBS = "INSERT INTO subscriptions (user_id, plan, start_date, end_date, amount) VALUES "
LESSON = "INSERT INTO lessons_done (learner_id, lesson_id, done_on) VALUES "
LEARNER = "INSERT INTO learners (learner_id, name, state, signup_date) VALUES "
EMP = "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) VALUES "
APPT = "INSERT INTO appointments (appt_id, patient_id, doctor_id, appt_date, status, fee) VALUES "
BAT = "INSERT INTO batting (match_id, player_id, runs, balls) VALUES "
BOOK = "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "

PROBLEMS = [
    # ------------------------------------------------------------------ EASY
    P("E1", "Order day only",
      "The order_time column in the orders table holds a date and a time. For every order with status "
      "'delivered', return the order_id and just the calendar date of order_time as order_day.",
      "food", ["orders"],
      [("order 1 at 2024-06-22 09:15:40, delivered", "1 | 2024-06-22", "date() drops the time part."),
       ("order 9 at 2025-01-27 18:45:30, delivered", "9 | 2025-01-27", "The evening time does not change the day."),
       ("order 2, cancelled", "(not returned)", "Only delivered orders are asked for.")],
      ["You need to cut the time off a datetime value.",
       "SQLite has a function that returns only the YYYY-MM-DD part.",
       "SELECT order_id, date(order_time) AS order_day ... WHERE status = 'delivered'."],
      """
SELECT order_id, date(order_time) AS order_day
FROM orders
WHERE status = 'delivered';
""",
      "date(x) reads a date or datetime text and returns it as YYYY-MM-DD, so the clock time is dropped. The WHERE "
      "clause keeps only delivered orders.",
      "Comparing order_time = '2024-06-22' to find a day's orders, which never matches because the stored text "
      "also has a time part.",
      ["E14", "M2"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATE(order_time) does the same."),

    P("E2", "Big transfers by month",
      "From the transactions table, return txn_id, amount and the year-month of txn_time (as text like "
      "'2024-10') named txn_month, for every transaction of 10000 or more.",
      "upi", ["transactions"],
      [("txn 3: 14761 on 2024-05-22 17:04:37", "3 | 14761.0 | 2024-05", "The amount is at least 10000; the month is "
        "the first seven characters of the date."),
       ("txn 14: 10089 on 2025-06-28", "14 | 10089.0 | 2025-06", "Also above 10000."),
       ("txn 9: 9852", "(not returned)", "Just under the limit.")],
      ["Format the timestamp so only the year and month remain.",
       "strftime takes a format string and a date.",
       "strftime('%Y-%m', txn_time) AS txn_month, with WHERE amount >= 10000."],
      """
SELECT txn_id, amount, strftime('%Y-%m', txn_time) AS txn_month
FROM transactions
WHERE amount >= 10000;
""",
      "strftime('%Y-%m', ...) formats the timestamp as a four-digit year, a dash and a two-digit month. 'Or more' "
      "means >=, so an amount of exactly 10000 is included.",
      "Using > 10000, which drops a transfer of exactly 10000.",
      ["M3", "H1"],
      [("h1", UPI_TXN + "(901, 1, 2, 10000.0, '2024-09-09 10:00:00', 'success');"), ("h2", "")],
      mysql="MySQL: DATE_FORMAT(txn_time, '%Y-%m') instead of strftime."),

    P("E3", "Weekday of each visit",
      "From the appointments table, return appt_id, appt_date and the weekday number of appt_date as weekday "
      "(0 = Sunday up to 6 = Saturday) for every appointment with status 'completed'.",
      "hospital", ["appointments"],
      [("appt 8 on 2024-12-31, completed", "8 | 2024-12-31 | 2", "31 Dec 2024 was a Tuesday, which is 2."),
       ("appt 9 on 2025-01-01, completed", "9 | 2025-01-01 | 3", "1 Jan 2025 was a Wednesday."),
       ("appt 3, cancelled", "(not returned)", "Only completed appointments.")],
      ["There is a strftime format letter for the day of the week.",
       "It counts from Sunday = 0.",
       "strftime('%w', appt_date) AS weekday."],
      """
SELECT appt_id, appt_date, strftime('%w', appt_date) AS weekday
FROM appointments
WHERE status = 'completed';
""",
      "strftime('%w', d) returns the day of the week as text from '0' (Sunday) to '6' (Saturday). The filter "
      "keeps completed appointments only.",
      "Using '%d' (day of the month) or '%W' (week of the year) instead of '%w'.",
      ["E16", "M17"],
      [("h1", ""), ("h2", "")],
      mysql="MySQL: DAYOFWEEK(appt_date) - 1 gives the same numbers (DAYOFWEEK is 1 = Sunday to 7 = Saturday)."),

    P("E4", "Length of stay",
      "From the admissions table, return admission_id, ward and stay_days, the number of days between admit_date "
      "and discharge_date as a whole number, for admissions that have a discharge_date.",
      "hospital", ["admissions"],
      [("admission 1: 2025-05-12 to 2025-05-21", "1 | General | 9", "21 - 12 = 9 days."),
       ("admission 2: 2025-05-28 to 2025-06-05", "2 | Day Care | 8", "The count runs across the month end."),
       ("admission 5: no discharge_date", "(not returned)", "The patient is still admitted.")],
      ["Text dates cannot be subtracted directly.",
       "julianday() turns a date into a day number.",
       "CAST(julianday(discharge_date) - julianday(admit_date) AS INTEGER), WHERE discharge_date IS NOT NULL."],
      """
SELECT admission_id, ward,
       CAST(julianday(discharge_date) - julianday(admit_date) AS INTEGER) AS stay_days
FROM admissions
WHERE discharge_date IS NOT NULL;
""",
      "julianday() gives a number of days, so the difference of two of them is the gap in days, even across months "
      "and leap days. CAST(... AS INTEGER) turns 9.0 into 9.",
      "Writing discharge_date - admit_date on the text values, which only subtracts the year numbers (giving 0).",
      ["M5", "E10"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATEDIFF(discharge_date, admit_date)."),

    P("E5", "Bills per day",
      "From the sales table, return each sale_date and the number of different bills (bill_no) on that date as "
      "bills. Order by sale_date.",
      "kirana", ["sales"],
      [("2025-03-01: bill 1001 with three lines", "2025-03-01 | 1", "Three lines, but one bill."),
       ("2025-03-03: bills 1003 and 1004", "2025-03-03 | 2", "Two bill numbers on the same day."),
       ("2025-03-05: bill 1005", "2025-03-05 | 1", "One bill.")],
      ["One row per day means grouping by the date.",
       "A bill has several lines, so do not count lines.",
       "GROUP BY sale_date with COUNT(DISTINCT bill_no), then ORDER BY sale_date."],
      """
SELECT sale_date, COUNT(DISTINCT bill_no) AS bills
FROM sales
GROUP BY sale_date
ORDER BY sale_date;
""",
      "The dates are stored as YYYY-MM-DD, so grouping by the column makes one row per day and sorting the text "
      "sorts by date. COUNT(DISTINCT bill_no) counts each bill once even though it has many lines.",
      "Using COUNT(*), which counts bill lines (3 on 2025-03-01) instead of bills.",
      ["E20", "M4"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: the same query works; if the column were DATETIME you would group by DATE(sale_date)."),

    P("E6", "October travellers",
      "From the bookings table, return pnr and passenger for every booking whose travel_date is in October 2024.",
      "trains", ["bookings"],
      [("Pallabi Gogoi, 2024-10-31", "4210000101 | Pallabi Gogoi", "31 October is still October."),
       ("Hiren Kalita, 2024-10-27", "4210000179 | Hiren Kalita", "In October 2024."),
       ("Shalini Tiwari, 2025-02-13", "(not returned)", "A different month.")],
      ["Compare only the year and month part of the date.",
       "strftime can give 'YYYY-MM'.",
       "WHERE strftime('%Y-%m', travel_date) = '2024-10'."],
      """
SELECT pnr, passenger
FROM bookings
WHERE strftime('%Y-%m', travel_date) = '2024-10';
""",
      "strftime('%Y-%m', travel_date) turns each date into its month, and only '2024-10' is kept. This avoids "
      "having to know whether the month has 30 or 31 days.",
      "Writing travel_date BETWEEN '2024-10-01' AND '2024-10-30', which forgets 31 October.",
      ["M1", "E12"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATE_FORMAT(travel_date, '%Y-%m') = '2024-10', or YEAR(...) = 2024 AND MONTH(...) = 10."),

    P("E7", "Joiners per year",
      "From the employees table, return each joining year (from join_date, as text like '2021') as join_year and "
      "the number of employees who joined that year as joined. Order by join_year.",
      "hr", ["employees"],
      [("Anurag Tiwari 2021-08-23, Jignesh Trivedi 2021-04-30, Amrendra Sinha 2021-04-04", "2021 | 3",
        "Three joiners in 2021."),
       ("Soumik Banerjee 2017-11-13", "2017 | 1", "The only 2017 joiner."),
       ("Kalpesh Desai 2019-09-15 and Jonali Gogoi 2019-05-05, Jignesh Desai 2019-08-03", "2019 | 3",
        "Three in 2019.")],
      ["Take the year out of the date first.",
       "Group by that year.",
       "strftime('%Y', join_date) AS join_year, COUNT(*), GROUP BY join_year ORDER BY join_year."],
      """
SELECT strftime('%Y', join_date) AS join_year, COUNT(*) AS joined
FROM employees
GROUP BY join_year
ORDER BY join_year;
""",
      "strftime('%Y', ...) gives the four-digit year. Grouping on it puts all joiners of a year together and "
      "COUNT(*) counts them.",
      "Grouping by join_date itself, which gives one row per day instead of per year.",
      ["E8", "M10"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: YEAR(join_date) or DATE_FORMAT(join_date, '%Y')."),

    P("E8", "Sign-ups per month",
      "From the learners table, return each signup month (text like '2024-04') as signup_month and the number of "
      "learners who signed up in it as learners. Order by signup_month.",
      "elearning", ["learners"],
      [("learners 1, 2, 4, 5 signed up in April 2024", "2024-04 | 4", "Four April sign-ups."),
       ("learner 6 signed up 2024-02-16", "2024-02 | 1", "February comes first in the order."),
       ("learner 3 signed up 2024-05-30", "2024-05 | 1", "One May sign-up.")],
      ["Turn each date into its month.",
       "Then group by that month.",
       "strftime('%Y-%m', signup_date), COUNT(*), GROUP BY and ORDER BY signup_month."],
      """
SELECT strftime('%Y-%m', signup_date) AS signup_month, COUNT(*) AS learners
FROM learners
GROUP BY signup_month
ORDER BY signup_month;
""",
      "A 'YYYY-MM' text sorts in calendar order, so it works both as the group and as the sort key.",
      "Using strftime('%m', ...) alone, which mixes April 2024 with April 2025.",
      ["E7", "H2"],
      [("h1", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATE_FORMAT(signup_date, '%Y-%m')."),

    P("E9", "Deliver-by date",
      "From the orders table, return order_id, order_date and deliver_by, the date 7 days after order_date, for "
      "every order with payment_mode 'COD'.",
      "shop", ["orders"],
      [("order 5003 on 2024-05-04, COD", "5003 | 2024-05-04 | 2024-05-11", "Seven days later."),
       ("order 5006 on 2024-10-02, COD", "5006 | 2024-10-02 | 2024-10-09", "Seven days later."),
       ("order 5001, UPI", "(not returned)", "Not cash on delivery.")],
      ["date() can take extra 'modifier' arguments.",
       "A modifier like '+3 days' moves the date.",
       "date(order_date, '+7 days') AS deliver_by."],
      """
SELECT order_id, order_date, date(order_date, '+7 days') AS deliver_by
FROM orders
WHERE payment_mode = 'COD';
""",
      "date(d, '+7 days') adds seven days and handles month and year ends for you (2024-12-28 becomes "
      "2025-01-04).",
      "Adding 7 to the text (order_date + 7), which turns the date into a number like 2031.",
      ["E14", "E18"],
      [("h1", ""), ("h2", "")],
      mysql="MySQL: DATE_ADD(order_date, INTERVAL 7 DAY)."),

    P("E10", "Account age in days",
      "From the accounts table, return account_no, opened_on and age_days, the whole number of days from "
      "opened_on to 2025-06-30, for every account of type 'savings'.",
      "banking", ["accounts"],
      [("SB62426592 opened 2024-02-22", "SB62426592 | 2024-02-22 | 494", "From 22 Feb 2024 to 30 Jun 2025 is "
        "494 days (2024 is a leap year)."),
       ("SB09938536 opened 2024-02-11", "SB09938536 | 2024-02-11 | 505", "Eleven days older."),
       ("FD71939902, type fd", "(not returned)", "Not a savings account.")],
      ["Turn both dates into day numbers.",
       "julianday() works on a fixed date text too.",
       "CAST(julianday('2025-06-30') - julianday(opened_on) AS INTEGER)."],
      """
SELECT account_no, opened_on,
       CAST(julianday('2025-06-30') - julianday(opened_on) AS INTEGER) AS age_days
FROM accounts
WHERE type = 'savings';
""",
      "julianday('2025-06-30') minus julianday(opened_on) is the number of days in between, with leap days "
      "counted correctly.",
      "Computing (2025 - year) * 365, which ignores months and leap days.",
      ["E4", "H9"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATEDIFF('2025-06-30', opened_on)."),

    P("E11", "Start of the signup month",
      "From the users table, return user_id, name, signup_date and month_start, the first day of the month in "
      "which the user signed up.",
      "streaming", ["users"],
      [("user 1 signed up 2023-12-23", "1 | Jignesh Mehta | 2023-12-23 | 2023-12-01", "Back to the 1st."),
       ("user 3 signed up 2024-06-28", "3 | Bhaskar Baruah | 2024-06-28 | 2024-06-01", "Back to 1 June."),
       ("user 2 signed up 2025-02-07", "2 | Navneet Grewal | 2025-02-07 | 2025-02-01", "Back to 1 February.")],
      ["There is a modifier that jumps to the first of the month.",
       "It is written in words, inside quotes.",
       "date(signup_date, 'start of month')."],
      """
SELECT user_id, name, signup_date, date(signup_date, 'start of month') AS month_start
FROM users;
""",
      "The 'start of month' modifier moves any date back to day 1 of its month. It is the usual first step for "
      "month arithmetic.",
      "Writing substr(signup_date, 1, 8) || '01' is fine, but forgetting the dash and producing '2023-1201'.",
      ["E14", "H2"],
      [("h1", ""), ("h2", "")],
      mysql="MySQL: DATE_FORMAT(signup_date, '%Y-%m-01')."),

    P("E12", "December offers",
      "From the offers table, return roll_no, company_id and offer_date for offers made in December of any year.",
      "placements", ["offers"],
      [("22CS001 on 2024-12-16", "22CS001 | 4 | 2024-12-16", "A December date."),
       ("21EC001 on 2024-12-04", "21EC001 | 1 | 2024-12-04", "Also December."),
       ("22ME002 on 2024-11-21", "(not returned)", "November.")],
      ["You only care about the month number.",
       "strftime has a format letter for the two-digit month.",
       "WHERE strftime('%m', offer_date) = '12'."],
      """
SELECT roll_no, company_id, offer_date
FROM offers
WHERE strftime('%m', offer_date) = '12';
""",
      "strftime('%m', ...) returns the month as two-digit text, so it must be compared with the text '12'.",
      "Comparing with the number 12: strftime returns text and in SQLite '12' = 12 is false.",
      ["E6", "E13"],
      [("h1", ""), ("h2", "")],
      mysql="MySQL: MONTH(offer_date) = 12."),

    P("E13", "The 2025 season",
      "From the matches table, return match_id, match_date and venue of every match played in 2025.",
      "cricket", ["matches"],
      [("match 3 on 2025-03-27", "3 | 2025-03-27 | Sandstone Oval", "A 2025 date."),
       ("match 6 on 2025-05-22", "6 | 2025-05-22 | Sandstone Oval", "Also 2025."),
       ("match 1 on 2024-04-30", "(not returned)", "A 2024 match.")],
      ["Only the year part matters.",
       "strftime('%Y', ...) gives it.",
       "WHERE strftime('%Y', match_date) = '2025'."],
      """
SELECT match_id, match_date, venue
FROM matches
WHERE strftime('%Y', match_date) = '2025';
""",
      "strftime('%Y', ...) returns the year as text; comparing it with '2025' keeps the matches of that year.",
      "Comparing strftime('%Y', match_date) with the number 2025: strftime returns text, and in SQLite "
      "'2025' = 2025 is false, so nothing comes back.",
      ["E12", "H8"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: YEAR(match_date) = 2025."),

    P("E14", "Month end of each order",
      "From the orders table, return order_id, order_time and month_end, the last calendar day of the month of "
      "order_time, for every order with status 'cancelled'.",
      "food", ["orders"],
      [("order 2 on 2024-08-16", "2 | 2024-08-16 10:15:57 | 2024-08-31", "August has 31 days."),
       ("order 7 on 2025-01-21", "7 | 2025-01-21 10:05:29 | 2025-01-31", "January ends on the 31st."),
       ("order 12 on 2025-05-29", "12 | 2025-05-29 09:11:43 | 2025-05-31", "May ends on the 31st.")],
      ["Go to the 1st of the month, then forward a month, then back a day.",
       "date() accepts several modifiers in a row.",
       "date(order_time, 'start of month', '+1 month', '-1 day')."],
      """
SELECT order_id, order_time,
       date(order_time, 'start of month', '+1 month', '-1 day') AS month_end
FROM orders
WHERE status = 'cancelled';
""",
      "The modifiers run left to right: start of month gives the 1st, '+1 month' gives the 1st of next month and "
      "'-1 day' steps back to the last day. This works for 28, 29, 30 and 31 day months.",
      "Writing date(order_time, '+1 month', '-1 day') without 'start of month', which just gives a date about a "
      "month later.",
      ["E11", "H6"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: LAST_DAY(order_time)."),

    P("E15", "First and last transfer",
      "From the transactions table, return three values: first_day (the date of the earliest txn_time), last_day "
      "(the date of the latest txn_time) and days_between, the whole number of days between those two dates.",
      "upi", ["transactions"],
      [("earliest txn: 2024-03-13 19:33:28", "first_day = 2024-03-13", "MIN finds the earliest timestamp."),
       ("latest txn: 2025-06-28 18:25:42", "last_day = 2025-06-28", "MAX finds the latest."),
       ("all 14 sample transactions", "2024-03-13 | 2025-06-28 | 472", "There are 472 days between the two "
        "dates.")],
      ["MIN and MAX work on date text because it sorts in time order.",
       "Strip the time with date() before taking the difference.",
       "julianday(date(MAX(txn_time))) - julianday(date(MIN(txn_time))), cast to INTEGER."],
      """
SELECT date(MIN(txn_time)) AS first_day,
       date(MAX(txn_time)) AS last_day,
       CAST(julianday(date(MAX(txn_time))) - julianday(date(MIN(txn_time))) AS INTEGER) AS days_between
FROM transactions;
""",
      "ISO timestamps sort in time order, so MIN and MAX give the earliest and latest. Taking date() first makes "
      "the difference count calendar days, not 24-hour periods.",
      "Subtracting the full timestamps and casting: 19:33 on day one to 18:25 on the last day is 471.95 days, "
      "which casts to 471.",
      ["E19", "M18"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATEDIFF(MAX(txn_time), MIN(txn_time)) (DATEDIFF ignores the time part)."),

    P("E16", "Bookings by weekday",
      "From the bookings table, return each weekday number of travel_date (0 = Sunday up to 6 = Saturday) as "
      "weekday and the number of bookings on that weekday as bookings. Order by weekday.",
      "trains", ["bookings"],
      [("six bookings on 2024-10-31 plus 2024-05-02 and 2025-02-13, all Thursdays", "4 | 8", "Thursday is 4."),
       ("Hiren Kalita on 2024-10-27 and Jonali Bora on 2024-04-28, both Sundays", "0 | 2",
        "Sunday is 0 and comes first."),
       ("Barnali Gogoi on 2024-04-19 and Komal Desai on 2025-03-14, both Fridays", "5 | 2", "Friday is 5.")],
      ["Turn each date into its weekday.",
       "Then group by it.",
       "strftime('%w', travel_date) AS weekday, COUNT(*), GROUP BY weekday ORDER BY weekday."],
      """
SELECT strftime('%w', travel_date) AS weekday, COUNT(*) AS bookings
FROM bookings
GROUP BY weekday
ORDER BY weekday;
""",
      "strftime('%w', ...) maps every date to '0'..'6'. Grouping on that value counts bookings per day of the "
      "week across all weeks.",
      "Grouping by travel_date, which counts per date rather than per weekday.",
      ["E3", "M17"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: DAYOFWEEK(travel_date) - 1, or WEEKDAY(travel_date) which starts at 0 = Monday."),

    P("E17", "Units in the first three days",
      "From the sales table, return the total quantity sold (sum of qty) as units for sales dated from "
      "2025-03-01 to 2025-03-03, both days included.",
      "kirana", ["sales"],
      [("2025-03-01: qty 1 + 3 + 3", "adds 7", "The first day is included."),
       ("2025-03-03: qty 1 + 6 + 1 + 1 + 2", "adds 11", "The last day is included too."),
       ("all sample sales", "28", "7 + 10 + 11 = 28; the 2025-03-05 bill is outside.")],
      ["You need both ends of the range.",
       "BETWEEN includes both of its limits.",
       "WHERE sale_date BETWEEN '2025-03-01' AND '2025-03-03', then SUM(qty)."],
      """
SELECT SUM(qty) AS units
FROM sales
WHERE sale_date BETWEEN '2025-03-01' AND '2025-03-03';
""",
      "sale_date holds plain dates, so BETWEEN with two dates includes both end days. This is safe only because "
      "there is no time part; see the shopping-cart problem for what changes when there is.",
      "Using sale_date < '2025-03-03', which leaves out the last day.",
      ["M1", "M2"],
      [("h1", KIR_SALE + "(9901, 1, 5, '2025-02-28', 'cash'), (9902, 1, 4, '2025-03-04', 'cash'), "
              "(9903, 2, 2, '2025-03-01', 'cash'), (9904, 2, 3, '2025-03-03', 'upi');"),
       ("h2", "")],
      mysql="MySQL: the same BETWEEN works for DATE columns."),

    P("E18", "First work anniversary",
      "From the employees table, return name, join_date and first_anniversary, the date one year after "
      "join_date, for employees in department 1 (dept_id = 1).",
      "hr", ["employees"],
      [("Ketaki Jadhav joined 2024-03-16", "Ketaki Jadhav | 2024-03-16 | 2025-03-16", "Same day, next year."),
       ("Jignesh Desai joined 2019-08-03", "Jignesh Desai | 2019-08-03 | 2020-08-03", "One year later."),
       ("Anurag Tiwari, dept 2", "(not returned)", "Not in department 1.")],
      ["A date modifier can add years.",
       "Write it as text with a plus sign.",
       "date(join_date, '+1 year')."],
      """
SELECT name, join_date, date(join_date, '+1 year') AS first_anniversary
FROM employees
WHERE dept_id = 1;
""",
      "date(d, '+1 year') moves the date to the same day next year. For 29 February SQLite rolls over to 1 March "
      "of the next year.",
      "Using '+365 days', which lands a day early when the year contains 29 February.",
      ["E9", "H9"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATE_ADD(join_date, INTERVAL 1 YEAR) (it gives 28 February for 29 February)."),

    P("E19", "First and last lesson",
      "From the lessons_done table, return each learner_id with first_lesson (earliest done_on) and last_lesson "
      "(latest done_on).",
      "elearning", ["lessons_done"],
      [("learner 1: lessons on 04-05, 04-06, 05-07, 06-07 (2024)", "1 | 2024-04-05 | 2024-06-07",
        "MIN and MAX of the dates."),
       ("learner 4: 2024-05-20 and 2024-06-20", "4 | 2024-05-20 | 2024-06-20", "Two lessons a month apart."),
       ("learner 6: no lessons", "(not returned)", "Only learners in lessons_done appear.")],
      ["One row per learner.",
       "Date text in YYYY-MM-DD form sorts in time order.",
       "GROUP BY learner_id with MIN(done_on) and MAX(done_on)."],
      """
SELECT learner_id, MIN(done_on) AS first_lesson, MAX(done_on) AS last_lesson
FROM lessons_done
GROUP BY learner_id;
""",
      "Because ISO dates sort like numbers, MIN gives the first activity and MAX the last activity of each learner.",
      "Sorting with ORDER BY and LIMIT 1, which gives one learner instead of one row per learner.",
      ["M7", "E15"],
      [("h1", ""), ("h2", "")],
      mysql="MySQL: the same query works."),

    P("E20", "Pharmacy sales per month",
      "From the pharmacy_bills table, return each month of bill_date (text like '2024-06') as month and the total "
      "amount billed in it as total. Order by month.",
      "hospital", ["pharmacy_bills"],
      [("bills 5 (2024-06-28, 1200) and 7 (2024-06-08, 2870)", "2024-06 | 4070.0", "Both June 2024 bills add up."),
       ("bill 6 on 2024-03-30, 420", "2024-03 | 420.0", "March 2024 comes first."),
       ("bills 3 (2025-06-18, 420) and 4 (2025-06-06, 250)", "2025-06 | 670.0", "June 2025 is a different month from "
        "June 2024.")],
      ["Group by the year and month together.",
       "strftime makes a 'YYYY-MM' text.",
       "strftime('%Y-%m', bill_date) AS month, SUM(amount), GROUP BY month ORDER BY month."],
      """
SELECT strftime('%Y-%m', bill_date) AS month, SUM(amount) AS total
FROM pharmacy_bills
GROUP BY month
ORDER BY month;
""",
      "This is the basic monthly report: make a month key, group by it, aggregate, and sort by the key.",
      "Grouping by strftime('%m', bill_date), which adds June 2024 and June 2025 together.",
      ["E5", "M3"],
      [("h1", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATE_FORMAT(bill_date, '%Y-%m')."),

    # ------------------------------------------------------------------ MEDIUM
    P("M1", "Carts added in March",
      "The added_on column in the carts table holds a date and a time. Return customer_id, product_id and "
      "added_on for every cart row added in March 2025 (from 1 March to 31 March, the whole of 31 March "
      "included).",
      "shop", ["carts"],
      [("customer 2 added at 2025-03-14 16:13:54", "2 | 8 | 2025-03-14 16:13:54", "Inside March."),
       ("customer 6 added at 2025-03-25 22:49:23", "6 | 4 | 2025-03-25 22:49:23", "Late in the evening, still "
        "March."),
       ("a row at 2025-03-31 18:00:00", "returned", "added_on <= '2025-03-31' would miss it, because the text "
        "'2025-03-31 18:00:00' is greater than '2025-03-31'.")],
      ["Comparing a datetime text with a plain date text has a trap at the upper end.",
       "Either compare only the date part, or use a 'less than the next day' bound.",
       "WHERE date(added_on) BETWEEN '2025-03-01' AND '2025-03-31'."],
      """
SELECT customer_id, product_id, added_on
FROM carts
WHERE date(added_on) BETWEEN '2025-03-01' AND '2025-03-31';
""",
      "date(added_on) cuts off the time, so both end days are fully included. The other safe form is added_on >= "
      "'2025-03-01' AND added_on < '2025-04-01'.",
      "Writing added_on BETWEEN '2025-03-01' AND '2025-03-31': any row on 31 March after midnight is lost.",
      ["E17", "M2"],
      [("h1", SHOP_CART + "(1, 1, '2025-03-01 00:05:00'), (1, 2, '2025-03-31 18:00:00'), "
              "(1, 3, '2025-02-28 23:59:00'), (1, 4, '2025-04-01 00:01:00');"),
       ("h2", ""), ("h3", "")],
      mysql="MySQL: WHERE DATE(added_on) BETWEEN '2025-03-01' AND '2025-03-31', or added_on < '2025-04-01'."),

    P("M2", "One week of orders by status",
      "From the orders table, take the orders placed from 2025-01-21 to 2025-01-27, both days fully included "
      "(order_time has a time part). Return each status with the number of such orders as orders and their total "
      "amount as amount. Order by status.",
      "food", ["orders"],
      [("order 7 at 2025-01-21 10:05:29, cancelled, 840", "cancelled | 1 | 840.0", "The first day counts."),
       ("orders 8 (2025-01-25, 1609) and 9 (2025-01-27 18:45:30, 499), delivered", "delivered | 2 | 2108.0",
        "Order 9 is on the last day in the evening and must be included."),
       ("order 10 on 2025-03-28", "(not counted)", "Outside the week.")],
      ["The week has a datetime column, so mind the last day.",
       "Compare the date part only, then group.",
       "WHERE date(order_time) BETWEEN '2025-01-21' AND '2025-01-27' GROUP BY status ORDER BY status."],
      """
SELECT status, COUNT(*) AS orders, SUM(amount) AS amount
FROM orders
WHERE date(order_time) BETWEEN '2025-01-21' AND '2025-01-27'
GROUP BY status
ORDER BY status;
""",
      "date(order_time) turns every timestamp into a day, so BETWEEN includes both whole end days. The rest is a "
      "normal grouped report.",
      "Writing order_time BETWEEN '2025-01-21' AND '2025-01-27', which drops order 9 at 18:45 on the 27th.",
      ["M1", "H10"],
      [("h1", FOOD_ORD + "(901, 1, 1, 1, '2025-01-20 23:59:00', 100.0, 'delivered'), "
              "(902, 1, 1, 1, '2025-01-28 00:01:00', 200.0, 'delivered'), "
              "(903, 1, 1, 1, '2025-01-27 23:30:00', 300.0, 'pending');"),
       ("h3", "")],
      ordered=True,
      mysql="MySQL: WHERE DATE(order_time) BETWEEN '2025-01-21' AND '2025-01-27'."),

    P("M3", "Monthly UPI report",
      "Using only transactions with status 'success', return each month of txn_time (text like '2024-10') as "
      "month, the number of transactions as txns and their total amount as total. Order by month.",
      "upi", ["transactions"],
      [("txns 5, 6 and 7 in October 2024: 29177, 7196, 14937", "2024-10 | 3 | 51310.0", "All three are successful."),
       ("txns 11, 12, 13 in April 2025: 500, 3996, 2000", "2025-04 | 3 | 6496.0", "Three successful transfers."),
       ("txn 4 in July 2024, failed", "(no 2024-07 row)", "Failed transfers are left out, so July has no row.")],
      ["Filter first, then group by month.",
       "The month key comes from strftime.",
       "WHERE status = 'success' GROUP BY strftime('%Y-%m', txn_time) ORDER BY month."],
      """
SELECT strftime('%Y-%m', txn_time) AS month, COUNT(*) AS txns, SUM(amount) AS total
FROM transactions
WHERE status = 'success'
GROUP BY month
ORDER BY month;
""",
      "WHERE removes failed rows before grouping. Each month key then collects its transactions; COUNT and SUM "
      "give the report columns.",
      "Grouping by strftime('%m', txn_time), which merges the same month of different years.",
      ["E20", "H1"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: GROUP BY DATE_FORMAT(txn_time, '%Y-%m')."),

    P("M4", "Weekly revenue",
      "Weeks start on Monday. Using sales joined to products, return week_start (the date of the Monday of the "
      "week of sale_date) and revenue (sum of qty * price) for each week. Order by week_start.",
      "kirana", ["sales", "products"],
      [("bill 1001 on 2025-03-01 (a Saturday)", "counts in week 2025-02-24", "The Monday before 1 March is "
        "24 February."),
       ("bill 1002 on 2025-03-02 (a Sunday)", "also week 2025-02-24", "Sunday is the last day of that week."),
       ("bills on 2025-03-03 (Monday) and 2025-03-05", "week 2025-03-03", "A Monday starts its own week.")],
      ["The 'weekday N' modifier moves forward to the next day with weekday N (or stays).",
       "Go back 6 days first, then forward to Monday (weekday 1).",
       "date(sale_date, '-6 days', 'weekday 1') AS week_start, SUM(s.qty * p.price), GROUP BY and ORDER BY "
       "week_start."],
      """
SELECT date(s.sale_date, '-6 days', 'weekday 1') AS week_start,
       SUM(s.qty * p.price) AS revenue
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY week_start
ORDER BY week_start;
""",
      "'weekday 1' moves forward to the next Monday, or stays if already Monday. Stepping back 6 days first makes "
      "the result the Monday on or before the sale date, which is the week start.",
      "Using date(sale_date, 'weekday 1') alone, which jumps forward to the next Monday, so Saturday 1 March "
      "lands in the week of 3 March.",
      ["M9", "E5"],
      [("h1", ""), ("h3", KIR_SALE + "(9901, 999, 2, '2025-06-10', 'cash');")],
      ordered=True,
      mysql="MySQL: DATE_SUB(sale_date, INTERVAL WEEKDAY(sale_date) DAY) gives the Monday."),

    P("M5", "Average stay per ward",
      "From the admissions table, using only admissions with a discharge_date, return each ward, the number of "
      "such admissions as stays and the average stay in days rounded to 2 decimals as avg_days. Order by ward.",
      "hospital", ["admissions"],
      [("Day Care: 2025-05-28 to 2025-06-05 (8 days), 2024-03-01 to 2024-03-09 (8 days)", "Day Care | 2 | 8.0",
        "Admission 5 has no discharge yet and is left out."),
       ("General: 2025-05-12 to 2025-05-21", "General | 1 | 9.0", "Nine days."),
       ("Private: 2025-02-20 to 2025-02-25", "Private | 1 | 5.0", "Five days.")],
      ["Work out each stay in days first.",
       "Then average it per ward.",
       "ROUND(AVG(julianday(discharge_date) - julianday(admit_date)), 2), WHERE discharge_date IS NOT NULL."],
      """
SELECT ward, COUNT(*) AS stays,
       ROUND(AVG(julianday(discharge_date) - julianday(admit_date)), 2) AS avg_days
FROM admissions
WHERE discharge_date IS NOT NULL
GROUP BY ward
ORDER BY ward;
""",
      "The julianday difference gives each stay in days; AVG inside a GROUP BY averages it per ward. Open "
      "admissions are filtered out so they do not count in stays.",
      "Leaving open admissions in: AVG ignores their NULL length but COUNT(*) still counts them in stays.",
      ["E4", "H5"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: ROUND(AVG(DATEDIFF(discharge_date, admit_date)), 2)."),

    P("M6", "Overdue EMIs",
      "An EMI is overdue on 2024-09-30 if it is unpaid (paid_date is NULL) and its due_date is on or before "
      "2024-09-30. From emi_payments return loan_id, due_date, amount and days_overdue (whole days from due_date "
      "to 2024-09-30). Order by due_date, then loan_id.",
      "banking", ["emi_payments"],
      [("loan 2, due 2024-06-14, unpaid", "2 | 2024-06-14 | 24143.0 | 108", "108 days from 14 June to 30 Sept."),
       ("loan 5, due 2024-09-26, unpaid", "5 | 2024-09-26 | 19442.0 | 4", "Four days overdue."),
       ("loan 6, due 2024-09-28, paid", "(not returned)", "Paid EMIs are not overdue.")],
      ["Two conditions: unpaid, and due by the date.",
       "The days come from a julianday difference with the fixed date.",
       "WHERE paid_date IS NULL AND due_date <= '2024-09-30', and julianday('2024-09-30') - julianday(due_date)."],
      """
SELECT loan_id, due_date, amount,
       CAST(julianday('2024-09-30') - julianday(due_date) AS INTEGER) AS days_overdue
FROM emi_payments
WHERE paid_date IS NULL AND due_date <= '2024-09-30'
ORDER BY due_date, loan_id;
""",
      "paid_date IS NULL finds unpaid EMIs and due_date <= the report date keeps only those already due. An EMI "
      "due exactly on 2024-09-30 is overdue by 0 days.",
      "Writing paid_date = NULL, which is never true, so nothing is returned.",
      ["H5", "M15"],
      [("h1", EMI + "(901, '2024-09-30', NULL, 1000.0), (902, '2024-10-01', NULL, 2000.0);"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATEDIFF('2024-09-30', due_date) AS days_overdue."),

    P("M7", "Active span of each learner",
      "For each learner who has done at least one lesson, return name, first_day (earliest done_on), last_day "
      "(latest done_on) and span_days, the whole number of days from first_day to last_day.",
      "elearning", ["learners", "lessons_done"],
      [("Anirban Ghosh: 2024-04-05 to 2024-06-07", "Anirban Ghosh | 2024-04-05 | 2024-06-07 | 63", "63 days "
        "between his first and last lesson."),
       ("Sayan Mukherjee: 2024-04-30 and 2024-05-31", "Sayan Mukherjee | 2024-04-30 | 2024-05-31 | 31",
        "31 days."),
       ("Prasanta Behera: no lessons", "(not returned)", "Learners without lessons are not listed.")],
      ["Join learners to their lessons and group per learner.",
       "MIN and MAX give the first and last days.",
       "CAST(julianday(MAX(d.done_on)) - julianday(MIN(d.done_on)) AS INTEGER) with GROUP BY l.learner_id, l.name."],
      """
SELECT l.name, MIN(d.done_on) AS first_day, MAX(d.done_on) AS last_day,
       CAST(julianday(MAX(d.done_on)) - julianday(MIN(d.done_on)) AS INTEGER) AS span_days
FROM learners l
JOIN lessons_done d ON d.learner_id = l.learner_id
GROUP BY l.learner_id, l.name;
""",
      "The inner join keeps only learners with lessons. MIN and MAX of the dates are the first and last activity, "
      "and julianday turns their gap into days.",
      "Grouping by name only, which merges two different learners who share a name.",
      ["E19", "M14"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATEDIFF(MAX(d.done_on), MIN(d.done_on)) AS span_days."),

    P("M8", "Active viewers per month",
      "From the watch_history table, return each month of watched_on (text like '2025-02') as month and the "
      "number of different users who watched something that month as active_users. Order by month.",
      "streaming", ["watch_history"],
      [("February 2025: user 2 once, user 4 twice", "2025-02 | 2", "User 4 counts once."),
       ("June 2024: users 5 and 2", "2024-06 | 2", "Two different users."),
       ("March 2024: user 4", "2024-03 | 1", "The first month in the order.")],
      ["Active users are distinct people, not rows.",
       "Group by the month key.",
       "COUNT(DISTINCT user_id) with GROUP BY strftime('%Y-%m', watched_on)."],
      """
SELECT strftime('%Y-%m', watched_on) AS month, COUNT(DISTINCT user_id) AS active_users
FROM watch_history
GROUP BY month
ORDER BY month;
""",
      "A monthly-active-users report counts each person once per month, so COUNT(DISTINCT user_id) is needed.",
      "Using COUNT(*), which counts viewing rows (3 in February 2025) instead of users (2).",
      ["H7", "E8"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: GROUP BY DATE_FORMAT(watched_on, '%Y-%m')."),

    P("M9", "Confirmed vs not, by month",
      "From the bookings table, return each travel month (text like '2024-10') as month, the number of bookings "
      "with status 'CNF' as confirmed, and the number with any other status as not_confirmed. Order by month.",
      "trains", ["bookings"],
      [("October 2024: 9 bookings, 4 of them CNF", "2024-10 | 4 | 5", "The WL and RAC bookings are not confirmed."),
       ("April 2024: Jonali Bora and Barnali Gogoi, both CNF", "2024-04 | 2 | 0", "No unconfirmed rows."),
       ("February 2025: Shalini Tiwari, CNF", "2025-02 | 1 | 0", "One confirmed booking.")],
      ["One row per month, two counts side by side.",
       "A CASE inside SUM counts only matching rows.",
       "SUM(CASE WHEN status = 'CNF' THEN 1 ELSE 0 END) and the opposite, grouped by strftime('%Y-%m', travel_date)."],
      """
SELECT strftime('%Y-%m', travel_date) AS month,
       SUM(CASE WHEN status = 'CNF' THEN 1 ELSE 0 END) AS confirmed,
       SUM(CASE WHEN status = 'CNF' THEN 0 ELSE 1 END) AS not_confirmed
FROM bookings
GROUP BY month
ORDER BY month;
""",
      "Conditional aggregation turns one grouped query into a small pivot: each SUM(CASE ...) counts only the rows "
      "that match its condition within the month.",
      "Writing status <> 'CNF' in WHERE, which removes the confirmed rows from the confirmed count too.",
      ["M4", "M3"],
      [("h1", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATE_FORMAT(travel_date, '%Y-%m'); SUM(status = 'CNF') also works there."),

    P("M10", "Joiners per financial year",
      "The Indian financial year runs from 1 April to 31 March; call it by the year it starts in (1 April 2024 to "
      "31 March 2025 is 2024). From employees, return fy_start (as text like '2024') and the number of employees "
      "who joined in that financial year as joined. Order by fy_start.",
      "hr", ["employees"],
      [("Ketaki Jadhav joined 2024-03-16", "counts in 2023", "March belongs to the year that started the April "
        "before."),
       ("Sangeetha Murugan joined 2020-04-11", "counts in 2020", "April starts a new financial year."),
       ("Gurleen Gill 2025-01-16 and Shwetha Kamath 2023-08-31", "both count in their FY (2024 and 2023)",
        "January 2025 is still in FY 2024.")],
      ["Shift every date back so April lines up with January.",
       "After moving back three months, the calendar year is the financial year.",
       "strftime('%Y', date(join_date, '-3 months')) AS fy_start."],
      """
SELECT strftime('%Y', date(join_date, '-3 months')) AS fy_start, COUNT(*) AS joined
FROM employees
GROUP BY fy_start
ORDER BY fy_start;
""",
      "Moving a date back three months maps April to January and March to December of the year before, so the "
      "shifted calendar year is exactly the financial year it belongs to.",
      "Grouping by the calendar year, which puts January to March joiners into the wrong financial year.",
      ["H3", "E7"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: YEAR(DATE_SUB(join_date, INTERVAL 3 MONTH)) AS fy_start."),

    P("M11", "Students with repeat offers",
      "For each student (roll_no) with at least 2 offers, return roll_no, the number of offers as offers, the "
      "earliest offer_date as first_offer and days_between, the whole number of days from their earliest to their "
      "latest offer_date.",
      "placements", ["offers"],
      [("21EC001: offers on 2024-08-13, 2024-11-06, 2024-12-04, 2025-04-28", "21EC001 | 4 | 2024-08-13 | 258",
        "258 days from the first offer to the last."),
       ("22ME002: 2024-11-21 and 2024-12-13", "22ME002 | 2 | 2024-11-21 | 22", "Exactly two offers count."),
       ("22ME001: one offer", "(not returned)", "Only one offer.")],
      ["Group by student and keep groups with 2 or more rows.",
       "HAVING filters groups.",
       "HAVING COUNT(*) >= 2, and julianday(MAX(offer_date)) - julianday(MIN(offer_date))."],
      """
SELECT roll_no, COUNT(*) AS offers, MIN(offer_date) AS first_offer,
       CAST(julianday(MAX(offer_date)) - julianday(MIN(offer_date)) AS INTEGER) AS days_between
FROM offers
GROUP BY roll_no
HAVING COUNT(*) >= 2;
""",
      "GROUP BY makes one row per student, HAVING keeps students with at least two offers, and the julianday "
      "difference of MAX and MIN gives the span in days.",
      "Putting COUNT(*) >= 2 in WHERE, which is an error because WHERE runs before grouping.",
      ["M7", "H8"],
      [("h1", ""), ("h2", "")],
      mysql="MySQL: DATEDIFF(MAX(offer_date), MIN(offer_date))."),

    P("M12", "Runs per month",
      "Join batting to matches and return each month of match_date (text like '2025-05') as month and the total "
      "runs scored in that month as runs. Order by month.",
      "cricket", ["batting", "matches"],
      [("match 1 (2024-04-30): 42 + 50", "2024-04 | 92", "Both innings of the April match."),
       ("matches 5 (2025-05-14) and 6 (2025-05-22): 4 + 13 + 14 + 5", "2025-05 | 36", "Two matches in May 2025."),
       ("match 2 (2024-05-16): 36 + 12", "2024-05 | 48", "One match in May 2024.")],
      ["The date lives in matches, the runs in batting.",
       "Join them, then group by the month key.",
       "JOIN matches m ON m.match_id = b.match_id, GROUP BY strftime('%Y-%m', m.match_date)."],
      """
SELECT strftime('%Y-%m', m.match_date) AS month, SUM(b.runs) AS runs
FROM batting b
JOIN matches m ON m.match_id = b.match_id
GROUP BY month
ORDER BY month;
""",
      "Each batting row gets its match date through the join; then the usual month key groups the runs.",
      "Using a LEFT JOIN: batting rows whose match is missing would form a NULL month row.",
      ["E20", "H8"],
      [("h1", ""), ("h3", BAT + "(999, 1, 40, 30);")],
      ordered=True,
      mysql="MySQL: GROUP BY DATE_FORMAT(m.match_date, '%Y-%m')."),

    P("M13", "Quick returns",
      "Join returns to orders and return order_id, product_id, order_date, return_date and days_after (whole days "
      "from order_date to return_date) for returns made within 7 days of the order (7 days included).",
      "shop", ["returns", "orders"],
      [("order 5010: ordered 2025-06-28, returned 2025-07-01", "5010 | 5 | 2025-06-28 | 2025-07-01 | 3",
        "Three days, inside the window."),
       ("order 5007: 2024-10-12 to 2024-10-16", "5007 | 4 | 2024-10-12 | 2024-10-16 | 4", "Four days."),
       ("order 5001: 2024-02-03 to 2024-02-11", "(not returned)", "Eight days is too late.")],
      ["The order date is in orders, the return date in returns.",
       "Compute the gap with julianday and filter on it.",
       "WHERE julianday(r.return_date) - julianday(o.order_date) <= 7."],
      """
SELECT r.order_id, r.product_id, o.order_date, r.return_date,
       CAST(julianday(r.return_date) - julianday(o.order_date) AS INTEGER) AS days_after
FROM returns r
JOIN orders o ON o.order_id = r.order_id
WHERE julianday(r.return_date) - julianday(o.order_date) <= 7;
""",
      "The join brings the order date next to the return date. The julianday difference is the gap in days, and "
      "<= 7 keeps the seventh day.",
      "Using < 7, which drops a return made exactly 7 days later.",
      ["M6", "H5"],
      [("h1", "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) VALUES "
              "(9901, 1, '2024-01-10', 'UPI', NULL); INSERT INTO returns (order_id, product_id, return_date, reason) "
              "VALUES (9901, 1, '2024-01-17', 'damaged');"),
       ("h3", "")],
      mysql="MySQL: DATEDIFF(r.return_date, o.order_date) <= 7.",
      equivalent={"L4 join: JOIN -> LEFT JOIN": "a return with no matching order gets a NULL order_date, so the "
                  "julianday difference in WHERE is NULL and the row is dropped, exactly as with the inner join."}),

    P("M14", "Lapsed customers",
      "A customer has lapsed if their latest order (any status) was placed before 2025-06-30 minus 90 days "
      "(that is, before 2025-04-01). Return name and last_order (the date part of their latest order_time) for "
      "every lapsed customer who has ordered at least once.",
      "food", ["customers", "orders"],
      [("Navdeep Gill: latest order 2025-03-28", "Navdeep Gill | 2025-03-28", "Before 2025-04-01, so lapsed."),
       ("Sweta Jha: latest order 2024-09-28", "Sweta Jha | 2024-09-28", "Long ago."),
       ("Sirisha Reddy: latest order 2025-04-12", "(not returned)", "Ordered after the cut-off.")],
      ["Find each customer's latest order first.",
       "Compare it with a date computed from 2025-06-30.",
       "GROUP BY customer, HAVING MAX(date(o.order_time)) < date('2025-06-30', '-90 days')."],
      """
SELECT c.name, MAX(date(o.order_time)) AS last_order
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
HAVING MAX(date(o.order_time)) < date('2025-06-30', '-90 days');
""",
      "MAX gives the last activity per customer. date('2025-06-30', '-90 days') is 2025-04-01, and HAVING keeps "
      "customers whose last order is before it.",
      "Filtering orders with WHERE order_time < '2025-04-01' before grouping, which reports every customer with "
      "any old order, even if they ordered again later.",
      ["M7", "H4"],
      [("h1", FOOD_ORD + "(901, 7, 1, 1, '2025-04-01 08:00:00', 100.0, 'delivered'), "
              "(902, 8, 1, 1, '2025-03-31 21:00:00', 100.0, 'pending');"),
       ("h2", ""), ("h3", "")],
      mysql="MySQL: HAVING MAX(DATE(o.order_time)) < DATE_SUB('2025-06-30', INTERVAL 90 DAY).",
      equivalent={"L3 join: JOIN -> LEFT JOIN": "a customer with no orders has MAX(...) = NULL, and NULL < date is "
                  "not true, so HAVING drops them; the result is the same as the inner join."}),

    P("M15", "Subscriptions live on New Year's Day",
      "A subscription is live on a date if start_date is on or before it and end_date is NULL (still running) or "
      "on or after it. Return user_id, plan, start_date and end_date of subscriptions live on 2025-01-01.",
      "streaming", ["subscriptions"],
      [("user 1 premium from 2024-03-23, no end", "1 | premium | 2024-03-23 | NULL", "Started before and never "
        "ended."),
       ("user 6 premium 2024-04-16 to 2024-10-15", "(not returned)", "Ended before New Year."),
       ("user 2 basic from 2025-02-07", "(not returned)", "Started after New Year.")],
      ["Two date conditions plus a NULL case.",
       "An open end date means 'still active'.",
       "start_date <= '2025-01-01' AND (end_date IS NULL OR end_date >= '2025-01-01')."],
      """
SELECT user_id, plan, start_date, end_date
FROM subscriptions
WHERE start_date <= '2025-01-01'
  AND (end_date IS NULL OR end_date >= '2025-01-01');
""",
      "A period covers a date when it starts on or before it and ends on or after it. The IS NULL branch treats "
      "a missing end as 'still running'; the brackets keep the OR from swallowing the start condition.",
      "Dropping the brackets: start_date <= x AND end_date IS NULL OR end_date >= x also returns plans that start "
      "after the date.",
      ["M6", "H7"],
      [("h1", SUBS + "(901, 'basic', '2025-01-01', '2025-03-31', 149.0), (902, 'basic', '2025-01-02', NULL, 149.0), "
              "(903, 'basic', '2024-10-01', '2025-01-01', 149.0), (904, 'basic', '2024-10-01', '2024-12-31', 149.0);"),
       ("h2", ""), ("h3", "")],
      mysql="MySQL: the same comparisons work on DATE columns."),

    P("M16", "When does the loan end",
      "For every loan with status 'active', return loan_id, start_date, tenure_months and last_emi, the date "
      "tenure_months months after start_date. Order by last_emi, then loan_id.",
      "banking", ["loans"],
      [("loan 6: 2024-07-28, 12 months", "6 | 2024-07-28 | 12 | 2025-07-28", "Twelve months later."),
       ("loan 5: 2024-07-26, 36 months", "5 | 2024-07-26 | 36 | 2027-07-26", "Three years later."),
       ("loan 3, closed", "(not returned)", "Only active loans.")],
      ["The number of months comes from a column, so build the modifier text.",
       "Join '+', the number and ' months' with ||.",
       "date(start_date, '+' || tenure_months || ' months') AS last_emi."],
      """
SELECT loan_id, start_date, tenure_months,
       date(start_date, '+' || tenure_months || ' months') AS last_emi
FROM loans
WHERE status = 'active'
ORDER BY last_emi, loan_id;
""",
      "A modifier is just text, so it can be built from a column: '+' || 12 || ' months' becomes '+12 months'.",
      "Writing date(start_date, '+tenure_months months'), which SQLite cannot read and returns NULL.",
      ["E9", "E18"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: DATE_ADD(start_date, INTERVAL tenure_months MONTH)."),

    P("M17", "Visits by day name",
      "From the appointments table, return each weekday number of appt_date (0 = Sunday up to 6 = Saturday) as "
      "dow, its three-letter name ('Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat') as day_name and the number of "
      "appointments as appointments. Order by dow.",
      "hospital", ["appointments"],
      [("appts 2 (2024-07-03) and 9 (2025-01-01), both Wednesdays", "3 | Wed | 2", "Two Wednesday appointments."),
       ("appts 1 (2024-01-21), 5 (2024-07-28): Sundays", "0 | Sun | 2", "Sunday is 0 and comes first."),
       ("appt 8 on 2024-12-31, a Tuesday, and appt 12 on 2025-02-11, a Tuesday", "2 | Tue | 2", "Two Tuesdays.")],
      ["Get the weekday number, then map it to a name.",
       "A CASE on the number gives the label.",
       "CASE strftime('%w', appt_date) WHEN '0' THEN 'Sun' ... END, GROUP BY dow ORDER BY dow."],
      """
SELECT strftime('%w', appt_date) AS dow,
       CASE strftime('%w', appt_date)
         WHEN '0' THEN 'Sun' WHEN '1' THEN 'Mon' WHEN '2' THEN 'Tue' WHEN '3' THEN 'Wed'
         WHEN '4' THEN 'Thu' WHEN '5' THEN 'Fri' ELSE 'Sat' END AS day_name,
       COUNT(*) AS appointments
FROM appointments
GROUP BY dow
ORDER BY dow;
""",
      "SQLite has no day-name format, so a CASE maps '0'..'6' to names. Sorting by the number keeps Sunday to "
      "Saturday order, which sorting by name would not.",
      "Ordering by day_name, which gives Fri, Mon, Sat, Sun ... (alphabetical, not weekly).",
      ["E3", "E16"],
      [("h1", ""), ("h2", "")],
      ordered=True,
      mysql="MySQL: DATE_FORMAT(appt_date, '%a') gives the short day name directly."),

    P("M18", "First and last payment sent",
      "For each user who sent at least one successful transaction, return name, first_sent (date of their "
      "earliest successful sent txn_time), last_sent (date of the latest) and sent (number of successful "
      "transactions sent).",
      "upi", ["users", "transactions"],
      [("Harsha Reddy sent txns 3, 7, 12, 14 (txn 8 failed)", "Harsha Reddy | 2024-05-22 | 2025-06-28 | 4",
        "The failed transfer is ignored."),
       ("Sanket Gaikwad sent txns 5, 6, 9", "Sanket Gaikwad | 2024-10-04 | 2025-02-08 | 3", "Three successful "
        "sends."),
       ("Chaitra Shetty: txn 4 and 10 failed, txn 13 succeeded", "Chaitra Shetty | 2025-04-15 | 2025-04-15 | 1",
        "Only one successful send.")],
      ["Join users to the transactions they sent.",
       "Keep only successful rows, then take MIN, MAX and COUNT.",
       "JOIN transactions t ON t.sender_id = u.user_id AND t.status = 'success', GROUP BY u.user_id, u.name."],
      """
SELECT u.name, date(MIN(t.txn_time)) AS first_sent, date(MAX(t.txn_time)) AS last_sent, COUNT(*) AS sent
FROM users u
JOIN transactions t ON t.sender_id = u.user_id AND t.status = 'success'
GROUP BY u.user_id, u.name;
""",
      "The join pairs each user with the transfers they sent; MIN and MAX of the timestamps give the first and "
      "last activity and date() strips the time.",
      "Forgetting the status test, so a failed transfer (like Chaitra Shetty's txn 4 in July 2024) becomes her "
      "first sent date.",
      ["E15", "H10"],
      [("h1", ""), ("h3", "")],
      mysql="MySQL: DATE(MIN(t.txn_time)) works the same."),

    P("M19", "Weekend vs weekday sales",
      "Using sales joined to products, return day_type ('weekend' for Saturday and Sunday, 'weekday' otherwise), "
      "the number of different bills as bills and revenue (sum of qty * price). Order by day_type.",
      "kirana", ["sales", "products"],
      [("bills 1001 (2025-03-01, Sat) and 1002 (2025-03-02, Sun)", "weekend | 2 | 562.0", "Both bills are on the "
        "weekend."),
       ("bills 1003 to 1005 (Mon and Wed)", "weekday | 3 | 5478.0", "Three weekday bills."),
       ("bill 1003: 1 curd at 50 and 6 rice at 650", "adds 3950 to weekday revenue", "qty times price.")],
      ["Label each sale first, then group by the label.",
       "strftime('%w') gives '0' for Sunday and '6' for Saturday.",
       "CASE WHEN strftime('%w', s.sale_date) IN ('0', '6') THEN 'weekend' ELSE 'weekday' END."],
      """
SELECT CASE WHEN strftime('%w', s.sale_date) IN ('0', '6') THEN 'weekend' ELSE 'weekday' END AS day_type,
       COUNT(DISTINCT s.bill_no) AS bills,
       SUM(s.qty * p.price) AS revenue
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY day_type
ORDER BY day_type;
""",
      "The CASE turns each date into a label, and grouping by the label gives two rows. COUNT(DISTINCT bill_no) "
      "counts bills, not lines.",
      "Writing IN (0, 6) with numbers: strftime returns text, so no day is a weekend.",
      ["M17", "M4"],
      [("h1", KIR_SALE + "(9901, 999, 1, '2025-03-08', 'cash');"), ("h2", "")],
      ordered=True,
      mysql="MySQL: CASE WHEN DAYOFWEEK(s.sale_date) IN (1, 7) THEN 'weekend' ELSE 'weekday' END."),

    P("M20", "Lessons in the signup month",
      "For each learner who did at least one lesson in the same calendar month they signed up, return name and "
      "the number of lessons done in that month as lessons.",
      "elearning", ["learners", "lessons_done"],
      [("Anirban Ghosh signed up 2024-04-04; lessons on 04-05 and 04-06", "Anirban Ghosh | 2", "Two April "
        "lessons; the May and June ones do not count."),
       ("Harjeet Grewal signed up 2024-05-30; lesson on 2024-05-31", "Harjeet Grewal | 1", "Just in time."),
       ("Reshma Varghese signed up in April, first lesson in May", "(not returned)", "No lesson in the signup "
        "month.")],
      ["Match each lesson's month with the learner's signup month.",
       "Put the month test in the join condition.",
       "JOIN lessons_done d ON d.learner_id = l.learner_id AND strftime('%Y-%m', d.done_on) = "
       "strftime('%Y-%m', l.signup_date)."],
      """
SELECT l.name, COUNT(*) AS lessons
FROM learners l
JOIN lessons_done d
  ON d.learner_id = l.learner_id
 AND strftime('%Y-%m', d.done_on) = strftime('%Y-%m', l.signup_date)
GROUP BY l.learner_id, l.name;
""",
      "Comparing the 'YYYY-MM' keys keeps only lessons in the signup month. The inner join drops learners with no "
      "such lesson.",
      "Comparing strftime('%m', ...) only, which matches April 2024 with April 2025.",
      ["H2", "M7"],
      [("h1", ""), ("h2", "")],
      mysql="MySQL: DATE_FORMAT(d.done_on, '%Y-%m') = DATE_FORMAT(l.signup_date, '%Y-%m')."),

    # ------------------------------------------------------------------ HARD
    P("H1", "Month-over-month change",
      "Using successful transactions only, build a monthly total of amount (month as text like '2024-04'). Return "
      "month, total, prev_total (the total of the calendar month just before, NULL if that month had no "
      "successful transactions) and change (total - prev_total, NULL when prev_total is NULL). Order by month.",
      "upi", ["transactions"],
      [("2024-04 total 500; 2024-03 total 4958", "2024-04 | 500.0 | 4958.0 | -4458.0", "March is the month just "
        "before April."),
       ("2024-05 total 14761; April 500", "2024-05 | 14761.0 | 500.0 | 14261.0", "A big rise."),
       ("2024-10 total 51310; no success in 2024-09", "2024-10 | 51310.0 | NULL | NULL", "The previous calendar "
        "month is September, not the previous row (May).")],
      ["First make the monthly totals in a CTE.",
       "Join the CTE to itself, matching each month with the month before it.",
       "LEFT JOIN m prev ON prev.month = strftime('%Y-%m', date(cur.month || '-01', '-1 month'))."],
      """
WITH m AS (
  SELECT strftime('%Y-%m', txn_time) AS month, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY month
)
SELECT cur.month, cur.total, prev.total AS prev_total, cur.total - prev.total AS change
FROM m cur
LEFT JOIN m prev ON prev.month = strftime('%Y-%m', date(cur.month || '-01', '-1 month'))
ORDER BY cur.month;
""",
      "The CTE gives one row per month. Turning '2024-04' into '2024-04-01' lets date() step back one month, and "
      "the self join finds that month's total. A LEFT JOIN keeps months whose previous month is missing.",
      "Using LAG(total) over the months, which compares with the previous row even when months in between had no "
      "transactions (October would be compared with May).",
      ["M3", "H6"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATE_FORMAT(DATE_SUB(STR_TO_DATE(CONCAT(cur.month, '-01'), '%Y-%m-%d'), INTERVAL 1 MONTH), "
            "'%Y-%m')."),

    P("H2", "Next-month retention",
      "For each signup month (text like '2024-04'), return signup_month, signed_up (the number of learners who "
      "signed up that month) and retained (how many of them did at least one lesson in the calendar month right "
      "after their signup month). Order by signup_month.",
      "elearning", ["learners", "lessons_done"],
      [("April 2024: learners 1, 2, 4, 5; all four did a lesson in May 2024", "2024-04 | 4 | 4", "Every April "
        "sign-up came back in May."),
       ("May 2024: learner 3; lessons on 2024-05-31 and in July, none in June", "2024-05 | 1 | 0", "Skipping a "
        "month does not count."),
       ("February 2024: learner 6, no lessons", "2024-02 | 1 | 0", "Signed up but never active.")],
      ["Work out each learner's signup month and the month after it.",
       "LEFT JOIN lessons in that next month so learners with none stay in the count.",
       "date(signup_date, 'start of month', '+1 month'); COUNT(DISTINCT l.learner_id) and COUNT(DISTINCT "
       "d.learner_id)."],
      """
SELECT strftime('%Y-%m', l.signup_date) AS signup_month,
       COUNT(DISTINCT l.learner_id) AS signed_up,
       COUNT(DISTINCT d.learner_id) AS retained
FROM learners l
LEFT JOIN lessons_done d
  ON d.learner_id = l.learner_id
 AND strftime('%Y-%m', d.done_on) = strftime('%Y-%m', date(l.signup_date, 'start of month', '+1 month'))
GROUP BY signup_month
ORDER BY signup_month;
""",
      "'start of month' then '+1 month' gives the first day of the next month safely. The LEFT JOIN keeps every "
      "learner; COUNT(DISTINCT d.learner_id) counts only those with a matching lesson, once each.",
      "Writing date(signup_date, '+1 month') without 'start of month': 31 January + 1 month is 3 March in "
      "SQLite, so February is skipped.",
      ["M20", "H7"],
      [("h1", LEARNER + "(901, 'Tara Sen', 'Goa', '2024-01-31'); "
              + LESSON + "(901, 1, '2024-02-10'), (901, 2, '2024-02-12'), (1, 9, '2024-05-25');"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATE_FORMAT(DATE_ADD(l.signup_date, INTERVAL 1 MONTH), '%Y-%m') (MySQL clamps to the month "
            "end, so 'start of month' is not needed there)."),

    P("H3", "Revenue by financial year",
      "Group orders by Indian financial year (1 April to 31 March), labelled like '2024-25' for 1 April 2024 to "
      "31 March 2025. Using orders joined to order_items, return fy, the number of different orders as orders and "
      "revenue (sum of qty * price from order_items). Order by fy.",
      "shop", ["orders", "order_items"],
      [("order 5001 on 2024-02-03", "counts in 2023-24", "February 2024 is still in the year that began April "
        "2023."),
       ("order 5002 on 2024-04-21", "counts in 2024-25", "April starts the new financial year."),
       ("orders 5009 and 5010 in June 2025", "2025-26 | 2 | 3298.0", "899 + 2399.")],
      ["Decide the starting year: the calendar year from April, the year before for January to March.",
       "Build the label from the starting year and the last two digits of the next year.",
       "CASE WHEN CAST(strftime('%m', o.order_date) AS INTEGER) >= 4 THEN ... ELSE ... END, with substr(year + 1, 3)."],
      """
SELECT CASE WHEN CAST(strftime('%m', o.order_date) AS INTEGER) >= 4
            THEN strftime('%Y', o.order_date) || '-' || substr(strftime('%Y', o.order_date) + 1, 3)
            ELSE (strftime('%Y', o.order_date) - 1) || '-' || substr(strftime('%Y', o.order_date), 3)
       END AS fy,
       COUNT(DISTINCT o.order_id) AS orders,
       SUM(oi.qty * oi.price) AS revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY fy
ORDER BY fy;
""",
      "Months 4 to 12 belong to the year that started that April; months 1 to 3 to the year before. strftime('%Y') "
      "+ 1 is a number, and substr(..., 3) keeps its last two digits for the label. Orders repeat across item "
      "lines, so they are counted with DISTINCT.",
      "Comparing strftime('%m', ...) >= '4' as text: '10', '11' and '12' are less than '4', so October to "
      "December land in the wrong year.",
      ["M10", "H8"],
      [("h1", "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) VALUES "
              "(9901, 1, '2025-03-31', 'UPI', NULL), (9902, 1, '2025-04-01', 'UPI', NULL), "
              "(9903, 1, '2025-05-05', 'UPI', NULL);"
              " INSERT INTO order_items (order_id, product_id, qty, price) VALUES (9901, 1, 1, 100.0), "
              "(9902, 1, 1, 200.0);"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: CONCAT(YEAR(DATE_SUB(o.order_date, INTERVAL 3 MONTH)), '-', "
            "RIGHT(YEAR(DATE_SUB(o.order_date, INTERVAL 3 MONTH)) + 1, 2)) builds the same label."),

    P("H4", "Longest gap between orders",
      "For each customer with at least two orders, find the longest gap in days between two consecutive orders "
      "(using the date part of order_time). Return name and longest_gap. Order by longest_gap from largest to "
      "smallest, then by customer_id.",
      "food", ["orders", "customers"],
      [("Sweta Jha: 2024-06-22, 2024-08-16, 2024-09-28", "Sweta Jha | 55", "Gaps of 55 and 43 days; the longest "
        "is 55."),
       ("Navdeep Gill: 08-20, 08-30 (2024), 01-21, 01-27, 03-28 (2025)", "Navdeep Gill | 144", "30 Aug 2024 to "
        "21 Jan 2025 is 144 days."),
       ("Sirisha Reddy: one order", "(not returned)", "No gap with a single order.")],
      ["Pair each order with the same customer's previous order.",
       "LAG(...) OVER (PARTITION BY customer_id ORDER BY order_time) gives the previous date.",
       "Compute julianday(day) - julianday(prev_day), drop rows with no previous order, take MAX per customer."],
      """
WITH d AS (
  SELECT customer_id, date(order_time) AS day,
         LAG(date(order_time)) OVER (PARTITION BY customer_id ORDER BY order_time) AS prev_day
  FROM orders
)
SELECT c.name, MAX(CAST(julianday(d.day) - julianday(d.prev_day) AS INTEGER)) AS longest_gap
FROM d
JOIN customers c ON c.customer_id = d.customer_id
WHERE d.prev_day IS NOT NULL
GROUP BY c.customer_id, c.name
ORDER BY longest_gap DESC, c.customer_id;
""",
      "LAG looks one row back inside each customer's orders in time order, so every order knows the previous "
      "order date. The first order has no previous one and is filtered out; MAX of the gaps is the longest.",
      "Using MAX(day) - MIN(day), which is the whole active span, not the longest single gap.",
      ["M14", "M7"],
      [("h1", FOOD_ORD + "(901, 999, 1, 1, '2024-01-01 10:00:00', 100.0, 'delivered'), "
              "(902, 999, 1, 1, '2024-12-01 10:00:00', 100.0, 'delivered');"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL 8: the same LAG works; use DATEDIFF(d.day, d.prev_day) for the gap."),

    P("H5", "EMI track record",
      "Report the EMI history of each loan as of 2024-12-31. Return loan_id, on_time (EMIs paid on or before "
      "due_date), late (EMIs paid after due_date), overdue (unpaid EMIs with due_date on or before 2024-12-31; "
      "unpaid EMIs due later are not counted) and days_late (total days late across the late EMIs, 0 if none). "
      "Order by loan_id.",
      "banking", ["emi_payments"],
      [("loan 1: paid 2 days early, 12 days late, on the day", "1 | 2 | 1 | 0 | 12", "Paying on the due date "
        "counts as on time."),
       ("loan 2: one on time, two unpaid (June and July 2024)", "2 | 1 | 0 | 2 | 0", "Both unpaid EMIs are due "
        "before the report date."),
       ("loan 6: paid 2024-09-09 for 2024-08-28, then on time", "6 | 1 | 1 | 0 | 12", "12 days late once.")],
      ["One row per loan with several counts: use SUM(CASE ...).",
       "Unpaid rows have paid_date NULL; comparisons with NULL are not true.",
       "SUM(CASE WHEN paid_date > due_date THEN julianday(paid_date) - julianday(due_date) ELSE 0 END) for the days."],
      """
SELECT loan_id,
       SUM(CASE WHEN paid_date <= due_date THEN 1 ELSE 0 END) AS on_time,
       SUM(CASE WHEN paid_date > due_date THEN 1 ELSE 0 END) AS late,
       SUM(CASE WHEN paid_date IS NULL AND due_date <= '2024-12-31' THEN 1 ELSE 0 END) AS overdue,
       CAST(SUM(CASE WHEN paid_date > due_date
                     THEN julianday(paid_date) - julianday(due_date) ELSE 0 END) AS INTEGER) AS days_late
FROM emi_payments
GROUP BY loan_id
ORDER BY loan_id;
""",
      "Each CASE classifies a row. A NULL paid_date fails both paid_date <= due_date and paid_date > due_date, so "
      "unpaid rows only count in the overdue column, and only if they were already due on the report date.",
      "Counting every unpaid EMI as overdue, including instalments whose due date is still in the future.",
      ["M6", "M13"],
      [("h1", EMI + "(901, '2024-12-31', NULL, 1000.0), (901, '2025-01-01', NULL, 1000.0), "
              "(901, '2024-11-30', '2024-11-30', 1000.0);"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATEDIFF(paid_date, due_date) for the days; SUM(paid_date <= due_date) also works.",
      equivalent={"L5 cmp: > -> >=": "in the days_late sum, an EMI paid exactly on its due date adds "
                  "julianday(paid_date) - julianday(due_date) = 0, so including it changes nothing."}),

    P("H6", "Monthly report with empty months",
      "Report completed appointments for every month from July 2024 to February 2025, including months with none. "
      "Return month (text like '2024-07') and completed (the number of appointments with status 'completed' in "
      "that month, 0 if none). Order by month.",
      "hospital", ["appointments"],
      [("August 2024: appt 6 completed", "2024-08 | 1", "One completed visit."),
       ("October and November 2024: no appointments", "2024-10 | 0", "Empty months still appear, with 0."),
       ("July 2024: appts 2, 3, 4, 5 (no-show or cancelled)", "2024-07 | 0", "None of them is completed.")],
      ["Months with no rows cannot come out of GROUP BY on appointments; you must generate the months.",
       "A recursive CTE can count 0, 1, 2, ... and date() can add that many months.",
       "WITH RECURSIVE n(i) AS (SELECT 0 UNION ALL SELECT i + 1 FROM n WHERE i < 7), then LEFT JOIN appointments "
       "and COUNT(a.appt_id)."],
      """
WITH RECURSIVE n(i) AS (
  SELECT 0
  UNION ALL
  SELECT i + 1 FROM n WHERE i < 7
),
months AS (
  SELECT strftime('%Y-%m', date('2024-07' || '-01', '+' || i || ' months')) AS month FROM n
)
SELECT months.month, COUNT(a.appt_id) AS completed
FROM months
LEFT JOIN appointments a
  ON strftime('%Y-%m', a.appt_date) = months.month AND a.status = 'completed'
GROUP BY months.month
ORDER BY months.month;
""",
      "The recursive CTE makes the numbers 0 to 7, which become the eight months July to February. The LEFT JOIN "
      "keeps every month, and COUNT(a.appt_id) counts only real matches, so empty months show 0.",
      "Using COUNT(*) after the LEFT JOIN, which counts the NULL row and shows 1 for empty months.",
      ["E20", "H1"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL 8: WITH RECURSIVE works; use DATE_FORMAT(DATE_ADD('2024-07-01', INTERVAL i MONTH), '%Y-%m')."),

    P("H7", "New and returning viewers",
      "For each month of watched_on (text like '2025-02'), return month, active_users (different users who "
      "watched that month) and new_users (how many of those watched for the very first time that month, judged "
      "by each user's earliest watched_on). Order by month.",
      "streaming", ["watch_history"],
      [("February 2025: users 2 and 4 (user 4 twice)", "2025-02 | 2 | 0", "Both had watched before, so neither is "
        "new."),
       ("April 2024: user 2, first ever watch", "2024-04 | 1 | 1", "User 2's earliest watch is in April 2024."),
       ("December 2024: user 3, first watch", "2024-12 | 1 | 1", "User 3 is new that month.")],
      ["First reduce the data to one row per (month, user).",
       "A user is new in a month if that month equals the month of their earliest watch.",
       "SELECT DISTINCT month, user_id in a subquery, then SUM(CASE WHEN month = (SELECT strftime('%Y-%m', "
       "MIN(watched_on)) ... ) THEN 1 ELSE 0 END)."],
      """
SELECT a.month,
       COUNT(*) AS active_users,
       SUM(CASE WHEN a.month = (SELECT strftime('%Y-%m', MIN(w.watched_on))
                                FROM watch_history w
                                WHERE w.user_id = a.user_id)
                THEN 1 ELSE 0 END) AS new_users
FROM (SELECT DISTINCT strftime('%Y-%m', watched_on) AS month, user_id FROM watch_history) a
GROUP BY a.month
ORDER BY a.month;
""",
      "The DISTINCT subquery leaves one row per user per month, so COUNT(*) is the active users. The correlated "
      "subquery finds each user's first month; when it matches, the user is new that month.",
      "Counting from the raw watch rows: a user who watched twice in their first month would be counted twice.",
      ["M8", "H2"],
      [("h1", ""), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATE_FORMAT(watched_on, '%Y-%m') in both places."),

    P("H8", "Players across seasons",
      "Find players who batted in matches in at least two different calendar years. Return name, first_match "
      "(earliest match_date they batted in), last_match (latest) and innings (number of batting rows). Order by "
      "first_match, then player_id.",
      "cricket", ["batting", "matches", "players"],
      [("Amrendra Jha: matches 1, 2 (2024) and 6 (2025)", "Amrendra Jha | 2024-04-30 | 2025-05-22 | 3",
        "Batted in 2024 and 2025."),
       ("Kundan Choudhary: match 1 (2024) and match 3 (2025)", "Kundan Choudhary | 2024-04-30 | 2025-03-27 | 2",
        "Two years, two innings."),
       ("Janhavi Kulkarni: matches 4 and 5, both 2025", "(not returned)", "Two innings but one year.")],
      ["Join batting to matches for the dates and to players for the names.",
       "Count different years per player in HAVING.",
       "HAVING COUNT(DISTINCT strftime('%Y', m.match_date)) >= 2 ORDER BY first_match, p.player_id."],
      """
SELECT p.name, MIN(m.match_date) AS first_match, MAX(m.match_date) AS last_match, COUNT(*) AS innings
FROM batting b
JOIN matches m ON m.match_id = b.match_id
JOIN players p ON p.player_id = b.player_id
GROUP BY p.player_id, p.name
HAVING COUNT(DISTINCT strftime('%Y', m.match_date)) >= 2
ORDER BY first_match, p.player_id;
""",
      "After the joins each innings has a date and a name. COUNT(DISTINCT year) per player tells how many seasons "
      "they played; HAVING keeps two or more.",
      "Writing HAVING COUNT(*) >= 2, which keeps a player with two innings in the same year.",
      ["M11", "M12"],
      [("h1", BAT + "(999, 5, 10, 8), (1, 999, 20, 10), (3, 999, 15, 12);"), ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: COUNT(DISTINCT YEAR(m.match_date))."),

    P("H9", "Completed years of service",
      "As of 30 June 2025, work out how many full years each employee has completed (a year counts only once the "
      "anniversary of join_date has been reached; joining on 30 June 2020 means 5 full years). For employees with "
      "a join_date, return name, join_date and years_done. Order by years_done from most to least, then emp_id.",
      "hr", ["employees"],
      [("Soumik Banerjee joined 2017-11-13", "Soumik Banerjee | 2017-11-13 | 7", "2025 - 2017 = 8, but the "
        "November anniversary has not come yet, so 7."),
       ("Jonali Gogoi joined 2019-05-05", "Jonali Gogoi | 2019-05-05 | 6", "Her May anniversary has passed: "
        "6 full years."),
       ("Gurleen Gill joined 2025-01-16", "Gurleen Gill | 2025-01-16 | 0", "Less than a year.")],
      ["Start with the difference of the years.",
       "Take one off if the month-day of joining is later than '06-30'.",
       "(2025 - CAST(strftime('%Y', join_date) AS INTEGER)) - (strftime('%m-%d', join_date) > '06-30')."],
      """
SELECT name, join_date,
       (2025 - CAST(strftime('%Y', join_date) AS INTEGER))
         - (strftime('%m-%d', join_date) > '06-30') AS years_done
FROM employees
WHERE join_date IS NOT NULL
ORDER BY years_done DESC, emp_id;
""",
      "The year difference is too big by one when the anniversary is still ahead. Comparing 'MM-DD' texts tells "
      "that, and in SQLite the comparison is 1 or 0, so it can be subtracted directly.",
      "Dividing the julianday difference by 365 (or 365.25), which is off by one around anniversaries and leap "
      "years.",
      ["E18", "E10"],
      [("h1", EMP + "(901, 'Tara Sen', 1, 101, 900000, '2020-06-30', 'Pune'), "
              "(902, 'Ira Sen', 1, 101, 900000, '2020-07-01', 'Pune');"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: TIMESTAMPDIFF(YEAR, join_date, '2025-06-30') gives completed years directly."),

    P("H10", "Money received in Q1",
      "For every user, return name and received, the total amount of successful transactions they received with "
      "txn_time from 1 January 2025 to 31 March 2025 (both whole days included; txn_time has a time part). Users "
      "who received nothing in that period show 0. Order by received from highest to lowest, then by user_id.",
      "upi", ["users", "transactions"],
      [("Subrat Sahoo received txn 9 (9852, 2025-02-08, success) and txn 10 (failed)", "Subrat Sahoo | 9852.0",
        "Only the successful transfer counts."),
       ("Harsha Reddy received transfers only in 2024", "Harsha Reddy | 0", "Still listed, with 0."),
       ("a success at 2025-03-31 22:10:00", "counts", "The whole of 31 March is inside the quarter.")],
      ["Every user must appear, so start from users and LEFT JOIN.",
       "Put the status and date tests in the ON clause, not in WHERE.",
       "ON t.receiver_id = u.user_id AND t.status = 'success' AND date(t.txn_time) BETWEEN '2025-01-01' AND "
       "'2025-03-31', then COALESCE(SUM(t.amount), 0)."],
      """
SELECT u.name, COALESCE(SUM(t.amount), 0) AS received
FROM users u
LEFT JOIN transactions t
  ON t.receiver_id = u.user_id
 AND t.status = 'success'
 AND date(t.txn_time) BETWEEN '2025-01-01' AND '2025-03-31'
GROUP BY u.user_id, u.name
ORDER BY received DESC, u.user_id;
""",
      "Conditions in the ON clause decide which transactions attach to a user without removing the user. date() "
      "makes the quarter's last day count in full. COALESCE turns the NULL sum of users with no match into 0.",
      "Putting the date test in WHERE, which turns the LEFT JOIN into an inner join and drops users with nothing "
      "received; or writing txn_time <= '2025-03-31', which loses 31 March.",
      ["M2", "M18"],
      [("h1", UPI_TXN + "(901, 1, 2, 700.0, '2024-12-31 23:50:00', 'success'), "
              "(902, 1, 3, 800.0, '2025-01-01 00:10:00', 'success'), "
              "(903, 1, 4, 900.0, '2025-03-31 22:10:00', 'success'), "
              "(904, 1, 6, 1000.0, '2025-04-01 00:05:00', 'success');"),
       ("h2", ""), ("h3", "")],
      ordered=True,
      mysql="MySQL: DATE(t.txn_time) BETWEEN '2025-01-01' AND '2025-03-31', or t.txn_time < '2025-04-01'."),
]


# ---- more hidden rows -------------------------------------------------------------------------------------------
# Rows that catch more wrong answers: a value whose ROUND matters (more than two decimals before rounding), rows
# stored out of order so that leaving out the final ORDER BY changes the result, ties that RANK and ROW_NUMBER number
# differently, and rows that an INNER JOIN drops but a LEFT JOIN keeps. build_topic.py adds each entry as one more
# hidden check; MORE_EQUIVALENT lists the mutants no data can catch, with the reason.
def reorder(table, order):
    """Store a table's rows again in the given order (same rows, a different scan order)."""
    return (f"CREATE TABLE tmp_{table} AS SELECT * FROM {table}; DELETE FROM {table}; "
            f"INSERT INTO {table} SELECT * FROM tmp_{table} ORDER BY {order}; DROP TABLE tmp_{table};")


TOL = ("the values here are many thousands of rupees, and taking the ROUND away changes them by less than 0.005, "
       "which is below the judge's number tolerance (1e-6 of the value), so the results count as equal")
GROUPED = ("the final ORDER BY sorts by the GROUP BY key, and SQLite sorts the groups by that key to form them, so "
           "the rows come out in this order with or without ORDER BY; no hidden rows can change that")


def by_rowid(table, col):
    return (f"{col} is the INTEGER PRIMARY KEY of {table} (its rowid): SQLite reads {table} in rowid order (looking any "
            f"joined rows up by key), so the rows come out by {col} with or without ORDER BY; no hidden rows can change "
            "that")


MORE_CHECKS = {}

MORE_EQUIVALENT = {
    "E5": {"L4 order: ORDER BY sale_date -> no ORDER BY": GROUPED},
    "E7": {"L4 order: ORDER BY join_year -> no ORDER BY": GROUPED},
    "E8": {"L4 order: ORDER BY signup_month -> no ORDER BY": GROUPED},
    "E16": {"L4 order: ORDER BY weekday -> no ORDER BY": GROUPED},
    "E20": {"L4 order: ORDER BY month -> no ORDER BY": GROUPED},
    "M2": {"L5 order: ORDER BY status -> no ORDER BY": GROUPED},
    "M3": {"L5 order: ORDER BY month -> no ORDER BY": GROUPED},
    "M4": {"L6 order: ORDER BY week_start -> no ORDER BY": GROUPED},
    "M5": {"L6 order: ORDER BY ward -> no ORDER BY": GROUPED},
    "M8": {"L4 order: ORDER BY month -> no ORDER BY": GROUPED},
    "M9": {"L6 order: ORDER BY month -> no ORDER BY": GROUPED},
    "M10": {"L4 order: ORDER BY fy_start -> no ORDER BY": GROUPED},
    "M12": {"L5 order: ORDER BY month -> no ORDER BY": GROUPED},
    "M17": {"L8 order: ORDER BY dow -> no ORDER BY": GROUPED},
    "M19": {"L7 order: ORDER BY day_type -> no ORDER BY": GROUPED},
    "H1": {"L10 order: ORDER BY cur.month -> no ORDER BY": ("m is a GROUP BY month CTE, so its rows are made in month order, and cur is the left (outer) table of the "
           "LEFT JOIN, so the rows come out by month with or without ORDER BY; no hidden rows can change that")},
    "H2": {"L9 order: ORDER BY signup_month -> no ORDER BY": GROUPED},
    "H3": {"L10 order: ORDER BY fy -> no ORDER BY": GROUPED},
    "H5": {"L9 order: ORDER BY loan_id -> no ORDER BY": GROUPED},
    "H6": {"L14 order: ORDER BY months.month -> no ORDER BY": GROUPED},
    "H7": {"L9 order: ORDER BY a.month -> no ORDER BY": GROUPED},
}
