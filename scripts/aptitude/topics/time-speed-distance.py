"""Time, speed and distance (including trains, boats and streams, races and circular tracks): 40 easy, 40 medium, 20 hard.

Each entry is written with the right option first; build with --balance to spread the answer slots.
Q(tag, level, text, options, check, hints, solution, shortcut, distractors for options 1..3, ...).
The tag groups questions of the same kind so "similar" can point at them.
"""

from fractions import Fraction as F
from math import lcm

QUESTIONS = []
_TAGS = []


def Q(tag, level, text, options, check, hints, solution, shortcut, wrong, seconds=None, mistake=1, time_unit=None):
    q = {
        "level": level,
        "text": text,
        "options": list(options),
        "answer": 0,
        "check": check,
        "hints": list(hints),
        "solution": solution,
        "shortcut": shortcut,
        "mistake": {"option": mistake, "text": wrong[mistake - 1]},
        "distractors": {1: wrong[0], 2: wrong[1], 3: wrong[2]},
    }
    if seconds:
        q["seconds"] = seconds
    if time_unit:
        q["time_unit"] = time_unit
    QUESTIONS.append(q)
    _TAGS.append(tag)


# ------------------------------------------------------------------ easy

Q("basic", "easy",
  "A state transport bus covers 240 km in 4 hours. What is its average speed?",
  ["60 km/h", "960 km/h", "240 km/h", "120 km/h"],
  "F(240, 4)",
  ["Speed = distance / time.", "Distance 240 km, time 4 hours.", "240 / 4."],
  "Speed = 240 / 4 = 60 km/h.",
  "Distance over time, nothing more.",
  ["Multiplied distance by time.",
   "Gave the distance as the speed.",
   "Divided by 2 instead of 4."])

Q("units", "easy",
  "Convert a speed of 72 km/h into metres per second.",
  ["20 m/s", "259.2 m/s", "72000 m/s", "1.2 m/s"],
  "72 * F(5, 18)",
  ["1 km = 1000 m and 1 hour = 3600 s.", "So 1 km/h = 1000/3600 = 5/18 m/s.", "72 x 5/18."],
  "72 km/h = 72 x 1000 / 3600 m/s = 72 x 5/18 = 20 m/s.",
  "km/h to m/s: multiply by 5/18.",
  ["Multiplied by 18/5, the factor for m/s to km/h.",
   "Changed km to metres but forgot to change hours to seconds.",
   "Divided by 60 only."])

Q("units", "easy",
  "A cheetah at a wildlife park is clocked at 15 m/s. What is this speed in km/h?",
  ["54 km/h", "4 1/6 km/h", "15000 km/h", "900 km/h"],
  "15 * F(18, 5)",
  ["m/s to km/h: multiply by 18/5.", "15 x 18 = 270.", "270 / 5."],
  "15 m/s = 15 x 3600 / 1000 km/h = 15 x 18/5 = 54 km/h.",
  "m/s to km/h: multiply by 3.6.",
  ["Multiplied by 5/18, the factor for km/h to m/s.",
   "Multiplied by 1000 for the metres but did not convert the seconds.",
   "Multiplied by 60 only."])

Q("trains", "easy",
  "A train 200 m long runs at 72 km/h. How long does it take to pass a signal pole?",
  ["10 seconds", "2 7/9 seconds", "20 seconds", "5 seconds"],
  "F(200, 72 * F(5, 18))",
  ["To pass a pole the train covers its own length.", "72 km/h = 20 m/s.", "200 / 20."],
  "Speed = 72 x 5/18 = 20 m/s.\nTime = 200 / 20 = 10 seconds.",
  "Length / speed in m/s.",
  ["Divided metres by km/h without converting.",
   "Covered twice the length, as if passing a platform as long as the train.",
   "Halved the time."])

Q("trains", "easy",
  "A 150 m long train running at 54 km/h crosses a platform 250 m long. How long does it take to cross completely?",
  ["26 2/3 seconds", "10 seconds", "16 2/3 seconds", "13 1/3 seconds"],
  "F(150 + 250, 54 * F(5, 18))",
  ["To cross a platform the train covers its length plus the platform.", "150 + 250 = 400 m; 54 km/h = 15 m/s.", "400 / 15."],
  "Distance = 150 + 250 = 400 m. Speed = 15 m/s.\nTime = 400 / 15 = 26 2/3 seconds.",
  "(train + platform) / speed in m/s.",
  ["Used only the train's length.",
   "Used only the platform's length.",
   "Halved the correct time."])

Q("avg", "easy",
  "Sanjay drives to his village at 60 km/h and returns along the same road at 40 km/h. What is his average speed for the round trip?",
  ["48 km/h", "50 km/h", "100 km/h", "24 km/h"],
  "F(2 * 60 * 40, 60 + 40)",
  ["Equal distances, so the plain average does not work.", "Average = total distance / total time.", "For equal distances: 2xy / (x + y)."],
  "Take the one-way distance as 120 km: 2 hours out, 3 hours back.\nAverage = 240 / 5 = 48 km/h.",
  "2 x 60 x 40 / (60 + 40) = 4800 / 100 = 48.",
  ["Took the simple average of the two speeds.",
   "Added the two speeds.",
   "Gave half of the right answer."])

Q("boats", "easy",
  "A boat moves at 10 km/h in still water and the river flows at 2 km/h. How long will it take to go 36 km downstream?",
  ["3 hours", "4.5 hours", "3.6 hours", "18 hours"],
  "F(36, 10 + 2)",
  ["Downstream, the river helps the boat.", "Downstream speed = 10 + 2 = 12 km/h.", "36 / 12."],
  "Downstream speed = 10 + 2 = 12 km/h. Time = 36 / 12 = 3 hours.",
  "Downstream = boat + stream.",
  ["Used the upstream speed (8 km/h).",
   "Ignored the river and used 10 km/h.",
   "Divided by the stream speed."])

Q("relative", "easy",
  "Two cars start from the same toll plaza at the same time and drive in opposite directions at 45 km/h and 55 km/h. How far apart are they after 3 hours?",
  ["300 km", "30 km", "100 km", "165 km"],
  "(45 + 55) * 3",
  ["In opposite directions the gap grows by both speeds.", "Gap grows at 45 + 55 = 100 km/h.", "100 x 3."],
  "They separate at 45 + 55 = 100 km/h. After 3 hours: 300 km.",
  "Opposite directions: add the speeds.",
  ["Subtracted the speeds, as if they went the same way.",
   "Gave the gap after one hour.",
   "Counted only the faster car."])

Q("relative", "easy",
  "Two trains leave a junction at the same time on parallel tracks in the same direction at 60 km/h and 40 km/h. After how long will they be 50 km apart?",
  ["2.5 hours", "0.5 hours", "1.25 hours", "5/6 hours"],
  "F(50, 60 - 40)",
  ["Same direction: the gap grows at the difference of speeds.", "60 - 40 = 20 km/h.", "50 / 20."],
  "Gap grows at 60 - 40 = 20 km/h. Time for 50 km = 50 / 20 = 2.5 hours.",
  "Same direction: subtract the speeds.",
  ["Added the speeds, as if they went opposite ways.",
   "Used the slower train's speed alone.",
   "Used the faster train's speed alone."])

Q("basic", "easy",
  "Priya walks to the bus stop at 5 km/h and takes 36 minutes. How far is the bus stop?",
  ["3 km", "180 km", "7.2 km", "30 km"],
  "5 * F(36, 60)",
  ["Change the minutes into hours.", "36 minutes = 0.6 hours.", "Distance = 5 x 0.6."],
  "36 minutes = 36/60 = 0.6 hours. Distance = 5 x 0.6 = 3 km.",
  "Distance = speed x time in hours.",
  ["Multiplied by 36 without changing minutes to hours.",
   "Divided 36 by 5.",
   "Multiplied by 6 instead of 0.6."])

Q("avg", "easy",
  "Ramesh drives 150 km at 50 km/h and then another 90 km at 45 km/h. What is his average speed for the whole drive?",
  ["48 km/h", "47.5 km/h", "50 km/h", "45 km/h"],
  "F(150 + 90, F(150, 50) + F(90, 45))",
  ["Find the time for each part.", "150/50 = 3 hours; 90/45 = 2 hours.", "Total 240 km in 5 hours."],
  "Times: 3 hours and 2 hours. Average = 240 / 5 = 48 km/h.",
  "Always total distance over total time.",
  ["Averaged the two speeds.",
   "Used the first part's speed only.",
   "Used the second part's speed only."])

Q("boats", "easy",
  "A ferry goes downstream at 18 km/h and upstream at 12 km/h. What is the speed of the stream?",
  ["3 km/h", "15 km/h", "6 km/h", "30 km/h"],
  "F(18 - 12, 2)",
  ["Downstream = boat + stream; upstream = boat - stream.", "The difference of the two is twice the stream.", "(18 - 12) / 2."],
  "Stream = (18 - 12) / 2 = 3 km/h. (The ferry's own speed is 15 km/h.)",
  "Stream = half the difference; boat = half the sum.",
  ["Gave the ferry's speed in still water.",
   "Forgot to halve the difference.",
   "Added the two speeds."])

