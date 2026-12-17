-- Food delivery sample database (SQL course). Made-up people and data.
CREATE TABLE restaurants (
  restaurant_id INTEGER PRIMARY KEY,
  name TEXT,
  cuisine TEXT,
  city TEXT,
  area TEXT,
  rating REAL,
  opened_on TEXT
);
CREATE TABLE menu_items (
  item_id INTEGER PRIMARY KEY,
  restaurant_id INTEGER REFERENCES restaurants(restaurant_id),
  name TEXT,
  category TEXT,
  price INTEGER,
  is_veg INTEGER
);
CREATE TABLE riders (
  rider_id INTEGER PRIMARY KEY,
  name TEXT,
  phone TEXT,
  city TEXT,
  vehicle TEXT,
  joined_on TEXT
);
CREATE TABLE deliveries (
  delivery_id INTEGER PRIMARY KEY,
  restaurant_id INTEGER REFERENCES restaurants(restaurant_id),
  item_id INTEGER REFERENCES menu_items(item_id),
  rider_id INTEGER REFERENCES riders(rider_id),
  customer_name TEXT,
  customer_area TEXT,
  quantity INTEGER,
  amount INTEGER,
  status TEXT,
  placed_at TEXT,
  delivered_at TEXT
);
INSERT INTO restaurants VALUES
  (1, 'Nawab Biryani House', 'Biryani', 'Hyderabad', 'Ameerpet', 4.4, '2015-03-10'),
  (2, 'Udupi Tiffins', 'South Indian', 'Hyderabad', 'Kukatpally', 4.2, '2012-07-01'),
  (3, 'Punjab Dhaba', 'North Indian', 'Hyderabad', 'Madhapur', 4.0, '2018-11-20'),
  (4, 'Dragon Wok', 'Chinese', 'Hyderabad', 'Gachibowli', 3.8, '2020-02-14'),
  (5, 'Andhra Ruchulu', 'Andhra', 'Hyderabad', 'Ameerpet', 4.5, '2016-09-05'),
  (6, 'Pizza Corner', 'Italian', 'Bengaluru', 'Koramangala', 3.9, '2019-06-18'),
  (7, 'Green Bowl', 'Healthy', 'Bengaluru', 'Indiranagar', 4.1, '2022-01-10'),
  (8, 'Irani Chai Cafe', 'Cafe', 'Hyderabad', 'Charminar', NULL, '2025-11-15');
INSERT INTO menu_items VALUES
  (1, 1, 'Chicken Biryani', 'Main', 280, 0),
  (2, 1, 'Veg Biryani', 'Main', 220, 1),
  (3, 2, 'Masala Dosa', 'Breakfast', 90, 1),
  (4, 2, 'Idli Vada', 'Breakfast', 70, 1),
  (5, 3, 'Paneer Butter Masala', 'Main', 260, 1),
  (6, 3, 'Butter Naan', 'Bread', 50, 1),
  (7, 4, 'Veg Hakka Noodles', 'Main', 180, 1),
  (8, 4, 'Chilli Chicken', 'Starter', 240, 0),
  (9, 5, 'Andhra Meals', 'Main', 200, 1),
  (10, 5, 'Gongura Mutton', 'Main', 380, 0),
  (11, 6, 'Margherita Pizza', 'Main', 299, 1),
  (12, 6, 'Garlic Bread', 'Starter', 149, 1),
  (13, 7, 'Quinoa Salad', 'Main', 249, 1),
  (14, 7, 'Fruit Bowl', 'Dessert', 129, 1),
  (15, 8, 'Irani Chai', 'Drinks', 30, 1),
  (16, 8, 'Osmania Biscuits', 'Snacks', 60, 1);
INSERT INTO riders VALUES
  (1, 'Srinu Yadav', '9848011223', 'Hyderabad', 'Bike', '2021-02-01'),
  (2, 'Mohammed Irfan', '+91 98480 11224', 'Hyderabad', 'Bike', '2021-06-15'),
  (3, 'Ramu Naik', '98480-11225', 'Hyderabad', 'Scooter', '2022-03-10'),
  (4, 'Venkat Rao', '9848011226', 'Hyderabad', 'Bicycle', '2023-08-21'),
  (5, 'Prakash Gowda', '9845011227', 'Bengaluru', 'Bike', '2022-11-05'),
  (6, 'Manjunath Swamy', ' 9845011228', 'Bengaluru', 'Scooter', '2024-05-12');
