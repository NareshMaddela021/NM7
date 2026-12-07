"""Topic 7: Window functions (ROW_NUMBER, RANK, DENSE_RANK, PARTITION BY, top-N per group, running totals and frames,
moving averages, LAG / LEAD, FIRST_VALUE / LAST_VALUE, NTILE, share of a group total, cumulative share, dedupe).

Every window ORDER BY that could tie has a tie-breaker, so each answer is well defined.
"""


def P(code, title, text, dataset, tables, examples, hints, answer, how, mistake, similar, checks, **extra):
    d = {"code": code, "title": title, "text": text, "dataset": dataset, "tables": tables, "examples": examples,
         "hints": hints, "answer": answer.strip() + "\n", "how": how, "commonMistake": mistake, "similar": similar,
         "checks": checks}
    d.update(extra)
    return d


PROBLEMS = [
    # ------------------------------------------------------------------ EASY
    P("E1", "Number the salaries",
      "From the employees table, give every employee a position number by salary, highest first, using emp_id to "
      "break ties (the smaller emp_id comes first). Return emp_id, name, salary and the number as rn, ordered by rn.",
      "hr", ["employees"],
      [("Soumik Banerjee earns 5425000, the most", "101 | Soumik Banerjee | 5425000 | 1",
        "The highest salary gets number 1."),
       ("emp 104, 105 and 106 all earn 2200000", "104 | ... | 4, 105 | ... | 5, 106 | ... | 6",
        "ROW_NUMBER never repeats a number, so the tie is broken by emp_id."),
       ("Amrendra Sinha earns 862500, the least", "112 | Amrendra Sinha | 862500 | 12",
        "The last of the 12 employees gets 12.")],
      ["You want a running counter 1, 2, 3 ... over the rows in salary order.",
       "A window function can number rows without grouping them away.",
       "ROW_NUMBER() OVER (ORDER BY salary DESC, emp_id)."],
      """
SELECT emp_id, name, salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC, emp_id) AS rn
FROM employees
ORDER BY rn;
""",
      "ROW_NUMBER gives consecutive numbers in the order written inside OVER. Adding emp_id after salary DESC makes the "
      "order unique, so equal salaries always get the same numbers in every run.",
      "Leaving out the emp_id tie-breaker: employees with equal salaries can then swap numbers from one run to the next.",
      ["E12", "E2", "M1"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E2", "Rank products by price",
      "From the products table, rank the products by price, most expensive first, with RANK so that equal prices share "
      "a rank. Return name, price and the rank as price_rank, ordered by price_rank and then name.",
      "kirana", ["products"],
      [("Basmati Rice 5kg costs 650, the most", "Basmati Rice 5kg | 650.0 | 1", "The top price gets rank 1."),
       ("Curd 400g and Red Chilli Powder 100g both cost 50", "Curd 400g | 50.0 | 5, Red Chilli Powder 100g | 50.0 | 5",
        "Equal prices share rank 5."),
       ("Toned Milk 500ml costs 28, next after the tie", "Toned Milk 500ml | 28.0 | 7",
        "RANK skips 6 because two products took rank 5.")],
      ["Equal prices should get the same rank number.",
       "Which ranking function leaves a gap after a tie?",
       "RANK() OVER (ORDER BY price DESC)."],
      """
SELECT name, price,
       RANK() OVER (ORDER BY price DESC) AS price_rank
FROM products
ORDER BY price_rank, name;
""",
      "RANK gives tied rows the same rank and then jumps ahead by the number of tied rows, like positions in a race. "
      "The outer ORDER BY adds name so rows with the same rank come out in a fixed order.",
      "Using ROW_NUMBER here: the two products priced 50 would get 5 and 6 instead of sharing rank 5.",
      ["E12", "E11", "E3"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E3", "Dense rank of innings",
      "From the batting table, rank every innings by runs, highest first, with DENSE_RANK so ties share a rank and no "
      "numbers are skipped. Return match_id, player_id, runs and the rank as run_rank, ordered by run_rank, match_id, "
      "player_id.",
      "cricket", ["batting"],
      [("player 12 scored 50 in match 1, the top score", "1 | 12 | 50 | 1", "The highest score gets rank 1."),
       ("two innings of 42 (match 1 player 5, match 3 player 9)", "1 | 5 | 42 | 2, 3 | 9 | 42 | 2",
        "Both 42s share rank 2."),
       ("player 12 scored 36 in match 2", "2 | 12 | 36 | 3", "DENSE_RANK goes on to 3 with no gap after the tie.")],
      ["Ties should share a number, and the next score should get the very next number.",
       "RANK leaves gaps; another function does not.",
       "DENSE_RANK() OVER (ORDER BY runs DESC)."],
      """
SELECT match_id, player_id, runs,
       DENSE_RANK() OVER (ORDER BY runs DESC) AS run_rank
FROM batting
ORDER BY run_rank, match_id, player_id;
""",
      "DENSE_RANK counts distinct run values from the top: equal runs share a rank and the next lower value gets the "
      "next number with no gap.",
      "Using RANK and expecting 36 to be rank 3: RANK gives it 4 because two innings tied for 2nd.",
      ["E2", "E12", "M18"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E4", "Booking number per train",
      "From the bookings table, number the bookings of each train separately, starting at 1 for the earliest "
      "travel_date (break ties by pnr). Return pnr, train_no, travel_date and the number as seq, ordered by train_no "
      "and seq.",
      "trains", ["bookings"],
      [("train 41011: bookings on 2024-04-19, then three on 2024-10-31", "4210000614 | 41011 | 2024-04-19 | 1",
        "The earliest booking of the train gets 1."),
       ("the three 41011 bookings on 2024-10-31", "pnr 4210000101 -> 2, 4210000204 -> 3, 4210000362 -> 4",
        "Same date, so the smaller pnr comes first."),
       ("train 41027 starts with 2024-04-28", "4210000083 | 41027 | 2024-04-28 | 1",
        "Numbering starts again at 1 for every train.")],
      ["The counter has to restart for each train.",
       "PARTITION BY splits the rows into groups for the window function.",
       "ROW_NUMBER() OVER (PARTITION BY train_no ORDER BY travel_date, pnr)."],
      """
SELECT pnr, train_no, travel_date,
       ROW_NUMBER() OVER (PARTITION BY train_no ORDER BY travel_date, pnr) AS seq
FROM bookings
ORDER BY train_no, seq;
""",
      "PARTITION BY train_no makes each train its own little list, and ROW_NUMBER counts 1, 2, 3 inside it in "
      "travel_date order. Unlike GROUP BY, every booking row stays in the result.",
      "Using GROUP BY train_no: that collapses each train to one row, while a window keeps every booking.",
      ["E13", "E18", "E1"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E5", "Running total of orders",
      "From the orders table, show a running total of amount in order_time order (break ties by order_id). Return "
      "order_id, order_time, amount and the total so far as running_total, ordered by order_time and order_id.",
      "food", ["orders"],
      [("first order: 1783", "1 | 2024-06-22 09:15:40 | 1783.0 | 1783.0", "Nothing came before, so the total is 1783."),
       ("second order: 1179", "2 | ... | 1179.0 | 2962.0", "1783 + 1179 = 2962."),
       ("last order: 1388", "12 | ... | 1388.0 | 9780.0", "The last running total is the sum of all 12 orders.")],
      ["Each row should add its amount to everything before it.",
       "SUM can be used as a window function with an ORDER BY inside OVER.",
       "SUM(amount) OVER (ORDER BY order_time, order_id)."],
      """
SELECT order_id, order_time, amount,
       SUM(amount) OVER (ORDER BY order_time, order_id) AS running_total
FROM orders
ORDER BY order_time, order_id;
""",
      "With ORDER BY inside OVER, SUM adds up the rows from the first one to the current one. Because order_time plus "
      "order_id is unique, each row's total includes exactly the orders before it and itself.",
      "Writing SUM(amount) OVER () with no ORDER BY: that puts the grand total on every row instead of a running total.",
      ["M2", "M6", "M19"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E6", "Previous transaction amount",
      "From the transactions table, show next to each transaction the amount of the transaction just before it in "
      "txn_time order (break ties by txn_id); the first one has NULL. Return txn_id, txn_time, amount and prev_amount, "
      "ordered by txn_time and txn_id.",
      "upi", ["transactions"],
      [("txn 1 is the earliest", "1 | 2024-03-13 19:33:28 | 4958.0 | NULL", "There is no earlier transaction."),
       ("txn 2 (500) comes after txn 1 (4958)", "2 | ... | 500.0 | 4958.0", "The previous row's amount is 4958."),
       ("txn 14 (10089) comes after txn 13 (2000)", "14 | ... | 10089.0 | 2000.0", "LAG looks one row back.")],
      ["You need a value from the row above, in time order.",
       "There is a window function that reads an earlier row.",
       "LAG(amount) OVER (ORDER BY txn_time, txn_id)."],
      """
SELECT txn_id, txn_time, amount,
       LAG(amount) OVER (ORDER BY txn_time, txn_id) AS prev_amount
FROM transactions
ORDER BY txn_time, txn_id;
""",
      "LAG(amount) returns amount from the previous row in the window order. The very first row has no previous row, "
      "so it gets NULL.",
      "Using LEAD instead of LAG: LEAD looks at the next row, not the previous one.",
      ["E14", "E20", "M4"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL 8 has LAG and LEAD with the same syntax."),

    P("E7", "Age next to the average",
      "From the patients table, show each patient with the average age of all patients on the same row, rounded to 2 "
      "decimals. Return patient_id, name, age and avg_age, ordered by patient_id.",
      "hospital", ["patients"],
      [("8 patients whose ages add up to 386", "1 | Rakesh Choudhary | 76 | 48.25", "386 / 8 = 48.25."),
       ("Rituraj Kalita is 11", "8 | Rituraj Kalita | 11 | 48.25", "Every row shows the same overall average."),
       ("a patient with a NULL age", "their row with age NULL and the same avg_age",
        "AVG skips the NULL, but the patient's row is still listed.")],
      ["You want an aggregate without collapsing the rows.",
       "An empty OVER () makes the whole table one window.",
       "ROUND(AVG(age) OVER (), 2)."],
      """
SELECT patient_id, name, age,
       ROUND(AVG(age) OVER (), 2) AS avg_age
FROM patients
ORDER BY patient_id;
""",
      "AVG(age) OVER () computes the average over all rows but keeps every row, so each patient sits next to the "
      "overall average. With GROUP BY you would get only one row.",
      "Writing SELECT name, age, AVG(age) FROM patients: without OVER this is a plain aggregate and returns one row.",
      ["E8", "E17", "M13"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E8", "College average next to each student",
      "From the students table, show each student's cgpa next to the average cgpa of their college, rounded to 2 "
      "decimals. Return roll_no, college_id, cgpa and college_avg, ordered by college_id and roll_no.",
      "placements", ["students"],
      [("college 1: cgpa 8.47, NULL, 8.43", "21CE002 | 1 | 8.47 | 8.45", "(8.47 + 8.43) / 2 = 8.45; the NULL is skipped."),
       ("college 2: 8.25, 7.23, 5.72, 6.41", "21CE001 | 2 | 8.25 | 6.9", "The four values average 6.9025, rounded 6.9."),
       ("student 21EC001 has no cgpa", "21EC001 | 1 | NULL | 8.45", "The student is still listed with the college average.")],
      ["The average should be per college, not over everyone.",
       "Split the window by college.",
       "AVG(cgpa) OVER (PARTITION BY college_id)."],
      """
SELECT roll_no, college_id, cgpa,
       ROUND(AVG(cgpa) OVER (PARTITION BY college_id), 2) AS college_avg
FROM students
ORDER BY college_id, roll_no;
""",
      "PARTITION BY college_id makes the average restart for each college, and every student keeps their own row. AVG "
      "ignores NULL cgpa values.",
      "Forgetting PARTITION BY: every student would then show the average of all students.",
      ["E7", "E9", "M13"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E9", "Ratings count per title",
      "From the ratings table, show each rating together with how many ratings that title has in total. Return "
      "user_id, title_id, stars and title_ratings, ordered by title_id and user_id.",
      "streaming", ["ratings"],
      [("title 1 is rated by users 3, 4 and 5", "3 | 1 | 3 | 3", "Title 1 has 3 ratings, shown on each of its rows."),
       ("title 4 is rated only by user 3", "3 | 4 | 1 | 1", "A single rating gives a count of 1."),
       ("title 2 is rated by users 1 and 2", "1 | 2 | 4 | 2", "Two ratings for title 2.")],
      ["Count rows per title, but keep every rating row.",
       "COUNT(*) can be a window function too.",
       "COUNT(*) OVER (PARTITION BY title_id)."],
      """
SELECT user_id, title_id, stars,
       COUNT(*) OVER (PARTITION BY title_id) AS title_ratings
FROM ratings
ORDER BY title_id, user_id;
""",
      "COUNT(*) OVER (PARTITION BY title_id) counts the rows of each title's window and writes that count on every "
      "row of the title.",
      "Adding ORDER BY inside this OVER: the count then becomes a running count (1, 2, 3) instead of the title's total.",
      ["E8", "E15", "M17"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E10", "Balance quartiles",
      "From the accounts table, split the accounts into 4 equal-sized groups by balance with NTILE, group 1 holding "
      "the largest balances (break ties by account_no). Return account_no, balance and quartile, ordered by balance "
      "descending and then account_no.",
      "banking", ["accounts"],
      [("8 accounts, largest SB09938536 with 858658.82", "SB09938536 | 858658.82 | 1", "8 rows / 4 groups = 2 per group."),
       ("the 3rd and 4th largest, 427611.34 and 165408.71", "both in quartile 2", "The next two rows form group 2."),
       ("two accounts with balance 0.0", "SB23201584 | 0.0 | 4, SB74595737 | 0.0 | 4", "The smallest two are group 4.")],
      ["You want to cut the sorted list into four buckets of (nearly) equal size.",
       "There is a window function that hands out bucket numbers.",
       "NTILE(4) OVER (ORDER BY balance DESC, account_no)."],
      """
SELECT account_no, balance,
       NTILE(4) OVER (ORDER BY balance DESC, account_no) AS quartile
FROM accounts
ORDER BY balance DESC, account_no;
""",
      "NTILE(4) walks down the ordered rows and deals them into 4 groups of equal size; when the rows do not divide "
      "evenly, the first groups get one extra row.",
      "Thinking NTILE splits by value ranges: it splits by row count, so equal balances can land in different groups.",
      ["M17", "E1", "E2"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E11", "Price rank inside each category",
      "From the products table, rank products by price within their category, most expensive first, using RANK. "
      "Return category, name, price and cat_rank, ordered by category, cat_rank and name.",
      "shop", ["products"],
      [("Apparel: Cotton Kurta 1169, Silk Dupatta 999", "Apparel | Cotton Kurta | 1169.0 | 1",
        "The dearest apparel item ranks 1."),
       ("Footwear: Running Shoes 2399, Kolhapuri Chappal 599", "Footwear | Kolhapuri Chappal | 599.0 | 2",
        "Ranks restart in each category."),
       ("two items in one category with the same price", "both get the same cat_rank", "RANK lets ties share a rank.")],
      ["The ranking should restart for each category.",
       "Combine PARTITION BY with ORDER BY inside OVER.",
       "RANK() OVER (PARTITION BY category ORDER BY price DESC)."],
      """
SELECT category, name, price,
       RANK() OVER (PARTITION BY category ORDER BY price DESC) AS cat_rank
FROM products
ORDER BY category, cat_rank, name;
""",
      "PARTITION BY category creates a separate ranking for each category, and ORDER BY price DESC puts the most "
      "expensive first inside it.",
      "Putting category in the ORDER BY instead of PARTITION BY: the rank then runs across all products without "
      "restarting.",
      ["E2", "E4", "M1"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E12", "Salary levels without gaps",
      "From the employees table, give each employee a salary level with DENSE_RANK, highest salary = level 1, equal "
      "salaries sharing a level. Return emp_id, name, salary and salary_level, ordered by salary_level and emp_id.",
      "hr", ["employees"],
      [("top salary 5425000", "101 | Soumik Banerjee | 5425000 | 1", "The highest salary is level 1."),
       ("emp 104, 105, 106 all earn 2200000", "all three at level 4", "Ties share one level."),
       ("emp 107-109 earn 1400000", "all three at level 5", "DENSE_RANK goes straight to 5, with no gap after the tie.")],
      ["Equal salaries should share a level, and levels should be 1, 2, 3 ... with no holes.",
       "Compare RANK and DENSE_RANK.",
       "DENSE_RANK() OVER (ORDER BY salary DESC)."],
      """
SELECT emp_id, name, salary,
       DENSE_RANK() OVER (ORDER BY salary DESC) AS salary_level
FROM employees
ORDER BY salary_level, emp_id;
""",
      "DENSE_RANK numbers the distinct salary values from the top. Three people on 2200000 all get level 4 and the "
      "next lower salary gets level 5.",
      "Using RANK: the level after the three-way tie would be 7, not 5.",
      ["E1", "E3", "H10"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E13", "Line numbers on a bill",
      "From the sales table, number the lines of each bill starting at 1, in product_id order. Return bill_no, "
      "product_id, qty and line_no, ordered by bill_no and line_no.",
      "kirana", ["sales"],
      [("bill 1001 has products 6, 7 and 3", "1001 | 3 | 3 | 1, 1001 | 6 | 1 | 2, 1001 | 7 | 3 | 3",
        "Sorted by product_id, product 3 is line 1."),
       ("bill 1003 has products 3 and 1", "1003 | 1 | 6 | 1", "Product 1 comes first in bill 1003."),
       ("bill 1004 has products 6, 2 and 5", "1004 | 2 | 1 | 1", "Numbering restarts for every bill.")],
      ["The counter restarts for each bill.",
       "Use a window split by bill_no.",
       "ROW_NUMBER() OVER (PARTITION BY bill_no ORDER BY product_id)."],
      """
SELECT bill_no, product_id, qty,
       ROW_NUMBER() OVER (PARTITION BY bill_no ORDER BY product_id) AS line_no
FROM sales
ORDER BY bill_no, line_no;
""",
      "PARTITION BY bill_no gives each bill its own numbering, and ORDER BY product_id decides which line is first.",
      "Ordering the window by qty: equal quantities on the same bill make the numbering change from run to run.",
      ["E4", "E18", "E1"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E14", "Player's previous innings",
      "From the batting table, show each player's runs next to their runs in their previous innings, taking innings "
      "in match_id order; a player's first innings has NULL. Return player_id, match_id, runs and prev_runs, ordered "
      "by player_id and match_id.",
      "cricket", ["batting"],
      [("player 5: 42 in match 1, 4 in match 3", "5 | 3 | 4 | 42", "The innings before match 3 was 42."),
       ("player 12: 50, 36, 5 in matches 1, 2, 6", "12 | 6 | 5 | 36", "Looking back one innings gives 36."),
       ("player 2 batted only in match 5", "2 | 5 | 4 | NULL", "There is no earlier innings.")],
      ["You need the row before, but only from the same player.",
       "LAG can be split per player.",
       "LAG(runs) OVER (PARTITION BY player_id ORDER BY match_id)."],
      """
SELECT player_id, match_id, runs,
       LAG(runs) OVER (PARTITION BY player_id ORDER BY match_id) AS prev_runs
FROM batting
ORDER BY player_id, match_id;
""",
      "PARTITION BY player_id stops LAG from looking at another player's innings; ORDER BY match_id defines which "
      "innings is the previous one.",
      "Leaving out PARTITION BY: the first innings of a player would then show the last runs of a different player.",
      ["E6", "E20", "M6"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E15", "Oldest passenger on the train",
      "From the bookings table, show each booking with the highest passenger age on the same train. Return pnr, "
      "train_no, age and oldest_on_train, ordered by train_no and pnr.",
      "trains", ["bookings"],
      [("train 41011 ages: 34, NULL, 19, 34, 58", "4210000101 | 41011 | 34 | 58", "The oldest on 41011 is 58."),
       ("train 41027 includes a 77-year-old", "4210000217 | 41027 | 40 | 77", "Every 41027 row shows 77."),
       ("train 41059 has one booking, age 8", "4210000695 | 41059 | 8 | 8", "A one-row window gives its own age.")],
      ["You need the maximum per train while keeping every booking.",
       "MAX works as a window function.",
       "MAX(age) OVER (PARTITION BY train_no)."],
      """
SELECT pnr, train_no, age,
       MAX(age) OVER (PARTITION BY train_no) AS oldest_on_train
FROM bookings
ORDER BY train_no, pnr;
""",
      "MAX(age) OVER (PARTITION BY train_no) finds the largest age in each train's rows and puts it on all of them; "
      "NULL ages are ignored.",
      "Adding ORDER BY age inside OVER: the default frame then stops at the current row and gives a running maximum.",
      ["E9", "E8", "H10"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E16", "First watch date of each user",
      "From the watch_history table, show each viewing with the date of that user's very first viewing, using "
      "FIRST_VALUE. Return user_id, title_id, watched_on and first_watch, ordered by user_id, watched_on and title_id.",
      "streaming", ["watch_history"],
      [("user 1 watched on 2024-05-26 and 2025-04-24", "1 | 5 | 2025-04-24 | 2024-05-26", "The first date is 2024-05-26."),
       ("user 4's earliest viewing is 2024-03-04", "4 | 4 | 2025-04-11 | 2024-03-04", "Every row of user 4 shows it."),
       ("user 3's first viewing on 2024-12-17", "3 | 2 | 2024-12-17 | 2024-12-17", "On the first row the two dates match.")],
      ["Per user, take the value from the earliest row.",
       "FIRST_VALUE returns the first value of the window frame.",
       "FIRST_VALUE(watched_on) OVER (PARTITION BY user_id ORDER BY watched_on)."],
      """
SELECT user_id, title_id, watched_on,
       FIRST_VALUE(watched_on) OVER (PARTITION BY user_id ORDER BY watched_on) AS first_watch
FROM watch_history
ORDER BY user_id, watched_on, title_id;
""",
      "With ORDER BY watched_on, the frame always starts at the user's earliest row, so FIRST_VALUE is the first date. "
      "(MIN(watched_on) OVER (PARTITION BY user_id) gives the same here.)",
      "Using LAST_VALUE with the same OVER to get the latest date: the default frame ends at the current row, so it "
      "just returns the current row's date.",
      ["H1", "E19", "M8"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E17", "Share of all money moved",
      "From the transactions table, show each transaction's amount as a percentage of the sum of all amounts, rounded "
      "to 2 decimals. Return txn_id, amount and pct_of_total, ordered by txn_id.",
      "upi", ["transactions"],
      [("all 14 amounts add up to 102270", "5 | 29177.0 | 28.53", "29177 / 102270 x 100 = 28.53."),
       ("txn 2 is 500", "2 | 500.0 | 0.49", "500 / 102270 x 100 rounds to 0.49."),
       ("txn 8 is 250", "8 | 250.0 | 0.24", "The smallest share.")],
      ["Divide each amount by the total of all amounts.",
       "Get that total on every row with an empty OVER ().",
       "ROUND(100.0 * amount / SUM(amount) OVER (), 2)."],
      """
SELECT txn_id, amount,
       ROUND(100.0 * amount / SUM(amount) OVER (), 2) AS pct_of_total
FROM transactions
ORDER BY txn_id;
""",
      "SUM(amount) OVER () is the grand total, written on every row, so a plain division gives each row's share. "
      "Multiplying by 100.0 keeps the maths in decimals.",
      "Writing 100 * amount / SUM(amount) with no OVER: that turns the query into a one-row aggregate.",
      ["M7", "M15", "H2"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E18", "Installment numbers",
      "From the emi_payments table, number the EMIs of each loan as 1, 2, 3 ... in due_date order. Return loan_id, "
      "due_date and installment_no, ordered by loan_id and installment_no.",
      "banking", ["emi_payments"],
      [("loan 1 EMIs due 2023-12-08, 2024-01-08, 2024-02-08", "1 | 2024-02-08 | 3", "The third due date is installment 3."),
       ("loan 4 EMIs due 2024-02-10 and 2024-03-10", "4 | 2024-02-10 | 1", "Each loan starts at 1."),
       ("loan 6 has two EMIs", "6 | 2024-09-28 | 2", "Its second EMI is installment 2.")],
      ["The count restarts per loan.",
       "Split by loan, order by due date.",
       "ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY due_date)."],
      """
SELECT loan_id, due_date,
       ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY due_date) AS installment_no
FROM emi_payments
ORDER BY loan_id, installment_no;
""",
      "Each loan forms its own partition and ROW_NUMBER counts its EMIs by due date. (loan_id, due_date) is the "
      "table's key, so there are no ties.",
      "Ordering by paid_date: unpaid EMIs have NULL paid_date and would be numbered first, not by when they were due.",
      ["E4", "E13", "M19"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E19", "Next lesson date",
      "From the lessons_done table, show for each finished lesson the date of the same learner's next finished lesson "
      "(order by done_on, then lesson_id); the last one has NULL. Return learner_id, lesson_id, done_on and "
      "next_done_on, ordered by learner_id, done_on and lesson_id.",
      "elearning", ["lessons_done"],
      [("learner 1 finished lessons on 04-05, 04-06, 05-07, 06-07", "1 | 1 | 2024-04-05 | 2024-04-06",
        "The next lesson came the following day."),
       ("learner 1's last lesson on 2024-06-07", "1 | 4 | 2024-06-07 | NULL", "There is no later lesson."),
       ("learner 3: 2024-05-31 then 2024-07-01", "3 | 1 | 2024-05-31 | 2024-07-01", "LEAD reads the next row.")],
      ["You need a value from the following row of the same learner.",
       "LAG looks back; its partner looks forward.",
       "LEAD(done_on) OVER (PARTITION BY learner_id ORDER BY done_on, lesson_id)."],
      """
SELECT learner_id, lesson_id, done_on,
       LEAD(done_on) OVER (PARTITION BY learner_id ORDER BY done_on, lesson_id) AS next_done_on
FROM lessons_done
ORDER BY learner_id, done_on, lesson_id;
""",
      "LEAD returns the value from the next row in the window order, and the partition keeps it inside one learner. "
      "The last row of each learner gets NULL.",
      "Ordering the window by lesson_id alone: if lessons were done out of number order, 'next' would not be the next "
      "date.",
      ["E20", "M5", "E14"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("E20", "Previous pharmacy bill date",
      "From the pharmacy_bills table, show each bill with the date of the same patient's previous bill (order by "
      "bill_date, then bill_id); the first bill has NULL. Return bill_id, patient_id, bill_date and prev_bill_date, "
      "ordered by patient_id, bill_date and bill_id.",
      "hospital", ["pharmacy_bills"],
      [("patient 2: bills on 2024-06-08, 2025-02-06, 2025-06-06", "1 | 2 | 2025-02-06 | 2024-06-08",
        "The bill before 2025-02-06 was on 2024-06-08."),
       ("patient 4 has one bill", "2 | 4 | 2024-05-31 | NULL", "No earlier bill."),
       ("patient 6: 2024-03-30, 2024-06-28, 2025-06-18", "3 | 6 | 2025-06-18 | 2024-06-28", "One bill back.")],
      ["Look one row back within the same patient.",
       "Split by patient and order by date.",
       "LAG(bill_date) OVER (PARTITION BY patient_id ORDER BY bill_date, bill_id)."],
      """
SELECT bill_id, patient_id, bill_date,
       LAG(bill_date) OVER (PARTITION BY patient_id ORDER BY bill_date, bill_id) AS prev_bill_date
FROM pharmacy_bills
ORDER BY patient_id, bill_date, bill_id;
""",
      "LAG(bill_date) inside each patient's partition returns the previous bill's date; bill_id breaks ties on the "
      "same day.",
      "Ordering the window by bill_id only: bill ids are not in date order (patient 6's bill 6 is older than bill 5).",
      ["E14", "E19", "M5"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    # ------------------------------------------------------------------ MEDIUM
    P("M1", "Top two earners per department",
      "Using the employees and departments tables, return the two highest-paid employees of each department (break "
      "salary ties by the smaller emp_id). Skip employees with no matching department. Return department (its name), "
      "name and salary, ordered by department, salary descending and emp_id.",
      "hr", ["employees", "departments"],
      [("Engineering: 3500000, then three people on 2200000 (emp 104, 106) ...",
        "Engineering | Jignesh Desai | 3500000, Engineering | Ketaki Jadhav | 2200000",
        "Ketaki (104) wins the tie for 2nd place over 106."),
       ("Finance has only Gurleen Gill", "Finance | Gurleen Gill | 1300000", "A department with one person gives one row."),
       ("Soumik Banerjee has no department", "(not returned)", "The join with departments drops him.")],
      ["Number the employees inside each department, best paid first.",
       "You cannot filter on a window function in WHERE of the same query; wrap it in a CTE or subquery.",
       "ROW_NUMBER() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC, e.emp_id), then WHERE rn <= 2."],
      """
WITH ranked AS (
  SELECT d.name AS department, e.name, e.salary, e.emp_id,
         ROW_NUMBER() OVER (PARTITION BY e.dept_id ORDER BY e.salary DESC, e.emp_id) AS rn
  FROM employees e
  JOIN departments d ON d.dept_id = e.dept_id
)
SELECT department, name, salary
FROM ranked
WHERE rn <= 2
ORDER BY department, salary DESC, emp_id;
""",
      "The CTE numbers employees per department by salary. Window functions are computed after WHERE, so the filter "
      "rn <= 2 has to go in the outer query. ROW_NUMBER with the emp_id tie-breaker gives exactly two per department.",
      "Writing WHERE ROW_NUMBER() OVER (...) <= 2 in the same SELECT: window functions are not allowed in WHERE.",
      ["M18", "M16", "M3"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M2", "Running payroll with tied salaries",
      "From the employees table, show for each employee the total salary of everyone paid at least as much as them "
      "(people on the same salary count together). Return emp_id, name, salary and paid_at_least_this, ordered by "
      "salary descending and emp_id.",
      "hr", ["employees"],
      [("top three: 5425000, 3500000, 3100000", "103 | Anurag Tiwari | 3100000 | 12025000",
        "5425000 + 3500000 + 3100000 = 12025000."),
       ("emp 104, 105, 106 each earn 2200000", "all three show 18625000",
        "12025000 + 3 x 2200000: tied rows are added together."),
       ("the lowest salary 862500", "112 | Amrendra Sinha | 862500 | 25937500", "The last row holds the whole payroll.")],
      ["Think about what a running SUM does when several rows have the same ORDER BY value.",
       "The default frame with ORDER BY is RANGE ... CURRENT ROW, which includes all peers of the current row.",
       "SUM(salary) OVER (ORDER BY salary DESC) with no tie-breaker and no ROWS frame."],
      """
SELECT emp_id, name, salary,
       SUM(salary) OVER (ORDER BY salary DESC) AS paid_at_least_this
FROM employees
ORDER BY salary DESC, emp_id;
""",
      "When OVER has ORDER BY but no frame, the frame is RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW: all rows "
      "with a salary greater than or equal to the current one. That is exactly 'paid at least as much', so tied "
      "employees share one value.",
      "Adding emp_id to the window ORDER BY or using ROWS: the three people on 2200000 would then get three different "
      "totals instead of one.",
      ["E5", "M11", "M6"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL 8 uses the same default RANGE frame, so the result is the same."),

    P("M3", "Latest order of each customer",
      "From the orders table, return only the most recent order of each customer (latest order_time; if two orders "
      "share that time, the larger order_id). Return customer_id, order_id, order_time and amount, ordered by "
      "customer_id.",
      "food", ["orders"],
      [("customer 1 ordered 5 times, last on 2025-03-28", "1 | 10 | 2025-03-28 22:17:01 | 349.0",
        "Order 10 is customer 1's latest."),
       ("customer 3's latest is order 12 on 2025-05-29", "3 | 12 | 2025-05-29 09:11:43 | 1388.0",
        "Status does not matter here."),
       ("customer 4 has one order", "4 | 11 | 2025-04-12 16:25:42 | 480.0", "A single order is also the latest.")],
      ["Number each customer's orders from newest to oldest.",
       "Keep the row numbered 1.",
       "ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_time DESC, order_id DESC), then rn = 1."],
      """
WITH ranked AS (
  SELECT customer_id, order_id, order_time, amount,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_time DESC, order_id DESC) AS rn
  FROM orders
)
SELECT customer_id, order_id, order_time, amount
FROM ranked
WHERE rn = 1
ORDER BY customer_id;
""",
      "ROW_NUMBER with a descending order puts each customer's newest order at 1, and the outer filter keeps just "
      "that row. This 'keep one row per group' pattern is the usual way to dedupe with window functions.",
      "Selecting MAX(order_time) with GROUP BY customer_id and then also order_id and amount: SQLite lets that run, "
      "but on a tie the other columns are not reliably from the chosen row.",
      ["M9", "M1", "M16"],
      [("h1", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
              "(9001, 1, 1, NULL, '2026-01-01 10:00:00', 100.0, 'delivered'), "
              "(9002, 1, 2, NULL, '2026-01-01 10:00:00', 200.0, 'delivered');"),
       ("h2", ""), ("h3", "")], ordered=True),

    P("M4", "Day-over-day change",
      "From the transactions table, take successful transactions only, total their amount per day (date of txn_time), "
      "and show each day's change from the previous day that had successful transactions; the first day has NULL. "
      "Return day, total and change, ordered by day.",
      "upi", ["transactions"],
      [("2024-03-13: 4958; 2024-04-01: 500", "2024-04-01 | 500.0 | -4458.0", "500 - 4958 = -4458."),
       ("2024-05-22: 14761", "2024-05-22 | 14761.0 | 14261.0", "14761 - 500 = 14261."),
       ("txn 4 on 2024-07-26 failed", "(no row for 2024-07-26)", "Failed transactions are left out, so the day is skipped.")],
      ["First build one row per day, then compare neighbouring rows.",
       "Do the GROUP BY in a CTE, then use a window function over its rows.",
       "total - LAG(total) OVER (ORDER BY day)."],
      """
WITH daily AS (
  SELECT date(txn_time) AS day, SUM(amount) AS total
  FROM transactions
  WHERE status = 'success'
  GROUP BY date(txn_time)
)
SELECT day, total,
       total - LAG(total) OVER (ORDER BY day) AS change
FROM daily
ORDER BY day;
""",
      "The CTE turns transactions into daily totals. LAG over those daily rows fetches the previous day's total, and "
      "subtracting gives the change. The first day has no previous total, so the change is NULL.",
      "Running LAG on the raw transactions before grouping: then you compare single transactions, not days.",
      ["E6", "M14", "M11"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL: use DATE(txn_time) for the day; LAG works the same."),

    P("M5", "Days between lessons",
      "From the lessons_done table, show for each finished lesson how many days passed since the same learner's "
      "previous finished lesson (order by done_on, then lesson_id); the first lesson has NULL. Return learner_id, "
      "lesson_id, done_on and gap_days as a whole number, ordered by learner_id, done_on and lesson_id.",
      "elearning", ["lessons_done"],
      [("learner 1: 2024-04-05 then 2024-04-06", "1 | 2 | 2024-04-06 | 1", "One day apart."),
       ("learner 1: 2024-04-06 then 2024-05-07", "1 | 3 | 2024-05-07 | 31", "31 days apart."),
       ("learner 3's first lesson on 2024-05-31", "3 | 1 | 2024-05-31 | NULL", "Nothing earlier to compare with.")],
      ["Get the previous date of the same learner on each row.",
       "Then subtract two dates; in SQLite julianday turns a date into a number of days.",
       "julianday(done_on) - julianday(LAG(done_on) OVER (PARTITION BY learner_id ORDER BY done_on, lesson_id))."],
      """
SELECT learner_id, lesson_id, done_on,
       CAST(julianday(done_on) - julianday(LAG(done_on) OVER (PARTITION BY learner_id ORDER BY done_on, lesson_id)) AS INTEGER) AS gap_days
FROM lessons_done
ORDER BY learner_id, done_on, lesson_id;
""",
      "LAG brings the previous lesson date onto the row, and the julianday difference counts the days between them. "
      "CAST to INTEGER turns 31.0 into 31.",
      "Subtracting the date strings directly ('2024-05-07' - '2024-04-06'): SQLite reads only the leading 2024 of "
      "each and returns 0.",
      ["E19", "M10", "H3"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL: DATEDIFF(done_on, LAG(done_on) OVER (...)) gives the days directly."),

    P("M6", "Career runs so far",
      "Using the batting and matches tables, show for each innings the player's total runs up to and including that "
      "match, taking matches in match_date order (then match_id). Return player_id, match_date, runs and "
      "career_runs, ordered by player_id, match_date and match_id.",
      "cricket", ["batting", "matches"],
      [("player 12: 50 (2024-04-30), 36 (2024-05-16), 5 (2025-05-22)", "12 | 2024-05-16 | 36 | 86", "50 + 36 = 86."),
       ("player 12's third innings", "12 | 2025-05-22 | 5 | 91", "86 + 5 = 91."),
       ("player 9 batted once, 42 runs", "9 | 2025-03-27 | 42 | 42", "One innings: the total is that innings.")],
      ["The date lives in matches, so join first.",
       "Then a running SUM that restarts for each player.",
       "SUM(b.runs) OVER (PARTITION BY b.player_id ORDER BY m.match_date, m.match_id)."],
      """
SELECT b.player_id, m.match_date, b.runs,
       SUM(b.runs) OVER (PARTITION BY b.player_id ORDER BY m.match_date, m.match_id) AS career_runs
FROM batting b
JOIN matches m ON m.match_id = b.match_id
ORDER BY b.player_id, m.match_date, m.match_id;
""",
      "The join brings each innings its match date. The window is split by player and ordered by date, so SUM adds "
      "that player's innings up to the current one.",
      "Ordering only by match_id: match ids need not follow dates, so 'so far' would follow the wrong sequence.",
      ["E5", "E14", "H1"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M7", "Share of a customer's money",
      "From the accounts table, show each account's balance as a percentage of the total balance of all accounts of "
      "the same customer, rounded to 2 decimals. Return customer_id, account_no, balance and pct_of_customer, "
      "ordered by customer_id and account_no.",
      "banking", ["accounts"],
      [("customer 1 has four accounts totalling 1362237.61", "1 | SB09938536 | 858658.82 | 63.03",
        "858658.82 / 1362237.61 x 100 = 63.03."),
       ("customer 2: 165408.71 and 0.0", "2 | SB94578088 | 165408.71 | 100.0", "The other account holds nothing."),
       ("customer 3 has one account", "3 | FD71939902 | 842808.05 | 100.0", "A single account is 100% of the total.")],
      ["Divide each balance by its customer's total.",
       "Get the customer's total on each row with a partitioned SUM.",
       "100.0 * balance / SUM(balance) OVER (PARTITION BY customer_id)."],
      """
SELECT customer_id, account_no, balance,
       ROUND(100.0 * balance / SUM(balance) OVER (PARTITION BY customer_id), 2) AS pct_of_customer
FROM accounts
ORDER BY customer_id, account_no;
""",
      "SUM(balance) OVER (PARTITION BY customer_id) is the customer's total, repeated on each of their rows, so a "
      "division gives the share. A customer whose accounts are all 0 gives NULL (division by zero) in SQLite.",
      "Using SUM(balance) OVER () without PARTITION BY: that divides by the bank's total, not the customer's.",
      ["E17", "M15", "H2"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL also returns NULL when dividing by zero (with the default SQL mode)."),

    P("M8", "Three-viewing moving average",
      "From the watch_history table, show for each viewing the average minutes_watched over that viewing and the same "
      "user's two viewings before it, rounded to 2 decimals. Order each user's viewings by watched_on, title_id, "
      "episode_id, minutes_watched. Return user_id, watched_on, minutes_watched and moving_avg, in that same order "
      "(user_id first).",
      "streaming", ["watch_history"],
      [("user 4: 25, 128, 52 minutes", "4 | 2025-02-07 | 52 | 68.33", "(25 + 128 + 52) / 3 = 68.33."),
       ("user 4's next viewing: 45", "4 | 2025-02-20 | 45 | 75.0", "The window slides: (128 + 52 + 45) / 3 = 75."),
       ("user 1's first viewing: 151", "1 | 2024-05-26 | 151 | 151.0", "At the start only one viewing is in the frame.")],
      ["The frame should be 'this row and the 2 rows before it', not everything so far.",
       "A frame clause sets exactly which rows the window covers.",
       "AVG(minutes_watched) OVER (PARTITION BY user_id ORDER BY ... ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)."],
      """
SELECT user_id, watched_on, minutes_watched,
       ROUND(AVG(minutes_watched) OVER (PARTITION BY user_id ORDER BY watched_on, title_id, episode_id, minutes_watched
                                       ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg
FROM watch_history
ORDER BY user_id, watched_on, title_id, episode_id, minutes_watched;
""",
      "ROWS BETWEEN 2 PRECEDING AND CURRENT ROW limits the frame to at most three rows, so AVG becomes a moving "
      "average. Near the start of each user the frame is shorter and averages fewer rows.",
      "Leaving out the frame: the default running frame averages all viewings so far, not just the last three.",
      ["M14", "E5", "M2"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M9", "Best offer per student",
      "Using the offers and companies tables, return each student's best offer: highest ctc_lpa, and on a tie the "
      "earlier offer_date. Skip offers whose company is not in the companies table. Return roll_no, company (its "
      "name) and ctc_lpa, ordered by roll_no.",
      "placements", ["offers", "companies"],
      [("21EC001 has offers of 12.0, 12.2, 12.0 and 3.7", "21EC001 | Tarang Fintech | 12.2", "12.2 is the highest."),
       ("22CS001: 27.2 (Neelkanth Infra) and NULL", "22CS001 | Neelkanth Infra | 27.2",
        "In a descending order SQLite puts NULL last, so 27.2 wins."),
       ("22ME002: 12.0 and 4.6", "22ME002 | Neelkanth Infra | 12.0", "The 12.0 offer is the best.")],
      ["Number each student's offers from best to worst.",
       "Join companies first so the name is there, then keep row 1.",
       "ROW_NUMBER() OVER (PARTITION BY o.roll_no ORDER BY o.ctc_lpa DESC, o.offer_date) and rn = 1."],
      """
WITH ranked AS (
  SELECT o.roll_no, c.name AS company, o.ctc_lpa,
         ROW_NUMBER() OVER (PARTITION BY o.roll_no ORDER BY o.ctc_lpa DESC, o.offer_date) AS rn
  FROM offers o
  JOIN companies c ON c.company_id = o.company_id
)
SELECT roll_no, company, ctc_lpa
FROM ranked
WHERE rn = 1
ORDER BY roll_no;
""",
      "After the join, ROW_NUMBER ranks each student's offers by ctc (best first, earlier date on a tie) and the outer "
      "query keeps the top one. Offers from unknown companies are removed before ranking, so they can never win.",
      "Using MAX(ctc_lpa) with GROUP BY roll_no and selecting c.name too: the name is not guaranteed to come from the "
      "best offer's row.",
      ["M3", "M1", "H9"],
      [("h1", "INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) VALUES "
              "('ZZ001', 999, 50.0, '2025-01-01'), ('ZZ001', 1, 10.0, '2025-02-01');"),
       ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL also sorts NULL first in ASC and last in DESC, so the result matches."),

    P("M10", "Order number and gap per customer",
      "From the orders table, show for each order the customer's order number (1 for their first, by order_date then "
      "order_id) and the days since their previous order (NULL for the first). Return customer_id, order_id, "
      "order_date, order_no and days_since_prev, ordered by customer_id and order_no.",
      "shop", ["orders"],
      [("customer 1: 2024-02-03, 2024-05-04, 2024-11-25", "1 | 5003 | 2024-05-04 | 2 | 91", "91 days after the first."),
       ("customer 2: 2025-06-18 then 2025-06-28", "2 | 5010 | 2025-06-28 | 3 | 10", "Ten days between the two."),
       ("customer 3 ordered once", "3 | 5005 | 2024-10-02 | 1 | NULL", "No previous order.")],
      ["Two window functions over the same window: one counts, one looks back.",
       "Use julianday for the day difference.",
       "ROW_NUMBER() and LAG(order_date), both OVER (PARTITION BY customer_id ORDER BY order_date, order_id)."],
      """
SELECT customer_id, order_id, order_date,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date, order_id) AS order_no,
       CAST(julianday(order_date) - julianday(LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date, order_id)) AS INTEGER) AS days_since_prev
FROM orders
ORDER BY customer_id, order_no;
""",
      "Both windows split by customer and sort by date. ROW_NUMBER gives the order's position, and LAG fetches the "
      "previous date for the day difference.",
      "Using RANK for the order number: two orders on the same day would both be number 2 and the next would be 4.",
      ["M5", "E4", "H7"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL: DATEDIFF(order_date, LAG(order_date) OVER (...)) replaces the julianday difference."),

    P("M11", "Cumulative bookings by date",
      "From the bookings table, count the bookings for each travel_date and show a cumulative count up to that date. "
      "Return travel_date, bookings and cumulative_bookings, ordered by travel_date.",
      "trains", ["bookings"],
      [("2024-04-19, 2024-04-28, 2024-05-02 each have 1 booking", "2024-05-02 | 1 | 3", "1 + 1 + 1 = 3."),
       ("2024-10-31 has 6 bookings", "2024-10-31 | 6 | 12", "6 added to the 6 before it."),
       ("the last date 2025-03-14", "2025-03-14 | 1 | 14", "All 14 bookings by then.")],
      ["First count per date, then add the counts up.",
       "A window function can wrap an aggregate: the window runs after GROUP BY.",
       "SUM(COUNT(*)) OVER (ORDER BY travel_date)."],
      """
SELECT travel_date, COUNT(*) AS bookings,
       SUM(COUNT(*)) OVER (ORDER BY travel_date) AS cumulative_bookings
FROM bookings
GROUP BY travel_date
ORDER BY travel_date;
""",
      "GROUP BY makes one row per date with COUNT(*). The window SUM then runs over those grouped rows in date order, "
      "giving a running total of the daily counts.",
      "Writing COUNT(*) OVER (ORDER BY travel_date) on the ungrouped table: you get one row per booking, not per date.",
      ["M2", "E5", "M4"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M12", "Doctors ranked by fees",
      "Using the appointments and doctors tables, total the fee of completed appointments per doctor and rank the "
      "doctors with DENSE_RANK, highest total first. Return name, earned and fee_rank, ordered by fee_rank and name.",
      "hospital", ["appointments", "doctors"],
      [("Dr. Garima Chauhan: completed fees 1050 + 800 + 1200 + 950", "Dr. Garima Chauhan | 4000.0 | 1",
        "The largest total ranks 1."),
       ("Dr. Bhaskar Bora: 1350 completed, 1000 cancelled", "Dr. Bhaskar Bora | 1350.0 | 2",
        "Only completed appointments count."),
       ("Dr. Biswajit Behera has only no-shows and a cancellation", "(not returned)", "No completed appointments.")],
      ["Group by doctor to get the totals, then rank those totals.",
       "A window function can rank an aggregate directly in the same SELECT.",
       "DENSE_RANK() OVER (ORDER BY SUM(a.fee) DESC)."],
      """
SELECT d.name, SUM(a.fee) AS earned,
       DENSE_RANK() OVER (ORDER BY SUM(a.fee) DESC) AS fee_rank
FROM appointments a
JOIN doctors d ON d.doctor_id = a.doctor_id
WHERE a.status = 'completed'
GROUP BY d.doctor_id, d.name
ORDER BY fee_rank, d.name;
""",
      "WHERE keeps completed visits, GROUP BY makes one row per doctor, and DENSE_RANK then orders those grouped rows "
      "by their totals. Grouping by doctor_id keeps two doctors with the same name apart.",
      "Ranking by a.fee instead of SUM(a.fee): after GROUP BY there is no single fee per doctor to rank on.",
      ["M20", "M15", "E3"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M13", "Distance from the department average",
      "From the employees table, for employees who have a department, show how far their salary is above (+) or "
      "below (-) their department's average salary, rounded to 2 decimals. Return emp_id, name, dept_id, salary and "
      "diff_from_dept_avg, ordered by dept_id and emp_id.",
      "hr", ["employees"],
      [("Engineering (dept 1) averages 1941666.67", "102 | Jignesh Desai | 1 | 3500000 | 1558333.33",
        "3500000 - 1941666.67."),
       ("Bhaskar Baruah, dept 1, earns 950000", "111 | Bhaskar Baruah | 1 | 950000 | -991666.67", "Below average."),
       ("Gurleen Gill is alone in dept 3", "110 | Gurleen Gill | 3 | 1300000 | 0.0", "She is her department's average.")],
      ["You need each department's average on each employee's row.",
       "Use AVG as a window split by department.",
       "salary - AVG(salary) OVER (PARTITION BY dept_id), with WHERE dept_id IS NOT NULL."],
      """
SELECT emp_id, name, dept_id, salary,
       ROUND(salary - AVG(salary) OVER (PARTITION BY dept_id), 2) AS diff_from_dept_avg
FROM employees
WHERE dept_id IS NOT NULL
ORDER BY dept_id, emp_id;
""",
      "The WHERE runs first and removes people without a department; then AVG OVER (PARTITION BY dept_id) puts each "
      "department's average on its rows, ready to subtract.",
      "Joining to a GROUP BY subquery works too, but forgetting the IS NOT NULL filter would make the NULL-department "
      "people a group of their own.",
      ["E8", "E7", "M7"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M14", "Moving average of daily sales",
      "Using the sales and products tables, compute revenue (qty x price) per sale_date, then show for each date the "
      "average revenue of that date and the two sale dates before it (dates with no sales are not counted), rounded "
      "to 2 decimals. Return sale_date, revenue and avg_3_days, ordered by sale_date.",
      "kirana", ["sales", "products"],
      [("2025-03-01: 254, 2025-03-02: 308", "2025-03-02 | 308.0 | 281.0", "(254 + 308) / 2 = 281."),
       ("2025-03-03: 4750", "2025-03-03 | 4750.0 | 1770.67", "(254 + 308 + 4750) / 3 = 1770.67."),
       ("no sales on 2025-03-04, then 728 on 2025-03-05", "2025-03-05 | 728.0 | 1928.67",
        "The frame is the last three sale dates: 308, 4750, 728.")],
      ["Get one row per date first.",
       "Then average the current row and the two before it.",
       "AVG(revenue) OVER (ORDER BY sale_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)."],
      """
WITH daily AS (
  SELECT s.sale_date, SUM(s.qty * p.price) AS revenue
  FROM sales s
  JOIN products p ON p.product_id = s.product_id
  GROUP BY s.sale_date
)
SELECT sale_date, revenue,
       ROUND(AVG(revenue) OVER (ORDER BY sale_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS avg_3_days
FROM daily
ORDER BY sale_date;
""",
      "The CTE builds daily revenue. The ROWS frame counts rows, not calendar days, so it covers the current and the "
      "two previous sale dates even when there are gaps between them.",
      "Running the moving average over bill lines before grouping: the frame would cover three lines, not three days.",
      ["M8", "M4", "E5"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M15", "Restaurant share of delivered revenue",
      "Using the orders and restaurants tables, total the amount of delivered orders per restaurant and show each "
      "restaurant's percentage of all delivered revenue, rounded to 2 decimals. Return name, revenue and pct_share, "
      "ordered by revenue descending and then name.",
      "food", ["orders", "restaurants"],
      [("Tulsi Tiffin Room delivered 1783 + 1609", "Tulsi Tiffin Room | 3392.0 | 62.61", "3392 of 5418 delivered = 62.61%."),
       ("Momo Mountain Hut delivered 349 + 349", "Momo Mountain Hut | 698.0 | 12.88", "698 / 5418 x 100."),
       ("Green Leaf Bowls has only a cancelled order", "(not returned)", "It has no delivered revenue.")],
      ["Group by restaurant for each total; the grand total is the sum of those totals.",
       "A window over the grouped rows can add up the group sums.",
       "100.0 * SUM(o.amount) / SUM(SUM(o.amount)) OVER ()."],
      """
SELECT r.name, SUM(o.amount) AS revenue,
       ROUND(100.0 * SUM(o.amount) / SUM(SUM(o.amount)) OVER (), 2) AS pct_share
FROM orders o
JOIN restaurants r ON r.restaurant_id = o.restaurant_id
WHERE o.status = 'delivered'
GROUP BY r.restaurant_id, r.name
ORDER BY revenue DESC, r.name;
""",
      "SUM(o.amount) is each restaurant's total after GROUP BY; SUM(SUM(o.amount)) OVER () adds those totals across "
      "all groups, giving the grand total on every row.",
      "Dividing by a subquery over all orders without the delivered filter: the shares then no longer add up to 100.",
      ["E17", "M7", "H2"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M16", "Each sender's biggest transfer",
      "From the transactions table, for successful transactions only, return each sender's largest transaction; if "
      "several tie for the largest amount, return all of them. Return sender_id, txn_id and amount, ordered by "
      "sender_id and txn_id.",
      "upi", ["transactions"],
      [("sender 3 sent 29177, 7196 and 9852", "3 | 5 | 29177.0", "29177 is the largest."),
       ("sender 2's 1326 and 2728 failed; 2000 succeeded", "2 | 13 | 2000.0", "Failed ones are not considered."),
       ("a sender with two transfers of the same top amount", "both rows", "RANK gives both rank 1.")],
      ["Rank each sender's transfers by amount.",
       "Ties should both stay, so pick the ranking function that repeats numbers.",
       "RANK() OVER (PARTITION BY sender_id ORDER BY amount DESC), keep rank 1."],
      """
WITH ranked AS (
  SELECT sender_id, txn_id, amount,
         RANK() OVER (PARTITION BY sender_id ORDER BY amount DESC) AS rnk
  FROM transactions
  WHERE status = 'success'
)
SELECT sender_id, txn_id, amount
FROM ranked
WHERE rnk = 1
ORDER BY sender_id, txn_id;
""",
      "RANK gives every transaction with the sender's top amount rank 1, so the filter keeps all tied rows. The status "
      "filter runs before the window, so failed transfers never get ranked.",
      "Using ROW_NUMBER: when two transfers tie for the largest, only one is returned.",
      ["M18", "M1", "M3"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M17", "Viewers in three buckets",
      "From the watch_history table, total minutes_watched per user and split the users into 3 buckets with NTILE, "
      "bucket 1 for the heaviest viewers (break ties by user_id). Return user_id, total_minutes and bucket, ordered by "
      "bucket, total_minutes descending and user_id.",
      "streaming", ["watch_history"],
      [("user 4 watched 361 minutes, user 1 207", "4 | 361 | 1, 1 | 207 | 1", "5 users in 3 buckets: sizes 2, 2, 1."),
       ("users 5 (136) and 2 (134)", "both in bucket 2", "The next two users."),
       ("user 3 watched 57 minutes", "3 | 57 | 3", "The lightest viewer is alone in bucket 3.")],
      ["Total per user first.",
       "Then deal the users into 3 groups in order of total.",
       "NTILE(3) OVER (ORDER BY total_minutes DESC, user_id)."],
      """
WITH totals AS (
  SELECT user_id, SUM(minutes_watched) AS total_minutes
  FROM watch_history
  GROUP BY user_id
)
SELECT user_id, total_minutes,
       NTILE(3) OVER (ORDER BY total_minutes DESC, user_id) AS bucket
FROM totals
ORDER BY bucket, total_minutes DESC, user_id;
""",
      "The CTE gives one row per user. NTILE(3) splits those rows into 3 groups by position; when the count does not "
      "divide evenly, the earlier buckets get the extra rows.",
      "Running NTILE over watch_history rows directly: users would be split by viewing, and one user could land in "
      "several buckets.",
      ["E10", "M12", "H2"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M18", "Top scorer of each match",
      "Using the batting and players tables, return the top scorer of each match; if players tie for the most runs, "
      "return all of them. Skip innings whose player is not in the players table. Return match_id, name and runs, "
      "ordered by match_id and name.",
      "cricket", ["batting", "players"],
      [("match 1: Amrendra Jha 50, Kundan Choudhary 42", "1 | Amrendra Jha | 50", "50 beats 42."),
       ("match 5: Janhavi Kulkarni 13, Rashmi Bhat 4", "5 | Janhavi Kulkarni | 13", "The higher score."),
       ("two players with the same top score in one match", "both rows", "RANK keeps ties.")],
      ["Rank innings inside each match.",
       "Join players so you can show names, then filter rank 1.",
       "RANK() OVER (PARTITION BY b.match_id ORDER BY b.runs DESC), keep rnk = 1."],
      """
WITH ranked AS (
  SELECT b.match_id, p.name, b.runs,
         RANK() OVER (PARTITION BY b.match_id ORDER BY b.runs DESC) AS rnk
  FROM batting b
  JOIN players p ON p.player_id = b.player_id
)
SELECT match_id, name, runs
FROM ranked
WHERE rnk = 1
ORDER BY match_id, name;
""",
      "The window ranks innings per match, highest runs first; RANK keeps every tied top scorer. The inner join drops "
      "unknown players before ranking.",
      "Using DENSE_RANK and keeping rank <= 1 is fine, but using ROW_NUMBER drops a tied top scorer.",
      ["M16", "M1", "E3"],
      [("h1", "INSERT INTO batting (match_id, player_id, runs, balls) VALUES (1, 999, 500, 200);"),
       ("h2", ""), ("h3", "")], ordered=True),

    P("M19", "Running total of EMIs paid",
      "From the emi_payments table, consider only paid EMIs (paid_date is not NULL) and show for each the running "
      "total paid on that loan in due_date order. Return loan_id, due_date, paid_date, amount and paid_so_far, "
      "ordered by loan_id and due_date.",
      "banking", ["emi_payments"],
      [("loan 1: three paid EMIs of 39591", "1 | 2024-02-08 | 2024-02-08 | 39591.0 | 118773.0", "3 x 39591 = 118773."),
       ("loan 2: one paid, two unpaid", "2 | 2024-05-14 | 2024-05-14 | 24143.0 | 24143.0",
        "Only the paid EMI appears."),
       ("loan 6 EMI due 2024-08-28 paid late on 2024-09-09", "6 | 2024-08-28 | 2024-09-09 | 10772.0 | 10772.0",
        "Late but paid, so it counts.")],
      ["Filter the paid EMIs, then a running SUM per loan.",
       "WHERE is applied before window functions are computed.",
       "SUM(amount) OVER (PARTITION BY loan_id ORDER BY due_date) with WHERE paid_date IS NOT NULL."],
      """
SELECT loan_id, due_date, paid_date, amount,
       SUM(amount) OVER (PARTITION BY loan_id ORDER BY due_date) AS paid_so_far
FROM emi_payments
WHERE paid_date IS NOT NULL
ORDER BY loan_id, due_date;
""",
      "WHERE removes unpaid EMIs before the window runs, so the running SUM only adds paid amounts. due_date is unique "
      "within a loan, so the default frame is a plain running total.",
      "Using SUM(CASE WHEN paid_date IS NOT NULL ...) without the WHERE: the unpaid rows would still be listed.",
      ["E5", "E18", "H5"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("M20", "Colleges ranked by placed students",
      "Using the offers, students and colleges tables, count the distinct students with at least one offer in each "
      "college and rank the colleges with RANK, most placed first. Skip offers whose student or college is unknown. "
      "Return name, placed and college_rank, ordered by college_rank and name.",
      "placements", ["offers", "students", "colleges"],
      [("Brahmaputra Delta: 22CS001 (two offers) and 22ME001", "Brahmaputra Delta Institute of Technology | 2 | 1",
        "Two distinct students."),
       ("Ganga Valley: 21EC001 (four offers) and 22ME002", "Ganga Valley Engineering College | 2 | 1",
        "Counting distinct roll_no gives 2, tying for rank 1."),
       ("Sahyadri Peaks: only 21CE001", "Sahyadri Peaks College of Engineering | 1 | 3", "RANK skips 2 after the tie.")],
      ["One student can have many offers; count each student once.",
       "Group by college, then rank the counts.",
       "COUNT(DISTINCT o.roll_no) and RANK() OVER (ORDER BY COUNT(DISTINCT o.roll_no) DESC)."],
      """
SELECT c.name, COUNT(DISTINCT o.roll_no) AS placed,
       RANK() OVER (ORDER BY COUNT(DISTINCT o.roll_no) DESC) AS college_rank
FROM offers o
JOIN students s ON s.roll_no = o.roll_no
JOIN colleges c ON c.college_id = s.college_id
GROUP BY c.college_id, c.name
ORDER BY college_rank, c.name;
""",
      "The joins link each offer to a college; COUNT(DISTINCT roll_no) counts placed students per college. RANK then "
      "orders the grouped rows, giving tied colleges the same rank.",
      "Using COUNT(*): a student with four offers would count four times.",
      ["M12", "E2", "H9"],
      [("h1", "INSERT INTO students (roll_no, name, branch, cgpa, college_id) VALUES ('ZZ001', 'Test Student', 'CSE', 7.0, 99); "
              "INSERT INTO offers (roll_no, company_id, ctc_lpa, offer_date) VALUES ('ZZ001', 1, 10.0, '2025-01-01');"),
       ("h2", ""), ("h3", "")], ordered=True,
      equivalent={"L4 join: JOIN -> LEFT JOIN": "An offer with an unknown roll_no gets a NULL college_id from the left "
                  "join, and the following inner join to colleges drops it, so the result is always the same."}),

    # ------------------------------------------------------------------ HARD
    P("H1", "First and latest innings",
      "Using the batting and matches tables, return one row per player with the runs of their first innings and of "
      "their latest innings, taking innings in match_date order (then match_id). Use FIRST_VALUE and LAST_VALUE. "
      "Return player_id, first_runs and latest_runs, ordered by player_id.",
      "cricket", ["batting", "matches"],
      [("player 12: 50 (2024-04-30), 36, 5 (2025-05-22)", "12 | 50 | 5", "First innings 50, latest 5."),
       ("player 5: 42 then 4", "5 | 42 | 4", "LAST_VALUE needs a frame that reaches the last row."),
       ("player 9 batted once (42)", "9 | 42 | 42", "One innings is both first and latest.")],
      ["FIRST_VALUE is easy with ORDER BY; LAST_VALUE is the trap.",
       "With ORDER BY, the default frame ends at the current row, so LAST_VALUE just returns the current row.",
       "Use ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING, then SELECT DISTINCT to get one row per player."],
      """
SELECT DISTINCT b.player_id,
       FIRST_VALUE(b.runs) OVER w AS first_runs,
       LAST_VALUE(b.runs) OVER w AS latest_runs
FROM batting b
JOIN matches m ON m.match_id = b.match_id
WINDOW w AS (PARTITION BY b.player_id ORDER BY m.match_date, m.match_id
             ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
ORDER BY b.player_id;
""",
      "The full frame lets LAST_VALUE see the player's final innings from every row. Each of the player's rows then "
      "carries the same pair of values, so DISTINCT folds them into one row. The WINDOW clause names the window once "
      "for both functions.",
      "Leaving out the frame: LAST_VALUE then returns each row's own runs, and DISTINCT leaves several rows per player.",
      ["E16", "M6", "H8"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL 8 supports the named WINDOW clause and the same frame."),

    P("H2", "Customers making up 80% of spend",
      "Using the orders and order_items tables, total each customer's spend (qty x price). Sort customers by spend, "
      "highest first (break ties by customer_id), and return the customers needed to reach 80% of all spend: every "
      "customer whose spend before them (the cumulative total excluding themselves) is still below 80% of the grand "
      "total. Return customer_id, total and cum_pct (cumulative spend including them as a percentage of the grand "
      "total, rounded to 2 decimals), ordered by total descending and customer_id.",
      "shop", ["orders", "order_items"],
      [("customer 2 spends 15632 of 31095", "2 | 15632.0 | 50.27", "Nothing before them, so they are needed."),
       ("customer 1 spends 9189", "1 | 9189.0 | 79.82", "Before them 50.27% < 80%, so they count; now 79.82%."),
       ("customer 4 spends 5675", "4 | 5675.0 | 98.07",
        "79.82% before is still below 80%, so customer 4 is needed to cross the line; customer 3 is not.")],
      ["Build each customer's total, then a running total in spend order.",
       "Use a ROWS frame and a tie-breaker so tied customers get different running totals.",
       "SUM(total) OVER (ORDER BY total DESC, customer_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), and keep "
       "rows where cum - total < 0.8 * grand."],
      """
WITH spend AS (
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
ORDER BY total DESC, customer_id;
""",
      "The first CTE totals spend per customer. The second adds a running total in spend order and the grand total. "
      "A customer is needed while the spend before them (cum - total) has not yet reached 80%, which also keeps the "
      "customer who pushes the share over the line.",
      "Filtering on cum <= 0.8 * grand: that drops the customer who crosses 80%, so the returned group never reaches 80%.",
      ["E17", "M15", "M17"],
      [("h1", "DELETE FROM order_items; DELETE FROM orders; "
              "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) VALUES "
              "(1, 1, '2025-01-01', 'UPI', NULL), (2, 2, '2025-01-02', 'UPI', NULL), (3, 3, '2025-01-03', 'UPI', NULL); "
              "INSERT INTO order_items (order_id, product_id, qty, price) VALUES "
              "(1, 1, 1, 50.0), (2, 1, 1, 30.0), (3, 1, 1, 20.0);"),
       ("h2", ""), ("h3", "")], ordered=True,
      equivalent={"L4 join: JOIN -> LEFT JOIN": "An order with no items adds a NULL that SUM ignores; a customer whose "
                  "orders all lack items gets a NULL total, which sorts last and fails the WHERE comparison, so the "
                  "result is always the same."}),

    P("H3", "Longest daily streak",
      "From the lessons_done table, find each learner's longest streak of consecutive calendar days with at least one "
      "finished lesson (several lessons on one day count as one day). Return learner_id and longest_streak, ordered "
      "by longest_streak descending and then learner_id.",
      "elearning", ["lessons_done"],
      [("learner 1 studied on 04-05 and 04-06, then a month later", "1 | 2", "Two days in a row."),
       ("learner 2 studied on 06-23 and 06-24", "2 | 2", "Another two-day streak."),
       ("learner 3: 05-31, 07-01, 07-03", "3 | 1", "No two dates are next to each other.")],
      ["Reduce the data to distinct (learner, day) pairs first.",
       "On consecutive days, the date minus the row number stays constant: that value labels each streak.",
       "julianday(done_on) - ROW_NUMBER() OVER (PARTITION BY learner_id ORDER BY done_on), group by it, count, then take MAX."],
      """
WITH days AS (
  SELECT DISTINCT learner_id, done_on
  FROM lessons_done
),
grp AS (
  SELECT learner_id, done_on,
         julianday(done_on) - ROW_NUMBER() OVER (PARTITION BY learner_id ORDER BY done_on) AS island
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
ORDER BY longest_streak DESC, learner_id;
""",
      "When days are consecutive, the day number and the row number both go up by 1, so their difference is the same "
      "for the whole streak. Grouping by that difference gives each streak, COUNT gives its length, and MAX picks the "
      "longest per learner. DISTINCT matters: two lessons on one day would otherwise break the pattern.",
      "Skipping the DISTINCT step: a day with two lessons adds an extra row number, which splits a real streak in two.",
      ["M5", "H4", "H5"],
      [("h1", "INSERT INTO lessons_done (learner_id, lesson_id, done_on) VALUES "
              "(9001, 1, '2026-01-01'), (9001, 2, '2026-01-02'), (9001, 3, '2026-01-02'), (9001, 4, '2026-01-03');"),
       ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL: use DATE_SUB(done_on, INTERVAL ROW_NUMBER() OVER (...) DAY) or TO_DAYS(done_on) - ROW_NUMBER() as the label."),

    P("H4", "Repeat transfers within 30 days",
      "From the transactions table, consider successful transactions only. Return every transaction for which the "
      "same sender made at least one other successful transaction in the 30 days before it (txn_time within 30 days "
      "earlier, inclusive). Return txn_id, sender_id, txn_time and amount, ordered by txn_id.",
      "upi", ["transactions"],
      [("sender 4: txn 1 on 2024-03-13, txn 2 on 2024-04-01", "2 | 4 | 2024-04-01 13:36:15 | 500.0",
        "19 days after txn 1, so it is a repeat."),
       ("sender 3: txn 5 on 2024-10-04, txn 6 on 2024-10-17", "6 | 3 | 2024-10-17 18:12:25 | 7196.0",
        "13 days after txn 5."),
       ("sender 5: successful transfers months apart", "(not returned)", "No two of them are within 30 days.")],
      ["Count, for each transaction, the sender's transactions in the 30 days up to it.",
       "A RANGE frame can be measured in values of the ORDER BY expression instead of rows.",
       "COUNT(*) OVER (PARTITION BY sender_id ORDER BY julianday(txn_time) RANGE BETWEEN 30 PRECEDING AND CURRENT ROW), keep >= 2."],
      """
SELECT txn_id, sender_id, txn_time, amount
FROM (
  SELECT txn_id, sender_id, txn_time, amount,
         COUNT(*) OVER (PARTITION BY sender_id ORDER BY julianday(txn_time)
                        RANGE BETWEEN 30 PRECEDING AND CURRENT ROW) AS in_window
  FROM transactions
  WHERE status = 'success'
)
WHERE in_window >= 2
ORDER BY txn_id;
""",
      "Ordering by julianday makes the window key a number of days, so RANGE BETWEEN 30 PRECEDING AND CURRENT ROW "
      "covers everything from 30 days earlier up to now. A count of 2 or more means at least one earlier transfer in "
      "that span (or one at the exact same time).",
      "Using ROWS BETWEEN 1 PRECEDING AND CURRENT ROW: that looks at the previous transaction however long ago it was.",
      ["H3", "M10", "E6"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL 8: ORDER BY txn_time RANGE BETWEEN INTERVAL 30 DAY PRECEDING AND CURRENT ROW."),

    P("H5", "Two missed EMIs in a row",
      "From the emi_payments table, find every pair of back-to-back EMIs of the same loan (consecutive due dates) "
      "that are both unpaid (paid_date is NULL). Return loan_id, first_missed (the earlier due_date) and "
      "second_missed (the later due_date), ordered by loan_id and second_missed.",
      "banking", ["emi_payments"],
      [("loan 2: paid 2024-05-14, unpaid 2024-06-14 and 2024-07-14", "2 | 2024-06-14 | 2024-07-14",
        "Two unpaid EMIs in a row."),
       ("loan 5: paid 2024-08-26, unpaid 2024-09-26", "(not returned)", "Only one unpaid EMI."),
       ("a loan whose very first EMI is unpaid", "not paired with anything",
        "LAG's default value 'x' marks 'no previous EMI', so a first EMI never counts as the second of a pair.")],
      ["Put the previous EMI's paid_date and due_date on each row.",
       "LAG returns NULL both for 'previous unpaid' and 'no previous row'; give it a default to tell them apart.",
       "LAG(paid_date, 1, 'x') OVER (PARTITION BY loan_id ORDER BY due_date), then keep rows where both are NULL."],
      """
WITH flagged AS (
  SELECT loan_id, due_date, paid_date,
         LAG(paid_date, 1, 'x') OVER (PARTITION BY loan_id ORDER BY due_date) AS prev_paid,
         LAG(due_date) OVER (PARTITION BY loan_id ORDER BY due_date) AS prev_due
  FROM emi_payments
)
SELECT loan_id, prev_due AS first_missed, due_date AS second_missed
FROM flagged
WHERE paid_date IS NULL AND prev_paid IS NULL
ORDER BY loan_id, due_date;
""",
      "Each row learns about the EMI just before it. The third argument of LAG is returned when there is no earlier "
      "row, so a NULL prev_paid really means 'the previous EMI was not paid'. Three unpaid in a row give two pairs.",
      "Using LAG(paid_date) without a default: a loan's first EMI, if unpaid, looks like it follows an unpaid EMI.",
      ["H3", "M19", "E18"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("H6", "Always spending more",
      "Using the orders and customers tables, look at each customer's delivered orders in order_time order (then "
      "order_id). Return customers with at least 2 delivered orders where every order's amount is strictly greater "
      "than the one before it. Skip customers not in the customers table. Return name and delivered_orders (the "
      "count), ordered by name.",
      "food", ["orders", "customers"],
      [("Chaitra Rai: delivered 349, then 1609", "Chaitra Rai | 2", "Each amount is higher than the one before."),
       ("Navdeep Gill: delivered 499, then 349", "(not returned)", "The second order is smaller."),
       ("Sirisha Reddy: one delivered order", "(not returned)", "Needs at least two.")],
      ["Put the previous delivered amount next to each delivered order.",
       "A customer qualifies if no row breaks the rule (amount <= previous).",
       "LAG(amount) OVER (PARTITION BY customer_id ORDER BY order_time, order_id), then GROUP BY with HAVING."],
      """
WITH seq AS (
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
   AND SUM(CASE WHEN s.prev_amount IS NOT NULL AND s.amount <= s.prev_amount THEN 1 ELSE 0 END) = 0
ORDER BY c.name;
""",
      "The CTE keeps delivered orders and attaches the previous delivered amount. A customer passes when there are at "
      "least two rows and no row has an amount less than or equal to the one before it; the first row (NULL previous) "
      "is ignored.",
      "Filtering status = 'delivered' after computing LAG: then the 'previous' order could be a cancelled one.",
      ["E14", "M4", "H8"],
      [("h1", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) VALUES "
              "(9001, 5555, 1, NULL, '2026-01-01 10:00:00', 100.0, 'delivered'), "
              "(9002, 5555, 1, NULL, '2026-01-02 10:00:00', 200.0, 'delivered');"),
       ("h2", ""), ("h3", "")], ordered=True),

    P("H7", "Quick readmissions",
      "From the admissions table, find admissions that came within 60 days (inclusive) of the same patient's previous "
      "admission, comparing admit dates (order by admit_date, then admission_id). Return patient_id, admission_id, "
      "prev_admit, admit_date and days_since_prev (whole days), ordered by patient_id and admission_id.",
      "hospital", ["admissions"],
      [("patient 2 admitted 2025-04-06 and again 2025-05-28", "2 | 2 | 2025-04-06 | 2025-05-28 | 52",
        "52 days apart, within 60."),
       ("patient 3 has a single admission", "(not returned)", "No previous admission."),
       ("a readmission exactly 60 days later", "returned", "The limit is inclusive.")],
      ["Bring the previous admit date onto each admission.",
       "Then measure the gap in days and filter.",
       "LAG(admit_date) OVER (PARTITION BY patient_id ORDER BY admit_date, admission_id) in a CTE, then julianday "
       "difference <= 60."],
      """
WITH prev AS (
  SELECT patient_id, admission_id, admit_date,
         LAG(admit_date) OVER (PARTITION BY patient_id ORDER BY admit_date, admission_id) AS prev_admit
  FROM admissions
)
SELECT patient_id, admission_id, prev_admit, admit_date,
       CAST(julianday(admit_date) - julianday(prev_admit) AS INTEGER) AS days_since_prev
FROM prev
WHERE julianday(admit_date) - julianday(prev_admit) <= 60
ORDER BY patient_id, admission_id;
""",
      "LAG finds the previous admission of the same patient. The filter has to be in the outer query because window "
      "results are not available in the WHERE of the query that computes them. First admissions have a NULL "
      "previous date, so the comparison is NULL and they drop out.",
      "Using < 60: an admission exactly 60 days later is left out, though the task includes it.",
      ["M10", "M5", "E20"],
      [("h1", "INSERT INTO admissions (admission_id, patient_id, ward, admit_date, discharge_date, bill_amount) VALUES "
              "(9001, 9001, 'General', '2026-01-01', '2026-01-05', 1000.0), "
              "(9002, 9001, 'General', '2026-03-02', '2026-03-04', 1000.0);"),
       ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL: DATEDIFF(admit_date, prev_admit) <= 60."),

    P("H8", "Plan upgrades",
      "From the subscriptions table, find every time a user moved to a subscription that costs more than their "
      "previous one (previous by start_date). Return user_id, prev_plan, new_plan and start_date (of the new one), "
      "ordered by user_id and start_date.",
      "streaming", ["subscriptions"],
      [("user 1: basic (149) then premium (499) from 2024-03-23", "1 | basic | premium | 2024-03-23", "499 > 149."),
       ("user 2: basic (149) then standard (299)", "2 | basic | standard | 2025-08-07", "299 > 149, an upgrade."),
       ("user 3 has one subscription", "(not returned)", "There is nothing to compare with.")],
      ["Each subscription row needs the plan and amount of the one before it.",
       "Two LAG calls over the same window.",
       "LAG(plan) and LAG(amount) OVER (PARTITION BY user_id ORDER BY start_date), keep amount > prev_amount."],
      """
WITH s AS (
  SELECT user_id, plan, start_date, amount,
         LAG(plan) OVER (PARTITION BY user_id ORDER BY start_date) AS prev_plan,
         LAG(amount) OVER (PARTITION BY user_id ORDER BY start_date) AS prev_amount
  FROM subscriptions
)
SELECT user_id, prev_plan, plan AS new_plan, start_date
FROM s
WHERE amount > prev_amount
ORDER BY user_id, start_date;
""",
      "LAG brings the previous subscription's plan and amount onto each row; comparing amounts finds the upgrades. "
      "First subscriptions have a NULL previous amount and are filtered out.",
      "Comparing plan names (plan > prev_plan): text order says 'standard' > 'premium', which is not a price order.",
      ["H6", "E14", "M4"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True),

    P("H9", "Median offer per college",
      "Using the offers and students tables, find the median ctc_lpa of the offers in each college (ignore NULL "
      "ctc_lpa; skip offers whose student is unknown). With an even number of offers, the median is the average of "
      "the two middle values. Return college_id and median_ctc rounded to 2 decimals, ordered by college_id.",
      "placements", ["offers", "students"],
      [("college 3: offers 27.2 and 15.1 (and one NULL)", "3 | 21.15", "Two values: (15.1 + 27.2) / 2 = 21.15."),
       ("college 1: 12.0, 12.2, 12.0, 3.7, 4.6, 12.0", "1 | 12.0", "Sorted: 3.7, 4.6, 12.0, 12.0, 12.0, 12.2; middle two are 12.0."),
       ("college 2: 12.0 only", "2 | 12.0", "A single value is its own median.")],
      ["Number the offers of each college in ctc order, and count them.",
       "The middle positions are (cnt + 1) / 2 and (cnt + 2) / 2 with integer division; for an odd count they are equal.",
       "ROW_NUMBER() and COUNT(*) OVER (PARTITION BY s.college_id), then AVG over rows whose rn is one of those."],
      """
WITH ranked AS (
  SELECT s.college_id, o.ctc_lpa,
         ROW_NUMBER() OVER (PARTITION BY s.college_id ORDER BY o.ctc_lpa) AS rn,
         COUNT(*) OVER (PARTITION BY s.college_id) AS cnt
  FROM offers o
  JOIN students s ON s.roll_no = o.roll_no
  WHERE o.ctc_lpa IS NOT NULL
)
SELECT college_id, ROUND(AVG(ctc_lpa), 2) AS median_ctc
FROM ranked
WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
GROUP BY college_id
ORDER BY college_id;
""",
      "ROW_NUMBER gives each offer its position in ctc order and COUNT(*) OVER gives the college's number of offers. "
      "For 6 offers the positions 3 and 4 are kept; for 5 offers both formulas give 3. Averaging the kept rows gives "
      "the median.",
      "Leaving NULL ctc_lpa in: the NULLs get row numbers and push the middle positions to the wrong offers.",
      ["M20", "M9", "E8"],
      [("h1", ""), ("h2", ""), ("h3", "")], ordered=True,
      mysql="MySQL: / is decimal division, so use (cnt + 1) DIV 2 and (cnt + 2) DIV 2.",
      equivalent={"L3 order: ORDER BY o.ctc_lpa -> ORDER BY o.ctc_lpa DESC": "The middle positions are symmetric, so "
                  "numbering from the top instead of the bottom picks the same middle values and the same median."}),

    P("H10", "Second oldest on each train",
      "Using the bookings and trains tables, return the passengers with the second-highest distinct age on each train "
      "(ignore NULL ages; if several share that age, return them all). Skip bookings whose train is not in the trains "
      "table. Return the train's name, passenger and age, ordered by name and passenger.",
      "trains", ["bookings", "trains"],
      [("Thar Sunrise Express ages: 58, 34, 34, 19", "Thar Sunrise Express | Komal Desai | 34, ... | Pallabi Gogoi | 34",
        "34 is the second-highest age, shared by two passengers."),
       ("Kaveri Breeze Express ages: 77, 59, 51, 40", "Kaveri Breeze Express | Krupa Parikh | 59", "59 comes after 77."),
       ("Hooghly Dawn Express has one passenger", "(not returned)", "There is no second age.")],
      ["'Second-highest distinct age' means ties at the top do not use up place 2.",
       "DENSE_RANK numbers distinct values with no gaps.",
       "DENSE_RANK() OVER (PARTITION BY train_no ORDER BY age DESC) = 2, after removing NULL ages."],
      """
WITH ranked AS (
  SELECT train_no, passenger, age,
         DENSE_RANK() OVER (PARTITION BY train_no ORDER BY age DESC) AS age_rank
  FROM bookings
  WHERE age IS NOT NULL
)
SELECT t.name, r.passenger, r.age
FROM ranked r
JOIN trains t ON t.train_no = r.train_no
WHERE r.age_rank = 2
ORDER BY t.name, r.passenger;
""",
      "Removing NULL ages first keeps them out of the ranking. DENSE_RANK gives the top age 1 and the next distinct age "
      "2, even if several passengers share the top age, and every passenger with that second age is returned.",
      "Using RANK: if two passengers share the oldest age, the next age gets rank 3 and nothing has rank 2.",
      ["E12", "E15", "M18"],
      [("h1", "INSERT INTO bookings (pnr, train_no, passenger, age, class, travel_date, status) VALUES "
              "('9000000001', 99999, 'Test One', 70, 'SL', '2025-01-01', 'CNF'), "
              "('9000000002', 99999, 'Test Two', 60, 'SL', '2025-01-01', 'CNF');"),
       ("h2", ""), ("h3", "")], ordered=True),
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
WINDOWED = ("the window's PARTITION BY and ORDER BY make SQLite sort the rows by those columns to compute it, which is "
            "the order the final ORDER BY asks for, so the rows come out in this order with or without it; no hidden "
            "rows can change that")
TIES_BY_ROWID = ("rows that tie on the window's sort key keep the order SQLite read them in, which is emp_id (the "
                 "INTEGER PRIMARY KEY, its rowid) order, the same tie-break the final ORDER BY asks for; no hidden rows "
                 "can change that")


MORE_CHECKS = {
    "H2": ("h1", "INSERT INTO customers (customer_id, name, city, pincode, signup_date) "
                 "VALUES (901, 'Nikhil Joshi', 'Pune', '411001', '2024-05-20'); "
                 "INSERT INTO orders (order_id, customer_id, order_date, payment_mode, coupon_code) VALUES "
                 "(9001, 1, '2025-02-01', 'UPI', NULL), (9002, 901, '2025-02-03', 'card', NULL);"),
    "E11": ("h1", "INSERT INTO products (product_id, name, category, brand, price, mrp) "
                  "VALUES (901, 'Air Fryer 4L', 'Kitchen', 'Neer Kitchenware', 899.0, 999.0);"),
    "E15": ("h1", reorder("bookings", "pnr DESC")),
    "E16": ("h1", "INSERT INTO watch_history (user_id, title_id, episode_id, watched_on, minutes_watched, device) VALUES "
                  "(1, 4, NULL, '2025-03-08', 52, 'tv'), (1, 2, NULL, '2025-03-08', 61, 'tv');"),
    "M12": ("h1", "INSERT INTO doctors (doctor_id, name, department, experience_years) VALUES (901, 'Dr. Aarti Joshi', 'Cardiology', 9); "
                  "INSERT INTO appointments (appt_id, patient_id, doctor_id, appt_date, status, fee) "
                  "VALUES (901, 2, 901, '2024-06-04', 'completed', 1050.0);"),
    "M13": ("h1", "INSERT INTO departments (dept_id, name) VALUES (6, 'Audit'); "
                  "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) VALUES "
                  "(901, 'Farhan Qureshi', 6, 101, 1200000, '2024-02-01', 'Lucknow'), "
                  "(902, 'Ishita Bose', 6, 901, 1200000, '2024-05-13', 'Kolkata'), "
                  "(903, 'Manav Shah', 6, 901, 1200001, '2024-08-19', 'Surat');"),
    "H7": ("h1", "INSERT INTO admissions (admission_id, patient_id, ward, admit_date, discharge_date, bill_amount) VALUES "
                 "(901, 2, 'General', '2025-03-20', '2025-03-25', 15000.0), "
                 "(902, 2, 'General', '2025-02-10', '2025-02-14', 12000.0), "
                 "(903, 2, 'General', '2025-01-15', '2025-01-18', 9000.0);"),
}

MORE_EQUIVALENT = {
    "E1": {"L4 order: ORDER BY rn -> no ORDER BY": WINDOWED},
    "E4": {"L4 order: ORDER BY train_no, seq -> no ORDER BY": WINDOWED},
    "E5": {"L4 order: ORDER BY order_time, order_id -> no ORDER BY": WINDOWED},
    "E6": {"L4 order: ORDER BY txn_time, txn_id -> no ORDER BY": WINDOWED},
    "E7": {"L4 order: ORDER BY patient_id -> no ORDER BY": by_rowid("patients", "patient_id")},
    "E10": {"L4 order: ORDER BY balance DESC, account_no -> no ORDER BY": WINDOWED},
    "E12": {"L4 order: ORDER BY salary_level, emp_id -> no ORDER BY": TIES_BY_ROWID},
    "E13": {"L4 order: ORDER BY bill_no, line_no -> no ORDER BY": WINDOWED},
    "E14": {"L4 order: ORDER BY player_id, match_id -> no ORDER BY": WINDOWED},
    "E17": {"L4 order: ORDER BY txn_id -> no ORDER BY": by_rowid("transactions", "txn_id")},
    "E18": {"L4 order: ORDER BY loan_id, installment_no -> no ORDER BY": WINDOWED},
    "E19": {"L4 order: ORDER BY learner_id, done_on, lesson_id -> no ORDER BY": WINDOWED},
    "E20": {"L4 order: ORDER BY patient_id, bill_date, bill_id -> no ORDER BY": WINDOWED},
    "M2": {"L4 order: ORDER BY salary DESC, emp_id -> no ORDER BY": TIES_BY_ROWID},
    "M3": {"L9 order: ORDER BY customer_id -> no ORDER BY": WINDOWED},
    "M4": {"L10 order: ORDER BY day -> no ORDER BY": WINDOWED},
    "M5": {"L4 order: ORDER BY learner_id, done_on, lesson_id -> no ORDER BY": WINDOWED},
    "M6": {"L5 order: ORDER BY b.player_id, m.match_date, m.match_id -> no ORDER BY": WINDOWED},
    "M8": {"L5 order: ORDER BY user_id, watched_on, title_id, episode_id, minutes_watched -> no ORDER BY": WINDOWED},
    "M9": {"L10 order: ORDER BY roll_no -> no ORDER BY": WINDOWED},
    "M10": {"L5 order: ORDER BY customer_id, order_no -> no ORDER BY": WINDOWED},
    "M11": {"L5 order: ORDER BY travel_date -> no ORDER BY": WINDOWED},
    "M13": {"L5 order: ORDER BY dept_id, emp_id -> no ORDER BY":
            "the window sorts by dept_id, and inside a department the rows keep the order SQLite read them in, which "
            "is emp_id (the INTEGER PRIMARY KEY, its rowid) order; no hidden rows can change that"},
    "M14": {"L10 order: ORDER BY sale_date -> no ORDER BY": WINDOWED},
    "M16": {"L10 order: ORDER BY sender_id, txn_id -> no ORDER BY":
            "the window sorts by sender_id, and a sender's tied top amounts keep the order SQLite read them in, which "
            "is txn_id (the INTEGER PRIMARY KEY, its rowid) order; no hidden rows can change that"},
    "M17": {"L9 order: ORDER BY bucket, total_minutes DESC, user_id -> no ORDER BY": WINDOWED},
    "M19": {"L5 order: ORDER BY loan_id, due_date -> no ORDER BY": WINDOWED},
    "H1": {"L8 order: ORDER BY b.player_id -> no ORDER BY": WINDOWED},
    "H2": {"L16 order: ORDER BY total DESC, customer_id -> no ORDER BY": WINDOWED,
           "L4 join: JOIN -> LEFT JOIN":
           "the WHERE tests cum - total, and total is SUM(oi.qty * oi.price) over columns of the joined order_items "
           "table: an order with no items adds NULL, so a customer with some empty orders keeps the same total and a "
           "customer with only empty orders (the hidden rows have both) gets a NULL total, which the window sums skip, "
           "which sorts after every other total, and which the WHERE drops"},
    "H5": {"L10 order: ORDER BY loan_id, due_date -> no ORDER BY": WINDOWED},
    "H8": {"L10 order: ORDER BY user_id, start_date -> no ORDER BY": WINDOWED},
    "H9": {"L13 order: ORDER BY college_id -> no ORDER BY": GROUPED,
           "L9 round: ROUND(AVG(ctc_lpa), 2) -> (AVG(ctc_lpa))":
           "every ctc_lpa has one decimal, so the median (one value or the mean of two) has at most two decimals and "
           "ROUND changes nothing"},
}