Q("trains", "easy",
  "A train running at 75 km/h passes a porter standing on a platform in 12 seconds. How long is the train?",
  ["250 m", "900 m", "125 m", "500 m"],
  "75 * F(5, 18) * 12",
  ["Passing a standing man, the train covers its own length.", "75 km/h = 125/6 m/s.", "125/6 x 12."],
  "Speed = 75 x 5/18 = 125/6 m/s. Length = 125/6 x 12 = 250 m.",
  "Length = speed in m/s x time.",
  ["Multiplied km/h by seconds without converting.",
   "Halved the length.",
   "Doubled the length."])

Q("basic", "easy",
  "A car travels at 80 km/h on an expressway. How long will it take to cover 280 km?",
  ["3 hours 30 minutes", "3 hours 50 minutes", "4 hours 40 minutes", "3 hours 5 minutes"],
  "F(280, 80)",
  ["Time = distance / speed.", "280 / 80 = 3.5 hours.", "0.5 hours is 30 minutes."],
  "Time = 280 / 80 = 3.5 hours = 3 hours 30 minutes.",
  "Half an hour is 30 minutes, not 50.",
  ["Read 3.5 hours as 3 hours 50 minutes.",
   "Used 60 km/h instead of 80 km/h.",
   "Read 0.5 hours as 5 minutes."])

Q("relative", "easy",
  "Two friends start walking towards each other from points 18 km apart, at 4 km/h and 5 km/h. After how long will they meet?",
  ["2 hours", "18 hours", "4.5 hours", "3.6 hours"],
  "F(18, 4 + 5)",
  ["Walking towards each other, the gap closes at both speeds.", "4 + 5 = 9 km/h.", "18 / 9."],
  "Gap closes at 9 km/h. Time = 18 / 9 = 2 hours.",
  "Towards each other: add the speeds.",
  ["Subtracted the speeds.",
   "Used only the slower friend's speed.",
   "Used only the faster friend's speed."])

Q("boats", "easy",
  "Mohan rows at 8 km/h in still water. The river flows at 2 km/h. How long will he take to row 15 km upstream?",
  ["2.5 hours", "1.5 hours", "1.875 hours", "7.5 hours"],
  "F(15, 8 - 2)",
  ["Upstream, the river slows the boat.", "Upstream speed = 8 - 2 = 6 km/h.", "15 / 6."],
  "Upstream speed = 6 km/h. Time = 15 / 6 = 2.5 hours.",
  "Upstream = boat - stream.",
  ["Used the downstream speed (10 km/h).",
   "Ignored the river and used 8 km/h.",
   "Divided by the stream speed."])

Q("units", "easy",
  "An athlete runs 400 m in 50 seconds. What is her speed in km/h?",
  ["28.8 km/h", "8 km/h", "2 2/9 km/h", "480 km/h"],
  "F(400, 50) * F(18, 5)",
  ["First find metres per second.", "400 / 50 = 8 m/s.", "8 x 18/5."],
  "Speed = 400 / 50 = 8 m/s = 8 x 18/5 = 28.8 km/h.",
  "m/s x 3.6 gives km/h.",
  ["Stopped at m/s and wrote it as km/h.",
   "Multiplied by 5/18 instead of 18/5.",
   "Multiplied 8 by 60."])

Q("trains", "easy",
  "A goods train 360 m long running at 54 km/h takes 40 seconds to cross a river bridge. How long is the bridge?",
  ["240 m", "600 m", "1800 m", "960 m"],
  "54 * F(5, 18) * 40 - 360",
  ["In 40 s the train covers its length plus the bridge.", "54 km/h = 15 m/s; 15 x 40 = 600 m.", "Take off the train's 360 m."],
  "Distance = 15 x 40 = 600 m = train + bridge.\nBridge = 600 - 360 = 240 m.",
  "Bridge = speed x time - train length.",
  ["Forgot to take off the train's length.",
   "Did not change km/h into m/s (54 x 40 - 360).",
   "Added the train's length instead of taking it off."])

Q("basic", "easy",
  "Neha rides her scooter at 36 km/h for 25 minutes. How far does she go?",
  ["15 km", "900 km", "1.44 km", "9 km"],
  "36 * F(25, 60)",
  ["Change 25 minutes into hours.", "25 minutes = 5/12 hour.", "36 x 5/12."],
  "Distance = 36 x 25/60 = 15 km.",
  "36 km/h is 0.6 km a minute: 0.6 x 25 = 15.",
  ["Multiplied by 25 without changing minutes to hours.",
   "Divided 36 by 25.",
   "Read 25 minutes as 0.25 hours."])

Q("boats", "easy",
  "A motorboat with a speed of 12 km/h in still water goes 45 km downstream in 3 hours. What is the speed of the current?",
  ["3 km/h", "15 km/h", "4 km/h", "27 km/h"],
  "F(45, 3) - 12",
  ["Downstream speed = 45 / 3.", "That is 15 km/h = boat + current.", "15 - 12."],
  "Downstream speed = 45 / 3 = 15 km/h. Current = 15 - 12 = 3 km/h.",
  "Current = downstream speed - boat speed.",
  ["Gave the downstream speed.",
   "Divided 12 by 3.",
   "Added 12 and 15."])

Q("ratio", "easy",
  "Anu takes 4 hours and Bala takes 6 hours to cycle the same route. What is the ratio of Anu's speed to Bala's speed?",
  ["3:2", "2:3", "1:1", "9:4"],
  "(3, 2)",
  ["Same distance: speed is inversely proportional to time.", "Times 4 : 6 = 2 : 3.", "Speeds are the other way round."],
  "For the same distance, speed ratio = inverse of time ratio = 6 : 4 = 3 : 2.",
  "Swap the time ratio.",
  ["Gave the ratio of times, not speeds.",
   "Thought the same route means the same speed.",
   "Squared the ratio."])

Q("basic", "easy",
  "A tempo leaves a market at 9:00 am and travels 160 km at 40 km/h without stopping. At what time does it arrive?",
  ["1:00 pm", "4:00 pm", "12:00 pm", "2:00 pm"],
  "13",
  ["Time taken = 160 / 40.", "That is 4 hours.", "4 hours after 9:00 am."],
  "Time = 160 / 40 = 4 hours. 9:00 am + 4 hours = 1:00 pm.",
  "Add the travel time to the start time.",
  ["Wrote the 4 hours as the clock time.",
   "Counted only 3 hours.",
   "Added 5 hours."])

Q("basic", "easy",
  "Kumar cycles to his farm at 12 km/h and takes 5 hours. At what speed must he cycle to reach in 4 hours?",
  ["15 km/h", "9.6 km/h", "13 km/h", "16 km/h"],
  "F(12 * 5, 4)",
  ["The distance stays the same.", "Distance = 12 x 5 = 60 km.", "60 / 4."],
  "Distance = 60 km. Speed for 4 hours = 60 / 4 = 15 km/h.",
  "Speed x time is fixed: 12 x 5 = v x 4.",
  ["Multiplied by 4/5 instead of 5/4.",
   "Added 1 km/h for the hour saved.",
   "Added 4 km/h."])

Q("trains", "easy",
  "Two trains 120 m and 180 m long run on parallel tracks in opposite directions at 40 km/h and 50 km/h. How long do they take to cross each other?",
  ["12 seconds", "108 seconds", "3 1/3 seconds", "4.8 seconds"],
  "F(120 + 180, (40 + 50) * F(5, 18))",
  ["Opposite directions: add the speeds.", "90 km/h = 25 m/s.", "Distance = 120 + 180 = 300 m."],
  "Relative speed = 90 km/h = 25 m/s. Distance = 300 m.\nTime = 300 / 25 = 12 seconds.",
  "Sum of lengths / sum of speeds (in m/s).",
  ["Subtracted the speeds, as if they ran the same way.",
   "Did not change km/h into m/s.",
   "Used only the first train's length."])

Q("units", "easy",
  "A cyclist covers 12 km in 40 minutes. What is the speed in km/h?",
  ["18 km/h", "0.3 km/h", "480 km/h", "30 km/h"],
  "F(12, F(40, 60))",
  ["Change 40 minutes into hours.", "40 minutes = 2/3 hour.", "12 / (2/3)."],
  "Speed = 12 / (2/3) = 18 km/h.",
  "12 km in 40 min is 3 km every 10 min, so 18 km an hour.",
  ["Divided 12 by 40 without changing to hours.",
   "Multiplied 12 by 40.",
   "Read 40 minutes as 0.4 hours."])

Q("basic", "easy",
  "A school van runs at 50 km/h for 1 hour 12 minutes. What distance does it cover?",
  ["60 km", "56 km", "50 km", "36 km"],
  "50 * (1 + F(12, 60))",
  ["1 hour 12 minutes is 1.2 hours.", "12 minutes = 12/60 = 0.2 hours.", "50 x 1.2."],
  "Time = 1.2 hours. Distance = 50 x 1.2 = 60 km.",
  "12 minutes is a fifth of an hour.",
  ["Read 1 hour 12 minutes as 1.12 hours.",
   "Counted only the 1 hour.",
   "Read 1 hour 12 minutes as 0.72 hours."])

