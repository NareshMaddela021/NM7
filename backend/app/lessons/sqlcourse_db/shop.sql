-- Online shop sample database (SQL course). Made-up people and data.
CREATE TABLE customers (
  customer_id INTEGER PRIMARY KEY,
  name TEXT,
  email TEXT,
  city TEXT,
  state TEXT,
  joined_on TEXT,
  phone TEXT
);
CREATE TABLE products (
  product_id INTEGER PRIMARY KEY,
  name TEXT,
  category TEXT,
  brand TEXT,
  price INTEGER,
  stock INTEGER
);
CREATE TABLE orders (
  order_id INTEGER PRIMARY KEY,
  customer_id INTEGER REFERENCES customers(customer_id),
  ordered_on TEXT,
  status TEXT,
  payment_method TEXT,
  shipping_fee INTEGER
);
CREATE TABLE order_items (
  order_item_id INTEGER PRIMARY KEY,
  order_id INTEGER REFERENCES orders(order_id),
  product_id INTEGER REFERENCES products(product_id),
  quantity INTEGER,
  unit_price INTEGER
);
INSERT INTO customers VALUES
  (1, 'Rohan Mehta', 'rohan.mehta@mail.example', 'Mumbai', 'Maharashtra', '2023-01-14', '9820011001'),
  (2, 'Sneha Kulkarni', 'sneha.kulkarni@mail.example', 'Pune', 'Maharashtra', '2023-03-02', '9822011002'),
  (3, 'Aditya Rao', 'aditya.rao@mail.example', 'Bengaluru', 'Karnataka', '2023-04-18', '9845011003'),
  (4, 'Fatima Shaikh', 'fatima.shaikh@mail.example', 'Hyderabad', 'Telangana', '2023-06-25', NULL),
  (5, 'Gaurav Singh', 'gaurav.singh@mail.example', 'Delhi', 'Delhi', '2023-08-09', '9810011005'),
  (6, 'Lavanya Reddy', 'lavanya.reddy@mail.example', 'Hyderabad', 'Telangana', '2023-10-30', '9848011006'),
  (7, 'Prakash Yadav', 'prakash.yadav@mail.example', 'Lucknow', 'Uttar Pradesh', '2024-01-05', '9839011007'),
  (8, 'Deepika Menon', 'deepika.menon@mail.example', 'Kochi', 'Kerala', '2024-02-20', '9847011008'),
  (9, 'Imran Sheikh', 'imran.sheikh@mail.example', 'Mumbai', 'Maharashtra', '2024-05-11', '9820011009'),
  (10, 'Bhavna Patel', 'bhavna.patel@mail.example', 'Ahmedabad', 'Gujarat', '2024-07-22', '9825011010'),
  (11, 'Kiran Shetty', 'kiran.shetty@mail.example', 'Bengaluru', 'Karnataka', '2024-11-03', '9845011011'),
  (12, 'Ritu Chawla', 'ritu.chawla@mail.example', 'Delhi', 'Delhi', '2025-01-19', '9810011012');
INSERT INTO products VALUES
  (1, 'Wireless Mouse', 'Electronics', 'Orbit', 699, 120),
  (2, 'USB-C Charger', 'Electronics', 'Orbit', 1299, 80),
  (3, 'Bluetooth Speaker', 'Electronics', 'Zenith', 2499, 45),
  (4, 'Cotton Kurta', 'Clothing', 'Kaveri', 899, 60),
  (5, 'Denim Jeans', 'Clothing', 'Kaveri', 1599, 40),
  (6, 'Running Shoes', 'Footwear', 'Stride', 2999, 25),
  (7, 'Steel Water Bottle', 'Home', 'Nilgiri', 449, 150),
  (8, 'Pressure Cooker', 'Home', 'Nilgiri', 2199, 30),
  (9, 'Notebook Pack', 'Stationery', 'Saffron', 250, 200),
  (10, 'Ball Pen Box', 'Stationery', 'Saffron', 120, 0),
  (11, 'Yoga Mat', 'Sports', 'Stride', 799, 35),
  (12, 'Smart Watch', 'Electronics', 'Zenith', 4999, 15);
INSERT INTO orders VALUES
  (1, 1, '2025-01-05', 'Delivered', 'UPI', 0),
  (2, 2, '2025-01-12', 'Delivered', 'Card', 40),
  (3, 1, '2025-01-20', 'Delivered', 'UPI', 0),
  (4, 3, '2025-02-03', 'Delivered', 'Cash on Delivery', 60),
  (5, 4, '2025-02-14', 'Cancelled', 'UPI', 0),
  (6, 5, '2025-02-25', 'Delivered', 'Net Banking', 40),
  (7, 6, '2025-03-08', 'Delivered', 'UPI', 0),
  (8, 2, '2025-03-19', 'Delivered', 'UPI', 0),
  (9, 7, '2025-04-02', 'Delivered', 'Cash on Delivery', 60),
  (10, 8, '2025-04-15', 'Delivered', 'Card', 0),
  (11, 1, '2025-05-01', 'Delivered', 'Card', 0),
  (12, 9, '2025-05-18', 'Cancelled', 'Cash on Delivery', 60),
  (13, 10, '2025-06-07', 'Delivered', 'UPI', 40),
  (14, 3, '2025-06-21', 'Delivered', 'UPI', 0),
  (15, 5, '2025-07-09', 'Shipped', 'Card', 40),
  (16, 6, '2025-07-26', 'Shipped', 'UPI', 0),
  (17, 4, '2025-08-04', 'Delivered', 'Net Banking', 40),
  (18, 8, '2025-08-17', 'Shipped', 'Cash on Delivery', 60);
INSERT INTO order_items VALUES
  (1, 1, 1, 1, 699),
  (2, 1, 9, 2, 250),
  (3, 2, 4, 1, 899),
  (4, 3, 3, 1, 2499),
  (5, 4, 6, 1, 2999),
  (6, 4, 7, 2, 449),
  (7, 5, 5, 1, 1599),
  (8, 6, 2, 1, 1299),
  (9, 6, 1, 1, 699),
  (10, 7, 8, 1, 2199),
  (11, 8, 9, 3, 250),
  (12, 8, 10, 2, 120),
  (13, 9, 4, 2, 899),
  (14, 10, 3, 1, 2499),
  (15, 11, 7, 4, 449),
  (16, 12, 6, 1, 2999),
  (17, 13, 5, 1, 1599),
  (18, 13, 4, 1, 899),
  (19, 14, 2, 1, 1299),
  (20, 15, 1, 2, 699);
INSERT INTO order_items VALUES
  (21, 16, 9, 5, 250),
  (22, 17, 8, 1, 2199),
  (23, 17, 7, 1, 449),
  (24, 18, 3, 1, 2499),
  (25, 18, 10, 3, 120);