INSERT INTO deliveries VALUES
  (1, 2, 3, 3, 'Sowmya Iyer', 'Kukatpally', 2, 180, 'Delivered', '2025-11-01 08:30:00', '2025-11-01 08:58:00'),
  (2, 1, 1, 1, 'Ravi Kumar', 'Ameerpet', 2, 560, 'Delivered', '2025-11-01 12:10:00', '2025-11-01 12:45:00'),
  (3, 5, 9, 2, 'Harsha Vardhan', 'Ameerpet', 1, 200, 'Delivered', '2025-11-02 13:05:00', '2025-11-02 13:40:00'),
  (4, 3, 5, 1, ' ravi kumar', 'Madhapur', 1, 260, 'Delivered', '2025-11-02 20:15:00', '2025-11-02 20:55:00'),
  (5, 4, 8, NULL, 'Neelima Reddy', 'Gachibowli', 1, 240, 'Cancelled', '2025-11-03 12:40:00', NULL),
  (6, 1, 2, 2, 'Sowmya Iyer', 'Ameerpet', 1, 220, 'Delivered', '2025-11-03 13:20:00', '2025-11-03 13:52:00'),
  (7, 7, 13, 5, 'Ananya Bhat', 'Indiranagar', 1, 249, 'Delivered', '2025-11-06 13:30:00', '2025-11-06 13:58:00'),
  (8, 6, 11, 5, 'Rakesh Gowda', 'Koramangala', 2, 598, 'Delivered', '2025-11-06 21:00:00', '2025-11-06 21:35:00'),
  (9, 5, 10, 1, 'RAVI KUMAR ', 'ameerpet ', 1, 380, 'Delivered', '2025-11-07 14:00:00', '2025-11-07 14:38:00'),
  (10, 2, 4, 3, 'Harsha Vardhan', 'Kukatpally', 3, 210, 'Delivered', '2025-11-08 08:05:00', '2025-11-08 08:30:00'),
  (11, 3, 6, 4, 'Neelima Reddy', ' Madhapur', 4, 200, 'Delivered', '2025-11-08 20:40:00', '2025-11-08 21:20:00'),
  (12, 1, 1, 2, 'Mohit  Jain', 'Ameerpet', 1, 280, 'Delivered', '2025-11-09 12:50:00', '2025-11-09 13:30:00'),
  (13, 6, 12, NULL, 'rakesh gowda', 'Koramangala', 2, 298, 'Cancelled', '2025-11-10 22:10:00', NULL),
  (14, 5, 9, 1, 'Harsha Vardhan', 'Ameerpet', 2, 400, 'Delivered', '2025-11-12 13:10:00', '2025-11-12 13:42:00'),
  (15, 4, 7, 4, 'Sowmya Iyer', 'Gachibowli', 1, 180, 'Delivered', '2025-11-12 19:15:00', '2025-11-12 19:50:00'),
  (16, 7, 14, 5, 'Ananya Bhat', 'Indiranagar', 2, 258, 'Delivered', '2025-11-13 16:20:00', '2025-11-13 16:42:00'),
  (17, 2, 3, 3, 'Sowmya Iyer', 'KUKATPALLY', 1, 90, 'Delivered', '2025-11-14 08:45:00', '2025-11-14 09:15:00'),
  (18, 1, 1, 1, 'Ravi Kumar', 'Ameerpet', 1, 280, 'Delivered', '2025-11-14 20:30:00', '2025-11-14 21:15:00'),
  (19, 3, 5, 4, 'Mohit Jain', 'Madhapur', 2, 520, 'Delivered', '2025-11-17 13:40:00', '2025-11-17 14:16:00'),
  (20, 5, 10, 2, 'Harsha Vardhan', 'Ameerpet', 2, 760, 'Delivered', '2025-11-18 14:15:00', '2025-11-18 14:57:00');
INSERT INTO deliveries VALUES
  (21, 6, 11, 5, 'Ananya Bhat', 'Koramangala', 1, 299, 'Delivered', '2025-11-18 20:05:00', '2025-11-18 20:35:00'),
  (22, 1, 2, 1, 'Neelima Reddy', 'Ameerpet', 2, 440, 'Delivered', '2025-11-19 12:25:00', '2025-11-19 12:58:00'),
  (23, 4, 7, 4, 'Ravi Kumar', 'Gachibowli', 2, 360, 'Delivered', '2025-11-19 19:50:00', '2025-11-19 20:28:00'),
  (24, 7, 13, 5, 'Rakesh Gowda', 'Indiranagar', 1, 249, 'Delivered', '2025-11-20 13:00:00', '2025-11-20 13:26:00'),
  (25, 5, 9, 2, 'Sowmya Iyer', 'Ameerpet', 1, 200, 'Delivered', '2025-11-20 13:35:00', '2025-11-20 14:06:00');