Q("boats", "easy",
  "A man rows 20 km downstream in 2 hours and 12 km upstream in 2 hours. What is his rowing speed in still water?",
  ["8 km/h", "2 km/h", "16 km/h", "10 km/h"],
  "F(F(20, 2) + F(12, 2), 2)",
  ["Downstream speed 10, upstream 6 km/h.", "Still-water speed is half their sum.", "(10 + 6) / 2."],
  "Downstream = 10 km/h, upstream = 6 km/h.\nStill water = (10 + 6) / 2 = 8 km/h.",
  "Boat = half the sum, stream = half the difference.",
  ["Gave the stream's speed.",
   "Forgot to halve the sum.",
   "Gave the downstream speed."])

Q("trains", "easy",
  "A metro train moving at 60 km/h passes an electric pole in 9 seconds. What is the length of the metro train?",
  ["150 m", "540 m", "300 m", "6 2/3 m"],
  "60 * F(5, 18) * 9",
  ["The train covers its own length.", "60 km/h = 50/3 m/s.", "50/3 x 9."],
  "Speed = 50/3 m/s. Length = 50/3 x 9 = 150 m.",
  "60 km/h is 1 km a minute, so 1000/60 m a second.",
  ["Multiplied 60 by 9 without converting.",
   "Doubled the length.",
   "Divided 60 by 9."])

Q("ratio", "easy",
  "The speeds of a scooter and a car are in the ratio 2 : 3. The car covers a distance in 4 hours. How long will the scooter take for the same distance?",
  ["6 hours", "2 2/3 hours", "4 hours", "5 hours"],
  "4 * F(3, 2)",
  ["Same distance: time is inversely proportional to speed.", "Time ratio scooter : car = 3 : 2.", "4 x 3/2."],
  "Time ratio = 3 : 2. Scooter's time = 4 x 3/2 = 6 hours.",
  "Slower vehicle, longer time: multiply by 3/2.",
  ["Multiplied by 2/3, giving the scooter less time.",
   "Kept the car's time.",
   "Added one hour for the one-part gap in the ratio."])

Q("boats", "easy",
  "A boat goes 24 km upstream in 4 hours. The stream flows at 2 km/h. What is the speed of the boat in still water?",
  ["8 km/h", "4 km/h", "6 km/h", "10 km/h"],
  "F(24, 4) + 2",
  ["Upstream speed = 24 / 4 = 6 km/h.", "Upstream = boat - stream.", "Boat = 6 + 2."],
  "Upstream speed = 6 km/h = boat - 2. Boat = 8 km/h.",
  "Add the stream back to the upstream speed.",
  ["Took the stream off instead of adding it.",
   "Gave the upstream speed.",
   "Added the stream twice."])

Q("avg", "easy",
  "Without stops a bus runs at 60 km/h; including stops its average is 45 km/h. For how many minutes does it stop each hour?",
  ["15 minutes", "25 minutes", "20 minutes", "45 minutes"],
  "F(60 - 45, 60) * 60",
  ["In one hour it covers 45 km instead of 60 km.", "The missing 15 km would take 15 minutes at 60 km/h.", "15/60 of an hour."],
  "Distance lost per hour = 15 km. At 60 km/h that is 15 minutes. So it stops 15 minutes an hour.",
  "Stop time per hour = (difference / speed without stops) x 60.",
  ["Took the 25% drop as 25 minutes.",
   "Divided by 45 instead of 60.",
   "Gave the speed with stops as minutes."])

Q("avg", "easy",
  "A truck runs for 2 hours at 30 km/h and then 3 hours at 50 km/h. What is its average speed?",
  ["42 km/h", "40 km/h", "80 km/h", "210 km/h"],
  "F(2 * 30 + 3 * 50, 5)",
  ["Find the total distance.", "60 + 150 = 210 km.", "210 km in 5 hours."],
  "Distance = 60 + 150 = 210 km in 5 hours. Average = 42 km/h.",
  "Weight each speed by its time.",
  ["Took the simple average of 30 and 50.",
   "Added the two speeds.",
   "Gave the total distance."])

Q("units", "easy",
  "A runner covers 1.5 km in 6 minutes. What is the speed in metres per second?",
  ["4 1/6 m/s", "250 m/s", "15 m/s", "0.25 m/s"],
  "F(1500, 360)",
  ["Use metres and seconds.", "1500 m in 360 s.", "1500 / 360."],
  "1.5 km = 1500 m; 6 minutes = 360 s. Speed = 1500/360 = 4 1/6 m/s.",
  "Change both units before dividing.",
  ["Divided metres by minutes.",
   "Found the speed in km/h (15) and called it m/s.",
   "Gave km per minute."])

Q("relative", "easy",
  "A thief running at 8 km/h is 250 m ahead of a constable who chases him at 10 km/h. How long will the constable take to catch him?",
  ["7.5 minutes", "50 seconds", "125 minutes", "15 minutes"],
  "F(F(250, 1000), 10 - 8) * 60",
  ["Same direction: the gap closes at 10 - 8 km/h.", "2 km/h; the gap is 0.25 km.", "0.25 / 2 hours in minutes."],
  "Gap closes at 2 km/h. Time = 0.25 / 2 = 1/8 hour = 7.5 minutes.",
  "Gap / difference of speeds.",
  ["Added the speeds, as if they ran towards each other.",
   "Divided 250 by 2 without matching the units.",
   "Took the speed gap as 1 km/h."])

Q("basic", "easy",
  "Deepa's school is 3 km from home and she cycles at 12 km/h. If school starts at 8:00 am, at what time must she leave home at the latest?",
  ["7:45 am", "7:57 am", "7:48 am", "7:36 am"],
  "7 + F(3, 4)",
  ["Time needed = 3 / 12 hour.", "That is 1/4 hour.", "15 minutes before 8:00 am."],
  "Time = 3/12 = 1/4 hour = 15 minutes. Leave by 7:45 am.",
  "12 km/h is 1 km every 5 minutes.",
  ["Took 3 minutes for 3 km.",
   "Took the speed number as minutes.",
   "Allowed twice the speed number in minutes."])

Q("boats", "easy",
  "A boat sails at 15 km/h in still water and the stream flows at 3 km/h. How long does it take to go 36 km downstream and come back?",
  ["5 hours", "4.8 hours", "6 hours", "4 hours"],
  "F(36, 18) + F(36, 12)",
  ["Downstream 18 km/h, upstream 12 km/h.", "36/18 = 2 hours down.", "36/12 = 3 hours back."],
  "Down: 36/18 = 2 hours. Up: 36/12 = 3 hours. Total 5 hours.",
  "Time each way separately, then add.",
  ["Ignored the stream: 72 / 15.",
   "Used the upstream speed both ways.",
   "Used the downstream speed both ways."])

Q("basic", "easy",
  "An intercity train covers 330 km in 5 hours 30 minutes. What is its average speed?",
  ["60 km/h", "66 km/h", "55 km/h", "62.26 km/h"],
  "F(330, F(11, 2))",
  ["5 hours 30 minutes = 5.5 hours.", "330 / 5.5.", "3300 / 55."],
  "Time = 5.5 hours. Speed = 330 / 5.5 = 60 km/h.",
  "30 minutes is half an hour.",
  ["Ignored the 30 minutes.",
   "Rounded the time up to 6 hours.",
   "Read 5 hours 30 minutes as 5.3 hours."])

Q("circular", "easy",
  "Two runners start together from the same point on a 400 m circular track and run in opposite directions at 3 m/s and 5 m/s. When do they meet for the first time?",
  ["50 seconds", "200 seconds", "80 seconds", "133 1/3 seconds"],
  "F(400, 3 + 5)",
  ["Opposite directions: they close the track length together.", "Relative speed = 3 + 5 = 8 m/s.", "400 / 8."],
  "Together they cover 400 m at 8 m/s: 50 seconds.",
  "Opposite directions on a track: length / sum of speeds.",
  ["Used the difference of speeds (same direction).",
   "Used only the faster runner.",
   "Used only the slower runner."])

Q("avg", "easy",
  "Ravi drives up a ghat road at 20 km/h and comes down the same road at 30 km/h. The round trip takes 5 hours. How long is the road one way?",
  ["60 km", "125 km", "62.5 km", "150 km"],
  "5 / (F(1, 20) + F(1, 30))",
  ["Let the road be d km: d/20 + d/30 = 5.", "d/20 + d/30 = 5d/60 = d/12.", "d/12 = 5."],
  "d/20 + d/30 = d/12 = 5, so d = 60 km.",
  "Average speed for the round trip is 24 km/h; 24 x 5 = 120 km both ways.",
  ["Used the simple average speed 25 km/h for 5 hours.",
   "Halved 125.",
   "Used the downhill speed for all 5 hours."])

Q("basic", "easy",
  "A suburban train runs at 90 km/h between two stations 15 km apart. How many minutes does the run take, without stops?",
  ["10 minutes", "6 minutes", "1350 minutes", "15 minutes"],
  "F(15, 90) * 60",
  ["Time = distance / speed, in hours first.", "15 / 90 = 1/6 hour.", "1/6 of 60 minutes."],
  "Time = 15 / 90 = 1/6 hour = 10 minutes.",
  "90 km/h is 1.5 km a minute; 15 / 1.5 = 10.",
  ["Divided the speed by the distance.",
   "Multiplied the distance by the speed.",
   "Assumed the train covers 1 km a minute."])

# ------------------------------------------------------------------ medium

