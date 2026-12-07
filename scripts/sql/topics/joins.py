"""SQL Practice topic 3: Joins (50 problems). Built with scripts/sql/build_topic.py."""

PROBLEMS = []


def P(code, title, text, dataset, tables, examples, hints, answer, how, mistake, similar, checks, **kw):
    d = dict(code=code, title=title, text=text, dataset=dataset, tables=tables, examples=examples, hints=hints,
             answer=answer.strip() + "\n", how=how, commonMistake=mistake, similar=similar, checks=checks)
    d.update(kw)
    PROBLEMS.append(d)


# ---------------------------------------------------------------- EASY
P("E1", "Employees with their department",
  "Using the employees and departments tables, return each employee's name and the name of their department. "
  "Columns: employee, department. Employees whose department is missing or unknown should not appear.",
  "hr", ["employees", "departments"],
  [("employee 102 Jignesh Desai has dept_id 1; department 1 is Engineering", "Jignesh Desai | Engineering",
    "dept_id 1 matches the Engineering row, so the two rows join."),
   ("employee 110 Gurleen Gill has dept_id 3; department 3 is Finance", "Gurleen Gill | Finance",
    "Each employee row picks up the department row with the same dept_id."),
   ("employee 101 Soumik Banerjee has dept_id NULL", "(no row)",
    "NULL matches nothing, so an inner join drops this employee.")],
  ["Which column do the two tables share?",
   "Match employees.dept_id with departments.dept_id.",
   "SELECT ... FROM employees e JOIN departments d ON d.dept_id = e.dept_id."],
  "SELECT e.name AS employee, d.name AS department\nFROM employees e\nJOIN departments d ON d.dept_id = e.dept_id;",
  "An inner join keeps only the pairs of rows where the ON condition is true. Each employee is paired with the "
  "department whose dept_id equals theirs; employees with a NULL or unknown dept_id find no partner and drop out.",
  "Writing FROM employees, departments with no join condition, which pairs every employee with every department.",
  ["E11", "E5", "M1"],
  [("h1", ""), ("h2", ""), ("h3", "")])

P("E2", "Orders with the customer's name",
  "Using the orders and customers tables, return every order's order_id, the customer's name and the order amount. "
  "Columns: order_id, customer, amount. Skip orders whose customer is not in the customers table. Order by order_id.",
  "food", ["orders", "customers"],
  [("order 1 has customer_id 2; customer 2 is Sweta Jha", "1 | Sweta Jha | 1783.0",
    "The order row is matched to the customer row with the same customer_id."),
   ("orders 3 and 4 both have customer_id 1 (Navdeep Gill)", "3 | Navdeep Gill | 310.0\n4 | Navdeep Gill | 645.0",
    "One customer can match many orders, so the name repeats."),
   ("customers 5 and 6 have no orders", "(no rows for them)",
    "The query starts from orders, so customers without orders never show up.")],
  ["The order holds a customer_id, and the name lives in customers.",
   "Join on orders.customer_id = customers.customer_id.",
   "Use JOIN ... ON and finish with ORDER BY o.order_id."],
  "SELECT o.order_id, c.name AS customer, o.amount\nFROM orders o\nJOIN customers c ON c.customer_id = o.customer_id\n"
  "ORDER BY o.order_id;",
  "Each order row looks up its customer through customer_id. The inner join removes orders that point to a "
  "customer_id that does not exist, and ORDER BY puts the rows in order_id order.",
  "Joining on order_id = customer_id because both are numbers: the join runs but pairs the wrong rows.",
  ["E17", "M3", "E12"],
  [("h1", ""), ("h3", "INSERT INTO orders VALUES (9001, 777, 1, NULL, '2025-01-01 10:00:00', 250.0, 'delivered');"),
   ("h2", "")], ordered=True)

P("E3", "Order lines with product names",
  "Using the order_items and products tables, return each order line's order_id, the product's name and the "
  "quantity. Columns: order_id, product, qty. Skip lines whose product is not in the products table.",
  "shop", ["order_items", "products"],
  [("order 5001 has lines for products 4 (qty 3) and 6 (qty 2)", "5001 | Silk Dupatta | 3\n5001 | Kolhapuri Chappal | 2",
    "Each line picks up the name of its product."),
   ("order 5004 has products 3 (qty 2) and 1 (qty 4)", "5004 | Cotton Kurta | 2\n5004 | Steel Pressure Cooker 5L | 4",
    "Two lines in the same order give two rows."),
   ("products 7 and 8 are never ordered", "(no rows for them)",
    "Only products that appear on an order line are returned.")],
  ["The order line stores product_id; the name is in products.",
   "Match order_items.product_id with products.product_id.",
   "FROM order_items oi JOIN products p ON p.product_id = oi.product_id."],
  "SELECT oi.order_id, p.name AS product, oi.qty\nFROM order_items oi\nJOIN products p ON p.product_id = oi.product_id;",
  "Every order line is paired with the product row that has the same product_id. Lines pointing to a missing "
  "product find no partner and are dropped by the inner join.",
  "Using LEFT JOIN here and returning lines with a NULL product name, when the task says to skip them.",
  ["E7", "M4", "E13"],
  [("h1", "INSERT INTO order_items VALUES (5001, 555, 1, 100.0);"), ("h3", ""), ("h2", "")])

P("E4", "Offers with the company name",
  "Using the offers and companies tables, return each offer's roll_no, the company's name and the ctc_lpa. "
  "Columns: roll_no, company, ctc_lpa. Skip offers from a company that is not in the companies table.",
  "placements", ["offers", "companies"],
  [("offer to 22CS001 from company 4 (Neelkanth Infra) at 27.2", "22CS001 | Neelkanth Infra | 27.2",
    "company_id 4 matches the Neelkanth Infra row."),
   ("21EC001 has three offers from company 1 (Tarang Fintech)",
    "21EC001 | Tarang Fintech | 12.0\n21EC001 | Tarang Fintech | 12.2\n21EC001 | Tarang Fintech | 12.0",
    "Every offer row is kept, even when the student and company repeat."),
   ("offer to 22CS001 from company 3 with ctc_lpa NULL", "22CS001 | Chakra Semiconductors | NULL",
    "A NULL in a non-join column does not stop the join.")],
  ["The company name is in another table.",
   "Join on offers.company_id = companies.company_id.",
   "SELECT o.roll_no, co.name, o.ctc_lpa FROM offers o JOIN companies co ON ..."],
  "SELECT o.roll_no, co.name AS company, o.ctc_lpa\nFROM offers o\nJOIN companies co ON co.company_id = o.company_id;",
  "Each offer is matched with its company through company_id. The inner join keeps only offers whose company "
  "exists; the offer's own NULL salary does not matter for the join.",
  "Adding DISTINCT 'to be safe', which merges two genuine offers that happen to have the same values.",
  ["E15", "M6", "M20"],
  [("h1", ""), ("h3", "INSERT INTO offers VALUES ('22CS001', 404, 9.5, '2025-02-02');"), ("h2", "")])

P("E5", "Players and their teams",
  "Using the players and teams tables, return each player's name and their team's name. Columns: player, team. "
  "Players whose team is missing or unknown should not appear.",
  "cricket", ["players", "teams"],
  [("player 1 Leena D'Souza has team_id 1 (Konkan Waves)", "Leena D'Souza | Konkan Waves",
    "team_id 1 matches the Konkan Waves row."),
   ("players 4, 5 and 6 have team_id 2 (Thar Falcons)",
    "Gurleen Gill | Thar Falcons\nKundan Choudhary | Thar Falcons\nSmruti Sahoo | Thar Falcons",
    "Many players share one team, so the team name repeats."),
   ("team 5 Doaba Riders has no players", "(no row)", "An inner join only returns teams that have players.")],
  ["players.team_id points to a team.",
   "Join players to teams on team_id.",
   "FROM players p JOIN teams t ON t.team_id = p.team_id."],
  "SELECT p.name AS player, t.name AS team\nFROM players p\nJOIN teams t ON t.team_id = p.team_id;",
  "Each player row is joined to the team row with the same team_id. Players with a NULL or unknown team_id are "
  "dropped by the inner join, and teams with no players never appear.",
  "Selecting just name, which is ambiguous because both tables have a name column; qualify it as p.name and t.name.",
  ["E1", "M12", "M11"],
  [("h1", "INSERT INTO players VALUES (901, 'Ravi Kumar', 77, 'batter');"), ("h3", ""), ("h2", "")])

P("E6", "Bookings with the train name",
  "Using the bookings and trains tables, return each booking's pnr, the passenger and the train's name. "
  "Columns: pnr, passenger, train. Skip bookings on a train number that is not in the trains table.",
  "trains", ["bookings", "trains"],
  [("pnr 4210000083 is on train 41027 (Kaveri Breeze Express)", "4210000083 | Jonali Bora | Kaveri Breeze Express",
    "train_no 41027 matches the Kaveri Breeze Express row."),
   ("pnr 4210000695 is on train 41059 (Hooghly Dawn Express)", "4210000695 | Praveen Hegde | Hooghly Dawn Express",
    "Each booking gets exactly one train name."),
   ("train 41065 Malabar Coastline Express has no bookings", "(no row)",
    "Trains without bookings do not appear in an inner join that starts from bookings.")],
  ["The train name is in the trains table.",
   "Match bookings.train_no with trains.train_no.",
   "FROM bookings b JOIN trains t ON t.train_no = b.train_no."],
  "SELECT b.pnr, b.passenger, t.name AS train\nFROM bookings b\nJOIN trains t ON t.train_no = b.train_no;",
  "Every booking is matched with the train that has the same train_no. Bookings whose train_no is unknown find no "
  "partner and drop out.",
  "Joining on the name columns instead of train_no; a booking's passenger name has nothing to do with a train name.",
  ["E2", "M17", "E8"],
  [("h1", "INSERT INTO bookings VALUES ('4219999999', 40000, 'Asha Rao', 30, 'SL', '2025-01-01', 'CNF');"),
   ("h3", ""), ("h2", "")])

P("E7", "Bill lines with product names",
  "Using the sales and products tables, return each bill line's bill_no, the product's name and the qty. "
  "Columns: bill_no, product, qty. Skip lines whose product is not in the products table.",
  "kirana", ["sales", "products"],
  [("bill 1003 has product 3 (qty 1) and product 1 (qty 6)", "1003 | Curd 400g | 1\n1003 | Basmati Rice 5kg | 6",
    "Each line picks up its product's name."),
   ("bill 1001 has product 6 (Masala Chips, category NULL)", "1001 | Masala Chips | 1",
    "A NULL category does not affect the join on product_id."),
   ("product 4 Red Chilli Powder is never sold", "(no row)", "Only sold products appear.")],
  ["The bill line has a product_id.",
   "Join sales to products on product_id.",
   "FROM sales s JOIN products p ON p.product_id = s.product_id."],
  "SELECT s.bill_no, p.name AS product, s.qty\nFROM sales s\nJOIN products p ON p.product_id = s.product_id;",
  "Each sale line is paired with its product through product_id. Lines with an unknown product_id are dropped.",
  "Putting products first and using LEFT JOIN, which adds unsold products with NULL bill numbers.",
  ["E3", "M16", "M7"],
  [("h1", "INSERT INTO sales VALUES (1999, 888, 2, '2025-03-09', 'cash');"), ("h3", ""), ("h2", "")])

