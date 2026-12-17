-- Cricket league sample database (SQL course). Made-up people and data.
CREATE TABLE teams (
  team_id INTEGER PRIMARY KEY,
  name TEXT,
  city TEXT,
  coach TEXT,
  founded INTEGER
);
CREATE TABLE players (
  player_id INTEGER PRIMARY KEY,
  name TEXT,
  team_id INTEGER REFERENCES teams(team_id),
  role TEXT,
  batting_hand TEXT,
  born_on TEXT
);
CREATE TABLE matches (
  match_id INTEGER PRIMARY KEY,
  played_on TEXT,
  venue TEXT,
  stage TEXT,
  team1_id INTEGER REFERENCES teams(team_id),
  team2_id INTEGER REFERENCES teams(team_id),
  winner_id INTEGER REFERENCES teams(team_id)
);
CREATE TABLE scores (
  score_id INTEGER PRIMARY KEY,
  match_id INTEGER REFERENCES matches(match_id),
  player_id INTEGER REFERENCES players(player_id),
  runs INTEGER,
  balls INTEGER,
  fours INTEGER,
  sixes INTEGER,
  wickets INTEGER
);
INSERT INTO teams VALUES
  (1, 'Hyderabad Hawks', 'Hyderabad', 'Srinivas Rao', 2018),
  (2, 'Chennai Chargers', 'Chennai', 'Ganesh Iyer', 2018),
  (3, 'Bengaluru Blasters', 'Bengaluru', 'Prasad Hegde', 2019),
  (4, 'Mumbai Mariners', 'Mumbai', 'Ajit Deshmukh', 2019);
INSERT INTO players VALUES
  (1, 'Aakash Reddy', 1, 'Batter', 'Right', '2000-04-12'),
  (2, 'Sai Kiran', 1, 'All-rounder', 'Left', '1998-09-03'),
  (3, 'Mohammed Faiz', 1, 'Bowler', 'Right', '2001-01-21'),
  (4, 'Karthik Raja', 2, 'Batter', 'Right', '1997-06-30'),
  (5, 'Dinesh Kumar', 2, 'All-rounder', 'Right', '1999-11-15'),
  (6, 'Vignesh Babu', 2, 'Bowler', 'Left', '2002-03-08'),
  (7, 'Rahul Hegde', 3, 'Batter', 'Left', '1996-12-25'),
  (8, 'Naveen Shetty', 3, 'All-rounder', 'Right', '2000-08-19'),
  (9, 'Chetan Gowda', 3, 'Bowler', 'Right', '1998-02-02'),
  (10, 'Siddharth Patil', 4, 'Batter', 'Right', '1999-05-27'),
  (11, 'Omkar Jadhav', 4, 'All-rounder', 'Left', '2001-10-10'),
  (12, 'Yash Pawar', 4, 'Bowler', 'Right', '2003-07-04');
INSERT INTO matches VALUES
  (1, '2025-04-05', 'Hyderabad City Ground', 'League', 1, 2, 1),
  (2, '2025-04-06', 'Bengaluru City Ground', 'League', 3, 4, 4),
  (3, '2025-04-12', 'Chennai City Ground', 'League', 2, 3, 2),
  (4, '2025-04-13', 'Mumbai City Ground', 'League', 4, 1, 1),
  (5, '2025-04-19', 'Hyderabad City Ground', 'League', 1, 3, NULL),
  (6, '2025-04-20', 'Chennai City Ground', 'Final', 2, 4, 2);
INSERT INTO scores VALUES
  (1, 1, 1, 64, 42, 6, 3, 0),
  (2, 1, 2, 35, 24, 3, 1, 2),
  (3, 1, 3, 4, 6, 0, 0, 3),
  (4, 1, 4, 48, 39, 5, 1, 0),
  (5, 1, 5, 22, 18, 2, 0, 1),
  (6, 1, 6, 9, 11, 1, 0, 2),
  (7, 2, 7, 30, 27, 3, 0, 0),
  (8, 2, 8, 41, 30, 4, 2, 1),
  (9, 2, 9, 2, 4, 0, 0, 2),
  (10, 2, 10, 72, 48, 8, 3, 0),
  (11, 2, 11, 18, 12, 1, 1, 2),
  (12, 2, 12, 0, 2, 0, 0, 3),
  (13, 3, 4, 62, 41, 6, 2, 0),
  (14, 3, 5, 40, 29, 3, 2, 2),
  (15, 3, 6, 6, 7, 1, 0, 1),
  (16, 3, 7, 58, 40, 6, 2, 0),
  (17, 3, 8, 35, 25, 2, 2, 1),
  (18, 3, 9, 12, 10, 1, 0, 3),
  (19, 4, 10, 45, 35, 5, 1, 0),
  (20, 4, 11, 27, 20, 2, 1, 1);
INSERT INTO scores VALUES
  (21, 4, 12, 8, 9, 1, 0, 2),
  (22, 4, 1, 48, 36, 5, 1, 0),
  (23, 4, 2, 30, 21, 2, 1, 1),
  (24, 4, 3, 11, 8, 1, 1, 2),
  (25, 6, 4, 52, 38, 6, 1, 0),
  (26, 6, 5, 33, 22, 2, 2, 1),
  (27, 6, 6, 15, 12, 2, 0, 2),
  (28, 6, 10, 40, 33, 4, 1, 0),
  (29, 6, 11, 35, 26, 3, 1, 3),
  (30, 6, 12, 4, 5, 0, 0, 1);