Q("late", "medium",
  "Walking at 5 km/h, a student reaches college 10 minutes late. Walking at 6 km/h, he reaches 5 minutes early. How far is the college?",
  ["7.5 km", "2.5 km", "15 km", "5 km"],
  "F(15, 60) / (F(1, 5) - F(1, 6))",
  ["The two times differ by 10 + 5 = 15 minutes.", "d/5 - d/6 = 15/60.", "d/30 = 1/4."],
  "Time difference = 15 minutes = 1/4 hour.\nd/5 - d/6 = d/30 = 1/4, so d = 7.5 km.",
  "Distance = product of speeds x time gap / difference of speeds = 30 x 1/4 = 7.5.",
  ["Used 5 minutes as the time gap.",
   "Used 30 minutes as the time gap.",
   "Used 10 minutes as the time gap."])

Q("late", "medium",
  "Running at 3/4 of its usual speed, a passenger train arrives 20 minutes late. What is its usual journey time?",
  ["1 hour", "80 minutes", "15 minutes", "26 2/3 minutes"],
  "1",
  ["At 3/4 speed, the time becomes 4/3 of usual.", "The extra time is 1/3 of the usual time.", "1/3 of usual = 20 minutes."],
  "New time = 4/3 of usual, so the delay = 1/3 of usual = 20 minutes.\nUsual time = 60 minutes = 1 hour.",
  "Speed falls to 3/4, time rises by 1/3: usual = 3 x 20 minutes.",
  ["Gave the slower journey's time.",
   "Multiplied 20 by 3/4.",
   "Multiplied 20 by 4/3."])

Q("trains", "medium",
  "A train passes a lamp post in 15 seconds and a 100 m long platform in 25 seconds. How long is the train?",
  ["150 m", "250 m", "100 m", "60 m"],
  "15 * F(100, 25 - 15)",
  ["The extra 10 seconds are for the platform's 100 m.", "Speed = 100 / 10 = 10 m/s.", "Length = 10 x 15."],
  "The platform's 100 m took 25 - 15 = 10 s, so speed = 10 m/s.\nLength = 10 x 15 = 150 m.",
  "Speed from the difference, then length = speed x pole time.",
  ["Gave train + platform.",
   "Gave the platform's length.",
   "Used speed = 100 / 25 = 4 m/s."])

Q("trains", "medium",
  "Two trains 150 m and 250 m long run in opposite directions and cross each other in 10 seconds. The faster one is 1.5 times as fast as the other. What is the faster train's speed?",
  ["86.4 km/h", "57.6 km/h", "144 km/h", "24 km/h"],
  "F(400, 10) * F(3, 5) * F(18, 5)",
  ["Relative speed = 400 m / 10 s = 40 m/s.", "Split 40 m/s in the ratio 3 : 2.", "Faster = 24 m/s; change to km/h."],
  "Relative speed = 40 m/s. Speeds 3 : 2, so faster = 24 m/s.\n24 x 18/5 = 86.4 km/h.",
  "Share the relative speed in the speed ratio, then multiply by 3.6.",
  ["Gave the slower train's speed.",
   "Gave the relative speed.",
   "Left the speed in m/s and wrote km/h."])

Q("trains", "medium",
  "A 200 m long train running at 68 km/h overtakes a man walking at 8 km/h in the same direction. How long does it take to pass him?",
  ["12 seconds", "9 9/19 seconds", "10 10/17 seconds", "3 1/3 seconds"],
  "F(200, (68 - 8) * F(5, 18))",
  ["Same direction: relative speed = 68 - 8.", "60 km/h = 50/3 m/s.", "200 / (50/3)."],
  "Relative speed = 60 km/h = 50/3 m/s. Time = 200 x 3/50 = 12 seconds.",
  "Subtract speeds, convert, divide the train's length.",
  ["Added the speeds.",
   "Ignored the man's speed.",
   "Did not convert km/h into m/s."])

Q("boats", "medium",
  "A boat takes twice as long to go upstream as to cover the same distance downstream. Its speed in still water is 9 km/h. What is the speed of the stream?",
  ["3 km/h", "4.5 km/h", "6 km/h", "12 km/h"],
  "3",
  ["Time up = 2 x time down, so speed down = 2 x speed up.", "9 + s = 2(9 - s).", "3s = 9."],
  "9 + s = 2(9 - s) gives 3s = 9, so s = 3 km/h.",
  "Down : up = 2 : 1, so boat : stream = (2 + 1) : (2 - 1) = 3 : 1; stream = 9/3.",
  ["Took half the boat's speed.",
   "Gave the upstream speed.",
   "Gave the downstream speed."])

Q("boats", "medium",
  "A boat moves at 10 km/h in still water and the stream flows at 2 km/h. It goes to a village and returns in 5 hours. How far is the village?",
  ["24 km", "25 km", "50 km", "20 km"],
  "5 / (F(1, 12) + F(1, 8))",
  ["d/12 + d/8 = 5.", "LCM 24: 2d/24 + 3d/24.", "5d/24 = 5."],
  "Downstream 12, upstream 8 km/h. d/12 + d/8 = 5d/24 = 5, so d = 24 km.",
  "Round-trip average speed = 2 x 12 x 8 / 20 = 9.6; 9.6 x 5 / 2 = 24.",
  ["Ignored the stream: 10 x 5 / 2.",
   "Ignored the stream and forgot to halve.",
   "Used the upstream speed for half the time."])

Q("avg", "medium",
  "A delivery rider covers three equal stretches of a route at 10 km/h, 20 km/h and 60 km/h. What is the average speed over the whole route?",
  ["18 km/h", "30 km/h", "6 km/h", "20 km/h"],
  "3 / (F(1, 10) + F(1, 20) + F(1, 60))",
  ["Equal distances: use total distance over total time.", "Take each stretch as 60 km: 6 + 3 + 1 = 10 hours.", "180 km in 10 hours."],
  "Each stretch 60 km: times 6, 3, 1 hours.\nAverage = 180 / 10 = 18 km/h.",
  "Equal distances: 3 / (1/10 + 1/20 + 1/60).",
  ["Took the simple average.",
   "Forgot to multiply by 3 (the number of stretches).",
   "Took the middle speed."])

Q("relative", "medium",
  "Car A leaves Pune at 8:00 am at 50 km/h. Car B leaves Pune at 9:00 am on the same road at 75 km/h. At what time does B catch up with A?",
  ["11:00 am", "10:00 am", "9:24 am", "12:00 pm"],
  "11",
  ["By 9:00 am A is 50 km ahead.", "B gains 75 - 50 = 25 km/h.", "50 / 25 = 2 hours after 9:00 am."],
  "At 9:00 am the gap is 50 km. It closes at 25 km/h, taking 2 hours. B catches A at 11:00 am.",
  "Lead / difference of speeds, counted from when the chaser starts.",
  ["Counted the 2 hours from 8:00 am.",
   "Added the speeds.",
   "Took B's speed, 75 km, as the lead."])

Q("relative", "medium",
  "Hyderabad and Vijayawada are 270 km apart. A train leaves Hyderabad at 7:00 am at 60 km/h and another leaves Vijayawada at 8:00 am at 90 km/h towards Hyderabad. When do they meet?",
  ["9:24 am", "8:48 am", "9:48 am", "3:00 pm"],
  "8 + F(270 - 60, 150)",
  ["By 8:00 am the first train has covered 60 km.", "210 km left, closing at 60 + 90 = 150 km/h.", "210 / 150 = 1.4 hours."],
  "At 8:00 am, 210 km separate them. Closing speed 150 km/h: 1.4 hours = 1 hour 24 minutes. They meet at 9:24 am.",
  "Give the early train its head start, then use the sum of speeds.",
  ["Started both trains at 7:00 am.",
   "Started both trains at 8:00 am.",
   "Used the difference of speeds."])

Q("late", "medium",
  "If a car's speed were 10 km/h more, it would take 1 hour less for a 300 km journey. What is its actual speed?",
  ["50 km/h", "60 km/h", "40 km/h", "30 km/h"],
  "50",
  ["300/v - 300/(v + 10) = 1.", "v(v + 10) = 3000.", "Try v = 50: 50 x 60 = 3000."],
  "300/v - 300/(v + 10) = 1 gives v(v + 10) = 3000, so v = 50 km/h.\nCheck: 6 hours at 50, 5 hours at 60.",
  "Look for two speeds 10 apart that multiply to 3000.",
  ["Gave the increased speed.",
   "Took the speed as 10 less instead of 10 more.",
   "Divided 300 by 10."])

Q("races", "medium",
  "In a 100 m sprint, Akash finishes in 12.5 seconds and Bharat in 15 seconds. By how many metres does Akash beat Bharat?",
  ["16 2/3 m", "2.5 m", "20 m", "83 1/3 m"],
  "100 - F(100, 15) * F(25, 2)",
  ["When Akash finishes, Bharat has run for 12.5 seconds.", "Bharat's speed = 100/15 m/s.", "Bharat covers 100/15 x 12.5 = 83 1/3 m."],
  "Bharat runs 100/15 m/s. In 12.5 s he covers 83 1/3 m.\nAkash wins by 100 - 83 1/3 = 16 2/3 m.",
  "Lead = time gap x loser's speed = 2.5 x 100/15.",
  ["Gave the time gap in seconds as metres.",
   "Used the winner's speed for the 2.5 seconds.",
   "Gave Bharat's distance, not the gap."])