P("E8", "Appointments with the doctor's name",
  "Using the appointments and doctors tables, return each appointment's appt_id, the doctor's name and the "
  "appt_date. Columns: appt_id, doctor, appt_date. Skip appointments with a doctor that is not in the doctors table.",
  "hospital", ["appointments", "doctors"],
  [("appointment 1 is with doctor 1 (Dr. Tanvi Saxena) on 2024-01-21", "1 | Dr. Tanvi Saxena | 2024-01-21",
    "doctor_id 1 matches Dr. Tanvi Saxena."),
   ("appointments 2, 3 and 5 are with doctor 4", "2 | Dr. Biswajit Behera | 2024-07-03\n3 | Dr. Biswajit Behera | "
    "2024-07-04\n5 | Dr. Biswajit Behera | 2024-07-28", "The same doctor matches several appointments."),
   ("doctor 5 Dr. Bhavya Kondapalli has no appointments", "(no row)", "Doctors with no appointments do not appear.")],
  ["The doctor's name is in the doctors table.",
   "Join on appointments.doctor_id = doctors.doctor_id.",
   "FROM appointments a JOIN doctors d ON d.doctor_id = a.doctor_id."],
  "SELECT a.appt_id, d.name AS doctor, a.appt_date\nFROM appointments a\nJOIN doctors d ON d.doctor_id = a.doctor_id;",
  "Each appointment looks up its doctor by doctor_id. All statuses are kept, since the task has no filter; "
  "appointments with an unknown doctor are dropped.",
  "Adding WHERE status = 'completed' when the task asks for every appointment.",
  ["E16", "E10", "H9"],
  [("h1", "INSERT INTO appointments VALUES (9001, 1, 99, '2025-01-01', 'completed', 500.0);"), ("h3", ""), ("h2", "")])

P("E9", "Episodes with the show's name",
  "Using the episodes and titles tables, return the title name, season and episode_no of every episode. "
  "Columns: title, season, episode_no. Skip episodes whose title is not in the titles table.",
  "streaming", ["episodes", "titles"],
  [("episodes 1-3 belong to title 1 (Paanchvi Manzil Ka Chaukidar), season 1",
    "Paanchvi Manzil Ka Chaukidar | 1 | 1\nPaanchvi Manzil Ka Chaukidar | 1 | 2\nPaanchvi Manzil Ka Chaukidar | 1 | 3",
    "Each episode picks up the name of its show."),
   ("episodes 7-8 belong to title 6 (Puneri Paati Detective)",
    "Puneri Paati Detective | 1 | 1\nPuneri Paati Detective | 1 | 2", "Two episodes give two rows."),
   ("movies such as Dhaba No. 9 have no episodes", "(no rows)", "Titles without episodes are not returned.")],
  ["episodes.title_id points to a title.",
   "Join episodes to titles on title_id.",
   "FROM episodes e JOIN titles t ON t.title_id = e.title_id."],
  "SELECT t.name AS title, e.season, e.episode_no\nFROM episodes e\nJOIN titles t ON t.title_id = e.title_id;",
  "Every episode row is joined to the title with the same title_id, which gives the show's name. Episodes with an "
  "unknown title_id are dropped.",
  "Joining on e.episode_id = t.title_id, which matches unrelated rows because the numbers overlap.",
  ["E5", "E18", "H7"],
  [("h1", "INSERT INTO episodes VALUES (9001, 404, 1, 1, 30);"), ("h3", ""), ("h2", "")])

P("E10", "Loans with the borrower's name",
  "Using the loans and customers tables, return each loan's loan_id, the customer's name and the loan amount. "
  "Columns: loan_id, customer, amount. Skip loans whose customer is not in the customers table.",
  "banking", ["loans", "customers"],
  [("loan 1 belongs to customer 3 (Prasanta Sahoo) for 2500000", "1 | Prasanta Sahoo | 2500000.0",
    "customer_id 3 matches Prasanta Sahoo."),
   ("loans 5 and 6 belong to customer 2", "5 | Garima Tiwari | 580000.0\n6 | Garima Tiwari | 120000.0",
    "A customer with two loans appears twice."),
   ("customers 4, 5 and 6 have no loans", "(no rows)", "Customers without loans are not part of this result.")],
  ["loans.customer_id says who borrowed.",
   "Join loans to customers on customer_id.",
   "FROM loans l JOIN customers c ON c.customer_id = l.customer_id."],
  "SELECT l.loan_id, c.name AS customer, l.amount\nFROM loans l\nJOIN customers c ON c.customer_id = l.customer_id;",
  "Each loan is matched to its borrower by customer_id. Loans that point to an unknown customer are dropped by "
  "the inner join.",
  "Returning c.customer_id = l.loan_id pairs because both tables number their rows from 1.",
  ["E8", "M14", "H10"],
  [("h1", "INSERT INTO loans VALUES (9001, 999, 'personal', 100000.0, 11.0, 12, '2025-01-01', 'active');"),
   ("h3", ""), ("h2", "")])

