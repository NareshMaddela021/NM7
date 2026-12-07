# Topic 4: Aggregates and GROUP BY. Built with:
#   python3 scripts/sql/build_topic.py aggregates scripts/sql/topics/aggregates.py

PROBLEMS = [
    # ------------------------------------------------------------------ Easy
    {
        "code": "E1",
        "title": "Orders with a rider",
        "text": "From the orders table, return two numbers: the total number of orders, and the number of orders "
                "that have a delivery partner assigned (partner_id is not NULL).",
        "dataset": "food",
        "tables": ["orders"],
        "examples": [
            ("all 12 sample orders; orders 2, 3, 4 and 12 have no partner_id", "12 | 8",
             "COUNT(*) counts every row, COUNT(partner_id) skips the 4 rows where partner_id is NULL."),
            ("orders 5 and 10 both have partner 1", "they add 2 to the second number",
             "COUNT(partner_id) counts rows with a value, not different partners."),
            ("an order whose partner_id is NULL", "adds 1 to the first number only",
             "NULL is ignored by COUNT(column) but the row still counts in COUNT(*)."),
        ],
        "hints": [
            "There are two flavours of COUNT and they treat NULL differently.",
            "One counts rows, the other counts non-NULL values in a column.",
            "Use COUNT(*) and COUNT(partner_id) in the same SELECT.",
        ],
        "answer": "SELECT COUNT(*) AS total_orders,\n       COUNT(partner_id) AS with_partner\nFROM orders;",
        "how": "COUNT(*) counts rows no matter what they hold. COUNT(partner_id) counts only rows where partner_id has "
               "a value, so the gap between the two is the number of unassigned orders.",
        "commonMistake": "Writing COUNT(*) with WHERE partner_id IS NOT NULL for both numbers, which makes the total "
                         "wrong; or thinking COUNT(partner_id) counts different partners.",
        "similar": ["E2", "M15"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E2",
        "title": "How many buyers",
        "text": "Return the number of different customers who have placed at least one order, using the orders "
                "table. Return a single number.",
        "dataset": "shop",
        "tables": ["orders"],
        "examples": [
            ("customer 1 placed orders 5001, 5003 and 5008", "counts once",
             "A customer with three orders is still one buyer."),
            ("orders are from customers 1, 4, 2 and 3", "4",
             "Ten orders, but only four different customer ids."),
            ("customers 5 and 6 never ordered", "not counted",
             "Only ids that appear in orders are counted."),
        ],
        "hints": [
            "Counting rows gives the number of orders, not buyers.",
            "You want each customer_id once.",
            "COUNT(DISTINCT customer_id) does it.",
        ],
        "answer": "SELECT COUNT(DISTINCT customer_id) AS buyers\nFROM orders;",
        "how": "COUNT(DISTINCT customer_id) removes repeated ids before counting, so each buyer counts once however "
               "many orders they placed.",
        "commonMistake": "Using COUNT(customer_id) or COUNT(*), which returns the number of orders (10), not buyers.",
        "similar": ["E1", "E3"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "E3",
        "title": "Units and bills",
        "text": "From the sales table, return the total quantity of units sold (sum of qty) and the number of "
                "different bills (bill_no). Return two numbers in that order.",
        "dataset": "kirana",
        "tables": ["sales"],
        "examples": [
            ("bill 1001 has three lines with qty 1, 3 and 3", "adds 7 units and 1 bill",
             "A bill has many lines; it counts once as a bill."),
            ("all 14 sample lines across bills 1001 to 1005", "31 | 5",
             "Quantities add up to 31 and there are five bill numbers."),
            ("bill 1003: qty 1 and qty 6", "adds 7 units and 1 bill",
             "SUM adds quantities; COUNT(DISTINCT) counts the bill once."),
        ],
        "hints": [
            "Two aggregates in one SELECT.",
            "Units are a SUM; bills repeat across lines.",
            "SUM(qty) and COUNT(DISTINCT bill_no).",
        ],
        "answer": "SELECT SUM(qty) AS units,\n       COUNT(DISTINCT bill_no) AS bills\nFROM sales;",
        "how": "SUM(qty) adds the quantity on every line. Since one bill has several lines, the bill count needs "
               "COUNT(DISTINCT bill_no).",
        "commonMistake": "Counting lines with COUNT(*) and calling it the number of bills.",
        "similar": ["E2", "H6"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E4",
        "title": "Salary range",
        "text": "From the employees table, return the lowest salary and the highest salary, in that order.",
        "dataset": "hr",
        "tables": ["employees"],
        "examples": [
            ("employee 112 earns 862500, the least in the sample", "first value 862500",
             "MIN picks the smallest salary."),
            ("employee 101 earns 5425000", "second value 5425000",
             "MAX picks the largest salary."),
            ("all 12 sample employees", "862500 | 5425000",
             "One row with both values; a NULL salary would simply be skipped."),
        ],
        "hints": [
            "No GROUP BY is needed: the whole table is one group.",
            "There are aggregate functions for the smallest and largest value.",
            "MIN(salary), MAX(salary).",
        ],
        "answer": "SELECT MIN(salary) AS lowest,\n       MAX(salary) AS highest\nFROM employees;",
        "how": "Without GROUP BY the aggregate runs over all rows and returns one row. MIN and MAX ignore NULL "
               "salaries.",
        "commonMistake": "Using ORDER BY salary LIMIT 1 twice in two queries instead of one SELECT with MIN and MAX.",
        "similar": ["E18", "E5"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E5",
        "title": "Average package",
        "text": "From the offers table, return the average ctc_lpa rounded to 2 decimals. Offers with no CTC "
                "recorded should not affect the average.",
        "dataset": "placements",
        "tables": ["offers"],
        "examples": [
            ("10 offers, one of them (22CS001 at company 3) has ctc_lpa NULL", "12.31",
             "AVG adds the 9 known values (110.8) and divides by 9, not 10."),
            ("offers of 27.2 and 3.7", "both are part of the 9 values",
             "Every non-NULL CTC counts once."),
            ("the NULL CTC row", "skipped",
             "AVG ignores NULL; treating it as 0 would give 11.08."),
        ],
        "hints": [
            "AVG already skips NULLs.",
            "Wrap the average to round it.",
            "ROUND(AVG(ctc_lpa), 2).",
        ],
        "answer": "SELECT ROUND(AVG(ctc_lpa), 2) AS avg_ctc\nFROM offers;",
        "how": "AVG divides the sum of non-NULL values by how many non-NULL values there are, which is exactly what "
               "is asked. ROUND(..., 2) trims it to 2 decimals.",
        "commonMistake": "Computing SUM(ctc_lpa) / COUNT(*), which divides by all rows and drags the average down.",
        "similar": ["E13", "M11"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E6",
        "title": "Bookings per class",
        "text": "From the bookings table, return each class and the number of bookings in it.",
        "dataset": "trains",
        "tables": ["bookings"],
        "examples": [
            ("8 sample bookings are in SL", "SL | 8", "All SL rows fall into one group."),
            ("bookings 4210000179, 4210000286 and 4210000614 are 3A", "3A | 3", "Three rows in the 3A group."),
            ("2A bookings: 4210000217, 4210000425, 4210000495", "2A | 3", "Every class gets one output row."),
        ],
        "hints": [
            "You want one output row per class.",
            "Group the rows, then count inside each group.",
            "GROUP BY class with COUNT(*).",
        ],
        "answer": "SELECT class, COUNT(*) AS bookings\nFROM bookings\nGROUP BY class;",
        "how": "GROUP BY class makes one group per class value and COUNT(*) counts the rows in each group.",
        "commonMistake": "Selecting passenger or pnr next to the count; columns not in GROUP BY have no single value "
                         "per group.",
        "similar": ["E14", "E9"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "E7",
        "title": "Successful money moved",
        "text": "From the transactions table, return the number of successful transactions (status 'success') and "
                "their total amount, in that order.",
        "dataset": "upi",
        "tables": ["transactions"],
        "examples": [
            ("transaction 1: 4958, success", "counted and added", "It passes the status filter."),
            ("transaction 4: 1326, failed", "ignored", "WHERE removes it before the sum."),
            ("all 14 sample transactions, 11 of them successful", "11 | 97966",
             "Only the 11 successful amounts are added."),
        ],
        "hints": [
            "Filter first, then aggregate.",
            "A WHERE clause runs before COUNT and SUM.",
            "WHERE status = 'success', then COUNT(*) and SUM(amount).",
        ],
        "answer": "SELECT COUNT(*) AS txns,\n       SUM(amount) AS total\nFROM transactions\nWHERE status = 'success';",
        "how": "WHERE keeps only successful rows; the aggregates then run over what is left and return one row.",
        "commonMistake": "Leaving out the WHERE and summing failed and pending transfers too.",
        "similar": ["E20", "M1"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E8",
        "title": "Runs per player",
        "text": "From the batting table, return each player_id and the total runs that player scored across all "
                "matches.",
        "dataset": "cricket",
        "tables": ["batting"],
        "examples": [
            ("player 12 scored 50, 36 and 5", "12 | 91", "The three innings add up to 91."),
            ("player 5 scored 42 and 4", "5 | 46", "Two innings in two matches."),
            ("player 2 batted once for 4", "2 | 4", "A single row is still a group."),
        ],
        "hints": [
            "One row per player.",
            "Add the runs within each player's group.",
            "GROUP BY player_id with SUM(runs).",
        ],
        "answer": "SELECT player_id, SUM(runs) AS total_runs\nFROM batting\nGROUP BY player_id;",
        "how": "Grouping by player_id puts all innings of a player together and SUM adds their runs. NULL runs are "
               "skipped by SUM.",
        "commonMistake": "Using COUNT(runs), which counts innings instead of adding runs.",
        "similar": ["M10", "M18"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E9",
        "title": "Star counts",
        "text": "From the ratings table, return each stars value and how many ratings gave that many stars.",
        "dataset": "streaming",
        "tables": ["ratings"],
        "examples": [
            ("five sample ratings have 4 stars", "4 | 5", "They form one group of five rows."),
            ("only user 1 gave 5 stars (title 3)", "5 | 1", "A group of one."),
            ("ratings of 1 star by user 3 on titles 5 and 4", "1 | 2", "Two rows with stars = 1."),
        ],
        "hints": [
            "Each star value becomes one group.",
            "Count the rows in each group.",
            "GROUP BY stars, COUNT(*).",
        ],
        "answer": "SELECT stars, COUNT(*) AS ratings\nFROM ratings\nGROUP BY stars;",
        "how": "GROUP BY stars builds a histogram: one row per distinct stars value with its row count.",
        "commonMistake": "Using SUM(stars) instead of COUNT(*), which adds star values rather than counting ratings.",
        "similar": ["E6", "M8"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "E10",
        "title": "Fees by status",
        "text": "From the appointments table, return each status and the total fee of the appointments with that "
                "status.",
        "dataset": "hospital",
        "tables": ["appointments"],
        "examples": [
            ("no-show appointments 2 (800) and 5 (300)", "no-show | 1100", "800 + 300."),
            ("cancelled appointments 3, 4, 11 have fee 0 and 12 has 1000", "cancelled | 1000",
             "Zero fees add nothing."),
            ("six completed appointments", "completed | 5650", "300 + 1050 + 1350 + 800 + 1200 + 950."),
        ],
        "hints": [
            "One row per status.",
            "Add the fee within each group.",
            "GROUP BY status with SUM(fee).",
        ],
        "answer": "SELECT status, SUM(fee) AS total_fee\nFROM appointments\nGROUP BY status;",
        "how": "Rows are grouped by status and the fees inside each group are summed.",
        "commonMistake": "Grouping by fee instead of status, which gives one row per distinct fee.",
        "similar": ["E17", "M3"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E11",
        "title": "Lessons per learner",
        "text": "From the lessons_done table, return each learner_id and the number of lesson rows recorded for "
                "that learner.",
        "dataset": "elearning",
        "tables": ["lessons_done"],
        "examples": [
            ("learner 1 finished lessons 1, 2, 3 and 4", "1 | 4", "Four rows for learner 1."),
            ("learner 4 finished lessons 1 and 2", "4 | 2", "Two rows."),
            ("learner 6 has no rows in lessons_done", "no row for 6",
             "GROUP BY only makes groups for values that appear."),
        ],
        "hints": [
            "Group by the learner.",
            "Count rows per group.",
            "GROUP BY learner_id, COUNT(*).",
        ],
        "answer": "SELECT learner_id, COUNT(*) AS lessons\nFROM lessons_done\nGROUP BY learner_id;",
        "how": "Each learner_id becomes a group and COUNT(*) counts its rows. Learners with no rows do not appear, "
               "because there is nothing to group.",
        "commonMistake": "Expecting learners with zero lessons to show up; that needs a LEFT JOIN from learners.",
        "similar": ["M12", "H9"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E12",
        "title": "Balance by account type",
        "text": "From the accounts table, return each type, the number of accounts of that type and their total "
                "balance rounded to 2 decimals.",
        "dataset": "banking",
        "tables": ["accounts"],
        "examples": [
            ("one fd account, FD71939902 with 842808.05", "fd | 1 | 842808.05", "A group with one row."),
            ("seven savings accounts, two of them with balance 0", "savings | 7 | 1552646.32",
             "Zero balances still count as accounts."),
            ("SB23201584 has balance 0.0", "counted in savings, adds 0",
             "0 is a value, not NULL."),
        ],
        "hints": [
            "One row per account type.",
            "COUNT for how many, SUM for the money.",
            "GROUP BY type; ROUND(SUM(balance), 2).",
        ],
        "answer": "SELECT type,\n       COUNT(*) AS accounts,\n       ROUND(SUM(balance), 2) AS total_balance\nFROM accounts\nGROUP BY type;",
        "how": "GROUP BY type makes one group per account type; COUNT(*) and SUM(balance) are computed per group and "
               "the sum is rounded.",
        "commonMistake": "Leaving out ROUND, so the total shows a long floating point tail instead of 2 decimals; "
                         "or using COUNT(balance) and expecting it to skip zero balances (0 is not NULL).",
        "similar": ["E10", "E16"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E13",
        "title": "Average order by status",
        "text": "From the orders table, return each status and the average amount of orders with that status, "
                "rounded to 2 decimals.",
        "dataset": "food",
        "tables": ["orders"],
        "examples": [
            ("pending orders 3 (310) and 4 (645)", "pending | 477.5", "(310 + 645) / 2."),
            ("cancelled orders 2, 7, 12: 1179, 840, 1388", "cancelled | 1135.67", "3407 / 3 rounded."),
            ("seven delivered orders adding to 5418", "delivered | 774", "5418 / 7."),
        ],
        "hints": [
            "One row per status.",
            "Average inside each group, then round.",
            "GROUP BY status with ROUND(AVG(amount), 2).",
        ],
        "answer": "SELECT status, ROUND(AVG(amount), 2) AS avg_amount\nFROM orders\nGROUP BY status;",
        "how": "AVG is computed per status group and rounded to 2 decimals.",
        "commonMistake": "Rounding to 0 decimals with ROUND(AVG(amount)), which loses the paise.",
        "similar": ["E5", "M8"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "E14",
        "title": "Orders by payment mode",
        "text": "From the orders table, return each payment_mode and the number of orders paid that way.",
        "dataset": "shop",
        "tables": ["orders"],
        "examples": [
            ("orders 5002, 5007, 5009, 5010 are card", "card | 4", "Four card orders."),
            ("orders 5003, 5004, 5006 are COD", "COD | 3", "Three cash on delivery orders."),
            ("orders 5001, 5005, 5008 are UPI", "UPI | 3", "Three UPI orders."),
        ],
        "hints": [
            "Group by how the order was paid.",
            "Count rows per group.",
            "GROUP BY payment_mode, COUNT(*).",
        ],
        "answer": "SELECT payment_mode, COUNT(*) AS orders\nFROM orders\nGROUP BY payment_mode;",
        "how": "Each payment mode becomes a group and COUNT(*) gives its size.",
        "commonMistake": "Counting COUNT(coupon_code) instead of COUNT(*), which skips orders without a coupon.",
        "similar": ["E6", "M2"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E15",
        "title": "Headcount by department id",
        "text": "From the employees table, return each dept_id and the number of employees with that dept_id. "
                "Employees with no department (NULL dept_id) should appear as their own group.",
        "dataset": "hr",
        "tables": ["employees"],
        "examples": [
            ("employees 102, 104, 106, 107, 109, 111 are in dept 1", "1 | 6", "Six rows in group 1."),
            ("employee 101 has dept_id NULL", "NULL | 1", "GROUP BY puts all NULLs into one group."),
            ("employee 110 is the only one in dept 3", "3 | 1", "A group of one."),
        ],
        "hints": [
            "GROUP BY treats NULL as a group of its own.",
            "Count rows, not dept_id values.",
            "GROUP BY dept_id with COUNT(*).",
        ],
        "answer": "SELECT dept_id, COUNT(*) AS headcount\nFROM employees\nGROUP BY dept_id;",
        "how": "GROUP BY collects all NULL dept_ids into one group. COUNT(*) counts that group's rows; "
               "COUNT(dept_id) would show 0 for it.",
        "commonMistake": "Using COUNT(dept_id), which gives 0 for the NULL group because it skips NULL values.",
        "similar": ["E1", "M19"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E16",
        "title": "Products per category",
        "text": "From the products table, return each category, the number of products in it and their average "
                "price rounded to 2 decimals. Products with no category form their own group.",
        "dataset": "kirana",
        "tables": ["products"],
        "examples": [
            ("Grains: 650 and 420", "Grains | 2 | 535", "(650 + 420) / 2."),
            ("Dairy: Curd 50 and Toned Milk 28", "Dairy | 2 | 39", "Two products, average 39."),
            ("Masala Chips has category NULL and price 20", "NULL | 1 | 20", "NULL category is one group."),
        ],
        "hints": [
            "One row per category, NULL included.",
            "Count and average in the same SELECT.",
            "GROUP BY category; COUNT(*), ROUND(AVG(price), 2).",
        ],
        "answer": "SELECT category,\n       COUNT(*) AS products,\n       ROUND(AVG(price), 2) AS avg_price\nFROM products\nGROUP BY category;",
        "how": "Grouping by category gives one row per category including NULL; COUNT(*) counts products and AVG "
               "skips any NULL prices.",
        "commonMistake": "Counting COUNT(category), which shows 0 products for the NULL category.",
        "similar": ["E12", "M9"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E17",
        "title": "Appointments by doctor and status",
        "text": "From the appointments table, return doctor_id, status and the number of appointments for each "
                "combination of doctor and status that occurs.",
        "dataset": "hospital",
        "tables": ["appointments"],
        "examples": [
            ("doctor 2 has four completed appointments", "2 | completed | 4", "One combination, four rows."),
            ("doctor 4: two no-shows and one cancelled", "4 | no-show | 2 and 4 | cancelled | 1",
             "The same doctor appears once per status."),
            ("doctor 5 has no appointments", "no rows for 5", "Only combinations that exist are grouped."),
        ],
        "hints": [
            "You can group by more than one column.",
            "Each pair (doctor, status) is a group.",
            "GROUP BY doctor_id, status.",
        ],
        "answer": "SELECT doctor_id, status, COUNT(*) AS appointments\nFROM appointments\nGROUP BY doctor_id, status;",
        "how": "GROUP BY with two columns makes one group per distinct pair of values; COUNT(*) counts each pair.",
        "commonMistake": "Grouping by doctor_id only while selecting status, which shows an arbitrary status per "
                         "doctor in SQLite.",
        "similar": ["E10", "M3"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "E18",
        "title": "Offers per company",
        "text": "From the offers table, return each company_id, the number of offers it made and the highest "
                "ctc_lpa among them.",
        "dataset": "placements",
        "tables": ["offers"],
        "examples": [
            ("company 4: offers of 27.2, 12.0 and 15.1", "4 | 3 | 27.2", "Three offers, best 27.2."),
            ("company 3: 3.7 and one NULL CTC", "3 | 2 | 3.7",
             "COUNT(*) counts both offers; MAX skips the NULL."),
            ("company 5 made no offers", "no row for 5", "No rows, no group."),
        ],
        "hints": [
            "Group by company.",
            "Count rows and take the largest CTC.",
            "GROUP BY company_id with COUNT(*) and MAX(ctc_lpa).",
        ],
        "answer": "SELECT company_id, COUNT(*) AS offers, MAX(ctc_lpa) AS best_ctc\nFROM offers\nGROUP BY company_id;",
        "how": "Each company is a group; COUNT(*) counts all its offers (even with unknown CTC) and MAX returns the "
               "best known CTC.",
        "commonMistake": "Using COUNT(ctc_lpa), which leaves out offers whose CTC is not recorded.",
        "similar": ["E4", "M7"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "E19",
        "title": "Minutes per device",
        "text": "From the watch_history table, return each device and the total minutes_watched on it. Rows with "
                "no device recorded form their own group.",
        "dataset": "streaming",
        "tables": ["watch_history"],
        "examples": [
            ("tv rows: 25, 30, 30, 128, 27", "tv | 240", "Five tv sessions add to 240."),
            ("user 5 watched 37 minutes with device NULL", "NULL | 37", "The NULL device is its own group."),
            ("laptop rows: 111, 56, 99", "laptop | 266", "Three laptop sessions."),
        ],
        "hints": [
            "One row per device value.",
            "Add the minutes inside each group.",
            "GROUP BY device, SUM(minutes_watched).",
        ],
        "answer": "SELECT device, SUM(minutes_watched) AS minutes\nFROM watch_history\nGROUP BY device;",
        "how": "Grouping by device gives one row per device, with NULL devices together; SUM adds their minutes.",
        "commonMistake": "Adding WHERE device IS NOT NULL, which drops the unknown-device group the task asks for.",
        "similar": ["E10", "M16"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "E20",
        "title": "Frequent senders",
        "text": "From the transactions table, return each sender_id that sent more than 2 transactions (any "
                "status), with the number of transactions they sent.",
        "dataset": "upi",
        "tables": ["transactions"],
        "examples": [
            ("sender 5 sent transactions 3, 7, 8, 12, 14", "5 | 5", "Five is more than 2."),
            ("sender 2 sent 4, 10 and 13", "2 | 3", "Three is more than 2, failed ones included."),
            ("sender 4 sent exactly 2", "not returned", "2 is not more than 2."),
        ],
        "hints": [
            "Count per sender first.",
            "A condition on a count cannot go in WHERE.",
            "GROUP BY sender_id HAVING COUNT(*) > 2.",
        ],
        "answer": "SELECT sender_id, COUNT(*) AS txns\nFROM transactions\nGROUP BY sender_id\nHAVING COUNT(*) > 2;",
        "how": "GROUP BY builds one group per sender, and HAVING filters the groups after counting. WHERE runs "
               "before grouping, so it cannot see the count.",
        "commonMistake": "Writing WHERE COUNT(*) > 2, which is an error, or using >= 2 and including sender 4.",
        "similar": ["M1", "M7"],
        "checks": [("h2", ""), ("h3", "")],
    },
    # ------------------------------------------------------------------ Medium
    {
        "code": "M1",
        "title": "Big delivered spenders",
        "text": "From the orders table, return customer_id and the total amount of that customer's delivered orders "
                "(status 'delivered'), only for customers whose delivered total is more than 1000.",
        "dataset": "food",
        "tables": ["orders"],
        "examples": [
            ("customer 2: delivered 1783 and 349, cancelled 1179", "2 | 2132",
             "The cancelled order is removed by WHERE before summing."),
            ("customer 3: delivered 349 and 1609, cancelled 1388", "3 | 1958", "Only delivered amounts count."),
            ("customer 1: delivered 499 and 349", "not returned", "848 is not more than 1000."),
        ],
        "hints": [
            "Two filters: one on rows, one on groups.",
            "Status is a row condition; the total is a group condition.",
            "WHERE status = 'delivered' ... GROUP BY customer_id HAVING SUM(amount) > 1000.",
        ],
        "answer": "SELECT customer_id, SUM(amount) AS delivered_spend\nFROM orders\nWHERE status = 'delivered'\nGROUP BY customer_id\nHAVING SUM(amount) > 1000;",
        "how": "WHERE removes non-delivered orders before grouping. After summing per customer, HAVING keeps only "
               "totals above 1000.",
        "commonMistake": "Putting the status test in HAVING or forgetting it, so cancelled orders inflate the total.",
        "similar": ["E20", "M16"],
        "checks": [("h1", "INSERT INTO orders (order_id, customer_id, restaurant_id, partner_id, order_time, amount, status) "
                          "VALUES (9001, 901, 1, 1, '2025-01-05 12:00:00', 600.0, 'delivered'), "
                          "(9002, 901, 2, 1, '2025-01-06 12:00:00', 400.0, 'delivered');"), ("h3", "")],
    },
    {
        "code": "M2",
        "title": "Coupon use by payment mode",
        "text": "From the orders table, return each payment_mode, the number of orders and the number of those "
                "orders that used a coupon (coupon_code is not NULL).",
        "dataset": "shop",
        "tables": ["orders"],
        "examples": [
            ("card orders 5002 (no coupon), 5007, 5009, 5010 (FLAT100)", "card | 4 | 3", "Three of four used one."),
            ("UPI orders 5001 (none), 5005 (NEWUSER), 5008 (FLAT100)", "UPI | 3 | 2", "Two coupons."),
            ("COD orders 5003, 5004, 5006, none with a coupon", "COD | 3 | 0", "The group still appears, with 0."),
        ],
        "hints": [
            "You need two different counts per group.",
            "A CASE inside SUM can count only the rows you care about.",
            "SUM(CASE WHEN coupon_code IS NOT NULL THEN 1 ELSE 0 END).",
        ],
        "answer": "SELECT payment_mode,\n       COUNT(*) AS orders,\n       SUM(CASE WHEN coupon_code IS NOT NULL THEN 1 ELSE 0 END) AS with_coupon\nFROM orders\nGROUP BY payment_mode;",
        "how": "COUNT(*) counts all orders in the group. The CASE gives 1 for coupon orders and 0 otherwise, so its "
               "SUM counts coupon orders without filtering the group away.",
        "commonMistake": "Adding WHERE coupon_code IS NOT NULL, which breaks the total count and drops COD entirely.",
        "similar": ["M3", "M4"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M3",
        "title": "Doctor outcome table",
        "text": "From the appointments table, return doctor_id and three counts: completed, cancelled and no-show "
                "appointments, in that order. Only doctors with at least one appointment appear.",
        "dataset": "hospital",
        "tables": ["appointments"],
        "examples": [
            ("doctor 4: appointments 2 and 5 no-show, 3 cancelled", "4 | 0 | 1 | 2", "One row with three counts."),
            ("doctor 2: four completed", "2 | 4 | 0 | 0", "Zeros where nothing matches."),
            ("doctor 1: one completed, one cancelled", "1 | 1 | 1 | 0", "Each CASE counts its own status."),
        ],
        "hints": [
            "Turn statuses into columns.",
            "One SUM(CASE ...) per status.",
            "SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) and the same for the others, GROUP BY doctor_id.",
        ],
        "answer": "SELECT doctor_id,\n       SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,\n       SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled,\n       SUM(CASE WHEN status = 'no-show' THEN 1 ELSE 0 END) AS no_show\nFROM appointments\nGROUP BY doctor_id;",
        "how": "Conditional aggregation pivots rows into columns: each CASE yields 1 for its status, and SUM adds "
               "them per doctor.",
        "commonMistake": "Writing CASE ... THEN 1 END without ELSE 0, which gives NULL instead of 0 for a doctor "
                         "with no rows of that status.",
        "similar": ["E17", "M2"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "M4",
        "title": "Confirmed share per train",
        "text": "From the bookings table, return train_no, the number of bookings and the percentage of them with "
                "status 'CNF', rounded to 2 decimals.",
        "dataset": "trains",
        "tables": ["bookings"],
        "examples": [
            ("train 41011: 5 bookings, 4 CNF and 1 WL", "41011 | 5 | 80", "100 * 4 / 5."),
            ("train 41027: 4 bookings, 2 CNF", "41027 | 4 | 50", "Half are confirmed."),
            ("train 41059: one CNF booking", "41059 | 1 | 100", "1 of 1."),
        ],
        "hints": [
            "Count confirmed bookings with a CASE.",
            "Integer divided by integer drops the fraction in SQLite.",
            "ROUND(100.0 * SUM(CASE WHEN status = 'CNF' THEN 1 ELSE 0 END) / COUNT(*), 2).",
        ],
        "answer": "SELECT train_no,\n       COUNT(*) AS bookings,\n       ROUND(100.0 * SUM(CASE WHEN status = 'CNF' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cnf_pct\nFROM bookings\nGROUP BY train_no;",
        "how": "The CASE counts confirmed bookings per train. Multiplying by 100.0 first makes the division decimal, "
               "then ROUND keeps 2 places.",
        "commonMistake": "Writing 100 * cnf / total or cnf / total * 100 with integers, which truncates (2 / 3 is 0).",
        "similar": ["M19", "H10"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M5",
        "title": "Well-paid departments",
        "text": "Using employees and departments, return the department name and its average salary rounded to 2 "
                "decimals, only for departments whose average salary is more than 1500000. Employees with no "
                "department are left out.",
        "dataset": "hr",
        "tables": ["employees", "departments"],
        "examples": [
            ("Engineering: 3500000, 2200000, 2200000, 1400000, 1400000, 950000", "Engineering | 1941666.67",
             "11650000 / 6."),
            ("Sales: 3100000, 2200000, 1400000, 862500", "Sales | 1890625", "Above the bar."),
            ("Finance: only 1300000", "not returned", "Not more than 1500000."),
        ],
        "hints": [
            "Join to get the name, then group by department.",
            "The condition is on the average, so it goes after grouping.",
            "GROUP BY d.dept_id, d.name HAVING AVG(e.salary) > 1500000.",
        ],
        "answer": "SELECT d.name, ROUND(AVG(e.salary), 2) AS avg_salary\nFROM employees e\nJOIN departments d ON d.dept_id = e.dept_id\nGROUP BY d.dept_id, d.name\nHAVING AVG(e.salary) > 1500000;",
        "how": "The join attaches the department name to each employee. After grouping, HAVING compares the "
               "unrounded average with the limit.",
        "commonMistake": "Filtering WHERE salary > 1500000, which removes low earners before averaging and changes "
                         "the question.",
        "similar": ["M19", "M7"],
        "checks": [("h2", ""), ("h3", "INSERT INTO departments (dept_id, name) VALUES (90, 'Audit'); "
                                      "INSERT INTO employees (emp_id, name, dept_id, manager_id, salary, join_date, city) "
                                      "VALUES (9001, 'Ritika Sen', 90, NULL, 1000000, '2024-01-01', 'Pune'), "
                                      "(9002, 'Omkar Patil', 90, 9001, 2000000, '2024-02-01', 'Pune');")],
    },
    {
        "code": "M6",
        "title": "Revenue per restaurant, zeros too",
        "text": "Using restaurants and orders, return every restaurant's name and its revenue from delivered orders "
                "(status 'delivered'). Restaurants with no delivered orders must appear with 0.",
        "dataset": "food",
        "tables": ["restaurants", "orders"],
        "examples": [
            ("Tulsi Tiffin Room: delivered 1783 and 1609, two pending", "Tulsi Tiffin Room | 3392",
             "Pending orders are not revenue."),
            ("Green Leaf Bowls: only order 12, cancelled", "Green Leaf Bowls | 0",
             "It has orders, but none delivered."),
            ("Konkan Kinara has no orders at all", "Konkan Kinara | 0", "LEFT JOIN keeps it; COALESCE turns NULL into 0."),
        ],
        "hints": [
            "Start from restaurants so none are lost.",
            "If the status test sits in WHERE, it removes the restaurants with no match.",
            "LEFT JOIN orders ON ... AND o.status = 'delivered', then COALESCE(SUM(o.amount), 0).",
        ],
        "answer": "SELECT r.name, COALESCE(SUM(o.amount), 0) AS revenue\nFROM restaurants r\nLEFT JOIN orders o\n  ON o.restaurant_id = r.restaurant_id AND o.status = 'delivered'\nGROUP BY r.restaurant_id, r.name;",
        "how": "The LEFT JOIN keeps every restaurant, joining only its delivered orders. Restaurants with no match "
               "get NULL from SUM, and COALESCE turns that into 0.",
        "commonMistake": "Putting o.status = 'delivered' in WHERE, which turns the LEFT JOIN back into an inner join "
                         "and drops the zero rows.",
        "similar": ["H1", "H10"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M7",
        "title": "Customers with several loans",
        "text": "Using customers and loans, return the customer name, number of loans and total loan amount, only "
                "for customers with at least 2 loans.",
        "dataset": "banking",
        "tables": ["customers", "loans"],
        "examples": [
            ("Prasanta Sahoo: loans of 2500000 and 520000", "Prasanta Sahoo | 2 | 3020000", "Two loans qualify."),
            ("Garima Tiwari: 580000 and 120000", "Garima Tiwari | 2 | 700000", "Exactly 2 is at least 2."),
            ("Praveen Gowda has no loans", "not returned", "No loans, no group from the inner join."),
        ],
        "hints": [
            "Join, then group per customer.",
            "At least 2 means 2 is included.",
            "GROUP BY c.customer_id, c.name HAVING COUNT(*) >= 2.",
        ],
        "answer": "SELECT c.name, COUNT(*) AS loans, SUM(l.amount) AS total_amount\nFROM customers c\nJOIN loans l ON l.customer_id = c.customer_id\nGROUP BY c.customer_id, c.name\nHAVING COUNT(*) >= 2;",
        "how": "Each customer-loan pair is a row after the join; grouping by customer counts and sums them, and "
               "HAVING keeps groups of 2 or more.",
        "commonMistake": "Grouping by name only, which merges two different customers who share a name.",
        "similar": ["E20", "M5"],
        "equivalent": {
            "L3 join: JOIN -> LEFT JOIN": "A customer with no loans would make one group with COUNT(*) = 1, which "
                                          "HAVING COUNT(*) >= 2 removes; loans with no customer are dropped by both "
                                          "joins because the query starts from customers.",
        },
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M8",
        "title": "Ratings by genre",
        "text": "Using ratings and titles, return each genre, the number of ratings for titles of that genre and "
                "the average stars rounded to 2 decimals.",
        "dataset": "streaming",
        "tables": ["ratings", "titles"],
        "examples": [
            ("Drama titles 2 and 3 got 4, 4, 5, 4", "Drama | 4 | 4.25", "17 / 4."),
            ("Comedy titles 1 and 4 got 3, 3, 4, 1", "Comedy | 4 | 2.75", "11 / 4."),
            ("Action title 5 got 1 and 4", "Action | 2 | 2.5", "Two ratings."),
        ],
        "hints": [
            "Genre lives in titles, stars in ratings.",
            "Join, then group by genre.",
            "JOIN titles; GROUP BY t.genre; ROUND(AVG(r.stars), 2).",
        ],
        "answer": "SELECT t.genre, COUNT(*) AS ratings, ROUND(AVG(r.stars), 2) AS avg_stars\nFROM ratings r\nJOIN titles t ON t.title_id = r.title_id\nGROUP BY t.genre;",
        "how": "The join gives each rating its title's genre; grouping by genre then counts and averages.",
        "commonMistake": "Averaging per title first and then averaging those averages, which weights titles equally "
                         "instead of ratings.",
        "similar": ["E9", "E13"],
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M9",
        "title": "Sales value by category",
        "text": "Using sales and products, return each product category and the sales value (qty times price, "
                "summed). Products with no category form their own group.",
        "dataset": "kirana",
        "tables": ["sales", "products"],
        "examples": [
            ("Basmati Rice (650) sold 6 + 1, Sona Masoori (420) sold 1", "Grains | 4970", "650*7 + 420."),
            ("Masala Chips (20, no category) sold 1 + 2 + 1", "NULL | 80", "4 * 20."),
            ("Mustard Oil (180) sold 2", "Oil | 360", "Sunflower Oil never sold."),
        ],
        "hints": [
            "Price is in products, quantity in sales.",
            "Multiply per line, then add per category.",
            "SUM(s.qty * p.price) GROUP BY p.category.",
        ],
        "answer": "SELECT p.category, SUM(s.qty * p.price) AS revenue\nFROM sales s\nJOIN products p ON p.product_id = s.product_id\nGROUP BY p.category;",
        "how": "Each bill line is joined to its product, its value is qty * price, and SUM adds those values per "
               "category.",
        "commonMistake": "Computing SUM(qty) * SUM(price), which multiplies totals instead of line values.",
        "similar": ["M13", "H6"],
        "checks": [("h1", ""), ("h2", "UPDATE products SET category = 'Snacks' WHERE category IS NULL; "
                                      "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) "
                                      "VALUES (99001, 999, 2, '2025-03-10', 'cash');")],
    },
    {
        "code": "M10",
        "title": "Team run totals",
        "text": "Using batting, players and teams, return each team name and the total runs scored by its players. "
                "Only teams whose players have batting rows appear.",
        "dataset": "cricket",
        "tables": ["batting", "players", "teams"],
        "examples": [
            ("Hooghly Tigers players 10 and 12: 20, 13, 50, 36, 5", "Hooghly Tigers | 124", "All innings added."),
            ("Konkan Waves: only player 2 batted, for 4", "Konkan Waves | 4", "One innings."),
            ("Doaba Riders has no players", "not returned", "Inner joins keep only matched rows."),
        ],
        "hints": [
            "Batting knows the player, players know the team.",
            "Two joins, then group by team.",
            "JOIN players, JOIN teams, GROUP BY t.team_id, t.name, SUM(b.runs).",
        ],
        "answer": "SELECT t.name, SUM(b.runs) AS team_runs\nFROM batting b\nJOIN players p ON p.player_id = b.player_id\nJOIN teams t ON t.team_id = p.team_id\nGROUP BY t.team_id, t.name;",
        "how": "Chaining the joins gives every innings its team, and grouping by team adds the runs.",
        "commonMistake": "Grouping by p.team_id from players without joining teams, then not being able to show the "
                         "name; or grouping by player instead of team.",
        "similar": ["E8", "M18"],
        "equivalent": {
            "L3 join: JOIN -> LEFT JOIN": "The next join to teams is an inner join on p.team_id, so any batting row "
                                          "the LEFT JOIN keeps without a player has p.team_id NULL and is dropped "
                                          "there anyway.",
        },
        "checks": [("h2", ""), ("h3", "")],
    },
    {
        "code": "M11",
        "title": "College CGPA summary",
        "text": "Using colleges and students, return each college name, its number of students, the number of "
                "students with a CGPA recorded, and the average CGPA rounded to 2 decimals (ignoring missing "
                "CGPAs). Only colleges with students appear.",
        "dataset": "placements",
        "tables": ["colleges", "students"],
        "examples": [
            ("Ganga Valley: 21EC001 (NULL), 22ME002 (8.43), 21CE002 (8.47)",
             "Ganga Valley Engineering College | 3 | 2 | 8.45", "Average of 8.43 and 8.47 only."),
            ("Brahmaputra Delta: 5.65, 8.25 and one NULL",
             "Brahmaputra Delta Institute of Technology | 3 | 2 | 6.95", "(5.65 + 8.25) / 2."),
            ("Coromandel Coast has no students", "not returned", "No students, no row."),
        ],
        "hints": [
            "COUNT(*) and COUNT(column) give different numbers here.",
            "AVG skips NULLs on its own.",
            "COUNT(*), COUNT(s.cgpa), ROUND(AVG(s.cgpa), 2) GROUP BY college.",
        ],
        "answer": "SELECT c.name,\n       COUNT(*) AS students,\n       COUNT(s.cgpa) AS with_cgpa,\n       ROUND(AVG(s.cgpa), 2) AS avg_cgpa\nFROM colleges c\nJOIN students s ON s.college_id = c.college_id\nGROUP BY c.college_id, c.name;",
        "how": "COUNT(*) counts all students, COUNT(s.cgpa) only those with a CGPA, and AVG divides by the second "
               "number, not the first.",
        "commonMistake": "Using COALESCE(cgpa, 0) inside AVG, which treats missing CGPAs as zeros and lowers the "
                         "average.",
        "similar": ["E5", "H5"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M12",
        "title": "Monthly activity",
        "text": "From the lessons_done table, return each month as 'YYYY-MM' (from done_on), the number of lesson "
                "rows in that month and the number of different learners active that month.",
        "dataset": "elearning",
        "tables": ["lessons_done"],
        "examples": [
            ("April 2024: learner 1 twice, learners 2 and 5 once", "2024-04 | 4 | 3", "4 rows, 3 learners."),
            ("May 2024: learners 1, 4, 2, 3, 5 once each", "2024-05 | 5 | 5", "Every row a different learner."),
            ("July 2024: learner 3 twice", "2024-07 | 2 | 1", "Two lessons, one learner."),
        ],
        "hints": [
            "Turn the date into a month first.",
            "strftime('%Y-%m', done_on) gives the month; group by it.",
            "COUNT(*) and COUNT(DISTINCT learner_id) per month.",
        ],
        "answer": "SELECT strftime('%Y-%m', done_on) AS month,\n       COUNT(*) AS lessons,\n       COUNT(DISTINCT learner_id) AS active_learners\nFROM lessons_done\nGROUP BY month;",
        "how": "strftime cuts each date to its month, so grouping by it puts each month's rows together. "
               "COUNT(DISTINCT) counts each learner once per month.",
        "commonMistake": "Grouping by done_on (the full date), which gives one row per day.",
        "mysql": "Use DATE_FORMAT(done_on, '%Y-%m') instead of strftime.",
        "similar": ["E11", "H9"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M13",
        "title": "Category sales",
        "text": "Using order_items and products, return each product category, the total units sold (qty) and the "
                "revenue (qty times the price on the order line, summed).",
        "dataset": "shop",
        "tables": ["order_items", "products"],
        "examples": [
            ("Kitchen lines: 4 cookers at 2499, tawas 2 and 1 at 899", "Kitchen | 7 | 12693",
             "9996 + 1798 + 899."),
            ("Footwear lines: chappals 2, 4, 1 and shoes 1", "Footwear | 8 | 7392",
             "Uses order_items.price, which differs per line."),
            ("Electronics never sold", "not returned", "No order lines, no group."),
        ],
        "hints": [
            "Category is on products; qty and line price are on order_items.",
            "Use the line price, not the catalogue price.",
            "SUM(oi.qty), SUM(oi.qty * oi.price) GROUP BY p.category.",
        ],
        "answer": "SELECT p.category, SUM(oi.qty) AS units, SUM(oi.qty * oi.price) AS revenue\nFROM order_items oi\nJOIN products p ON p.product_id = oi.product_id\nGROUP BY p.category;",
        "how": "Each order line is joined to its product for the category, and units and line values are summed "
               "per category.",
        "commonMistake": "Multiplying by p.price (today's price) instead of oi.price (the price actually paid).",
        "similar": ["M9", "H2"],
        "checks": [("h1", ""), ("h2", "INSERT INTO order_items (order_id, product_id, qty, price) VALUES (9001, 999, 2, 450.0);")],
    },
    {
        "code": "M14",
        "title": "Average stay by ward",
        "text": "From the admissions table, return each ward, the number of admissions and the average stay in days "
                "(discharge_date minus admit_date) rounded to 2 decimals. Patients not yet discharged count as "
                "admissions but do not affect the average.",
        "dataset": "hospital",
        "tables": ["admissions"],
        "examples": [
            ("Day Care: stays of 8 and 8 days, plus admission 5 with no discharge", "Day Care | 3 | 8",
             "Three admissions, average over the two finished stays."),
            ("General: 2025-05-12 to 2025-05-21", "General | 1 | 9", "9 days."),
            ("Private: 2025-02-20 to 2025-02-25", "Private | 1 | 5", "5 days."),
        ],
        "hints": [
            "julianday turns a date into a number of days.",
            "A NULL discharge makes the difference NULL, and AVG skips NULL.",
            "ROUND(AVG(julianday(discharge_date) - julianday(admit_date)), 2).",
        ],
        "answer": "SELECT ward,\n       COUNT(*) AS admissions,\n       ROUND(AVG(julianday(discharge_date) - julianday(admit_date)), 2) AS avg_stay_days\nFROM admissions\nGROUP BY ward;",
        "how": "The day difference is NULL for patients still admitted, so AVG leaves them out while COUNT(*) "
               "still counts their admission.",
        "commonMistake": "Adding WHERE discharge_date IS NOT NULL, which also removes those rows from the admission "
                         "count.",
        "mysql": "Use DATEDIFF(discharge_date, admit_date) instead of the julianday difference.",
        "similar": ["E5", "M15"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "M15",
        "title": "Passenger age by class",
        "text": "From the bookings table, return each class, the average passenger age rounded to 2 decimals "
                "(ignoring unknown ages) and the number of bookings whose age is unknown (NULL).",
        "dataset": "trains",
        "tables": ["bookings"],
        "examples": [
            ("SL: 8 bookings, one (Rutuja Deshmukh) with no age", "SL | 35.71 | 1",
             "Average of the 7 known ages; 1 unknown."),
            ("3A ages 71, 6, 58", "3A | 45 | 0", "135 / 3, nothing unknown."),
            ("2A ages 40, 16, 51", "2A | 35.67 | 0", "107 / 3."),
        ],
        "hints": [
            "AVG already ignores NULL.",
            "Unknown ages = all rows minus rows with an age.",
            "COUNT(*) - COUNT(age).",
        ],
        "answer": "SELECT class,\n       ROUND(AVG(age), 2) AS avg_age,\n       COUNT(*) - COUNT(age) AS unknown_age\nFROM bookings\nGROUP BY class;",
        "how": "AVG(age) divides by the number of known ages. COUNT(*) - COUNT(age) is how many rows had no age.",
        "commonMistake": "Using SUM(age) / COUNT(*), which counts unknown ages as zero.",
        "similar": ["E1", "M11"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "M16",
        "title": "Heavy viewers in 2025",
        "text": "From the watch_history table, return user_id and total minutes_watched in the year 2025, only for "
                "users who watched more than 60 minutes in 2025.",
        "dataset": "streaming",
        "tables": ["watch_history"],
        "examples": [
            ("user 4 in 2025: 52, 45, 111", "4 | 208", "Their 2024 rows are not counted."),
            ("user 2 in 2025: 27 and 47", "2 | 74", "More than 60."),
            ("user 1 in 2025: only 56", "not returned", "151 minutes in 2024 do not help."),
        ],
        "hints": [
            "Filter the year on rows, the total on groups.",
            "strftime('%Y', watched_on) gives the year as text.",
            "WHERE strftime('%Y', watched_on) = '2025' ... HAVING SUM(minutes_watched) > 60.",
        ],
        "answer": "SELECT user_id, SUM(minutes_watched) AS minutes\nFROM watch_history\nWHERE strftime('%Y', watched_on) = '2025'\nGROUP BY user_id\nHAVING SUM(minutes_watched) > 60;",
        "how": "WHERE keeps only 2025 rows, GROUP BY adds minutes per user, and HAVING keeps totals above 60.",
        "commonMistake": "Filtering the year in HAVING with a column that is not grouped, or comparing the year to "
                         "the number 2025 when strftime returns text.",
        "mysql": "Use YEAR(watched_on) = 2025 instead of strftime.",
        "similar": ["M1", "E19"],
        "checks": [("h2", "INSERT INTO watch_history (user_id, title_id, episode_id, watched_on, minutes_watched, device) "
                          "VALUES (901, 2, NULL, '2025-03-01', 35, 'tv'), (901, 4, NULL, '2025-03-02', 25, 'tv');"),
                   ("h3", "")],
    },
    {
        "code": "M17",
        "title": "EMI payment record",
        "text": "From the emi_payments table, return loan_id, the number of EMIs paid (paid_date not NULL), the "
                "number unpaid (paid_date NULL), and the number paid late (paid_date after due_date), in that order.",
        "dataset": "banking",
        "tables": ["emi_payments"],
        "examples": [
            ("loan 2: one paid on time, two with no paid_date", "2 | 1 | 2 | 0", "Unpaid rows are not late here."),
            ("loan 3: paid on the due date once, 12 days late twice", "3 | 3 | 0 | 2",
             "Paying on the due date is not late."),
            ("loan 4: paid a day early, then on time", "4 | 2 | 0 | 0", "Nothing late."),
        ],
        "hints": [
            "COUNT(paid_date) skips NULLs.",
            "Late needs a CASE that compares two columns.",
            "SUM(CASE WHEN paid_date > due_date THEN 1 ELSE 0 END).",
        ],
        "answer": "SELECT loan_id,\n       COUNT(paid_date) AS paid,\n       COUNT(*) - COUNT(paid_date) AS unpaid,\n       SUM(CASE WHEN paid_date > due_date THEN 1 ELSE 0 END) AS late\nFROM emi_payments\nGROUP BY loan_id;",
        "how": "COUNT(paid_date) counts paid EMIs and the difference from COUNT(*) gives unpaid ones. For late, the "
               "comparison is NULL when unpaid, so CASE falls to ELSE 0.",
        "commonMistake": "Using >= in the late test, which marks EMIs paid on the due date as late.",
        "similar": ["M3", "M15"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "M18",
        "title": "Strike rates",
        "text": "From the batting table, return player_id, total runs, total balls and strike rate (100 times runs "
                "divided by balls, rounded to 2 decimals), only for players who faced at least 30 balls in total.",
        "dataset": "cricket",
        "tables": ["batting"],
        "examples": [
            ("player 5: 42 off 30 and 4 off 3", "5 | 46 | 33 | 139.39", "100 * 46 / 33."),
            ("player 7: 30 off 45", "7 | 30 | 45 | 66.67", "Integer division would give 0."),
            ("player 6: 12 off 16", "not returned", "Fewer than 30 balls."),
        ],
        "hints": [
            "Add runs and balls per player first, then divide the totals.",
            "Both columns are integers; make the division decimal.",
            "ROUND(100.0 * SUM(runs) / SUM(balls), 2) with HAVING SUM(balls) >= 30.",
        ],
        "answer": "SELECT player_id,\n       SUM(runs) AS runs,\n       SUM(balls) AS balls,\n       ROUND(100.0 * SUM(runs) / SUM(balls), 2) AS strike_rate\nFROM batting\nGROUP BY player_id\nHAVING SUM(balls) >= 30;",
        "how": "Strike rate is computed from the totals, not averaged per innings. 100.0 makes the division "
               "decimal, and HAVING applies the 30-ball minimum to the total.",
        "commonMistake": "Averaging per-innings strike rates with AVG(100.0 * runs / balls), which weights short "
                         "innings the same as long ones.",
        "similar": ["E8", "M4"],
        "checks": [("h2", "INSERT INTO batting (match_id, player_id, runs, balls) VALUES (9001, 901, 18, 20), (9002, 901, 7, 10);"),
                   ("h3", "")],
    },
    {
        "code": "M19",
        "title": "Department share of staff",
        "text": "Using employees and departments, return each department name, its headcount and that headcount as "
                "a percentage of all employees in the company (including those with no department), rounded to 2 "
                "decimals. Only departments with employees appear.",
        "dataset": "hr",
        "tables": ["employees", "departments"],
        "examples": [
            ("Engineering has 6 of the 12 employees", "Engineering | 6 | 50", "100 * 6 / 12."),
            ("Sales has 4 of 12", "Sales | 4 | 33.33", "Rounded to 2 decimals."),
            ("employee 101 has no department", "counts in the 12 but in no row",
             "The denominator is the whole company."),
        ],
        "hints": [
            "The denominator is one number for the whole table.",
            "A scalar subquery can give it: (SELECT COUNT(*) FROM employees).",
            "ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2).",
        ],
        "answer": "SELECT d.name,\n       COUNT(*) AS headcount,\n       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM employees), 2) AS pct_of_company\nFROM employees e\nJOIN departments d ON d.dept_id = e.dept_id\nGROUP BY d.dept_id, d.name;",
        "how": "The join and grouping give each department's headcount; the subquery gives the company total, and "
               "100.0 keeps the division decimal.",
        "commonMistake": "Dividing by the number of employees in the join, which leaves out employees with no "
                         "department and makes the shares add to 100.",
        "similar": ["M4", "M5"],
        "checks": [("h1", ""), ("h2", "")],
    },
    {
        "code": "M20",
        "title": "Restaurant variety by city",
        "text": "Using customers and orders, return each customer city and the number of different restaurants "
                "that customers from that city ordered from (any status). Customers with no city are left out.",
        "dataset": "food",
        "tables": ["customers", "orders"],
        "examples": [
            ("Nagpur (customer 1) ordered from restaurants 4, 4, 3, 3, 2", "Nagpur | 3", "Restaurants 4 and 3 count once each."),
            ("Nashik (customer 2) ordered from 4, 2 and 3", "Nashik | 3", "Three different restaurants."),
            ("customer 3 has no city", "not returned", "WHERE removes them before grouping."),
        ],
        "hints": [
            "City is on customers, restaurant on orders.",
            "The same restaurant can appear many times in a city.",
            "COUNT(DISTINCT o.restaurant_id) GROUP BY c.city, with WHERE c.city IS NOT NULL.",
        ],
        "answer": "SELECT c.city, COUNT(DISTINCT o.restaurant_id) AS restaurants\nFROM customers c\nJOIN orders o ON o.customer_id = c.customer_id\nWHERE c.city IS NOT NULL\nGROUP BY c.city;",
        "how": "The join gives each order its customer's city; COUNT(DISTINCT) counts each restaurant once per city.",
        "commonMistake": "Using COUNT(o.restaurant_id), which counts orders, not restaurants.",
        "similar": ["E2", "M12"],
        "checks": [("h2", ""), ("h3", "")],
    },
    # ------------------------------------------------------------------ Hard
    {
        "code": "H1",
        "title": "Money in, money out",
        "text": "Using users and transactions, return every user's name, the total they sent in successful "
                "transactions, the total they received in successful transactions, and net = received minus sent. "
                "Users with no successful transactions show 0 for all three.",
        "dataset": "upi",
        "tables": ["users", "transactions"],
        "examples": [
            ("Subrat Sahoo sent 500, received 7196 + 9852 + 3996 + 2000", "Subrat Sahoo | 500 | 23044 | 22544",
             "His failed incoming 2728 is not counted."),
            ("Sanket Gaikwad sent 29177 + 7196 + 9852, received 500", "Sanket Gaikwad | 46225 | 500 | -45725",
             "Net can be negative."),
            ("Royston Rodrigues has no transactions", "Royston Rodrigues | 0 | 0 | 0", "Kept with zeros."),
        ],
        "hints": [
            "A user can be a sender or a receiver; those are two different sums.",
            "Joining transactions twice at once multiplies rows. Sum each side separately first.",
            "Two CTEs (sent, received) grouped by user, LEFT JOINed to users, with COALESCE(..., 0).",
        ],
        "answer": "WITH sent AS (\n  SELECT sender_id AS user_id, SUM(amount) AS amt\n  FROM transactions WHERE status = 'success' GROUP BY sender_id\n), recv AS (\n  SELECT receiver_id AS user_id, SUM(amount) AS amt\n  FROM transactions WHERE status = 'success' GROUP BY receiver_id\n)\nSELECT u.name,\n       COALESCE(s.amt, 0) AS sent,\n       COALESCE(r.amt, 0) AS received,\n       COALESCE(r.amt, 0) - COALESCE(s.amt, 0) AS net\nFROM users u\nLEFT JOIN sent s ON s.user_id = u.user_id\nLEFT JOIN recv r ON r.user_id = u.user_id;",
        "how": "Each CTE reduces transactions to one row per user for one role. LEFT JOINs keep every user, and "
               "COALESCE turns missing sums into 0 so the net is never NULL.",
        "commonMistake": "Joining transactions twice (as sender and as receiver) in one query and summing, which "
                         "repeats each sent amount once per received row.",
        "similar": ["M6", "H4"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H2",
        "title": "Return rate per product",
        "text": "Using order_items, products and returns, return each product name that was sold, the number of "
                "order lines, the number of those lines that were returned (a returns row with the same order_id and "
                "product_id), and the return percentage rounded to 2 decimals. A line counts as returned once even "
                "if it has several returns rows.",
        "dataset": "shop",
        "tables": ["order_items", "products", "returns"],
        "examples": [
            ("Kolhapuri Chappal on orders 5001, 5003, 5005; 5001 and 5003 returned",
             "Kolhapuri Chappal | 3 | 2 | 66.67", "2 of 3 lines."),
            ("Cotton Kurta on 5002, 5004, 5006; 5004 returned", "Cotton Kurta | 3 | 1 | 33.33", "1 of 3."),
            ("Non-stick Tawa on 5008 and 5009, no returns", "Non-stick Tawa | 2 | 0 | 0", "Still listed, with 0."),
        ],
        "hints": [
            "Not every line has a return, so the returns join must keep unmatched lines.",
            "Duplicate returns rows would count a line twice; make the return pairs unique first.",
            "LEFT JOIN (SELECT DISTINCT order_id, product_id FROM returns), then COUNT(r.order_id) over COUNT(*).",
        ],
        "answer": "SELECT p.name,\n       COUNT(*) AS lines_sold,\n       COUNT(r.order_id) AS lines_returned,\n       ROUND(100.0 * COUNT(r.order_id) / COUNT(*), 2) AS return_pct\nFROM order_items oi\nJOIN products p ON p.product_id = oi.product_id\nLEFT JOIN (SELECT DISTINCT order_id, product_id FROM returns) r\n  ON r.order_id = oi.order_id AND r.product_id = oi.product_id\nGROUP BY p.product_id, p.name;",
        "how": "The LEFT JOIN keeps lines with no return (r columns NULL), so COUNT(r.order_id) counts only returned "
               "lines. DISTINCT in the subquery stops duplicate returns rows from multiplying a line.",
        "commonMistake": "Joining returns directly; a line with two returns rows then counts twice and can push the "
                         "rate over 100%.",
        "similar": ["M13", "H3"],
        "checks": [("h1", ""), ("h3", "")],
    },
    {
        "code": "H3",
        "title": "Restaurants with many cancellations",
        "text": "Using restaurants and orders, return the restaurant name, its number of orders, number of "
                "cancelled orders (status 'cancelled') and the cancelled percentage rounded to 2 decimals, only for "
                "restaurants where at least 25% of orders were cancelled.",
        "dataset": "food",
        "tables": ["restaurants", "orders"],
        "examples": [
            ("Pind Tandoor Kothi: 4 orders, order 7 cancelled", "Pind Tandoor Kothi | 4 | 1 | 25",
             "Exactly 25% counts as at least 25%."),
            ("Momo Mountain Hut: 3 orders, order 2 cancelled", "Momo Mountain Hut | 3 | 1 | 33.33", "1 of 3."),
            ("Tulsi Tiffin Room: 4 orders, none cancelled", "not returned", "0% is below the bar."),
        ],
        "hints": [
            "Count cancelled orders with a CASE inside SUM.",
            "The condition is on a ratio of two aggregates, so it belongs in HAVING.",
            "HAVING 100.0 * SUM(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*) >= 25.",
        ],
        "answer": "SELECT r.name,\n       COUNT(*) AS orders,\n       SUM(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled,\n       ROUND(100.0 * SUM(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_pct\nFROM restaurants r\nJOIN orders o ON o.restaurant_id = r.restaurant_id\nGROUP BY r.restaurant_id, r.name\nHAVING 100.0 * SUM(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*) >= 25;",
        "how": "Conditional aggregation counts cancellations per restaurant. HAVING compares the unrounded ratio "
               "with 25, and 100.0 avoids integer division (1 / 4 would be 0).",
        "commonMistake": "Writing WHERE status = 'cancelled', which leaves only cancelled orders so every "
                         "restaurant looks 100% cancelled.",
        "similar": ["M4", "H2"],
        "equivalent": {
            "L6 join: JOIN -> LEFT JOIN": "A restaurant with no orders gets one row whose CASE is 0, so its "
                                          "percentage is 0 and HAVING (>= 25) removes it anyway.",
        },
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H4",
        "title": "Total spend per patient",
        "text": "Using patients, appointments, admissions and pharmacy_bills, return every patient's patient_id, "
                "name and total spend = fees of completed appointments + admission bill amounts + pharmacy bill "
                "amounts. Patients with nothing to pay show 0.",
        "dataset": "hospital",
        "tables": ["patients", "appointments", "admissions", "pharmacy_bills"],
        "examples": [
            ("patient 2: completed fee 800, admissions 25000 and NULL bill, pharmacy 2010 + 250 + 2870",
             "2 | Sai Kondapalli | 30930", "No-show and cancelled fees are not included; NULL bill adds nothing."),
            ("patient 6: completed 300, admission 67000, pharmacy 420 + 1200 + 420", "6 | Lavanya Reddy | 69340",
             "Summed per source, then added."),
            ("patient 7 has no rows anywhere", "7 | Rimjhim Gogoi | 0", "COALESCE makes missing totals 0."),
        ],
        "hints": [
            "Joining all three tables to patients at once multiplies rows (3 bills x 2 admissions = 6 rows).",
            "Sum each source per patient first, in its own subquery or CTE.",
            "Three CTEs grouped by patient_id, LEFT JOINed to patients, added with COALESCE(..., 0).",
        ],
        "answer": "WITH a AS (\n  SELECT patient_id, SUM(fee) AS amt FROM appointments\n  WHERE status = 'completed' GROUP BY patient_id\n), ad AS (\n  SELECT patient_id, SUM(bill_amount) AS amt FROM admissions GROUP BY patient_id\n), ph AS (\n  SELECT patient_id, SUM(amount) AS amt FROM pharmacy_bills GROUP BY patient_id\n)\nSELECT p.patient_id, p.name,\n       COALESCE(a.amt, 0) + COALESCE(ad.amt, 0) + COALESCE(ph.amt, 0) AS total_spend\nFROM patients p\nLEFT JOIN a ON a.patient_id = p.patient_id\nLEFT JOIN ad ON ad.patient_id = p.patient_id\nLEFT JOIN ph ON ph.patient_id = p.patient_id;",
        "how": "Pre-aggregating each table gives at most one row per patient per source, so the LEFT JOINs cannot "
               "fan out. COALESCE stops one missing source from turning the whole total into NULL.",
        "commonMistake": "LEFT JOINing the raw tables and summing, which repeats each pharmacy bill once per "
                         "admission row; or adding without COALESCE, so NULL + number gives NULL.",
        "similar": ["H1", "M6"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H5",
        "title": "Placement rate by college",
        "text": "Using colleges, students and offers, return each college name, its number of students, the number "
                "of students with at least one offer, and the placed percentage rounded to 2 decimals. Only colleges "
                "with students appear.",
        "dataset": "placements",
        "tables": ["colleges", "students", "offers"],
        "examples": [
            ("Ganga Valley: 3 students; 21EC001 has 4 offers, 22ME002 has 2", "Ganga Valley Engineering College | 3 | 2 | 66.67",
             "Students are counted once however many offers they hold."),
            ("Sahyadri Peaks: 4 students, only 21CE001 has an offer", "Sahyadri Peaks College of Engineering | 4 | 1 | 25",
             "1 of 4."),
            ("Brahmaputra Delta: 22ME001 and 22CS001 placed, 22CE001 not", "Brahmaputra Delta Institute of Technology | 3 | 2 | 66.67",
             "An offer with unknown CTC is still an offer."),
        ],
        "hints": [
            "Students without offers must stay in, so join offers with LEFT JOIN.",
            "After joining offers, a student with 4 offers appears 4 times.",
            "COUNT(DISTINCT s.roll_no) and COUNT(DISTINCT o.roll_no).",
        ],
        "answer": "SELECT c.name,\n       COUNT(DISTINCT s.roll_no) AS students,\n       COUNT(DISTINCT o.roll_no) AS placed,\n       ROUND(100.0 * COUNT(DISTINCT o.roll_no) / COUNT(DISTINCT s.roll_no), 2) AS placed_pct\nFROM colleges c\nJOIN students s ON s.college_id = c.college_id\nLEFT JOIN offers o ON o.roll_no = s.roll_no\nGROUP BY c.college_id, c.name;",
        "how": "The LEFT JOIN keeps unplaced students with NULL offer columns. COUNT(DISTINCT) undoes the repetition "
               "caused by several offers, and NULL o.roll_no is not counted as placed.",
        "commonMistake": "Using COUNT(*) for students after joining offers, which counts offers, not students.",
        "similar": ["M11", "H9"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H6",
        "title": "Daily bill summary",
        "text": "Using sales and products, return for each sale_date: the number of bills, the day's sales value "
                "(qty times price, summed) and the average bill value (sales value divided by number of bills) "
                "rounded to 2 decimals. Order by sale_date.",
        "dataset": "kirana",
        "tables": ["sales", "products"],
        "examples": [
            ("2025-03-03: bill 1003 (50 + 3900) and bill 1004 (20 + 420 + 360)", "2025-03-03 | 2 | 4750 | 2375",
             "Two bills; the average is per bill, not per line."),
            ("2025-03-01: bill 1001 with chips, milk, curd", "2025-03-01 | 1 | 254 | 254", "20 + 84 + 150."),
            ("2025-03-04 has no sales", "no row", "Only dates that appear in sales."),
        ],
        "hints": [
            "The average bill is not AVG of line values: lines are not bills.",
            "Divide the day's total by the number of distinct bills.",
            "SUM(s.qty * p.price) / COUNT(DISTINCT s.bill_no), grouped by sale_date, ORDER BY sale_date.",
        ],
        "answer": "SELECT s.sale_date,\n       COUNT(DISTINCT s.bill_no) AS bills,\n       SUM(s.qty * p.price) AS revenue,\n       ROUND(SUM(s.qty * p.price) / COUNT(DISTINCT s.bill_no), 2) AS avg_bill\nFROM sales s\nJOIN products p ON p.product_id = s.product_id\nGROUP BY s.sale_date\nORDER BY s.sale_date;",
        "how": "Grouping by date adds all line values; dividing by COUNT(DISTINCT bill_no) gives value per bill. "
               "Each date appears once, so ordering by it is unique.",
        "commonMistake": "Using AVG(s.qty * p.price), which averages over lines and gives a much smaller number.",
        "ordered": True,
        "similar": ["E3", "M9"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H7",
        "title": "Genres each user watched",
        "text": "Using users, watch_history and titles, return each user's name and the list of different genres "
                "they watched, sorted alphabetically and joined with ', ' (comma and space). Users who watched "
                "nothing are left out.",
        "dataset": "streaming",
        "tables": ["users", "watch_history", "titles"],
        "examples": [
            ("Barnali Bora watched titles 3, 2, 1, 1, 4 (Drama, Drama, Comedy, Comedy, Comedy)",
             "Barnali Bora | Comedy, Drama", "Each genre once, in alphabetical order."),
            ("Jignesh Mehta watched title 5 twice (Action)", "Jignesh Mehta | Action", "Duplicates removed."),
            ("Nagesh Shetty has no watch history", "not returned", "Inner joins drop him."),
        ],
        "hints": [
            "First get the distinct (user, genre) pairs.",
            "GROUP_CONCAT's order is not guaranteed unless you ask for one inside it.",
            "GROUP_CONCAT(genre, ', ' ORDER BY genre) over a DISTINCT user-genre CTE.",
        ],
        "answer": "WITH g AS (\n  SELECT DISTINCT w.user_id, t.genre\n  FROM watch_history w\n  JOIN titles t ON t.title_id = w.title_id\n)\nSELECT u.name, GROUP_CONCAT(g.genre, ', ' ORDER BY g.genre) AS genres\nFROM users u\nJOIN g ON g.user_id = u.user_id\nGROUP BY u.user_id, u.name;",
        "how": "The CTE keeps each user-genre pair once. GROUP_CONCAT with ORDER BY inside (SQLite 3.44+) joins the "
               "genres in a fixed order, so the text is predictable.",
        "commonMistake": "Relying on an ORDER BY in a subquery to order GROUP_CONCAT; SQLite does not promise that "
                         "order, so the list can come out shuffled.",
        "mysql": "Use GROUP_CONCAT(genre ORDER BY genre SEPARATOR ', ').",
        "similar": ["M8", "E9"],
        "checks": [("h1", ""), ("h2", ""),
                   ("h3", "INSERT INTO users (user_id, name, city, plan, signup_date) "
                          "VALUES (901, 'Tanvir Ahmed', 'Lucknow', 'basic', '2025-01-01'); "
                          "INSERT INTO watch_history (user_id, title_id, episode_id, watched_on, minutes_watched, device) "
                          "VALUES (901, 999, NULL, '2025-02-01', 40, 'mobile');")],
    },
    {
        "code": "H8",
        "title": "Credit score bands",
        "text": "Using customers and loans, put each customer in a credit band: 'unknown' when credit_score is NULL, "
                "'800+' when it is at least 800, '700-799' when at least 700, otherwise 'below 700'. Return each "
                "band that has customers, the number of customers in it and how many of them have at least one loan.",
        "dataset": "banking",
        "tables": ["customers", "loans"],
        "examples": [
            ("Pallabi Kalita, score 819, two loans", "800+ | 1 | 1", "Counted once although she has two loans."),
            ("scores 750, 700, 750, 750: Garima, Prasanta, Praveen, Subrat", "700-799 | 4 | 2",
             "700 is in this band; Garima and Prasanta have loans."),
            ("Gurpreet Virk, score NULL, no loans", "unknown | 1 | 0", "NULL needs its own CASE branch."),
        ],
        "hints": [
            "You can GROUP BY a CASE expression (or its alias).",
            "Check IS NULL first; a NULL score fails every comparison.",
            "LEFT JOIN loans, then COUNT(DISTINCT c.customer_id) and COUNT(DISTINCT l.customer_id).",
        ],
        "answer": "SELECT CASE WHEN c.credit_score IS NULL THEN 'unknown'\n            WHEN c.credit_score >= 800 THEN '800+'\n            WHEN c.credit_score >= 700 THEN '700-799'\n            ELSE 'below 700' END AS band,\n       COUNT(DISTINCT c.customer_id) AS customers,\n       COUNT(DISTINCT l.customer_id) AS with_loan\nFROM customers c\nLEFT JOIN loans l ON l.customer_id = c.customer_id\nGROUP BY band;",
        "how": "The CASE turns each score into a band label, and grouping by that label buckets customers. The LEFT "
               "JOIN keeps customers without loans; DISTINCT stops customers with several loans from counting twice.",
        "commonMistake": "Leaving out the IS NULL branch, so NULL scores fall into 'below 700' through ELSE.",
        "similar": ["H5", "M7"],
        "checks": [("h1", ""), ("h2", "INSERT INTO customers (customer_id, name, city, pan_last4, credit_score, joined_on) "
                                      "VALUES (901, 'Meera Pillai', 'Kochi', '4417', 800, '2024-05-05');"), ("h3", "")],
    },
    {
        "code": "H9",
        "title": "Signup cohorts that stuck",
        "text": "Using learners and lessons_done, group learners by signup month ('YYYY-MM' from signup_date). For "
                "each month return the number of learners who signed up, how many of them finished at least 3 "
                "different lessons, and that share as a percentage rounded to 2 decimals.",
        "dataset": "elearning",
        "tables": ["learners", "lessons_done"],
        "examples": [
            ("April 2024 signups: learners 1, 2, 4, 5; 1 and 2 finished 4 lessons each", "2024-04 | 4 | 2 | 50",
             "Learners 4 and 5 finished only 2."),
            ("May 2024: learner 3 finished lessons 1, 2, 3", "2024-05 | 1 | 1 | 100", "Exactly 3 counts."),
            ("February 2024: learner 6, no lessons", "2024-02 | 1 | 0 | 0", "Kept, with 0."),
        ],
        "hints": [
            "First work out, per learner, how many different lessons they finished.",
            "Join that to learners with LEFT JOIN so learners with no lessons stay.",
            "CTE with COUNT(DISTINCT lesson_id) per learner; then SUM(CASE WHEN n >= 3 THEN 1 ELSE 0 END) per month.",
        ],
        "answer": "WITH done AS (\n  SELECT learner_id, COUNT(DISTINCT lesson_id) AS n\n  FROM lessons_done GROUP BY learner_id\n)\nSELECT strftime('%Y-%m', l.signup_date) AS month,\n       COUNT(*) AS signups,\n       SUM(CASE WHEN d.n >= 3 THEN 1 ELSE 0 END) AS finished_3,\n       ROUND(100.0 * SUM(CASE WHEN d.n >= 3 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct\nFROM learners l\nLEFT JOIN done d ON d.learner_id = l.learner_id\nGROUP BY month;",
        "how": "The CTE reduces lessons to one row per learner, so the join to learners cannot multiply rows. "
               "Learners with no lessons get NULL n, which the CASE treats as not finished.",
        "commonMistake": "Counting lesson rows instead of distinct lessons, so a learner who repeated one lesson "
                         "three times looks like they finished three.",
        "mysql": "Use DATE_FORMAT(l.signup_date, '%Y-%m') instead of strftime.",
        "similar": ["M12", "H5"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
    {
        "code": "H10",
        "title": "Waitlist report for every train",
        "text": "Using trains and bookings, return every train's name, its number of bookings, the number of "
                "waitlisted bookings (status 'WL') and the waitlisted percentage rounded to 2 decimals. Trains with "
                "no bookings show 0 bookings, 0 waitlisted and NULL for the percentage.",
        "dataset": "trains",
        "tables": ["trains", "bookings"],
        "examples": [
            ("Thar Sunrise Express: 5 bookings, 1 WL", "Thar Sunrise Express | 5 | 1 | 20", "100 * 1 / 5."),
            ("Kaveri Breeze Express: 4 bookings, none WL", "Kaveri Breeze Express | 4 | 0 | 0", "0%, not NULL."),
            ("Malabar Coastline Express has no bookings", "Malabar Coastline Express | 0 | 0 | NULL",
             "No bookings means no percentage; NULLIF avoids dividing by 0."),
        ],
        "hints": [
            "Start from trains with LEFT JOIN so empty trains stay.",
            "COUNT(*) would count the empty train's NULL row as one booking.",
            "COUNT(b.pnr), SUM(CASE ...), and divide by NULLIF(COUNT(b.pnr), 0).",
        ],
        "answer": "SELECT t.name,\n       COUNT(b.pnr) AS bookings,\n       SUM(CASE WHEN b.status = 'WL' THEN 1 ELSE 0 END) AS waitlisted,\n       ROUND(100.0 * SUM(CASE WHEN b.status = 'WL' THEN 1 ELSE 0 END) / NULLIF(COUNT(b.pnr), 0), 2) AS wl_pct\nFROM trains t\nLEFT JOIN bookings b ON b.train_no = t.train_no\nGROUP BY t.train_no, t.name;",
        "how": "The LEFT JOIN keeps trains without bookings as one row of NULLs. COUNT(b.pnr) counts 0 for them, the "
               "CASE gives 0, and NULLIF turns the zero divisor into NULL so the percentage is NULL.",
        "commonMistake": "Using COUNT(*) after the LEFT JOIN, which reports 1 booking for a train that has none.",
        "similar": ["M4", "M6"],
        "checks": [("h1", ""), ("h2", ""), ("h3", "")],
    },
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


MORE_CHECKS = {
    "M7": ("h1", "INSERT INTO customers (customer_id, name, city, pan_last4, credit_score, joined_on) "
                 "VALUES (901, 'Kavya Reddy', 'Hyderabad', '4821', 742, '2024-02-11');"),
    "H6": ("h1", "INSERT INTO sales (bill_no, product_id, qty, sale_date, payment_mode) VALUES "
                 "(2001, 1, 1, '2024-10-05', 'cash'), (2002, 2, 1, '2024-10-05', 'UPI'), (2003, 8, 1, '2024-10-05', 'cash');"),
}

MORE_EQUIVALENT = {
    "E12": {"L3 round: ROUND(SUM(balance), 2) -> (SUM(balance))": TOL},
    "M5": {"L1 round: ROUND(AVG(e.salary), 2) -> (AVG(e.salary))": TOL},
    "M7": {"L3 join: JOIN -> LEFT JOIN":
           "a customer with no loans (the hidden rows have one) makes a LEFT JOIN group of exactly one row, so its "
           "COUNT(*) is 1, and HAVING COUNT(*) >= 2 can never keep it; loans whose customer is unknown are dropped "
           "by both joins because the query starts from customers"},
    "H6": {"L8 order: ORDER BY s.sale_date -> no ORDER BY": GROUPED},
}