Q("races", "medium",
  "In a 1 km race, Ankita beats Bina by 40 m or 8 seconds. How long does Ankita take to run the race?",
  ["192 seconds", "200 seconds", "25 seconds", "208 seconds"],
  "F(1000, F(40, 8)) - 8",
  ["Bina runs 40 m in 8 seconds.", "Bina's speed = 5 m/s; she takes 200 s for 1 km.", "Ankita is 8 s faster."],
  "Bina: 40 m in 8 s = 5 m/s, so 1000 m takes 200 s.\nAnkita takes 200 - 8 = 192 seconds.",
  "Loser's time from the beat, then subtract the time gap.",
  ["Gave Bina's time.",
   "Divided 1000 by 40.",
   "Added the 8 seconds instead of subtracting."])

Q("trains", "medium",
  "A 180 m long train runs at 45 km/h. How long does it take to pass a cyclist riding at 9 km/h in the opposite direction?",
  ["12 seconds", "18 seconds", "14.4 seconds", "3 1/3 seconds"],
  "F(180, (45 + 9) * F(5, 18))",
  ["Opposite directions: add the speeds.", "54 km/h = 15 m/s.", "180 / 15."],
  "Relative speed = 54 km/h = 15 m/s. Time = 180 / 15 = 12 seconds.",
  "Add, convert, divide.",
  ["Subtracted the speeds, as if the cyclist rode the same way.",
   "Ignored the cyclist's speed.",
   "Did not convert km/h into m/s."])

Q("ratio", "medium",
  "Two trains start at the same time from Mumbai and Pune towards each other. After they meet, they take 9 hours and 16 hours to reach Pune and Mumbai respectively. What is the ratio of their speeds?",
  ["4:3", "3:4", "16:9", "9:16"],
  "(4, 3)",
  ["After meeting, the speed ratio is the square root of the inverse time ratio.", "Speeds = square root of 16 : 9.", "4 : 3."],
  "Speed of first : second = square root of (16 / 9) = 4 : 3.",
  "S1 : S2 = square root of (T2 : T1).",
  ["Took the square roots the wrong way round.",
   "Forgot the square root.",
   "Forgot the square root and turned it round."])

Q("boats", "medium",
  "A man rows 40 km downstream and 24 km upstream, taking 4 hours each time. How long will he take to row 32 km in still water?",
  ["4 hours", "3.2 hours", "5 1/3 hours", "16 hours"],
  "F(32, F(F(40, 4) + F(24, 4), 2))",
  ["Downstream 10 km/h, upstream 6 km/h.", "Still water speed = (10 + 6) / 2 = 8.", "32 / 8."],
  "Down = 10, up = 6, so still water = 8 km/h. 32 / 8 = 4 hours.",
  "Half the sum gives the rowing speed.",
  ["Used the downstream speed.",
   "Used the upstream speed.",
   "Used the stream's speed (2 km/h)."])

Q("avg", "medium",
  "A taxi covers 300 km in 6 hours, partly at 40 km/h and the rest at 60 km/h. How many kilometres did it cover at 40 km/h?",
  ["120 km", "180 km", "150 km", "240 km"],
  "120",
  ["Let x km be at 40 km/h.", "x/40 + (300 - x)/60 = 6.", "3x + 600 - 2x = 720."],
  "x/40 + (300 - x)/60 = 6. Multiply by 120: 3x + 2(300 - x) = 720, so x = 120 km.",
  "If all 6 hours were at 60 km/h it would be 360 km; each hour at 40 loses 20 km, and 60 km is lost, so 3 hours at 40 = 120 km.",
  ["Gave the distance at 60 km/h.",
   "Split the distance equally.",
   "Assumed all 6 hours at 40 km/h."])

Q("trains", "medium",
  "A train passes a man walking at 3 km/h in 10 seconds and another man walking at 6 km/h in 11 seconds, both walking in the same direction as the train. What is the speed of the train?",
  ["36 km/h", "33 km/h", "30 km/h", "39 km/h"],
  "36",
  ["The train's length is the same both times.", "(v - 3) x 10 = (v - 6) x 11.", "10v - 30 = 11v - 66."],
  "(v - 3) x 10 = (v - 6) x 11 gives v = 36 km/h.",
  "Equate length = relative speed x time for both men.",
  ["Gave the speed relative to the first man.",
   "Gave the speed relative to the second man.",
   "Added 3 instead of solving."])

Q("circular", "medium",
  "On a 600 m circular track, two cyclists start together from the same point in the same direction at 5 m/s and 8 m/s. When will they first be together again?",
  ["200 seconds", "46 2/13 seconds", "75 seconds", "120 seconds"],
  "F(600, 8 - 5)",
  ["Same direction: the faster gains one full lap.", "Relative speed = 3 m/s.", "600 / 3."],
  "The faster cyclist must gain 600 m at 3 m/s: 200 seconds.",
  "Same direction on a track: length / difference of speeds.",
  ["Added the speeds (opposite directions).",
   "Used only the faster cyclist.",
   "Used only the slower cyclist."])

Q("ratio", "medium",
  "The speeds of Anu and Bala are in the ratio 3 : 4. Anu takes 30 minutes more than Bala to cover the same distance. How long does Bala take?",
  ["1 hour 30 minutes", "2 hours", "22 1/2 minutes", "40 minutes"],
  "F(3, 2)",
  ["Time ratio Anu : Bala = 4 : 3.", "The difference, 1 part, is 30 minutes.", "Bala = 3 parts."],
  "Time ratio = 4 : 3; 1 part = 30 minutes. Bala = 3 x 30 = 90 minutes = 1 hour 30 minutes.",
  "Difference of ratio terms = time gap.",
  ["Gave Anu's time.",
   "Multiplied 30 by 3/4.",
   "Multiplied 30 by 4/3."])

Q("trains", "medium",
  "A 240 m long train passes a 360 m long platform in 30 seconds. How long will it take to pass a man standing on the platform?",
  ["12 seconds", "18 seconds", "30 seconds", "20 seconds"],
  "F(240, F(240 + 360, 30))",
  ["Speed = (240 + 360) / 30.", "That is 20 m/s.", "Passing a man: 240 / 20."],
  "Speed = 600 / 30 = 20 m/s. Time to pass a man = 240 / 20 = 12 seconds.",
  "Find speed from the platform, then use the length alone.",
  ["Used the platform's length instead of the train's.",
   "Kept the platform time.",
   "Gave the speed number as seconds."])

Q("avg", "medium",
  "A car covers the first 100 km at 50 km/h, then drives 2 hours at 65 km/h, and finally covers 70 km in 1 hour. What is its average speed for the whole trip?",
  ["60 km/h", "61 2/3 km/h", "50 km/h", "75 km/h"],
  "F(100 + 130 + 70, 2 + 2 + 1)",
  ["Find each part's distance and time.", "Part 1: 2 hours. Part 2: 130 km. Part 3: 70 km in 1 hour.", "300 km in 5 hours."],
  "Distance = 100 + 130 + 70 = 300 km; time = 2 + 2 + 1 = 5 hours.\nAverage = 60 km/h.",
  "Total distance over total time.",
  ["Averaged the three speeds.",
   "Used 6 hours by counting the middle part twice.",
   "Counted the first part as 1 hour."])

Q("boats", "medium",
  "A launch goes 48 km upstream in 6 hours and returns downstream in 4 hours. What is the speed of the stream?",
  ["2 km/h", "10 km/h", "4 km/h", "1 km/h"],
  "F(F(48, 4) - F(48, 6), 2)",
  ["Upstream 8 km/h, downstream 12 km/h.", "Stream = half the difference.", "(12 - 8) / 2."],
  "Up = 8, down = 12 km/h. Stream = (12 - 8) / 2 = 2 km/h.",
  "Half the difference of down and up speeds.",
  ["Gave the launch's speed in still water.",
   "Forgot to halve.",
   "Halved twice."])

Q("trains", "medium",
  "Two trains 100 m and 150 m long run on parallel tracks in the same direction at 72 km/h and 54 km/h. How long will the faster train take to pass the slower one completely?",
  ["50 seconds", "7 1/7 seconds", "12.5 seconds", "30 seconds"],
  "F(250, (72 - 54) * F(5, 18))",
  ["Same direction: relative speed = 18 km/h = 5 m/s.", "Distance = both lengths = 250 m.", "250 / 5."],
  "Relative speed = 5 m/s; distance = 250 m. Time = 50 seconds.",
  "Sum of lengths / difference of speeds.",
  ["Added the speeds.",
   "Used the faster train's speed alone.",
   "Used only the slower train's length."])

Q("late", "medium",
  "A train starts 30 minutes late. To arrive on time over the 150 km run, the driver goes 10 km/h faster than usual. How long does the run actually take?",
  ["2 hours 30 minutes", "3 hours", "2 hours", "3 hours 30 minutes"],
  "F(5, 2)",
  ["Let the usual speed be v: 150/v - 150/(v + 10) = 1/2.", "v(v + 10) = 3000, so v = 50.", "Actual speed 60 km/h."],
  "150/v - 150/(v + 10) = 1/2 gives v(v + 10) = 3000, so v = 50.\nActual speed 60 km/h: 150/60 = 2.5 hours = 2 hours 30 minutes.",
  "Find two speeds 10 apart with 150/v - 150/(v + 10) = 1/2: 50 and 60.",
  ["Gave the usual time.",
   "Took a full hour off the usual time.",
   "Added the 30 minutes to the usual time."])