P("E11", "All employees, department if known",
  "Using the employees and departments tables, return every employee's name with their department's name. "
  "Employees with no department, or a dept_id that does not exist, must still appear with NULL as department. "
  "Columns: employee, department.",
  "hr", ["employees", "departments"],
  [("employee 101 Soumik Banerjee has dept_id NULL", "Soumik Banerjee | NULL",
    "A LEFT JOIN keeps the employee and fills the department columns with NULL."),
   ("employee 104 Ketaki Jadhav has dept_id 1", "Ketaki Jadhav | Engineering", "Matching rows join as usual."),
   ("department 4 Human Resources has no employees", "(no row)",
    "A LEFT JOIN keeps every row of the left table (employees), not of the right one.")],
  ["Which table must keep all of its rows?",
   "Put employees on the left and use an outer join.",
   "FROM employees e LEFT JOIN departments d ON d.dept_id = e.dept_id."],
  "SELECT e.name AS employee, d.name AS department\nFROM employees e\nLEFT JOIN departments d ON d.dept_id = e.dept_id;",
  "A LEFT JOIN keeps every row of the left table. When an employee has no matching department, the department "
  "columns come back as NULL instead of the row being dropped.",
  "Writing departments LEFT JOIN employees, which keeps empty departments and still drops employees with no department.",
  ["E1", "M1", "E12"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E12", "Customers who never ordered",
  "Using the customers and orders tables, return the name of every customer who has never placed an order "
  "(no row in orders at all). Column: name.",
  "food", ["customers", "orders"],
  [("customer 5 Sangeetha Selvam has no orders", "Sangeetha Selvam",
    "The LEFT JOIN gives her one row with NULL order columns, and the IS NULL test keeps it."),
   ("customer 1 Navdeep Gill has 5 orders", "(no row)", "He has matching orders, so order_id is not NULL."),
   ("customer 6 Srinivas Goud has no orders", "Srinivas Goud", "Same as Sangeetha.")],
  ["Join customers to orders but keep customers without a match.",
   "Unmatched rows have NULL in every orders column.",
   "LEFT JOIN orders o ON o.customer_id = c.customer_id WHERE o.order_id IS NULL."],
  "SELECT c.name\nFROM customers c\nLEFT JOIN orders o ON o.customer_id = c.customer_id\nWHERE o.order_id IS NULL;",
  "The LEFT JOIN keeps every customer; customers with no orders get one row whose order columns are NULL. "
  "Filtering on o.order_id IS NULL keeps exactly those rows. order_id is a primary key, so it is never NULL in a real match.",
  "Testing WHERE o.order_id = NULL, which is never true; use IS NULL.",
  ["E13", "E14", "M5"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E13", "Products nobody ordered",
  "Using the products and order_items tables, return the name of every product that has never appeared on an "
  "order line. Column: name.",
  "shop", ["products", "order_items"],
  [("product 7 Bluetooth Earbuds is on no order line", "Bluetooth Earbuds", "It finds no match, so it is kept."),
   ("product 6 Kolhapuri Chappal is on orders 5001, 5003 and 5005", "(no row)", "It has matches, so it is removed."),
   ("product 8 Power Bank 10000mAh is only in a cart", "Power Bank 10000mAh",
    "Carts are not orders; only order_items counts.")],
  ["Keep every product, then look for the ones with no match.",
   "A LEFT JOIN gives NULLs for products with no order line.",
   "LEFT JOIN order_items oi ON oi.product_id = p.product_id WHERE oi.order_id IS NULL."],
  "SELECT p.name\nFROM products p\nLEFT JOIN order_items oi ON oi.product_id = p.product_id\nWHERE oi.order_id IS NULL;",
  "Each product is joined to its order lines; products with none get a single row of NULLs, which the IS NULL "
  "filter keeps.",
  "Using an inner join and then WHERE oi.order_id IS NULL, which always returns nothing.",
  ["E12", "E16", "H6"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E14", "Learners who finished nothing",
  "Using the learners and lessons_done tables, return the name of every learner who has not finished any lesson. "
  "Column: name.",
  "elearning", ["learners", "lessons_done"],
  [("learner 6 Prasanta Behera has no rows in lessons_done", "Prasanta Behera", "No match, so the row is kept."),
   ("learner 3 Harjeet Grewal (state NULL) finished lessons 1, 2 and 3", "(no row)",
    "A NULL state does not matter; he has finished lessons."),
   ("learner 1 Anirban Ghosh finished 4 lessons", "(no row)", "He has matches.")],
  ["Find learners with no matching row in lessons_done.",
   "LEFT JOIN, then keep the rows where the right side is empty.",
   "LEFT JOIN lessons_done d ON d.learner_id = l.learner_id WHERE d.learner_id IS NULL."],
  "SELECT l.name\nFROM learners l\nLEFT JOIN lessons_done d ON d.learner_id = l.learner_id\nWHERE d.learner_id IS NULL;",
  "The LEFT JOIN pairs each learner with their finished lessons and gives NULLs to learners with none. Testing the "
  "join column for NULL keeps only those learners.",
  "Testing a column that can be NULL in real matches (like done_on) instead of the join column.",
  ["E12", "E15", "M19"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E15", "Students without an offer",
  "Using the students and offers tables, return the roll_no and name of every student who has no offer. "
  "Columns: roll_no, name.",
  "placements", ["students", "offers"],
  [("22CS002 Bhavya Naidu has no row in offers", "22CS002 | Bhavya Naidu", "No offer matches her roll_no."),
   ("21EC001 Aswathy Menon has four offers", "(no row)", "She has matching offers."),
   ("22CE001 Biswajit Panda (cgpa NULL) has no offer", "22CE001 | Biswajit Panda",
    "The NULL cgpa is irrelevant; only the missing offer counts.")],
  ["Keep all students, then find the ones with no matching offer.",
   "offers.roll_no is NULL after a LEFT JOIN when there is no match.",
   "LEFT JOIN offers o ON o.roll_no = s.roll_no WHERE o.roll_no IS NULL."],
  "SELECT s.roll_no, s.name\nFROM students s\nLEFT JOIN offers o ON o.roll_no = s.roll_no\nWHERE o.roll_no IS NULL;",
  "Each student is joined to their offers; students with no offer get a row of NULLs from offers, and the IS NULL "
  "filter keeps exactly those.",
  "Filtering WHERE o.ctc_lpa IS NULL, which also catches real offers whose salary is missing.",
  ["E14", "E4", "M6"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E16", "Doctors with no appointments",
  "Using the doctors and appointments tables, return the name of every doctor who has no appointment of any status. "
  "Column: name.",
  "hospital", ["doctors", "appointments"],
  [("doctor 5 Dr. Bhavya Kondapalli has no appointments", "Dr. Bhavya Kondapalli", "No match, so kept."),
   ("doctor 4 Dr. Biswajit Behera has only no-show and cancelled appointments", "(no row)",
    "Any appointment counts, whatever its status."),
   ("doctor 2 Dr. Garima Chauhan has 4 appointments", "(no row)", "She has matches.")],
  ["Which doctors find no partner in appointments?",
   "LEFT JOIN appointments and look for the NULL side.",
   "LEFT JOIN appointments a ON a.doctor_id = d.doctor_id WHERE a.appt_id IS NULL."],
  "SELECT d.name\nFROM doctors d\nLEFT JOIN appointments a ON a.doctor_id = d.doctor_id\nWHERE a.appt_id IS NULL;",
  "The LEFT JOIN keeps every doctor. Doctors without any appointment get NULL in appt_id, and only those survive "
  "the WHERE filter.",
  "Starting FROM appointments, which can never show a doctor who has no appointments.",
  ["E13", "E8", "H9"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E17", "Transactions with the sender's name",
  "Using the transactions and users tables, return each transaction's txn_id, the sender's name and the amount. "
  "Columns: txn_id, sender, amount. Skip transactions whose sender is not in users. Order by txn_id.",
  "upi", ["transactions", "users"],
  [("txn 1 was sent by user 4 Anirban Ghosh for 4958", "1 | Anirban Ghosh | 4958.0",
    "sender_id 4 matches Anirban Ghosh."),
   ("txn 3 was sent by user 5 Harsha Reddy (bank NULL)", "3 | Harsha Reddy | 14761.0",
    "A NULL bank does not affect the join on user_id."),
   ("txn 4 failed but was sent by user 2", "4 | Chaitra Shetty | 1326.0", "Every status is kept.")],
  ["The sender is stored as an id.",
   "Join transactions.sender_id to users.user_id.",
   "FROM transactions t JOIN users u ON u.user_id = t.sender_id ORDER BY t.txn_id."],
  "SELECT t.txn_id, u.name AS sender, t.amount\nFROM transactions t\nJOIN users u ON u.user_id = t.sender_id\n"
  "ORDER BY t.txn_id;",
  "Each transaction looks up the user whose user_id equals its sender_id. Transactions with an unknown sender are "
  "dropped, and the rows are sorted by txn_id.",
  "Joining on receiver_id by mistake, which gives the receiver's name instead of the sender's.",
  ["E20", "E2", "M8"],
  [("h1", ""), ("h3", ""), ("h2", "")], ordered=True)

P("E18", "Premium users and movies",
  "Using the users and titles tables, list every combination of a user on the 'premium' plan and a title of "
  "type 'movie' (a list of movie suggestions). Columns: user_name, title.",
  "streaming", ["users", "titles"],
  [("premium users: Bhaskar Baruah, Barnali Bora, Nagesh Shetty; movies: Dhaba No. 9, Kolkata Kachori Club, "
    "Godavari Gang Returns", "9 rows, e.g. Bhaskar Baruah | Dhaba No. 9", "3 users x 3 movies = 9 pairs."),
   ("Jignesh Mehta is on the basic plan", "(no rows for him)", "Only premium users are paired."),
   ("Paanchvi Manzil Ka Chaukidar is a series", "(no rows for it)", "Only movies are paired.")],
  ["There is no column linking users to titles here; you want all pairs.",
   "A CROSS JOIN pairs every row of one table with every row of the other.",
   "FROM users u CROSS JOIN titles t WHERE u.plan = 'premium' AND t.type = 'movie'."],
  "SELECT u.name AS user_name, t.name AS title\nFROM users u\nCROSS JOIN titles t\n"
  "WHERE u.plan = 'premium' AND t.type = 'movie';",
  "A CROSS JOIN makes every user-title pair. Filtering both sides first in the WHERE keeps only premium users "
  "and movies, so the result has (premium users) x (movies) rows.",
  "Running a CROSS JOIN without filters on big tables; the row count is the product of both sizes.",
  ["M7", "E9", "M10"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E19", "Employees and their managers",
  "Using the employees table, return each employee's name and their manager's name. Columns: employee, manager. "
  "Employees with no manager, or whose manager_id is not an employee, should not appear.",
  "hr", ["employees"],
  [("employee 102 Jignesh Desai has manager_id 101 (Soumik Banerjee)", "Jignesh Desai | Soumik Banerjee",
    "The manager is just another row of employees."),
   ("employee 107 Kalpesh Desai has manager_id 104 (Ketaki Jadhav)", "Kalpesh Desai | Ketaki Jadhav",
    "manager_id is matched with emp_id of a second copy of the table."),
   ("employee 101 Soumik Banerjee has manager_id NULL", "(no row)", "No manager, so the inner join drops him.")],
  ["The manager is also in the employees table.",
   "Use the employees table twice, with two different aliases.",
   "FROM employees e JOIN employees m ON m.emp_id = e.manager_id."],
  "SELECT e.name AS employee, m.name AS manager\nFROM employees e\nJOIN employees m ON m.emp_id = e.manager_id;",
  "A self join reads the same table twice: e is the employee and m is the manager. Each employee row is paired with "
  "the row whose emp_id equals its manager_id.",
  "Writing ON e.emp_id = m.manager_id, which flips the roles and lists each manager next to one of their reports.",
  ["M1", "H1", "M2"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("E20", "Sender and receiver names",
  "Using the transactions and users tables, return each transaction's txn_id, the sender's name, the receiver's "
  "name and the amount. Columns: txn_id, sender, receiver, amount. Skip transactions where the sender or the "
  "receiver is not in users. Order by txn_id.",
  "upi", ["transactions", "users"],
  [("txn 1: user 4 Anirban Ghosh sent 4958 to user 5 Harsha Reddy", "1 | Anirban Ghosh | Harsha Reddy | 4958.0",
    "users is joined once for the sender and once for the receiver."),
   ("txn 3: user 5 sent 14761 to user 4", "3 | Harsha Reddy | Anirban Ghosh | 14761.0",
    "The same two users, with the roles swapped."),
   ("txn 6: user 3 sent 7196 to user 1", "6 | Sanket Gaikwad | Subrat Sahoo | 7196.0",
    "Each alias looks up a different id column.")],
  ["You need two different names from the same table.",
   "Join users twice with two aliases: one for sender_id, one for receiver_id.",
   "JOIN users s ON s.user_id = t.sender_id JOIN users r ON r.user_id = t.receiver_id."],
  "SELECT t.txn_id, s.name AS sender, r.name AS receiver, t.amount\nFROM transactions t\n"
  "JOIN users s ON s.user_id = t.sender_id\nJOIN users r ON r.user_id = t.receiver_id\nORDER BY t.txn_id;",
  "The users table plays two roles, so it is joined twice under two aliases. Each copy matches a different id "
  "column, and the inner joins drop transactions with an unknown sender or receiver.",
  "Joining users once with ON u.user_id = t.sender_id OR u.user_id = t.receiver_id, which gives two rows per "
  "transaction with one name each.",
  ["E17", "H3", "M17"],
  [("h1", ""), ("h3", ""), ("h2", "")], ordered=True)

# ---------------------------------------------------------------- MEDIUM
P("M1", "Everyone with their manager",
  "Using the employees table, return every employee's name and their manager's name. Employees with no manager "
  "(or a manager_id that matches no employee) must still appear, with NULL as manager. Columns: employee, manager.",
  "hr", ["employees"],
  [("employee 101 Soumik Banerjee has manager_id NULL", "Soumik Banerjee | NULL",
    "A LEFT self join keeps him with a NULL manager."),
   ("employee 105 Shwetha Kamath reports to 103 Anurag Tiwari", "Shwetha Kamath | Anurag Tiwari",
    "Matched rows join normally."),
   ("employee 112 Amrendra Sinha reports to 108 Sangeetha Murugan", "Amrendra Sinha | Sangeetha Murugan",
    "Every employee gives exactly one row.")],
  ["Same self join as before, but nobody may go missing.",
   "Switch the inner join to an outer one.",
   "FROM employees e LEFT JOIN employees m ON m.emp_id = e.manager_id."],
  "SELECT e.name AS employee, m.name AS manager\nFROM employees e\nLEFT JOIN employees m ON m.emp_id = e.manager_id;",
  "The LEFT self join keeps every employee row (alias e). When manager_id is NULL or points to no one, the manager "
  "alias m has no match and its name comes back as NULL.",
  "Using an inner self join, which silently drops the top boss and anyone whose manager_id is broken.",
  ["E19", "H1", "E11"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("M2", "Joined before their manager",
  "Using the employees table, find employees who joined the company strictly earlier than their own manager. "
  "Return the employee's name, the employee's join_date, the manager's name and the manager's join_date. "
  "Columns: employee, join_date, manager, manager_join_date.",
  "hr", ["employees"],
  [("107 Kalpesh Desai joined 2019-09-15; his manager 104 Ketaki Jadhav joined 2024-03-16",
    "Kalpesh Desai | 2019-09-15 | Ketaki Jadhav | 2024-03-16", "2019-09-15 is before 2024-03-16."),
   ("109 Jonali Gogoi joined 2019-05-05; her manager 106 Jignesh Trivedi joined 2021-04-30",
    "Jonali Gogoi | 2019-05-05 | Jignesh Trivedi | 2021-04-30", "She joined about two years earlier."),
   ("102 Jignesh Desai joined 2019-08-03; his manager 101 joined 2017-11-13", "(no row)",
    "He joined after his manager.")],
  ["You need the employee's row and the manager's row side by side.",
   "Self join employees, then compare the two join_date columns.",
   "JOIN employees m ON m.emp_id = e.manager_id WHERE e.join_date < m.join_date."],
  "SELECT e.name AS employee, e.join_date, m.name AS manager, m.join_date AS manager_join_date\n"
  "FROM employees e\nJOIN employees m ON m.emp_id = e.manager_id\nWHERE e.join_date < m.join_date;",
  "The self join puts each employee next to their manager. Dates stored as YYYY-MM-DD text compare correctly as "
  "strings, so e.join_date < m.join_date keeps the employees who were there first.",
  "Using <= and including people who joined on the same day as their manager; the task says strictly earlier.",
  ["E19", "M18", "H1"],
  [("h1", "INSERT INTO employees VALUES (901, 'Same Day', 1, 102, 900000, (SELECT join_date FROM employees WHERE emp_id = 102), 'Pune');"),
   ("h3", ""), ("h2", "")],
  equivalent={"L3 join: JOIN -> LEFT JOIN": "the WHERE compares m.join_date, which is NULL on an unmatched row, so "
              "rows without a manager are removed either way."})

P("M3", "Delivered orders, full picture",
  "Using the orders, customers and restaurants tables, return every order with status 'delivered' together with "
  "the customer's name and the restaurant's name. Columns: order_id, customer, restaurant, amount. Skip orders "
  "whose customer or restaurant is unknown. Order by order_id.",
  "food", ["orders", "customers", "restaurants"],
  [("order 1: customer 2 Sweta Jha, restaurant 4 Tulsi Tiffin Room, 1783, delivered",
    "1 | Sweta Jha | Tulsi Tiffin Room | 1783.0", "Two joins add the two names."),
   ("order 2 was cancelled", "(no row)", "Only delivered orders are kept."),
   ("order 5: customer 3 Chaitra Rai, restaurant 2 Momo Mountain Hut, delivered",
    "5 | Chaitra Rai | Momo Mountain Hut | 349.0", "Each order has one customer and one restaurant.")],
  ["Start from orders; you need two lookups.",
   "Join customers on customer_id and restaurants on restaurant_id, then filter the status.",
   "... JOIN customers c ON ... JOIN restaurants r ON ... WHERE o.status = 'delivered' ORDER BY o.order_id."],
  "SELECT o.order_id, c.name AS customer, r.name AS restaurant, o.amount\nFROM orders o\n"
  "JOIN customers c ON c.customer_id = o.customer_id\nJOIN restaurants r ON r.restaurant_id = o.restaurant_id\n"
  "WHERE o.status = 'delivered'\nORDER BY o.order_id;",
  "Joins chain from left to right: each order picks up its customer, then its restaurant. The WHERE clause then "
  "keeps only delivered orders.",
  "Joining restaurants on r.restaurant_id = c.customer_id (the previous table) instead of the order's restaurant_id.",
  ["E2", "M4", "M5"],
  [("h1", "INSERT INTO orders VALUES (9001, 1, 404, NULL, '2025-01-01 12:00:00', 300.0, 'delivered');"),
   ("h3", ""), ("h2", "INSERT INTO orders VALUES (9002, 888, 1, NULL, '2025-01-01 13:00:00', 300.0, 'delivered');")],
  ordered=True)

P("M4", "What was bought with FLAT100",
  "Using the orders, customers, order_items and products tables, list what was bought in orders that used the "
  "coupon_code 'FLAT100': the customer's name, the order_id and the product's name, one row per order line. "
  "Columns: customer, order_id, product. Skip lines whose customer or product is unknown.",
  "shop", ["orders", "customers", "order_items", "products"],
  [("order 5007 by Krupa Mehta used FLAT100 and has one line: product 4", "Krupa Mehta | 5007 | Silk Dupatta",
    "Four tables are chained: order, customer, line, product."),
   ("orders 5009 and 5010 by Prasanta Panda used FLAT100",
    "Prasanta Panda | 5009 | Non-stick Tawa\nPrasanta Panda | 5010 | Running Shoes", "One row per order line."),
   ("order 5005 used NEWUSER", "(no row)", "Other coupons are not included.")],
  ["Four tables: which keys connect them?",
   "orders->customers on customer_id, orders->order_items on order_id, order_items->products on product_id.",
   "Chain three JOINs and finish with WHERE o.coupon_code = 'FLAT100'."],
  "SELECT c.name AS customer, o.order_id, p.name AS product\nFROM orders o\n"
  "JOIN customers c ON c.customer_id = o.customer_id\nJOIN order_items oi ON oi.order_id = o.order_id\n"
  "JOIN products p ON p.product_id = oi.product_id\nWHERE o.coupon_code = 'FLAT100';",
  "Each join adds one table using the key it shares with a table already in the query. The filter on coupon_code "
  "then keeps only the FLAT100 orders, with one row per order line.",
  "Joining products on p.product_id = o.order_id, skipping order_items; orders do not store product ids.",
  ["M3", "M15", "H5"],
  [("h1", "INSERT INTO orders VALUES (9901, 1, '2025-01-01', 'UPI', 'FLAT100'); "
          "INSERT INTO order_items VALUES (9901, 999, 1, 10.0), (9901, 1, 1, 10.0);"),
   ("h3", "INSERT INTO orders VALUES (9901, 777, '2025-01-01', 'UPI', 'FLAT100'); INSERT INTO order_items VALUES (9901, 1, 1, 100.0);"),
   ("h2", "")],
  equivalent={"L4 join: JOIN -> LEFT JOIN": "an order with no lines would get a NULL product_id, and the next inner "
              "join to products (p.product_id = oi.product_id) removes that row again."})

P("M5", "Delivered orders per customer, zeros included",
  "Using the customers and orders tables, return every customer's name and how many of their orders have status "
  "'delivered'. Customers with no delivered orders must show 0. Columns: name, delivered_orders.",
  "food", ["customers", "orders"],
  [("customer 1 Navdeep Gill: orders 3, 4 (pending), 7 (cancelled), 9, 10 (delivered)", "Navdeep Gill | 2",
    "Only the two delivered orders are counted."),
   ("customer 4 Sirisha Reddy: order 11 (delivered)", "Sirisha Reddy | 1", "One delivered order."),
   ("customer 5 Sangeetha Selvam has no orders", "Sangeetha Selvam | 0",
    "The LEFT JOIN keeps her and COUNT of a NULL column gives 0.")],
  ["Every customer must appear, so use an outer join.",
   "If you filter status in WHERE, customers without delivered orders disappear. Put the filter in the ON clause.",
   "LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status = 'delivered', then COUNT(o.order_id) with GROUP BY."],
  "SELECT c.name, COUNT(o.order_id) AS delivered_orders\nFROM customers c\n"
  "LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status = 'delivered'\nGROUP BY c.customer_id, c.name;",
  "The status test sits in the ON clause, so it only decides which orders match; every customer is still kept. "
  "COUNT(o.order_id) skips the NULL row of customers with no delivered orders and returns 0 for them.",
  "Writing WHERE o.status = 'delivered' after a LEFT JOIN: the NULL rows fail the test, so the LEFT JOIN behaves "
  "like an inner join and the zeros vanish.",
  ["M6", "E12", "H4"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("M6", "Offers per company, zeros included",
  "Using the companies and offers tables, return every company's name and the number of offers it made. Companies "
  "with no offers must show 0. Columns: company, offers.",
  "placements", ["companies", "offers"],
  [("company 1 Tarang Fintech made 3 offers (all to 21EC001)", "Tarang Fintech | 3", "Each offer row counts."),
   ("company 5 Ankur Agritech made no offers", "Ankur Agritech | 0", "The LEFT JOIN keeps it with a NULL match."),
   ("company 3 Chakra Semiconductors: 2 offers, one with ctc_lpa NULL", "Chakra Semiconductors | 2",
    "The offer with a missing salary still counts.")],
  ["Every company must appear.",
   "LEFT JOIN offers, group by company, and count a column that is NULL only when there is no match.",
   "COUNT(o.company_id), not COUNT(*), which would give 1 for a company with no offers."],
  "SELECT co.name AS company, COUNT(o.company_id) AS offers\nFROM companies co\n"
  "LEFT JOIN offers o ON o.company_id = co.company_id\nGROUP BY co.company_id, co.name;",
  "The LEFT JOIN keeps every company. COUNT(o.company_id) counts real matches only, because the join column is "
  "NULL exactly when a company has no offers.",
  "Using COUNT(*), which counts the single NULL-filled row and reports 1 offer for a company that made none.",
  ["M5", "E15", "H9"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("M7", "Every category with every payment mode",
  "Using the products and sales tables, return every pair of product category (ignore a NULL category) and payment "
  "mode (the non-NULL payment_mode values that appear in sales), with the number of sale lines for that category "
  "paid that way. Pairs with no sales must show 0. Columns: category, payment_mode, lines.",
  "kirana", ["products", "sales"],
  [("Dairy (Curd, Toned Milk) appears on 4 card lines and 3 cash lines", "Dairy | card | 4\nDairy | cash | 3",
    "Each category-mode pair gets its own count."),
   ("Spices (Red Chilli Powder) is never sold", "Spices | card | 0\nSpices | cash | 0",
    "The CROSS JOIN creates the pairs even when nothing was sold."),
   ("Masala Chips has category NULL", "(no rows for it)", "NULL categories are left out.")],
  ["First build the full grid of categories x payment modes.",
   "CROSS JOIN two DISTINCT lists, then LEFT JOIN the sales onto the grid.",
   "Put both s.product_id = p.product_id and s.payment_mode = m.payment_mode in the LEFT JOIN's ON clause."],
  "SELECT c.category, m.payment_mode, COUNT(s.product_id) AS lines\n"
  "FROM (SELECT DISTINCT category FROM products WHERE category IS NOT NULL) c\n"
  "CROSS JOIN (SELECT DISTINCT payment_mode FROM sales WHERE payment_mode IS NOT NULL) m\n"
  "JOIN products p ON p.category = c.category\n"
  "LEFT JOIN sales s ON s.product_id = p.product_id AND s.payment_mode = m.payment_mode\n"
  "GROUP BY c.category, m.payment_mode;",
  "The CROSS JOIN of the two distinct lists is the grid of every pair. Each pair is then joined to its products and "
  "LEFT JOINed to matching sales; COUNT of a sales column gives 0 where nothing matched.",
  "Starting from sales and grouping by category and mode, which can never produce the 0 rows.",
  ["E18", "M5", "M16"],
  [("h1", ""), ("h3", ""), ("h2", "")],
  equivalent={"L4 join: JOIN -> LEFT JOIN": "every category in c is taken from products, so each category has at "
              "least one product and the inner and left joins to products give the same rows."})

P("M8", "Never sent money successfully",
  "Using the users and transactions tables, return the name of every user who has never been the sender of a "
  "transaction with status 'success' (failed or pending attempts do not count). Column: name.",
  "upi", ["users", "transactions"],
  [("user 6 Royston Rodrigues sent nothing", "Royston Rodrigues", "No successful sends, so he is kept."),
   ("user 2 Chaitra Shetty sent txns 4 and 10 (failed) and 13 (success)", "(no row)",
    "One successful send is enough to exclude her."),
   ("user 1 Subrat Sahoo sent txn 11 (success)", "(no row)", "He has a successful send.")],
  ["Look for users with no matching successful transaction.",
   "The status condition must be part of the match, not a filter after it.",
   "LEFT JOIN transactions t ON t.sender_id = u.user_id AND t.status = 'success' WHERE t.txn_id IS NULL."],
  "SELECT u.name\nFROM users u\nLEFT JOIN transactions t ON t.sender_id = u.user_id AND t.status = 'success'\n"
  "WHERE t.txn_id IS NULL;",
  "With the status test inside ON, only successful sends can match. A user with none gets NULLs, and WHERE "
  "t.txn_id IS NULL keeps them. Moving the status test to WHERE would make the query return nobody.",
  "Writing WHERE t.status <> 'success', which returns users who have at least one failed send, even if they also "
  "have successful ones.",
  ["M5", "M9", "H4"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("M9", "No viewing in 2025",
  "Using the users and watch_history tables, return the name of every user who watched nothing during the year "
  "2025 (they may have watched in other years). Column: name.",
  "streaming", ["users", "watch_history"],
  [("user 6 Nagesh Shetty has no watch history at all", "Nagesh Shetty", "Nothing in 2025, so he is kept."),
   ("user 4 Barnali Bora watched in 2024 and on 2025-02-07", "(no row)", "She watched in 2025."),
   ("user 5 Praveen Bhat watched on 2024-06-14 and 2025-06-11", "(no row)", "One 2025 row is enough.")],
  ["Keep users who have no matching 2025 row.",
   "Put the year test in the join condition so the other years do not count as matches.",
   "LEFT JOIN watch_history w ON w.user_id = u.user_id AND strftime('%Y', w.watched_on) = '2025' WHERE w.user_id IS NULL."],
  "SELECT u.name\nFROM users u\nLEFT JOIN watch_history w ON w.user_id = u.user_id AND strftime('%Y', w.watched_on) = '2025'\n"
  "WHERE w.user_id IS NULL;",
  "Only 2025 viewing rows can match because the year test is in ON. Users with no such row are left with NULLs "
  "and survive the IS NULL filter.",
  "Putting the year in WHERE (w.watched_on LIKE '2025%' AND w.user_id IS NULL), which can never be true together.",
  ["M8", "H7", "E14"],
  [("h1", ""), ("h3", ""), ("h2", "")],
  mysql="Use YEAR(w.watched_on) = 2025 instead of strftime.")

P("M10", "Four stars and up",
  "Using the ratings, users and titles tables, return every rating of 4 or more stars with the user's name and the "
  "title's name. Columns: user_name, title, stars. Skip ratings whose user or title is unknown.",
  "streaming", ["ratings", "users", "titles"],
  [("user 1 Jignesh Mehta gave title 3 Madurai Midnight Kitchen 5 stars", "Jignesh Mehta | Madurai Midnight Kitchen | 5",
    "5 is at least 4."),
   ("user 2 Navneet Grewal gave title 2 Dhaba No. 9 4 stars", "Navneet Grewal | Dhaba No. 9 | 4",
    "Exactly 4 counts too."),
   ("user 5 Praveen Bhat gave title 1 3 stars", "(no row)", "3 is below 4.")],
  ["ratings holds two ids; each name lives in its own table.",
   "Join users on user_id and titles on title_id.",
   "... JOIN users u ON u.user_id = r.user_id JOIN titles t ON t.title_id = r.title_id WHERE r.stars >= 4."],
  "SELECT u.name AS user_name, t.name AS title, r.stars\nFROM ratings r\nJOIN users u ON u.user_id = r.user_id\n"
  "JOIN titles t ON t.title_id = r.title_id\nWHERE r.stars >= 4;",
  "The ratings row is the centre: one join fetches the user's name and another fetches the title's name. The "
  "WHERE then keeps ratings of 4 and 5 stars.",
  "Using stars > 4, which drops every 4-star rating.",
  ["M3", "H7", "E18"],
  [("h1", "INSERT INTO ratings VALUES (999, 1, 5, '2025-01-01');"),
   ("h3", ""), ("h2", "INSERT INTO ratings VALUES (1, 999, 5, '2025-01-01');")])

P("M11", "Match cards with team names",
  "Using the matches and teams tables, return each match's match_id with the names of team1, team2 and the winner. "
  "Matches with no winner (NULL) must still appear with NULL as winner. Columns: match_id, team1, team2, winner. "
  "Skip matches where team1 or team2 is unknown.",
  "cricket", ["matches", "teams"],
  [("match 1: team1 2 Thar Falcons, team2 4 Hooghly Tigers, winner 4",
    "1 | Thar Falcons | Hooghly Tigers | Hooghly Tigers", "teams is joined three times, once per role."),
   ("match 4: teams 3 and 4, winner NULL", "4 | Kaveri Tuskers | Hooghly Tigers | NULL",
    "A LEFT JOIN for the winner keeps the no-result match."),
   ("match 3: team1 2, team2 3, winner 2", "3 | Thar Falcons | Kaveri Tuskers | Thar Falcons",
    "The winner is one of the two teams.")],
  ["Three different team ids, one teams table.",
   "Join teams three times with three aliases.",
   "Inner joins for team1 and team2, LEFT JOIN teams w ON w.team_id = m.winner."],
  "SELECT m.match_id, t1.name AS team1, t2.name AS team2, w.name AS winner\nFROM matches m\n"
  "JOIN teams t1 ON t1.team_id = m.team1\nJOIN teams t2 ON t2.team_id = m.team2\n"
  "LEFT JOIN teams w ON w.team_id = m.winner;",
  "Each alias of teams answers a different question about the match. The winner join is a LEFT JOIN so a match "
  "with no result keeps its row with NULL as winner.",
  "Using an inner join for the winner, which drops washed-out matches.",
  ["E20", "H8", "E5"],
  [("h1", "INSERT INTO matches VALUES (9001, '2025-01-01', 99, 1, 1, 'Test Ground');"),
   ("h3", ""), ("h2", "INSERT INTO matches VALUES (9002, '2025-01-02', 1, 98, 1, 'Test Ground');")])

P("M12", "Thirty-plus scores with team",
  "Using the batting, players and teams tables, return every batting score of 30 runs or more with the player's "
  "name and the player's team name. Columns: player, team, match_id, runs. Skip rows whose player or team is unknown.",
  "cricket", ["batting", "players", "teams"],
  [("match 1: player 12 Amrendra Jha (team 4 Hooghly Tigers) scored 50", "Amrendra Jha | Hooghly Tigers | 1 | 50",
    "50 is at least 30."),
   ("match 4: player 7 Anirban Chatterjee (Kaveri Tuskers) scored 30", "Anirban Chatterjee | Kaveri Tuskers | 4 | 30",
    "Exactly 30 counts."),
   ("match 4: player 10 Janhavi Kulkarni scored 20", "(no row)", "Below 30.")],
  ["batting -> players -> teams: follow the ids.",
   "Join players on player_id, then teams on the player's team_id.",
   "... JOIN teams t ON t.team_id = p.team_id WHERE b.runs >= 30."],
  "SELECT p.name AS player, t.name AS team, b.match_id, b.runs\nFROM batting b\n"
  "JOIN players p ON p.player_id = b.player_id\nJOIN teams t ON t.team_id = p.team_id\nWHERE b.runs >= 30;",
  "The team is two steps away from batting: batting knows the player, and the player knows the team. Chaining "
  "the two joins and filtering on runs gives the result.",
  "Joining teams on t.team_id = b.match_id; batting rows do not store a team.",
  ["E5", "H8", "M10"],
  [("h1", "INSERT INTO batting VALUES (1, 999, 60, 40);"),
   ("h3", "INSERT INTO players VALUES (998, 'Ravi Kumar', 77, 'batter'); INSERT INTO batting VALUES (2, 998, 31, 20);"),
   ("h2", "")],
  equivalent={"L3 join: JOIN -> LEFT JOIN": "a batting row with an unknown player gets a NULL team_id, and the next "
              "inner join to teams (t.team_id = p.team_id) removes it again."})

P("M13", "Account holders without loans",
  "Using the customers, accounts and loans tables, return the customer_id and name of every customer who has at "
  "least one account but no loan at all. Each customer once. Columns: customer_id, name.",
  "banking", ["customers", "accounts", "loans"],
  [("customer 5 Gurpreet Virk has account SB62426592 and no loans", "5 | Gurpreet Virk",
    "Has an account, no loan."),
   ("customer 1 Pallabi Kalita has 4 accounts and loans 2 and 4", "(no row)", "She has loans."),
   ("customer 4 Praveen Gowda has no account and no loan", "(no row)", "No account, so the inner join drops him.")],
  ["Two conditions: an account must exist, a loan must not.",
   "Inner join accounts, LEFT JOIN loans and keep the NULL side.",
   "A customer with two accounts appears twice, so add DISTINCT."],
  "SELECT DISTINCT c.customer_id, c.name\nFROM customers c\nJOIN accounts a ON a.customer_id = c.customer_id\n"
  "LEFT JOIN loans l ON l.customer_id = c.customer_id\nWHERE l.loan_id IS NULL;",
  "The inner join to accounts keeps customers who have an account (one row per account). The LEFT JOIN to loans "
  "plus IS NULL keeps those with no loan, and DISTINCT removes the repeats caused by several accounts.",
  "Forgetting DISTINCT, so a customer with three accounts and no loan is listed three times.",
  ["E12", "H10", "M14"],
  [("h1", "INSERT INTO customers VALUES (901, 'Asha Rao', 'Pune', '1111', 700, '2024-01-01'); "
          "INSERT INTO accounts VALUES ('SB0000000901', 901, 'savings', 'Aundh', 100.0, '2024-01-02'), "
          "('SB0000000902', 901, 'savings', 'Aundh', 50.0, '2024-01-03');"),
   ("h3", "INSERT INTO accounts VALUES ('SB0000000999', 999, 'savings', 'Aundh', 100.0, '2024-01-02');"),
   ("h2", "")])

P("M14", "Late EMIs with the borrower",
  "Using the emi_payments, loans and customers tables, return every EMI that was paid after its due date, with "
  "the borrower's name. Columns: customer, loan_id, due_date, paid_date. Unpaid EMIs (paid_date NULL) are not late "
  "payments here. Order by loan_id, then due_date.",
  "banking", ["emi_payments", "loans", "customers"],
  [("loan 1 (Prasanta Sahoo): due 2024-01-08, paid 2024-01-20", "Prasanta Sahoo | 1 | 2024-01-08 | 2024-01-20",
    "Paid 12 days late."),
   ("loan 4: due 2024-02-10, paid 2024-02-09", "(no row)", "Paid early."),
   ("loan 2: due 2024-06-14, paid_date NULL", "(no row)", "NULL > date is not true, so unpaid EMIs drop out.")],
  ["The borrower is two joins away: EMI -> loan -> customer.",
   "Compare paid_date with due_date in the WHERE.",
   "WHERE e.paid_date > e.due_date ORDER BY l.loan_id, e.due_date."],
  "SELECT c.name AS customer, l.loan_id, e.due_date, e.paid_date\nFROM emi_payments e\n"
  "JOIN loans l ON l.loan_id = e.loan_id\nJOIN customers c ON c.customer_id = l.customer_id\n"
  "WHERE e.paid_date > e.due_date\nORDER BY l.loan_id, e.due_date;",
  "Each EMI finds its loan and then the loan's customer. The comparison keeps late payments; rows with a NULL "
  "paid_date give NULL for the comparison and are dropped.",
  "Using >=, which also lists EMIs paid exactly on the due date.",
  ["E10", "H10", "M13"],
  [("h1", ""), ("h3", "INSERT INTO loans VALUES (9001, 999, 'personal', 100000.0, 11.0, 12, '2024-01-01', 'active'); "
                       "INSERT INTO emi_payments VALUES (9001, '2024-02-01', '2024-02-09', 9000.0);"),
   ("h2", "")], ordered=True,
  equivalent={"L3 join: JOIN -> LEFT JOIN": "an EMI with an unknown loan gets a NULL customer_id, and the next inner "
              "join to customers removes it again."})

P("M15", "Orders and lines per customer",
  "Using the customers, orders and order_items tables, return for each customer who has at least one order line: "
  "the name, the number of different orders, and the number of order lines. Columns: customer, orders, item_lines.",
  "shop", ["customers", "orders", "order_items"],
  [("customer 1 Prasanta Behera: order 5001 (2 lines), 5003 (1 line), 5008 (1 line)", "Prasanta Behera | 3 | 4",
    "3 different orders, 4 lines in total."),
   ("customer 3 Debolina Mukherjee: order 5005 with 1 line", "Debolina Mukherjee | 1 | 1", "One of each."),
   ("customer 4 Krupa Mehta: orders 5002, 5006, 5007 with 1 line each", "Krupa Mehta | 3 | 3",
    "Without DISTINCT, a two-line order would be counted twice.")],
  ["After joining order_items, an order with 3 lines appears on 3 rows.",
   "Counting order_id directly counts lines, not orders.",
   "COUNT(DISTINCT o.order_id) for orders and COUNT(*) for lines."],
  "SELECT c.name AS customer, COUNT(DISTINCT o.order_id) AS orders, COUNT(*) AS item_lines\nFROM customers c\n"
  "JOIN orders o ON o.customer_id = c.customer_id\nJOIN order_items oi ON oi.order_id = o.order_id\n"
  "GROUP BY c.customer_id, c.name;",
  "Joining to a child table multiplies the parent rows: each order appears once per line. COUNT(*) therefore "
  "counts lines, while COUNT(DISTINCT o.order_id) counts each order once.",
  "Writing COUNT(o.order_id) for orders, which counts lines because the join repeated each order.",
  ["M4", "H4", "H10"],
  [("h1", "INSERT INTO orders VALUES (9901, 1, '2025-01-01', 'UPI', NULL);"),
   ("h3", "INSERT INTO customers VALUES (901, 'Asha Rao', 'Pune', '411001', '2024-01-01'); "
          "INSERT INTO orders VALUES (9902, 901, '2025-01-01', 'UPI', NULL);"),
   ("h2", "")],
  equivalent={"L3 join: JOIN -> LEFT JOIN": "a customer with no orders gets a NULL order_id, and the next inner join "
              "to order_items (oi.order_id = o.order_id) removes that row again."})

P("M16", "Bought together with curd",
  "Using the sales and products tables, return the names of all other products that appear on the same bill as the "
  "product named 'Curd 400g'. Each name once. Column: name.",
  "kirana", ["sales", "products"],
  [("bill 1001: Masala Chips, Toned Milk 500ml, Curd 400g", "Masala Chips\nToned Milk 500ml",
    "Both share a bill with curd."),
   ("bill 1003: Curd 400g and Basmati Rice 5kg", "Basmati Rice 5kg", "Another bill with curd."),
   ("bill 1004 has no curd: Masala Chips, Sona Masoori Rice, Mustard Oil", "(Sona Masoori and Mustard Oil not listed)",
    "Products only count if they share a bill with curd.")],
  ["Find the bills that contain curd, then the other lines on those bills.",
   "Self join sales on bill_no, and make sure a line does not pair with itself.",
   "JOIN sales b ON b.bill_no = a.bill_no AND b.product_id <> a.product_id, then SELECT DISTINCT."],
  "SELECT DISTINCT p.name\nFROM sales a\nJOIN products cp ON cp.product_id = a.product_id\n"
  "JOIN sales b ON b.bill_no = a.bill_no AND b.product_id <> a.product_id\n"
  "JOIN products p ON p.product_id = b.product_id\nWHERE cp.name = 'Curd 400g';",
  "Alias a is a curd line, alias b is any other line on the same bill. Joining products twice gives the name to "
  "test (curd) and the name to return. DISTINCT is needed because the same product shares many bills with curd.",
  "Leaving out b.product_id <> a.product_id, so curd is listed as bought together with itself.",
  ["M17", "M18", "E7"],
  [("h1", ""), ("h3", ""),
   ("h2", "INSERT INTO sales VALUES (1999, (SELECT product_id FROM products WHERE name = 'Curd 400g'), 1, '2025-03-09', 'cash'), "
          "(1999, 999, 1, '2025-03-09', 'cash');")],
  equivalent={"L3 join: JOIN -> LEFT JOIN": "the WHERE tests cp.name = 'Curd 400g', which is NULL for an unmatched "
              "row, so the outer join adds nothing.",
              "L4 join: JOIN -> LEFT JOIN": "a curd line with no other line on its bill gets a NULL b.product_id, and "
              "the next inner join to products removes that row again."})

P("M17", "Fellow travellers",
  "Using the bookings and trains tables, list every pair of bookings on the same train, the same travel_date and "
  "the same class. Show each pair once, with the smaller pnr first. Columns: passenger_1, passenger_2, train, "
  "travel_date.",
  "trains", ["bookings", "trains"],
  [("train 41011 on 2024-10-31 in SL: pnrs 4210000101 Pallabi Gogoi, 4210000204 Rutuja Deshmukh, 4210000362 Kundan Sinha",
    "Pallabi Gogoi | Rutuja Deshmukh | Thar Sunrise Express | 2024-10-31\nPallabi Gogoi | Kundan Sinha | ...\n"
    "Rutuja Deshmukh | Kundan Sinha | ...", "Three people make three pairs."),
   ("train 41027 on 2024-10-31: Gopika Menon in 2A, Krupa Parikh in SL", "(no row)", "Different classes."),
   ("each booking compared with itself", "(no row)", "a.pnr < b.pnr removes self-pairs and mirror pairs.")],
  ["Compare bookings with other bookings: a self join.",
   "Match train_no, travel_date and class; then stop each pair appearing twice.",
   "JOIN bookings b ON ... AND a.pnr < b.pnr, then JOIN trains for the name."],
  "SELECT a.passenger AS passenger_1, b.passenger AS passenger_2, t.name AS train, a.travel_date\nFROM bookings a\n"
  "JOIN bookings b ON b.train_no = a.train_no AND b.travel_date = a.travel_date AND b.class = a.class AND a.pnr < b.pnr\n"
  "JOIN trains t ON t.train_no = a.train_no;",
  "The self join pairs bookings that share train, date and class. The condition a.pnr < b.pnr keeps only one order of "
  "each pair and removes a booking paired with itself.",
  "Using a.pnr <> b.pnr, which lists every pair twice (A-B and B-A).",
  ["M18", "M16", "H3"],
  [("h1", "INSERT INTO bookings VALUES ('4219999998', 40000, 'Asha Rao', 30, 'SL', '2025-01-01', 'CNF'), "
          "('4219999999', 40000, 'Ravi Rao', 32, 'SL', '2025-01-01', 'CNF');"),
   ("h3", ""), ("h2", "")])

P("M18", "Colleagues in the same city",
  "Using the employees table, list every pair of different employees whose city is exactly the same (same text). "
  "Show each pair once, with the smaller emp_id first. Employees with a NULL city are not paired. "
  "Columns: employee_1, employee_2, city.",
  "hr", ["employees"],
  [("102 Jignesh Desai and 108 Sangeetha Murugan both have city Kolkata", "Jignesh Desai | Sangeetha Murugan | Kolkata",
    "Smaller emp_id first."),
   ("106 Jignesh Trivedi and 107 Kalpesh Desai are in Ahmedabad", "Jignesh Trivedi | Kalpesh Desai | Ahmedabad",
    "One row per pair."),
   ("110 Gurleen Gill and 111 Bhaskar Baruah both have city NULL", "(no row)", "NULL = NULL is not true.")],
  ["Pair the employees table with itself.",
   "Match on city, and use an id comparison to keep each pair once.",
   "JOIN employees b ON b.city = a.city AND a.emp_id < b.emp_id."],
  "SELECT a.name AS employee_1, b.name AS employee_2, a.city\nFROM employees a\n"
  "JOIN employees b ON b.city = a.city AND a.emp_id < b.emp_id;",
  "The self join pairs employees with equal city values; a.emp_id < b.emp_id removes self-pairs and mirror pairs. "
  "NULL cities never compare equal, so they are skipped automatically.",
  "Writing a.emp_id <> b.emp_id, which returns each pair twice.",
  ["M17", "M2", "H2"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("M19", "Lesson 2 done, lesson 3 not",
  "Using the learners and lessons_done tables, return the learner_id and name of every learner who has finished "
  "lesson 2 but has not finished lesson 3. Each learner once. Columns: learner_id, name.",
  "elearning", ["learners", "lessons_done"],
  [("learner 4 Reshma Varghese finished lessons 1 and 2", "4 | Reshma Varghese", "Lesson 2 yes, lesson 3 no."),
   ("learner 1 Anirban Ghosh finished lessons 1-4", "(no row)", "He finished lesson 3."),
   ("learner 6 Prasanta Behera finished nothing", "(no row)", "He has not finished lesson 2.")],
  ["Two copies of lessons_done: one that must match, one that must not.",
   "Inner join for lesson 2, LEFT JOIN for lesson 3 with the lesson number inside ON.",
   "JOIN lessons_done a ON ... AND a.lesson_id = 2 LEFT JOIN lessons_done b ON ... AND b.lesson_id = 3 WHERE b.learner_id IS NULL."],
  "SELECT DISTINCT l.learner_id, l.name\nFROM learners l\n"
  "JOIN lessons_done a ON a.learner_id = l.learner_id AND a.lesson_id = 2\n"
  "LEFT JOIN lessons_done b ON b.learner_id = l.learner_id AND b.lesson_id = 3\nWHERE b.learner_id IS NULL;",
  "The inner join keeps learners with a lesson 2 row; the LEFT JOIN looks for a lesson 3 row and IS NULL keeps those "
  "without one. DISTINCT covers learners who have lesson 2 logged more than once.",
  "Putting b.lesson_id = 3 in WHERE, which turns the LEFT JOIN into an inner join and returns nobody.",
  ["E14", "M9", "M8"],
  [("h1", "INSERT INTO learners VALUES (901, 'Asha Rao', 'Kerala', '2024-01-01'); "
          "INSERT INTO lessons_done VALUES (901, 2, '2024-02-01'), (901, 2, '2024-02-02');"),
   ("h3", ""), ("h2", "")])

P("M20", "Offers at tier-1 colleges",
  "Using the offers, students, colleges and companies tables, return every offer made to a student of a tier 1 "
  "college: the student's name, the college's name, the company's name and the ctc_lpa. Columns: student, college, "
  "company, ctc_lpa. Skip offers where the student, college or company is unknown.",
  "placements", ["offers", "students", "colleges", "companies"],
  [("21CE001 Srinivas Chowdary (college 2, tier 1) got 12.0 from company 2 Indrayani Consulting",
    "Srinivas Chowdary | Sahyadri Peaks College of Engineering | Indrayani Consulting | 12.0", "Tier 1, so kept."),
   ("22ME002 Manjunath Kamath is at college 1, tier 2", "(no row)", "Tier 2 is filtered out."),
   ("22CS001 Kalpesh Shah is at college 3, tier 3", "(no row)", "Tier 3 is filtered out.")],
  ["Four tables; the offer row is the centre.",
   "offers -> students (roll_no) -> colleges (college_id), and offers -> companies (company_id).",
   "Chain three joins and filter WHERE c.tier = 1."],
  "SELECT s.name AS student, c.name AS college, co.name AS company, o.ctc_lpa\nFROM offers o\n"
  "JOIN students s ON s.roll_no = o.roll_no\nJOIN colleges c ON c.college_id = s.college_id\n"
  "JOIN companies co ON co.company_id = o.company_id\nWHERE c.tier = 1;",
  "The college is reached through the student, and the company directly from the offer. After the joins, every row "
  "has the tier available for the filter.",
  "Joining colleges on c.college_id = o.company_id; the college comes from the student, not from the company.",
  ["E4", "M4", "M6"],
  [("h1", "INSERT INTO offers VALUES ((SELECT s.roll_no FROM students s JOIN colleges c ON c.college_id = s.college_id WHERE c.tier = 1 LIMIT 1), 999, 10.0, '2025-01-01');"),
   ("h3", ""), ("h2", "")],
  equivalent={"L3 join: JOIN -> LEFT JOIN": "an offer to an unknown student gets a NULL college_id, and the next "
              "inner join to colleges removes it again.",
              "L4 join: JOIN -> LEFT JOIN": "the WHERE tests c.tier = 1, which is NULL for a student with no matching "
              "college, so the outer join adds nothing."})

# ---------------------------------------------------------------- HARD
P("H1", "Manager and skip-level manager",
  "Using the employees table, return every employee who has a manager (a manager_id that matches an employee), with "
  "the manager's name and the manager's own manager's name (NULL when the manager has none). "
  "Columns: employee, manager, skip_manager.",
  "hr", ["employees"],
  [("104 Ketaki Jadhav -> 102 Jignesh Desai -> 101 Soumik Banerjee", "Ketaki Jadhav | Jignesh Desai | Soumik Banerjee",
    "Two hops up the chain."),
   ("102 Jignesh Desai -> 101 Soumik Banerjee, who has no manager", "Jignesh Desai | Soumik Banerjee | NULL",
    "The second hop finds nothing, so a LEFT JOIN gives NULL."),
   ("101 Soumik Banerjee has no manager", "(no row)", "The first hop is an inner join.")],
  ["Climb the reporting chain two steps.",
   "Join employees three times: employee, manager, manager's manager.",
   "JOIN employees m ON m.emp_id = e.manager_id LEFT JOIN employees g ON g.emp_id = m.manager_id."],
  "SELECT e.name AS employee, m.name AS manager, g.name AS skip_manager\nFROM employees e\n"
  "JOIN employees m ON m.emp_id = e.manager_id\nLEFT JOIN employees g ON g.emp_id = m.manager_id;",
  "Each extra copy of employees climbs one level. The first hop is an inner join because the employee must have a "
  "manager; the second is a LEFT JOIN so employees who report directly to the top still appear.",
  "Joining the third copy on g.emp_id = e.manager_id, which just repeats the manager instead of going one level up.",
  ["M1", "E19", "H2"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("H2", "Reports managed from another department",
  "Using the departments and employees tables, return every department's name and how many of its employees have "
  "a manager in a different department (count only managers whose dept_id is known and differs from the "
  "employee's). Departments with none must show 0. Columns: department, cross_dept_reports.",
  "hr", ["departments", "employees"],
  [("110 Gurleen Gill is in Finance (3); her manager 104 is in Engineering (1)", "Finance | 1",
    "Different departments, so she counts for Finance."),
   ("102 Jignesh Desai (Engineering) reports to 101, whose dept_id is NULL", "Engineering | 0",
    "An unknown manager department does not count."),
   ("department 5 Legal has no employees", "Legal | 0", "Kept by the LEFT JOIN with a count of 0.")],
  ["First pair employees with their managers, then attach those pairs to departments.",
   "Do the employee-manager self join inside parentheses, and LEFT JOIN that block to departments.",
   "LEFT JOIN (employees e JOIN employees m ON m.emp_id = e.manager_id AND m.dept_id <> e.dept_id) ON e.dept_id = d.dept_id, then COUNT(e.emp_id)."],
  "SELECT d.name AS department, COUNT(e.emp_id) AS cross_dept_reports\nFROM departments d\n"
  "LEFT JOIN (employees e JOIN employees m ON m.emp_id = e.manager_id AND m.dept_id <> e.dept_id)\n"
  "  ON e.dept_id = d.dept_id\nGROUP BY d.dept_id, d.name;",
  "The parenthesised inner join builds only the employee-manager pairs that cross departments. LEFT JOINing that "
  "block keeps every department, and COUNT(e.emp_id) is 0 where no pair matched. m.dept_id <> e.dept_id is NULL "
  "(not true) when the manager's department is unknown.",
  "Writing departments LEFT JOIN employees e LEFT JOIN employees m ... WHERE m.dept_id <> e.dept_id: the WHERE "
  "removes the departments with no such employee, so the zeros disappear.",
  ["M5", "M18", "H1"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("H3", "Two-way money friends",
  "Using the transactions and users tables, find pairs of users who have both sent money to each other with "
  "status 'success' (A paid B successfully and B paid A successfully). Show each pair once, as the name of the user "
  "with the smaller user_id, then the other. Each pair once. Columns: user_a, user_b.",
  "upi", ["transactions", "users"],
  [("txn 1: 4 -> 5 success; txn 3: 5 -> 4 success", "Anirban Ghosh | Harsha Reddy",
    "Money went both ways, user 4 has the smaller id."),
   ("txns 6 and 9: 3 -> 1 success; no successful 1 -> 3", "(no row)", "Only one direction."),
   ("txn 13: 2 -> 1 success; txn 10: 2 -> 1 failed; no 1 -> 2", "(no row)", "Still one direction only.")],
  ["Match a transaction with another one going the opposite way.",
   "Self join transactions: t2.sender_id = t1.receiver_id AND t2.receiver_id = t1.sender_id, both successful.",
   "Keep t1.sender_id < t1.receiver_id, join users twice for names, and use DISTINCT."],
  "SELECT DISTINCT a.name AS user_a, b.name AS user_b\nFROM transactions t1\n"
  "JOIN transactions t2 ON t2.sender_id = t1.receiver_id AND t2.receiver_id = t1.sender_id\n"
  "JOIN users a ON a.user_id = t1.sender_id\nJOIN users b ON b.user_id = t1.receiver_id\n"
  "WHERE t1.status = 'success' AND t2.status = 'success' AND t1.sender_id < t1.receiver_id;",
  "The self join pairs each transaction with any transaction going back the other way. Requiring "
  "t1.sender_id < t1.receiver_id keeps one direction per pair (and rules out sending to yourself), and DISTINCT "
  "collapses pairs that traded many times.",
  "Forgetting DISTINCT: two users with 3 payments each way would appear 9 times.",
  ["E20", "H4", "M17"],
  [("h1", "INSERT INTO transactions VALUES (9001, 1, 1, 50.0, '2025-01-01 10:00:00', 'success'), "
          "(9005, 0, 1, 50.0, '2025-01-02 10:00:00', 'success'), (9006, 1, 0, 50.0, '2025-01-03 10:00:00', 'success'), "
          "(9007, 1, 777, 50.0, '2025-01-04 10:00:00', 'success'), (9008, 777, 1, 50.0, '2025-01-05 10:00:00', 'success');"),
   ("h3", ""),
   ("h2", "INSERT INTO transactions VALUES (9002, 1, 2, 50.0, '2025-01-01 10:00:00', 'success'), "
          "(9003, 2, 1, 50.0, '2025-01-01 11:00:00', 'success'), (9004, 2, 1, 70.0, '2025-01-02 11:00:00', 'success');")],
  equivalent={"L3 join: JOIN -> LEFT JOIN": "the WHERE requires t2.status = 'success', which is NULL when no reverse "
              "transaction matched, so the outer join adds nothing."})

P("H4", "Sent and received counts",
  "Using the users and transactions tables, return every user's name with the number of successful transactions "
  "they sent and the number of successful transactions they received. Users with none must show 0. "
  "Columns: name, sent, received.",
  "upi", ["users", "transactions"],
  [("user 4 Anirban Ghosh: sent txns 1, 2 (success); received 3, 11, 14 (success) and 4 (failed)",
    "Anirban Ghosh | 2 | 3", "The failed txn 4 is not counted."),
   ("user 6 Royston Rodrigues: no transactions", "Royston Rodrigues | 0 | 0", "Kept by the LEFT JOINs."),
   ("user 5 Harsha Reddy: 4 successful sends, 2 successful receipts", "Harsha Reddy | 4 | 2",
    "Joining both lists gives 4 x 2 = 8 rows; COUNT(DISTINCT ...) undoes the multiplication.")],
  ["You need two different lists of transactions for each user.",
   "Two LEFT JOINs multiply rows: each sent row is paired with each received row.",
   "LEFT JOIN transactions s ON ... AND s.status = 'success' LEFT JOIN transactions r ON ..., then COUNT(DISTINCT s.txn_id), COUNT(DISTINCT r.txn_id)."],
  "SELECT u.name, COUNT(DISTINCT s.txn_id) AS sent, COUNT(DISTINCT r.txn_id) AS received\nFROM users u\n"
  "LEFT JOIN transactions s ON s.sender_id = u.user_id AND s.status = 'success'\n"
  "LEFT JOIN transactions r ON r.receiver_id = u.user_id AND r.status = 'success'\nGROUP BY u.user_id, u.name;",
  "Both LEFT JOINs keep every user and put the status test in ON so unmatched users still appear. Because the two "
  "joins multiply (every sent row meets every received row), counting distinct txn_ids gives the true numbers.",
  "Using COUNT(s.txn_id) and COUNT(r.txn_id): a user with 4 sends and 2 receipts would show 8 and 8.",
  ["M5", "M15", "H10"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("H5", "Returned items and refunds",
  "Using the returns, order_items, orders, customers and products tables, return every return with the customer's "
  "name, the product's name, the return_date and the refund (qty * price of that product's line in that order). "
  "A return matches an order line on both order_id and product_id. Columns: customer, product, return_date, refund. "
  "Skip returns with no matching order line, order, customer or product.",
  "shop", ["returns", "order_items", "orders", "customers", "products"],
  [("return of product 6 from order 5003 (line: 4 x 799) by Prasanta Behera",
    "Prasanta Behera | Kolhapuri Chappal | 2024-05-14 | 3196.0", "Refund = 4 * 799."),
   ("return of product 6 from order 5001; that order also has product 4", "Prasanta Behera | Kolhapuri Chappal | 2024-02-11 | 1198.0",
    "Matching on order_id alone would also pair it with the Silk Dupatta line."),
   ("return of product 5 from order 5010 (1 x 2399) by Prasanta Panda",
    "Prasanta Panda | Running Shoes | 2025-07-01 | 2399.0", "One line, one return.")],
  ["A return points to a line of an order, not just to an order.",
   "Join order_items on two columns: order_id and product_id.",
   "JOIN order_items oi ON oi.order_id = r.order_id AND oi.product_id = r.product_id, then join orders, customers, products."],
  "SELECT c.name AS customer, p.name AS product, r.return_date, oi.qty * oi.price AS refund\nFROM returns r\n"
  "JOIN order_items oi ON oi.order_id = r.order_id AND oi.product_id = r.product_id\n"
  "JOIN orders o ON o.order_id = r.order_id\nJOIN customers c ON c.customer_id = o.customer_id\n"
  "JOIN products p ON p.product_id = r.product_id;",
  "The composite join on (order_id, product_id) finds the exact line that was returned, which gives qty and price. "
  "The other joins add the customer (through the order) and the product name.",
  "Joining order_items on order_id only: a returned item from a multi-line order is paired with every line and "
  "gets several refund rows.",
  ["M4", "H6", "M15"],
  [("h1", "INSERT INTO returns VALUES (5001, 999, '2024-02-12', 'damaged');"),
   ("h3", ""),
   ("h2", "INSERT INTO orders VALUES (9901, 777, '2025-01-01', 'UPI', NULL); INSERT INTO order_items VALUES (9901, 1, 1, 100.0); "
          "INSERT INTO returns VALUES (9901, 1, '2025-01-05', 'damaged'); "
          "INSERT INTO orders VALUES (9902, 1, '2025-01-01', 'UPI', NULL); INSERT INTO order_items VALUES (9902, 999, 2, 50.0); "
          "INSERT INTO returns VALUES (9902, 999, '2025-01-06', 'damaged');")],
  equivalent={"L4 join: JOIN -> LEFT JOIN": "a return whose order is missing gets a NULL customer_id, and the next "
              "inner join to customers removes it again."})

P("H6", "In the cart, never bought",
  "Using the carts, customers, products, orders and order_items tables, return each customer name and product name "
  "where the product is in the customer's cart but the customer has never ordered that product in any order. Each "
  "pair once. Columns: customer, product. Skip cart rows whose customer or product is unknown.",
  "shop", ["carts", "customers", "products", "orders", "order_items"],
  [("customer 2 Prasanta Panda has product 8 Power Bank in the cart; his orders hold products 3, 1, 2, 5",
    "Prasanta Panda | Power Bank 10000mAh", "He never ordered product 8."),
   ("customer 6 Sai Yadavalli has products 2 and 4 in the cart and no orders",
    "Sai Yadavalli | Non-stick Tawa\nSai Yadavalli | Silk Dupatta", "No orders at all, so both count."),
   ("if customer 1 had product 6 in the cart (he ordered it in 5001 and 5003)", "(no row)",
    "A product he already bought is left out.")],
  ["First build the list of (customer, product) pairs that were ever ordered.",
   "orders JOIN order_items gives those pairs; LEFT JOIN the cart rows to it on both columns.",
   "WITH bought AS (...) ... LEFT JOIN bought b ON b.customer_id = ca.customer_id AND b.product_id = ca.product_id WHERE b.customer_id IS NULL."],
  "WITH bought AS (\n  SELECT o.customer_id, oi.product_id\n  FROM orders o\n  JOIN order_items oi ON oi.order_id = o.order_id\n)\n"
  "SELECT DISTINCT c.name AS customer, p.name AS product\nFROM carts ca\nJOIN customers c ON c.customer_id = ca.customer_id\n"
  "JOIN products p ON p.product_id = ca.product_id\n"
  "LEFT JOIN bought b ON b.customer_id = ca.customer_id AND b.product_id = ca.product_id\nWHERE b.customer_id IS NULL;",
  "The CTE turns orders and their lines into (customer, product) pairs. The anti-join (LEFT JOIN on both columns, "
  "then IS NULL) keeps cart rows with no matching pair, and DISTINCT removes repeated cart additions.",
  "Matching the cart only on customer_id, which removes every cart item of any customer who has ever ordered anything.",
  ["E13", "H5", "H7"],
  [("h1", "INSERT INTO carts VALUES (1, (SELECT oi.product_id FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.customer_id = 1 LIMIT 1), '2025-05-01 10:00:00');"),
   ("h3", ""), ("h2", "INSERT INTO carts VALUES (1, 999, '2025-05-01 10:00:00');")],
  equivalent={"L4 join: JOIN -> LEFT JOIN": "inside the CTE a LEFT JOIN only adds (customer, NULL) rows for orders "
              "with no lines; a NULL product_id never equals a cart's product_id, so the anti-join result is the same."})

P("H7", "Watched but never rated",
  "Using the watch_history, users, titles and ratings tables, return each user name and title name where the user "
  "watched the title (any episode or the movie) but has no rating for that title. Each pair once. "
  "Columns: user_name, title. Skip history rows whose user or title is unknown.",
  "streaming", ["watch_history", "users", "titles", "ratings"],
  [("user 4 Barnali Bora watched title 3 Madurai Midnight Kitchen and never rated it",
    "Barnali Bora | Madurai Midnight Kitchen", "Watched, no rating."),
   ("user 4 watched title 1 twice (episodes 1 and 2) and rated it 4 stars", "(no row)",
    "A rating exists for that user and title."),
   ("user 2 Navneet Grewal watched title 3 twice (episodes 5 and 6), no rating", "Navneet Grewal | Madurai Midnight Kitchen",
    "Listed once thanks to DISTINCT.")],
  ["The rating has to match on both the user and the title.",
   "LEFT JOIN ratings on two columns and keep the rows with no match.",
   "LEFT JOIN ratings r ON r.user_id = w.user_id AND r.title_id = w.title_id WHERE r.user_id IS NULL, with SELECT DISTINCT."],
  "SELECT DISTINCT u.name AS user_name, t.name AS title\nFROM watch_history w\nJOIN users u ON u.user_id = w.user_id\n"
  "JOIN titles t ON t.title_id = w.title_id\n"
  "LEFT JOIN ratings r ON r.user_id = w.user_id AND r.title_id = w.title_id\nWHERE r.user_id IS NULL;",
  "Every viewing row gets the names, then looks for the rating by the same user for the same title. Rows with no "
  "rating keep NULLs and pass the IS NULL filter; DISTINCT folds multiple episodes of a series into one row.",
  "Joining ratings on user_id only, which hides a title whenever the user has rated anything else.",
  ["M9", "H6", "M10"],
  [("h1", ""), ("h3", ""), ("h2", "")])

P("H8", "Who did they bat against?",
  "Using the batting, players, matches and teams tables, return each batting row's player name, match_id and the "
  "name of the opposing team (the team in that match that is not the player's team). Only include rows where the "
  "player's team actually played in that match. Columns: player, match_id, opponent.",
  "cricket", ["batting", "players", "matches", "teams"],
  [("match 1 is team 2 vs team 4; player 5 Kundan Choudhary plays for team 2", "Kundan Choudhary | 1 | Hooghly Tigers",
    "His team is team1, so the opponent is team2."),
   ("match 1: player 12 Amrendra Jha plays for team 4", "Amrendra Jha | 1 | Thar Falcons",
    "His team is team2, so the opponent is team1."),
   ("match 5 is team 1 vs team 4; player 2 Rashmi Bhat plays for team 1", "Rashmi Bhat | 5 | Hooghly Tigers",
    "The opponent depends on which side the player is on.")],
  ["The opponent's id is either team1 or team2, depending on the player's team.",
   "A join condition can use an expression, such as a CASE.",
   "JOIN teams opp ON opp.team_id = CASE WHEN p.team_id = m.team1 THEN m.team2 ELSE m.team1 END, with WHERE p.team_id IN (m.team1, m.team2)."],
  "SELECT p.name AS player, b.match_id, opp.name AS opponent\nFROM batting b\nJOIN players p ON p.player_id = b.player_id\n"
  "JOIN matches m ON m.match_id = b.match_id\n"
  "JOIN teams opp ON opp.team_id = CASE WHEN p.team_id = m.team1 THEN m.team2 ELSE m.team1 END\n"
  "WHERE p.team_id IN (m.team1, m.team2);",
  "The batting row reaches the player (for the team) and the match (for both sides). The CASE picks whichever side is "
  "not the player's team, and the teams join turns that id into a name. The WHERE drops rows where the player's team "
  "was not in the match.",
  "Joining teams on opp.team_id <> p.team_id, which returns every other team in the league, not the opponent.",
  ["M11", "M12", "E5"],
  [("h1", "INSERT INTO batting VALUES (1, (SELECT player_id FROM players WHERE team_id NOT IN (SELECT team1 FROM matches WHERE match_id = 1) "
          "AND team_id NOT IN (SELECT team2 FROM matches WHERE match_id = 1) LIMIT 1), 10, 10);"),
   ("h3", ""), ("h2", "")],
  equivalent={"L3 join: JOIN -> LEFT JOIN": "a batting row with an unknown player has p.team_id NULL, so the WHERE "
              "p.team_id IN (m.team1, m.team2) removes it either way.",
              "L4 join: JOIN -> LEFT JOIN": "a batting row with an unknown match has m.team1 and m.team2 NULL, so the "
              "WHERE removes it either way."})

P("H9", "Seen, then admitted",
  "Using the doctors, appointments and admissions tables, return every doctor's name and the number of different "
  "patients who had a 'completed' appointment with that doctor and were admitted to hospital strictly after that "
  "appointment date. Doctors with none must show 0. Columns: doctor, later_admitted.",
  "hospital", ["doctors", "appointments", "admissions"],
  [("Dr. Garima Chauhan: completed visits by patient 2 (2024-12-31) and patient 3 (2025-01-01); both admitted in 2025-05",
    "Dr. Garima Chauhan | 2", "Two different patients admitted later."),
   ("Dr. Tanvi Saxena: patient 6 completed 2024-01-21, admitted 2025-02-20", "Dr. Tanvi Saxena | 1", "One patient."),
   ("Dr. Biswajit Behera: only no-show and cancelled appointments", "Dr. Biswajit Behera | 0",
    "No completed visits, but the doctor still appears.")],
  ["Start from doctors so every doctor appears.",
   "Two LEFT JOINs, with the status and the date comparison inside their ON clauses.",
   "LEFT JOIN appointments a ON ... AND a.status = 'completed' LEFT JOIN admissions ad ON ad.patient_id = a.patient_id AND ad.admit_date > a.appt_date; COUNT(DISTINCT ad.patient_id)."],
  "SELECT d.name AS doctor, COUNT(DISTINCT ad.patient_id) AS later_admitted\nFROM doctors d\n"
  "LEFT JOIN appointments a ON a.doctor_id = d.doctor_id AND a.status = 'completed'\n"
  "LEFT JOIN admissions ad ON ad.patient_id = a.patient_id AND ad.admit_date > a.appt_date\n"
  "GROUP BY d.doctor_id, d.name;",
  "Keeping every filter inside ON clauses means no doctor is lost. A patient can have several visits and several "
  "admissions, so the joins can repeat a patient; COUNT(DISTINCT ad.patient_id) counts each patient once.",
  "Putting a.status = 'completed' in WHERE, which drops doctors without completed visits instead of showing 0.",
  ["M6", "E16", "H10"],
  [("h1", ""), ("h3", ""),
   ("h2", "INSERT INTO appointments VALUES (9001, 1, 1, '2025-03-01', 'completed', 500.0); "
          "INSERT INTO admissions VALUES (9001, 1, 'General', '2025-03-01', '2025-03-02', 1000.0);")])

P("H10", "Loans and missed EMIs per customer",
  "Using the customers, loans and emi_payments tables, return every customer's name, their number of loans, and "
  "the number of EMIs on their loans that are still unpaid (paid_date NULL). Customers with no loans show 0 and 0. "
  "Columns: customer, loans, missed_emis.",
  "banking", ["customers", "loans", "emi_payments"],
  [("customer 1 Pallabi Kalita: loan 2 (two unpaid EMIs) and loan 4 (all paid)", "Pallabi Kalita | 2 | 2",
    "Loan 2 appears twice after the join, so loans must be counted with DISTINCT."),
   ("customer 3 Prasanta Sahoo: loans 1 and 3, all EMIs paid", "Prasanta Sahoo | 2 | 0",
    "Loans are still counted when no EMI matches."),
   ("customer 4 Praveen Gowda: no loans", "Praveen Gowda | 0 | 0", "Kept by the LEFT JOINs.")],
  ["Every customer must appear; only unpaid EMIs should join.",
   "Put e.paid_date IS NULL in the ON clause of the EMI join.",
   "COUNT(DISTINCT l.loan_id) for loans (the EMI join repeats loans) and COUNT(e.loan_id) for missed EMIs."],
  "SELECT c.name AS customer, COUNT(DISTINCT l.loan_id) AS loans, COUNT(e.loan_id) AS missed_emis\nFROM customers c\n"
  "LEFT JOIN loans l ON l.customer_id = c.customer_id\n"
  "LEFT JOIN emi_payments e ON e.loan_id = l.loan_id AND e.paid_date IS NULL\nGROUP BY c.customer_id, c.name;",
  "The LEFT JOINs keep every customer and every loan, while the paid_date test in ON lets only unpaid EMIs match. "
  "A loan with two unpaid EMIs shows up twice, so loans are counted with DISTINCT; COUNT(e.loan_id) counts only "
  "real EMI matches.",
  "Writing WHERE e.paid_date IS NULL: it keeps rows where no EMI matched at all, mixing up 'no unpaid EMI' with 'unpaid EMI'.",
  ["H4", "M13", "M14"],
  [("h1", ""), ("h3", ""), ("h2", "")])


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
    "M14": ("h1", reorder("emi_payments", "loan_id DESC, due_date DESC")),
}

MORE_EQUIVALENT = {
    "E2": {"L4 order: ORDER BY o.order_id -> no ORDER BY": by_rowid("orders", "order_id")},
    "E17": {"L4 order: ORDER BY t.txn_id -> no ORDER BY": by_rowid("transactions", "txn_id")},
    "E20": {"L5 order: ORDER BY t.txn_id -> no ORDER BY": by_rowid("transactions", "txn_id")},
    "M3": {"L6 order: ORDER BY o.order_id -> no ORDER BY": by_rowid("orders", "order_id")},
}