Q("boats", "medium",
  "A swimmer covers 3 km against the current in 1.5 hours and the same 3 km with the current in 30 minutes. What is the speed of the current?",
  ["2 km/h", "4 km/h", "8 km/h", "3 km/h"],
  "F(6 - 2, 2)",
  ["Against: 3 / 1.5 = 2 km/h. With: 3 / 0.5 = 6 km/h.", "Current = half the difference.", "(6 - 2) / 2."],
  "Against = 2 km/h, with = 6 km/h. Current = (6 - 2)/2 = 2 km/h.",
  "Half the difference of the two speeds.",
  ["Gave the swimmer's speed in still water.",
   "Added the two speeds.",
   "Divided 6 by 2."])

Q("late", "medium",
  "By raising his speed from 40 km/h to 50 km/h, Vikram saves 30 minutes on a trip. How long is the trip?",
  ["100 km", "200 km", "60 km", "50 km"],
  "F(1, 2) / (F(1, 40) - F(1, 50))",
  ["d/40 - d/50 = 1/2.", "d/40 - d/50 = d/200.", "d/200 = 1/2."],
  "d/40 - d/50 = d/200 = 1/2, so d = 100 km.",
  "Distance = product of speeds x time saved / difference = 2000 x 0.5 / 10 = 100.",
  ["Forgot that 30 minutes is half an hour (used 1 hour).",
   "Read 30 minutes as 0.3 hours.",
   "Took 30 minutes as a quarter of an hour."])

Q("relative", "medium",
  "From a crossroads, Lata cycles north at 6 km/h and Meera cycles east at 8 km/h, both starting together. How far apart are they after 2 hours?",
  ["20 km", "28 km", "4 km", "10 km"],
  "20",
  ["After 2 hours: Lata 12 km north, Meera 16 km east.", "The paths are at right angles.", "Distance = square root of (12^2 + 16^2)."],
  "Lata: 12 km north. Meera: 16 km east.\nDistance = square root of (144 + 256) = square root of 400 = 20 km.",
  "A 3-4-5 triangle scaled by 4: 12, 16, 20.",
  ["Added the two distances.",
   "Subtracted the two distances.",
   "Gave the gap after 1 hour."])

Q("trains", "medium",
  "A train crosses a 300 m bridge in 30 seconds and a 150 m bridge in 20 seconds. How long is the train?",
  ["150 m", "15 m", "300 m", "450 m"],
  "15 * 30 - 300",
  ["The extra 150 m of bridge took 10 seconds.", "Speed = 15 m/s.", "In 30 s: 450 m = train + 300 m."],
  "Extra 150 m in 10 s: speed = 15 m/s.\n15 x 30 = 450 m = train + 300, so the train is 150 m.",
  "Difference of bridges / difference of times = speed.",
  ["Gave the speed in m/s.",
   "Gave the longer bridge's length.",
   "Forgot to take off the bridge."])

Q("avg", "medium",
  "Rekha's average speed for a round trip to Mysuru is 48 km/h. She drove there at 60 km/h. At what speed did she return?",
  ["40 km/h", "36 km/h", "54 km/h", "24 km/h"],
  "40",
  ["Round trip average = 2 x 60 x v / (60 + v).", "120v / (60 + v) = 48.", "120v = 2880 + 48v."],
  "120v = 48(60 + v) gives 72v = 2880, so v = 40 km/h.",
  "Check: 2 x 60 x 40 / 100 = 48.",
  ["Used 2 x 48 - 60, treating the average as a simple mean.",
   "Took the mean of 48 and 60.",
   "Halved the average speed."])

Q("relative", "medium",
  "Delhi and Agra are 200 km apart. A train leaves Delhi at 6:00 am towards Agra at 50 km/h, and another leaves Agra at 7:00 am towards Delhi at 50 km/h. How far from Delhi do they meet?",
  ["125 km", "100 km", "75 km", "150 km"],
  "50 + 50 * F(150, 100)",
  ["By 7:00 am the first train is 50 km from Delhi.", "150 km left, closing at 100 km/h: 1.5 hours.", "First train covers 50 + 75 km."],
  "At 7:00 am, 150 km remain; they close at 100 km/h, taking 1.5 hours.\nFirst train: 50 + 50 x 1.5 = 125 km from Delhi.",
  "Head start first, then split what is left by speed.",
  ["Took the midpoint, ignoring the head start.",
   "Gave the second train's distance.",
   "Gave the first train's head start plus 100 km."])

Q("boats", "medium",
  "A man takes three times as long to row upstream as to row the same distance downstream. What is the ratio of his rowing speed in still water to the speed of the stream?",
  ["2:1", "3:1", "1:2", "4:1"],
  "(2, 1)",
  ["Downstream speed = 3 x upstream speed.", "b + s = 3(b - s).", "2b = 4s."],
  "b + s = 3(b - s) gives 2b = 4s, so b : s = 2 : 1.",
  "Boat : stream = (3 + 1) : (3 - 1) = 2 : 1.",
  ["Took the time ratio as the answer.",
   "Turned the ratio round.",
   "Used 3 + 1 against 1."])

Q("circular", "medium",
  "Three joggers take 4, 6 and 9 minutes to complete one lap of a park. They start together from the gate. After how many minutes will they all be at the gate together again?",
  ["36 minutes", "216 minutes", "19 minutes", "12 minutes"],
  "lcm(4, 6, 9)",
  ["They meet at the gate when each has done whole laps.", "Find the LCM of 4, 6 and 9.", "LCM = 36."],
  "LCM of 4, 6 and 9 = 36 minutes.",
  "Common multiple of the lap times.",
  ["Multiplied the lap times.",
   "Added the lap times.",
   "Took the LCM of only 4 and 6."])

Q("units", "medium",
  "A car moves at a steady 25 m/s. How many kilometres does it cover in 12 minutes?",
  ["18 km", "300 km", "5 km", "90 km"],
  "F(25 * 12 * 60, 1000)",
  ["12 minutes = 720 seconds.", "25 x 720 = 18,000 m.", "Change to km."],
  "Distance = 25 x 720 = 18,000 m = 18 km.",
  "25 m/s = 90 km/h = 1.5 km a minute; 12 x 1.5 = 18.",
  ["Multiplied 25 by 12 without changing units.",
   "Multiplied 25 by 12 and divided by 60.",
   "Gave the speed in km/h."])

Q("trains", "medium",
  "A 150 m long train at 90 km/h overtakes another train running at 54 km/h in the same direction in 40 seconds. How long is the other train?",
  ["250 m", "400 m", "1450 m", "1290 m"],
  "(90 - 54) * F(5, 18) * 40 - 150",
  ["Same direction: relative speed 36 km/h = 10 m/s.", "In 40 s: 400 m = both lengths.", "400 - 150."],
  "Relative speed = 10 m/s. Distance = 400 m = both trains.\nOther train = 400 - 150 = 250 m.",
  "Relative speed x time - own length.",
  ["Forgot to take off the first train's length.",
   "Added the speeds.",
   "Did not convert km/h to m/s (36 x 40 - 150)."])

Q("late", "medium",
  "If a cab goes at 40 km/h it reaches the station 5 minutes late; at 60 km/h it reaches 10 minutes early. How long should the trip take to arrive exactly on time?",
  ["40 minutes", "45 minutes", "30 minutes", "37 1/2 minutes"],
  "F(30, 40) * 60 - 5",
  ["d/40 - d/60 = 15 minutes = 1/4 hour.", "d/120 = 1/4, so d = 30 km.", "At 40 km/h: 45 minutes, which is 5 minutes late."],
  "d/40 - d/60 = d/120 = 1/4, so d = 30 km.\nAt 40 km/h it takes 45 minutes, 5 minutes late, so the right time is 40 minutes.",
  "Right time = slow time - lateness = 45 - 5.",
  ["Gave the time at 40 km/h.",
   "Gave the time at 60 km/h.",
   "Averaged 45 and 30."])

Q("trains", "medium",
  "Two trains run in the same direction at 65 km/h and 45 km/h. A passenger sitting in the slower train sees the faster train pass him completely in 18 seconds. How long is the faster train?",
  ["100 m", "550 m", "325 m", "360 m"],
  "(65 - 45) * F(5, 18) * 18",
  ["Relative speed = 20 km/h.", "20 km/h = 50/9 m/s.", "50/9 x 18."],
  "Relative speed = 50/9 m/s. Length = 50/9 x 18 = 100 m.",
  "Only the faster train's length is covered.",
  ["Added the speeds.",
   "Used the faster train's speed alone.",
   "Did not convert 20 km/h to m/s."])

Q("avg", "medium",
  "A courier drives for one-third of the time at 20 km/h, one-third at 40 km/h and one-third at 60 km/h. What is the average speed?",
  ["40 km/h", "32 8/11 km/h", "120 km/h", "60 km/h"],
  "F(20 + 40 + 60, 3)",
  ["Equal times, not equal distances.", "In 3 hours: 20 + 40 + 60 km.", "120 km in 3 hours."],
  "Equal times: in 3 hours the courier covers 20 + 40 + 60 = 120 km.\nAverage = 120 / 3 = 40 km/h.",
  "Equal times: the simple mean works.",
  ["Used the equal-distance formula.",
   "Added the speeds.",
   "Took the highest speed."])

Q("boats", "medium",
  "A motorboat whose speed in still water is 15 km/h goes 30 km downstream and comes back in 4 hours 30 minutes. What is the speed of the stream?",
  ["5 km/h", "10 km/h", "20 km/h", "25 km/h"],
  "5",
  ["30/(15 + s) + 30/(15 - s) = 4.5.", "900 / (225 - s^2) = 4.5.", "225 - s^2 = 200."],
  "30/(15 + s) + 30/(15 - s) = 900/(225 - s^2) = 4.5, so 225 - s^2 = 200 and s = 5 km/h.\nCheck: 30/20 + 30/10 = 1.5 + 3 = 4.5 hours.",
  "Test options: s = 5 gives 1.5 + 3 = 4.5.",
  ["Gave the upstream speed.",
   "Gave the downstream speed.",
   "Gave s^2 instead of s."])

Q("ratio", "medium",
  "If a man reduces his walking speed by 20%, by what percentage does the time for the same distance increase?",
  ["25%", "20%", "80%", "120%"],
  "25",
  ["New speed = 4/5 of old.", "New time = 5/4 of old.", "5/4 - 1 = 1/4."],
  "Speed becomes 4/5, so time becomes 5/4: an increase of 25%.",
  "Speed down by 1/5 means time up by 1/4.",
  ["Assumed time rises by the same 20%.",
   "Gave the new speed as a percentage.",
   "Added 20% to 100% and gave the total as the increase."])

# ------------------------------------------------------------------ hard

Q("relative", "hard",
  "Two trains start together from towns X and Y towards each other at 60 km/h and 40 km/h. When they meet, the faster train has travelled 60 km more than the other. How far apart are X and Y?",
  ["300 km", "180 km", "120 km", "150 km"],
  "60 / (60 - 40) * (60 + 40)",
  ["The faster train gains 20 km every hour.", "60 km extra takes 3 hours.", "In 3 hours they close 3 x 100 km."],
  "Extra distance grows at 60 - 40 = 20 km/h, so they meet after 3 hours.\nDistance = 3 x (60 + 40) = 300 km.",
  "Time = extra / difference; distance = time x sum.",
  ["Gave the faster train's distance.",
   "Gave the slower train's distance.",
   "Halved the total."])

Q("late", "hard",
  "Walking at 3/4 of his usual speed, Raman reaches office 20 minutes late. The next day he walks half the way at his usual speed and the other half at 3/4 of it. How late is he that day?",
  ["10 minutes", "20 minutes", "15 minutes", "5 minutes"],
  "10",
  ["At 3/4 speed the whole way is 4/3 of usual time.", "Usual time = 60 minutes.", "Only half the way is slow, so the delay is half."],
  "Whole way slow: delay = 1/3 of usual = 20 min, so usual = 60 min.\nHalf the way slow: delay = 1/3 of 30 = 10 minutes.",
  "Delay is proportional to the slow part: half the way, half the delay.",
  ["Kept the full delay.",
   "Took three-quarters of the delay.",
   "Took a quarter of the delay."])

Q("boats", "hard",
  "A boat covers 24 km upstream and 36 km downstream in 6 hours, and 36 km upstream and 24 km downstream in 6 1/2 hours. What is the speed of the stream?",
  ["2 km/h", "10 km/h", "4 km/h", "1 km/h"],
  "2",
  ["Let u = 1/upstream speed and d = 1/downstream speed.", "24u + 36d = 6 and 36u + 24d = 6.5.", "Adding: u + d = 5/24; subtracting: u - d = 1/24."],
  "u + d = 12.5/60 = 5/24 and u - d = 0.5/12 = 1/24, so u = 1/8 and d = 1/12.\nUpstream 8 km/h, downstream 12 km/h. Stream = (12 - 8)/2 = 2 km/h.",
  "Solve for the reciprocals of the speeds first.",
  ["Gave the boat's speed in still water.",
   "Forgot to halve the difference.",
   "Halved twice."])

Q("trains", "hard",
  "A train crosses a 180 m platform in 20 seconds and passes a man walking at 6 km/h in the same direction in 12 seconds. What is the speed of the train?",
  ["72 km/h", "81 km/h", "20 km/h", "66 km/h"],
  "72",
  ["Let the speed be v m/s and length L.", "L + 180 = 20v; L = 12(v - 5/3).", "20v - 180 = 12v - 20."],
  "Man's speed = 6 km/h = 5/3 m/s.\nL + 180 = 20v and L = 12(v - 5/3) give 8v = 160, v = 20 m/s = 72 km/h. (L = 220 m.)",
  "Equate the two expressions for the length.",
  ["Ignored the man's speed (treated him as standing).",
   "Left 20 m/s unconverted.",
   "Subtracted the man's speed from the answer."])

Q("circular", "hard",
  "Two runners go round a 600 m track. Running in opposite directions they meet every 30 seconds; in the same direction the faster one laps the other every 150 seconds. What is the faster runner's speed?",
  ["12 m/s", "8 m/s", "20 m/s", "10 m/s"],
  "F(F(600, 30) + F(600, 150), 2)",
  ["Opposite: a + b = 600/30 = 20 m/s.", "Same: a - b = 600/150 = 4 m/s.", "a = (20 + 4)/2."],
  "a + b = 20 and a - b = 4, so a = 12 m/s (and b = 8 m/s).",
  "Half the sum of the two relative speeds.",
  ["Gave the slower runner's speed.",
   "Gave the sum of speeds.",
   "Halved the sum only."])

Q("relative", "hard",
  "A car is stolen at 1:30 pm and driven away at 40 km/h. The theft is noticed at 2:00 pm and the owner chases in another car at 50 km/h. At what time does he catch the thief?",
  ["4:00 pm", "3:30 pm", "4:30 pm", "2:13 pm"],
  "16",
  ["By 2:00 pm the thief is 20 km ahead.", "The owner gains 10 km/h.", "20 / 10 = 2 hours after 2:00 pm."],
  "Lead at 2:00 pm = 40 x 1/2 = 20 km. Gain = 10 km/h. Catch-up = 2 hours, at 4:00 pm.",
  "Head start / difference of speeds, from the chase start.",
  ["Counted the 2 hours from 1:30 pm.",
   "Added the half-hour head start again.",
   "Used the sum of speeds."])

Q("trains", "hard",
  "Two trains of equal length take 10 seconds and 15 seconds to pass a telegraph post. If they run in opposite directions, how long do they take to cross each other?",
  ["12 seconds", "12.5 seconds", "25 seconds", "60 seconds"],
  "12",
  ["Let each length be L.", "Speeds are L/10 and L/15; together L/6.", "Distance 2L at L/6."],
  "Relative speed = L/10 + L/15 = L/6. Distance = 2L.\nTime = 2L / (L/6) = 12 seconds.",
  "2 x t1 x t2 / (t1 + t2) = 2 x 150 / 25 = 12.",
  ["Averaged the two times.",
   "Added the two times.",
   "Used the same-direction relative speed."])

Q("boats", "hard",
  "A steamer goes downstream from Patna to a ghat in 5 hours and comes back upstream in 7 hours. How long would a log floating with the current take to drift from Patna to the ghat?",
  ["35 hours", "2 hours", "6 hours", "12 hours"],
  "1 / ((F(1, 5) - F(1, 7)) / 2)",
  ["Take the distance as 35 km: down 7, up 5 km/h.", "Stream = (7 - 5)/2 = 1 km/h.", "The log moves at the stream's speed."],
  "With distance 35 km, downstream = 7 km/h and upstream = 5 km/h.\nStream = 1 km/h, so the log takes 35 hours.",
  "Log time = 2 x t1 x t2 / (t2 - t1) = 70 / 2 = 35.",
  ["Took the difference of times.",
   "Averaged the two times.",
   "Added the two times."])

Q("avg", "hard",
  "Arjun drives from A to B at 60 km/h and then from B to C, which is twice as far as A to B, at 40 km/h. What is his average speed from A to C?",
  ["45 km/h", "50 km/h", "46 2/3 km/h", "48 km/h"],
  "3 / (F(1, 60) + F(2, 40))",
  ["Let AB = d, BC = 2d.", "Time = d/60 + 2d/40.", "Average = 3d / time."],
  "Time = d/60 + d/20 = 4d/60. Average = 3d / (4d/60) = 45 km/h.",
  "Take AB = 60 km: 1 hour + 3 hours for 180 km.",
  ["Took the simple average of the speeds.",
   "Weighted the speeds by distance instead of time.",
   "Used the equal-distance formula for two parts."])

Q("races", "hard",
  "In a 200 m race A beats B by 20 m, and in another 200 m race B beats C by 10 m. By how many metres would A beat C in a 200 m race, if all run at the same speeds?",
  ["29 m", "30 m", "171 m", "10 m"],
  "200 - F(180 * 190, 200)",
  ["When A runs 200, B runs 180.", "When B runs 200, C runs 190; when B runs 180, C runs 171.", "200 - 171."],
  "B runs 180 while A runs 200. C runs 190/200 of B's distance: 180 x 190/200 = 171.\nA beats C by 29 m.",
  "Multiply the speed ratios, not add the leads.",
  ["Added the two leads.",
   "Gave C's distance, not the gap.",
   "Gave B's lead over C."])

Q("relative", "hard",
  "A jogger running at 9 km/h beside a railway track is 240 m ahead of the engine of a 120 m long train running at 45 km/h in the same direction. How long will the train take to pass the jogger?",
  ["36 seconds", "24 seconds", "12 seconds", "10 seconds"],
  "F(240 + 120, (45 - 9) * F(5, 18))",
  ["Relative speed = 36 km/h = 10 m/s.", "The train must cover the gap plus its own length.", "360 / 10."],
  "Distance = 240 + 120 = 360 m. Relative speed = 10 m/s. Time = 36 seconds.",
  "Gap + length over the speed difference.",
  ["Covered only the 240 m gap.",
   "Covered only the train's length.",
   "Did not convert 36 km/h into m/s."])

Q("boats", "hard",
  "An airport walkway is 60 m long. A traveller walking on it takes 20 seconds going with the walkway and 60 seconds walking against it. How long would she take just standing on the walkway?",
  ["60 seconds", "30 seconds", "40 seconds", "120 seconds"],
  "F(60, F(F(60, 20) - F(60, 60), 2))",
  ["With: w + m = 3 m/s. Against: w - m = 1 m/s.", "Walkway speed m = (3 - 1)/2 = 1 m/s.", "60 m at 1 m/s."],
  "w + m = 3 and w - m = 1, so the walkway moves at 1 m/s.\nStanding: 60 / 1 = 60 seconds.",
  "Like a stream: walkway = half the difference of the two speeds.",
  ["Gave her walking time on still ground (60 / 2).",
   "Averaged 20 and 60.",
   "Forgot to halve the difference: 60 / 0.5."])

Q("avg", "hard",
  "Prakash drives from P to Q at 50 km/h, rests for 2 hours at Q and returns at 30 km/h. The whole outing takes 8 hours. How far is Q from P?",
  ["112.5 km", "150 km", "120 km", "225 km"],
  "6 / (F(1, 50) + F(1, 30))",
  ["Driving time = 8 - 2 = 6 hours.", "d/50 + d/30 = 6.", "8d/150 = 6."],
  "Driving time = 6 hours. d/50 + d/30 = 8d/150 = 6, so d = 112.5 km.",
  "Round-trip average = 2 x 50 x 30 / 80 = 37.5; 37.5 x 6 / 2 = 112.5.",
  ["Forgot the 2-hour rest.",
   "Used the simple mean 40 km/h for 6 hours, halved.",
   "Gave the round-trip distance."])

Q("ratio", "hard",
  "Two trains running in opposite directions pass a man standing on a platform in 27 seconds and 17 seconds, and pass each other in 23 seconds. What is the ratio of their speeds?",
  ["3:2", "2:3", "27:17", "17:27"],
  "(3, 2)",
  ["Lengths: 27v1 and 17v2.", "Crossing: 27v1 + 17v2 = 23(v1 + v2).", "4v1 = 6v2."],
  "27v1 + 17v2 = 23v1 + 23v2 gives 4v1 = 6v2, so v1 : v2 = 3 : 2.",
  "Ratio = (23 - 17) : (27 - 23) = 6 : 4 = 3 : 2.",
  ["Turned the ratio round.",
   "Used the ratio of times.",
   "Used the inverse ratio of times."])

Q("boats", "hard",
  "A man rows at 6 km/h in still water. When the river flows at 1.2 km/h, he takes 1 hour to row to a point and back. How far is the point?",
  ["2.88 km", "3 km", "2.4 km", "3.6 km"],
  "1 / (F(1, F(36, 5)) + F(1, F(24, 5)))",
  ["Downstream 7.2 km/h, upstream 4.8 km/h.", "d/7.2 + d/4.8 = 1.", "d = 7.2 x 4.8 / 12."],
  "d/7.2 + d/4.8 = 1, so d = (7.2 x 4.8)/(7.2 + 4.8) = 34.56 / 12 = 2.88 km.",
  "d = (down x up) / (down + up) x time.",
  ["Ignored the river: 6 x 1 / 2.",
   "Used the upstream speed for half an hour.",
   "Used the downstream speed for half an hour."])

Q("late", "hard",
  "If Arun drives at 50 km/h he reaches 6 minutes late; at 60 km/h he reaches 4 minutes early. At what speed should he drive to reach exactly on time?",
  ["55 5/9 km/h", "55 km/h", "54 km/h", "56 km/h"],
  "F(50, F(54, 60))",
  ["d/50 - d/60 = 10 minutes.", "d/300 = 1/6, so d = 50 km.", "On-time = 60 - 6 = 54 minutes."],
  "d/50 - d/60 = d/300 = 1/6, so d = 50 km.\nAt 50 km/h it takes 60 minutes, 6 late, so the right time is 54 minutes.\nSpeed = 50 / (54/60) = 55 5/9 km/h.",
  "Find distance and the right time first; never just average the speeds.",
  ["Took the simple mean of the speeds.",
   "Gave the on-time minutes as the speed.",
   "Weighted the speeds by the minutes late and early."])

Q("relative", "hard",
  "Two cars start together from the same point in the same direction at 40 km/h and 50 km/h. After 2 hours the slower car speeds up to 60 km/h. How long after the start will it catch up?",
  ["4 hours", "2 hours", "3 hours", "1 hour"],
  "2 + F(20, 60 - 50)",
  ["After 2 hours the gap is 20 km.", "Now the slower car gains 10 km/h.", "20 / 10 = 2 more hours."],
  "Gap after 2 hours = 2 x 10 = 20 km. Then gain = 60 - 50 = 10 km/h, so 2 more hours.\nTotal = 4 hours.",
  "Gap first, then gap / new difference, then add the first 2 hours.",
  ["Gave only the time after speeding up.",
   "Used 60 - 40 = 20 km/h as the gain and added 2 hours.",
   "Used 60 - 40 = 20 km/h and forgot the first 2 hours."])

Q("relative", "hard",
  "Buses leave a depot every 15 minutes and run at 40 km/h. A cyclist riding towards the depot along the same road meets a bus every 12 minutes. What is the cyclist's speed?",
  ["10 km/h", "8 km/h", "50 km/h", "40 km/h"],
  "F(10, F(12, 60)) - 40",
  ["Buses are 40 x 15/60 = 10 km apart.", "The cyclist meets one every 12 minutes: closing speed = 10 / 0.2.", "50 - 40."],
  "Gap between buses = 10 km. Closing speed = 10 / (12/60) = 50 km/h.\nCyclist = 50 - 40 = 10 km/h.",
  "Spacing / meeting interval = sum of speeds.",
  ["Took 40 x (15 - 12)/15.",
   "Gave the closing speed.",
   "Assumed the cyclist moves as fast as the buses."])

Q("boats", "hard",
  "Two boats start towards each other from two jetties 108 km apart on a river. Their speeds in still water are 12 km/h and 15 km/h, and the river flows at 3 km/h. After how long do they meet?",
  ["4 hours", "3.6 hours", "4.5 hours", "8 hours"],
  "F(108, 12 + 15)",
  ["One boat gains 3 km/h from the river, the other loses 3 km/h.", "The river's effect cancels.", "Closing speed = 12 + 15 = 27 km/h."],
  "Whichever way the river flows, one boat gets +3 and the other -3, so the closing speed is 27 km/h.\nTime = 108 / 27 = 4 hours.",
  "Head-on boats on one river: the stream cancels out.",
  ["Added the stream to both boats.",
   "Took the stream off both boats.",
   "Used 13.5 km/h, half the closing speed."])

Q("avg", "hard",
  "Ravi completes a journey in 10 hours. He travels the first half of the distance at 21 km/h and the second half at 24 km/h. What is the total distance?",
  ["224 km", "225 km", "112 km", "240 km"],
  "10 / (F(1, 42) + F(1, 48))",
  ["Each half is d/2.", "(d/2)/21 + (d/2)/24 = 10.", "d/42 + d/48 = 10."],
  "d/42 + d/48 = 10. LCM 336: 8d + 7d = 3360, so d = 224 km.",
  "Average speed = 2 x 21 x 24 / 45 = 22.4; x 10 = 224.",
  ["Used the simple mean 22.5 km/h.",
   "Gave half the distance.",
   "Used 24 km/h for all 10 hours."])

# ------------------------------------------------------------------ similar: same kind of question, nearest first


def _ids():
    count = {"easy": 0, "medium": 0, "hard": 0}
    out = []
    for q in QUESTIONS:
        count[q["level"]] += 1
        out.append(q["level"][0] + str(count[q["level"]]))
    return out


def _link():
    ids = _ids()
    order = {"easy": 0, "medium": 1, "hard": 2}
    for i, q in enumerate(QUESTIONS):
        same = [j for j in range(len(QUESTIONS)) if j != i and _TAGS[j] == _TAGS[i]]
        same.sort(key=lambda j: (abs(order[QUESTIONS[j]["level"]] - order[q["level"]]), abs(j - i)))
        pick = same[:3]
        k = 1
        while len(pick) < 2:
            for j in (i + k, i - k):
                if 0 <= j < len(QUESTIONS) and j != i and j not in pick and len(pick) < 2:
                    pick.append(j)
            k += 1
        q["similar"] = [ids[j] for j in pick]


_link()
