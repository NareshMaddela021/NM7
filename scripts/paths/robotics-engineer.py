#!/usr/bin/env python3
"""Robotics Engineer: writes the roadmap and quiz JSON, and checks every number and code question.

python3 scripts/paths/robotics-engineer.py        write both files, then verify (exit 1 on a wrong answer)
python3 scripts/paths/robotics-engineer.py -v     also print every checked question
"""

import json
import math
import re
import subprocess
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend" / "src" / "content"


def sl(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40].strip("-")


def yt(name, handle, lang="English"):
    return {"kind": "youtube", "title": name, "channel": name, "url": f"https://www.youtube.com/@{handle}", "lang": lang}


def web(title, url, note=""):
    return {"kind": "web", "title": title, "url": url, **({"note": note} if note else {})}


def nm7(title, to, note=""):
    return {"kind": "nm7", "title": title, "url": to, **({"note": note} if note else {})}


def groups(n, gs):
    return [{"label": label, "topics": [{"id": f"s{n}-{sl(t)}", "title": t} for t in topics]} for label, topics in gs]


def step(n, title, time, gs, tips, resources, milestone="", note=""):
    return {"n": n, "title": title, "time": time, "groups": groups(n, gs), "tips": tips, "resources": resources,
            "id": f"s{n}", "milestone": milestone, "note": note}


def tips(pro, avoid, edge):
    return {"pro": pro, "avoid": avoid, "edge": edge}


def projects_step(projects, time, milestone, tp, resources):
    ps = [{"id": f"s9-{sl(t)}", "title": t, "brief": b} for t, b in projects]
    return {"n": 9, "title": "Projects", "time": time, "milestone": milestone,
            "note": "A project ticks only when you add its link (report, drawing, code or files) and a short video or photos link.",
            "demoLabel": "Video or photos link", "projects": ps,
            "groups": [{"label": "Projects", "topics": [{"id": p["id"], "title": p["title"]} for p in ps]}],
            "tips": tp, "resources": resources, "id": "s9"}


def interview_step(framework, rounds, tp):
    return {"n": 10, "title": "Interview preparation on Nm7", "time": "1-2 weeks", "framework": framework,
            "groups": groups(10, [("Rounds", rounds)]), "tips": tp,
            "resources": [nm7("Nm7 Practice tests", "/me/practice", "Timed practice questions"),
                          nm7("Nm7 Interview preparation", "/me/feedback", "Practise and get feedback on your answers")],
            "id": "s10", "milestone": "", "note": ""}


# ---------------------------------------------------------------- quiz helpers
# Q(level, question, correct, [3 wrong], why, chk=None, code="")
# chk: a Python expression (math, F available) equal to the first number in the correct option,
#      or "run": run `code` with python3 and its printed output must equal the correct option exactly.

LV = {"e": "easy", "m": "medium", "h": "hard"}
SLOTS = [1, 3, 0, 2, 2, 0, 3, 1, 0, 2, 3, 1]


def Q(level, q, correct, wrong, why, chk=None, code=""):
    q = q.replace("...", "…")
    return dict(level=LV[level], q=q, correct=correct, wrong=wrong, why=why, chk=chk, code=code)


def build_quiz(QS, TASKS):
    out = {"passPct": 70, "steps": {}}
    for k in range(1, 10):
        sid = f"s{k}"
        key, qs = QS[sid]
        items = []
        for i, x in enumerate(qs):
            slot = SLOTS[(i + k) % len(SLOTS)]
            opts = list(x["wrong"])
            opts.insert(slot, x["correct"])
            items.append({"id": f"{key}-{i + 1}", "level": x["level"], "q": x["q"], "code": x["code"], "options": opts, "answer": slot, "why": x["why"]})
        out["steps"][sid] = {"key": key, "questions": items, "tasks": TASKS.get(sid, [])}
    return out


def first_num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    return (F(m.group(0)), len(m.group(0).split(".")[1]) if "." in m.group(0) else 0) if m else (None, 0)


def verify(QS):
    bad = 0
    for sid, (key, qs) in QS.items():
        for i, x in enumerate(qs):
            c = x["chk"]
            if not c:
                continue
            qid = f"{key}-{i + 1}"
            if c == "run":
                r = subprocess.run([sys.executable, "-I", "-c", x["code"]], capture_output=True, text=True, timeout=60)
                got = r.stdout.strip()
                ok = r.returncode == 0 and got == x["correct"] and got not in x["wrong"]
            else:
                got = F(eval(c, {"F": F, "math": math}))  # noqa: S307 - our own constant expressions
                want, dp = first_num(x["correct"])
                tol = F(1, 2 * 10 ** dp) + F(1, 10 ** 9)
                ok = want is not None and abs(got - want) <= tol
                for w in x["wrong"]:
                    wn, wdp = first_num(w)
                    if wn is not None and abs(wn - got) <= F(1, 2 * 10 ** wdp):
                        ok = False
                got = float(got)
            bad += not ok
            if not ok or "-v" in sys.argv:
                print(f"{'OK ' if ok else 'BAD'} {qid}: got {got!r} want {x['correct']!r}")
    return bad


def self_check(road, quiz, QS, TASKS):
    text = json.dumps(road, ensure_ascii=False) + json.dumps(quiz, ensure_ascii=False)
    bad = sorted({c for c in text if ord(c) > 127 and c not in "₹…"})
    assert not bad, bad
    for k in range(1, 9):
        lv = [x["level"] for x in QS[f"s{k}"][1]]
        assert len(lv) == 10 and lv.count("easy") == 4 and lv.count("medium") == 4 and lv.count("hard") == 2, (k, lv)
        assert len(TASKS[f"s{k}"]) == 2
    lv = [x["level"] for x in QS["s9"][1]]
    assert len(lv) == 5 and lv.count("hard") <= 2, lv
    seen = set()
    for sid, (key, qs) in QS.items():
        for x in qs:
            assert len({o.strip() for o in [x["correct"], *x["wrong"]]}) == 4 and len(x["wrong"]) == 3, x["q"]
            k = x["q"] + x["code"]
            assert k not in seen, x["q"]
            seen.add(k)
    n = lo = 0
    for st in quiz["steps"].values():
        for x in st["questions"]:
            L = [len(o) for o in x["options"]]
            n += 1
            lo += L[x["answer"]] > max(v for i, v in enumerate(L) if i != x["answer"])
    print(f"right answer strictly longest in {lo}/{n} = {lo / n:.0%}")


def main(ROLE, road, QS, TASKS):
    road["line"] = road["line"].replace("{TOPICS}", str(sum(len(g["topics"]) for s in road["steps"] for g in s["groups"])))
    quiz = build_quiz(QS, TASKS)
    self_check(road, quiz, QS, TASKS)
    (OUT / "roadmaps" / f"{ROLE}.json").write_text(json.dumps(road, indent=2, ensure_ascii=False) + "\n")
    (OUT / "quizzes" / f"{ROLE}.json").write_text(json.dumps(quiz, indent=2, ensure_ascii=False) + "\n")
    print(ROLE, "topics", sum(len(g["topics"]) for s in road["steps"] for g in s["groups"]))
    sys.exit(1 if verify(QS) else 0)


ROLE = "robotics-engineer"
TITLE = "Robotics Engineer"

# ---------------------------------------------------------------- roadmap

NPTEL = web("NPTEL: free robotics and control courses", "https://nptel.ac.in/courses")
ROS = web("ROS 2 documentation (Jazzy)", "https://docs.ros.org/en/jazzy/")
GZ = web("Gazebo simulator docs", "https://gazebosim.org/docs")
NAV2 = web("Nav2 documentation", "https://docs.nav2.org/")
MOVEIT = web("MoveIt 2 documentation", "https://moveit.picknik.ai/")
MR = web("Modern Robotics (free book and videos, Northwestern)", "https://hades.mech.northwestern.edu/index.php/Modern_Robotics")
PY = web("Python tutorial (official)", "https://docs.python.org/3/tutorial/")
NUMPY = web("NumPy user guide", "https://numpy.org/doc/stable/user/")
OPENCV = web("OpenCV tutorials", "https://docs.opencv.org/4.x/d9/df8/tutorial_root.html")
ARDUINO = web("Arduino documentation", "https://docs.arduino.cc/")
MATLAB = web("MATLAB Onramp (free, MathWorks)", "https://matlabacademy.mathworks.com/")
AR = yt("Articulated Robotics", "ArticulatedRobotics")
RBE = yt("Robotics Back-End", "RoboticsBackEnd")
MLYT = yt("MATLAB", "MATLAB")
BRUNTON = yt("Steve Brunton", "Eigensteve")
NPTELYT = yt("NPTEL", "nptelhrd")
CWH = yt("CodeWithHarry", "CodeWithHarry", "Hindi")
PMW = yt("Paul McWhorter", "PaulMcWhorter")

S = []
S.append(step(1, "Maths, Python and Linux foundations", "4 weeks",
    [("Core", ["Vectors and matrices", "Trigonometry for robots", "Python basics", "NumPy arrays", "Linux terminal basics", "Git and GitHub",
               "Units and coordinate frames"]),
     ("Advanced", ["C++ basics for robotics", "Calculus for motion: velocity and acceleration", "Probability basics for sensors", "Plotting with Matplotlib",
                   "Debugging and reading error messages"])],
    tips(["Write every maths idea as a small NumPy script and print the result.", "Use Ubuntu (dual boot or a VM); ROS 2 runs best there."],
         ["Skipping linear algebra; kinematics is built on it.", "Copying code you cannot explain line by line."],
         ["A notebook of worked rotation and matrix examples", "Fixing a broken script from its traceback alone"]),
    [PY, NUMPY, NPTEL, CWH, BRUNTON],
    note="Robotics engineers in India work at warehouse and logistics robot firms, automotive and electronics plants with industrial arms, drone and defence startups, agri-tech, research labs and system integrators."))
S.append(step(2, "Electronics, sensors and actuators", "4 weeks",
    [("Core", ["Microcontrollers: Arduino and ESP32", "Digital and analog IO", "PWM", "DC motors and motor drivers", "Servo and stepper motors",
               "Encoders", "IMU: accelerometer and gyroscope"]),
     ("Advanced", ["LiDAR and depth cameras", "Serial, I2C, SPI and CAN", "Batteries and power for robots", "Raspberry Pi and Jetson boards",
                   "Sensor noise and filtering"])],
    tips(["Build a line-follower or obstacle-avoider before touching ROS.", "Read every motor and sensor datasheet for voltage, current and limits."],
         ["Powering motors from the microcontroller's pin.", "Ignoring a common ground between boards."],
         ["Reading an encoder and computing speed", "Choosing a motor and driver for a given load"]),
    [ARDUINO, web("Raspberry Pi documentation", "https://www.raspberrypi.com/documentation/"), PMW, NPTEL]))
S.append(step(3, "Kinematics and robot motion", "4 weeks",
    [("Core", ["Degrees of freedom", "Rotation matrices", "Homogeneous transforms", "Forward kinematics", "Inverse kinematics of a 2-link arm",
               "Differential drive kinematics", "Workspace and reach"]),
     ("Advanced", ["Denavit-Hartenberg (DH) parameters", "Quaternions and Euler angles", "Jacobians and velocity kinematics", "Singularities",
                   "Mobile robot odometry"])],
    tips(["Check every transform with a quick NumPy calculation and a sketch.", "Keep frames and angle units (radians) consistent everywhere."],
         ["Mixing degrees and radians.", "Multiplying transforms in the wrong order."],
         ["Writing FK and IK for a 2-link arm from scratch", "Explaining gimbal lock and why quaternions help"]),
    [MR, NPTEL, MLYT, NPTELYT],
    milestone="Robotics Engineer (trainee), Robotics Intern"))
S.append(step(4, "Control and trajectory planning", "3 weeks",
    [("Core", ["Open and closed loop control", "PID control", "Motor speed and position control", "Tuning PID gains", "Trajectory planning basics",
               "Velocity and acceleration limits", "Feedback from encoders"]),
     ("Advanced", ["Discrete-time PID in code", "Feedforward control", "State-space basics", "Kalman filter idea", "Model predictive control (MPC) idea"])],
    tips(["Simulate a PID loop in Python before tuning a real motor.", "Plot setpoint and response every time you change a gain."],
         ["Tuning gains on a real robot at full speed.", "Ignoring integral windup when motors saturate."],
         ["A tuned motor position loop with a plotted step response", "A smooth trapezoidal velocity profile"]),
    [BRUNTON, MLYT, NPTEL, MATLAB]))
S.append(step(5, "ROS 2 fundamentals", "4-5 weeks",
    [("Core", ["What ROS 2 is", "Nodes", "Topics, publishers and subscribers", "Services and actions", "Parameters", "Launch files",
               "Workspaces and colcon builds"]),
     ("Advanced", ["rclpy and rclcpp", "tf2 and coordinate frames", "URDF robot models", "RViz", "QoS settings and DDS basics"])],
    tips(["Follow the official ROS 2 tutorials in order, typing every command yourself.", "Use ros2 topic list, echo and hz to see what a robot is doing."],
         ["Mixing ROS 1 and ROS 2 instructions from old blogs.", "Forgetting to source the workspace after building."],
         ["A two-node system you can explain end to end", "A URDF of your own robot shown in RViz"]),
    [ROS, AR, RBE, CWH]))
S.append(step(6, "Simulation, mapping and navigation", "4 weeks",
    [("Core", ["Simulating robots in Gazebo", "Odometry", "Localisation", "SLAM", "Path planning: A* and Dijkstra", "Nav2 navigation stack",
               "Costmaps and obstacles"]),
     ("Advanced", ["Particle filters (AMCL)", "Sensor fusion with IMU and wheel odometry", "Local planners and controllers", "Multi-robot basics",
                   "Testing navigation in simulation"])],
    tips(["Get a robot mapping and navigating in simulation before buying hardware.", "Record bag files so you can replay and debug runs."],
         ["Tuning Nav2 without understanding the costmap.", "Trusting wheel odometry alone over long distances."],
         ["A map of a simulated warehouse and a robot navigating it", "An A* planner you wrote yourself"]),
    [GZ, NAV2, AR, RBE]))
S.append(step(7, "Perception and manipulation", "4 weeks",
    [("Core", ["Cameras and images", "OpenCV basics", "Camera calibration", "Object detection idea", "Depth and point clouds", "Pick and place",
               "Grippers and end effectors"]),
     ("Advanced", ["MoveIt 2 motion planning", "Hand-eye calibration", "AprilTags and markers", "Deep learning models on the robot",
                   "Collision checking"])],
    tips(["Start with colour or marker detection before deep learning.", "Use MoveIt in simulation to plan arm motions safely."],
         ["Skipping camera calibration and wondering why positions are off.", "Running a real arm at speed near people while testing."],
         ["A simulated arm picking a detected object", "Pose of an AprilTag printed to the terminal"]),
    [OPENCV, MOVEIT, AR, NPTEL]))
S.append(step(8, "Industrial robots, integration and safety", "3 weeks",
    [("Core", ["Industrial robot arms and their parts", "Teach pendant programming", "Robot coordinate systems: base, tool, user", "Cobots",
               "Robot cells: fixtures, conveyors, sensors", "PLC and robot handshake", "Cycle time"]),
     ("Advanced", ["Robot safety standards as a concept (ISO 10218)", "Safety zones, light curtains and speed limits", "Offline programming and simulation",
                   "Vision-guided robots", "Maintenance and calibration of arms"])],
    tips(["Learn one vendor's pendant language deeply; the ideas transfer.", "Measure cycle time step by step to find waste."],
         ["Entering a robot cell without lockout and the right mode.", "Teaching points too close to fixtures."],
         ["Cutting a cell's cycle time with data", "Explaining a PLC-robot handshake signal by signal"]),
    [NPTEL, web("International Federation of Robotics", "https://ifr.org/"), MLYT, NPTELYT],
    milestone="Robotics Engineer, Robot Programmer, Automation and Robotics Engineer"))

S.append(projects_step([
    ("Differential drive robot", "An Arduino or ESP32 robot with encoders and PID speed control that drives a square and reports odometry error."),
    ("2-link arm kinematics and simulation", "Python FK and IK for a planar 2-link arm with plots of the workspace and a path traced by the end effector."),
    ("ROS 2 navigation in simulation", "A simulated mobile robot in Gazebo that builds a map with SLAM and navigates to goals with Nav2."),
    ("Vision pick and place", "Detect coloured blocks or AprilTags with OpenCV and plan a pick-and-place with MoveIt in simulation or on a small arm."),
], "4-6 weeks", "Robotics Engineer (fresher)",
    tips(["Put code on GitHub with a clear README and a demo video link.", "Show failures you fixed; interviewers love debugging stories."],
         ["Projects that only work in a video you cannot repeat.", "Copied ROS packages you cannot explain."],
         ["A 2-minute video of your robot reaching a goal", "Plots comparing planned and actual paths"]),
    [ROS, GZ]))
S.append(interview_step("Problem -> Frames and model -> Algorithm -> Code -> Test -> Safety",
    ["HR and self-introduction", "Maths and kinematics on paper", "Python coding round", "ROS 2 and architecture questions",
     "Control, sensors and debugging scenarios", "Explaining your own projects"],
    tips(["Practise FK, IK and transform questions on paper.", "Be ready to sketch the node and topic graph of your project."],
         ["Listing tools without showing what you built.", "Ignoring safety in a hardware answer."],
         ["Deriving differential drive equations live", "Explaining how you debugged a drifting robot"])))

road = {
    "id": ROLE, "title": TITLE,
    "line": "Build and program robots: maths and Python, electronics and sensors, kinematics, control, ROS 2, simulation and navigation, perception and manipulation, and industrial robot cells. 10 steps, {TOPICS} topics, practice questions in every step.",
    "motto": "Sense, think, act, and do it safely.",
    "levels": [
        {"id": "fresher", "label": "Fresher", "who": "B.E./B.Tech in Mechatronics, Robotics, ECE, EEE, Mechanical or CSE", "time": "7-9 months"},
        {"id": "mid", "label": "Experienced 0-3 yrs", "who": "Already in embedded, automation or software work", "time": "4-5 months", "quick": ["s1", "s2"]},
        {"id": "senior", "label": "Experienced 3+ yrs", "who": "Already builds or programs robots or automation cells", "time": "2-3 months", "known": ["s1", "s2"]},
    ],
    "freshersTip": "Tip for freshers: also apply for Robotics Intern, Automation Engineer, Robot Programmer, ROS Developer and Embedded Engineer roles. Robotics competitions and student teams are strong proof; a working simulation project shared as a link helps a lot.",
    "practice": {"questions": 10, "minutes": 10, "ready": True},
    "finish": ["Use vectors, matrices and Python for robot maths", "Wire sensors, motors and drivers to microcontrollers",
               "Solve forward and inverse kinematics", "Tune PID loops and plan smooth motions",
               "Build ROS 2 systems with nodes, topics and launch files", "Simulate, map and navigate robots, and work safely with arms"],
    "steps": S,
}

# ---------------------------------------------------------------- quiz

QS = {}
QS["s1"] = ("robmath", [
    Q("e", "What does this print?", "[4 6]", ["[3 8]", "10", "[1 2 3 4]"], "NumPy adds arrays element by element.", chk="run",
      code="import numpy as np\na = np.array([1, 2])\nb = np.array([3, 4])\nprint(a + b)"),
    Q("e", "What is 90 degrees in radians?", "About 1.571", ["About 3.142", "About 0.785", "About 90.0"], "pi / 2.", chk="math.pi / 2"),
    Q("e", "Which Linux command shows the folder you are in?", "pwd", ["ls -l", "cd ..", "mkdir"], "pwd = print working directory."),
    Q("e", "In Git, what does a commit record?", "Saves a snapshot of staged changes", ["Uploads files to a USB drive", "Deletes the whole repository",
      "Installs the Python packages listed"], "git push sends commits to a remote."),
    Q("m", "What does this print?", "11", ["[3 8]", "10", "[[3] [8]]"], "The dot product is 1 x 3 + 2 x 4 = 11.", chk="run",
      code="import numpy as np\nprint(np.dot([1, 2], [3, 4]))"),
    Q("m", "What does this print?", "5.0", ["7.0", "25.0", "12.0"], "The length of (3, 4) is 5.", chk="run",
      code="import numpy as np\nprint(np.linalg.norm([3, 4]))"),
    Q("m", "What does this print?", "(3, 2)", ["(2, 3)", "(6,)", "(3, 3)"], "Transpose swaps rows and columns.", chk="run",
      code="import numpy as np\nm = np.zeros((2, 3))\nprint(m.T.shape)"),
    Q("m", "What does this print?", "[0.0, 1.0]", ["[1.0, 0.0]", "[0.5, 0.5]", "[1.0, 1.0]"], "cos 90 = 0 and sin 90 = 1.", chk="run",
      code="import math\nt = math.radians(90)\nprint([round(math.cos(t), 3), round(math.sin(t), 3)])"),
    Q("h", "What does this print?", "[[1 0]\n [0 1]]", ["[[0 1]\n [1 0]]", "[[2 0]\n [0 2]]", "[[0 0]\n [0 0]]"],
      "A matrix times its inverse gives the identity.", chk="run",
      code="import numpy as np\nA = np.array([[2, 1], [1, 1]])\nprint(np.round(A @ np.linalg.inv(A)).astype(int))"),
    Q("h", "What does this print?", "-90.0", ["90.0", "270.0", "0.0"], "atan2(-1, 0) is -pi/2: the point (0, -1) is straight below.", chk="run",
      code="import math\nprint(math.degrees(math.atan2(-1, 0)))"),
])
QS["s2"] = ("robelec", [
    Q("e", "A motor driver (H-bridge) is needed because...", "The microcontroller pin cannot supply motor current", ["Motors only run on AC mains",
      "It makes the motor quieter at all speeds", "It replaces the battery entirely"], "It also lets the motor run both ways."),
    Q("e", "A standard 1.8 degree stepper motor has how many full steps per turn?", "200", ["180", "360", "100"], "360 / 1.8 = 200.", chk="360 / F(18, 10)"),
    Q("e", "An IMU usually contains...", "Accelerometer and gyroscope", ["A camera and a small speaker", "A GPS receiver and a radio", "A motor and a gearbox"],
      "Many also add a magnetometer."),
    Q("e", "Hobby servo motors are usually controlled by...", "A PWM pulse width", ["The supply voltage alone", "An I2C address only", "A 4-20 mA loop"],
      "Pulse width sets the angle."),
    Q("m", "A quadrature encoder has 1000 pulses per revolution and is read in x4 mode. How many counts per revolution?", "4000", ["1000", "250", "2000"],
      "x4 counts both edges of both channels.", chk="1000 * 4"),
    Q("m", "With 1/16 microstepping, a 200-step stepper takes how many microsteps per turn?", "3200", ["216", "12.5", "1600"], "200 x 16.", chk="200 * 16"),
    Q("m", "A motor turns at 3000 rpm through a 50:1 gearbox. What is the output speed?", "60 rpm", ["150000 rpm", "300 rpm", "6 rpm"], "3000 / 50.",
      chk="F(3000, 50)"),
    Q("m", "I2C uses which two lines?", "SDA and SCL", ["TX and RX only (UART)", "MOSI and MISO only", "CAN-H and CAN-L lines"],
      "Data and clock lines; many sensors share them by address."),
    Q("h", "An arm must hold 2 kg at 0.3 m from the joint, horizontal. Using g = 9.81 and ignoring the arm's weight, what torque is needed?", "About 5.9 Nm",
      ["About 0.6 Nm", "About 19.6 Nm", "About 58.9 Nm"], "T = m g r = 2 x 9.81 x 0.3 = 5.886 Nm.", chk="2 * F(981, 100) * F(3, 10)"),
    Q("h", "Wheel diameter is 0.1 m and the encoder gives 4000 counts per wheel turn. What distance is one count?", "About 0.0785 mm",
      ["About 0.0250 mm", "About 0.314 mm", "About 0.785 mm"], "pi x 100 mm / 4000.", chk="math.pi * 100 / 4000"),
])
QS["s3"] = ("robkin", [
    Q("e", "How many degrees of freedom does a typical industrial arm have?", "6", ["2", "3", "12"], "Three for position and three for orientation.", chk="6"),
    Q("e", "Forward kinematics finds...", "End-effector pose from joint angles", ["Joint angles from a target pose", "The motor current needed for a torque",
      "The best path around obstacles"], "Inverse kinematics does the reverse."),
    Q("e", "A homogeneous transform matrix for 3D is what size?", "4 x 4", ["3 x 3", "6 x 6", "4 x 3"], "Rotation 3 x 3 plus translation, with a 0 0 0 1 row."),
    Q("e", "A differential drive robot steers by...", "Turning its two wheels at different speeds", ["Turning its front wheels with a rack",
      "Changing the battery voltage only", "Using one wheel and a rudder"], "Equal speeds go straight."),
    Q("m", "What does this print?", "[-1.0, 0.0, 0.0]", ["[0.0, 1.0, 0.0]", "[1.0, 0.0, 0.0]", "[0.0, -1.0, 0.0]"],
      "Rotating the y axis by 90 degrees about z points it along -x.", chk="run",
      code="import numpy as np\nt = np.radians(90)\nRz = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])\nprint([round(float(v), 3) + 0.0 for v in Rz @ [0, 1, 0]])"),
    Q("m", "Planar 2-link arm with L1 = L2 = 1. What does this print?", "1.0 1.0", ["2.0 0.0", "0.0 2.0", "1.0 0.0"],
      "Link 1 points up; link 2 turns back 90 degrees to point along x.", chk="run",
      code="import math\nL1 = L2 = 1.0\nt1, t2 = math.radians(90), math.radians(-90)\nx = L1 * math.cos(t1) + L2 * math.cos(t1 + t2)\ny = L1 * math.sin(t1) + L2 * math.sin(t1 + t2)\nprint(round(x, 3), round(y, 3))"),
    Q("m", "Wheels of radius 0.05 m both spin at 10 rad/s on a differential drive robot. What is its forward speed?", "0.5 m/s", ["1.0 m/s", "0.05 m/s",
      "5 m/s"], "v = r x (wR + wL) / 2.", chk="F(5, 100) * (10 + 10) / 2"),
    Q("m", "What does this print (yaw of a quaternion)?", "90.0", ["45.0", "180.0", "0.0"], "This quaternion is a 90 degree turn about z.", chk="run",
      code="import math\nw, x, y, z = math.cos(math.pi / 4), 0.0, 0.0, math.sin(math.pi / 4)\nyaw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))\nprint(round(math.degrees(yaw), 1))"),
    Q("h", "Wheel radius 0.05 m, track width 0.3 m, right wheel 12 rad/s, left wheel 8 rad/s. What is the turn rate?", "About 0.667 rad/s",
      ["About 3.333 rad/s", "About 0.2 rad/s", "About 1.33 rad/s"], "omega = r x (wR - wL) / track = 0.05 x 4 / 0.3.", chk="F(5, 100) * 4 / F(3, 10)"),
    Q("h", "2-link arm, L1 = L2 = 1. What elbow angle does this IK step print for a target at distance 1.414 (point 1, 1)?", "90.0",
      ["45.0", "60.0", "120.0"], "Law of cosines: cos(t2) = (d squared - L1 squared - L2 squared) / (2 L1 L2) = 0.", chk="run",
      code="import math\nL1 = L2 = 1.0\nx, y = 1.0, 1.0\nc2 = (x * x + y * y - L1 * L1 - L2 * L2) / (2 * L1 * L2)\nprint(round(math.degrees(math.acos(c2)), 1))"),
])
QS["s4"] = ("robctrl", [
    Q("e", "Closed loop control means...", "Sensor feedback corrects the output", ["The motor runs with no sensor at all",
      "The robot is switched off and locked", "The program loops forever doing nothing"], "Open loop has no feedback."),
    Q("e", "In a PID controller, which term reacts to the rate of change of error?", "Derivative", ["Proportional", "Integral", "Bias"],
      "D damps fast changes."),
    Q("e", "A trapezoidal velocity profile has...", "Accelerate, cruise, decelerate", ["Only a constant speed from the start", "Random jumps in speed and direction",
      "Speed that keeps rising until the end"], "It keeps acceleration within limits."),
    Q("e", "Raising the proportional gain too much usually causes...", "Overshoot and oscillation", ["A slower, smoother response", "Zero steady error always",
      "The sensor to stop working"], "Too much gain makes the loop unstable."),
    Q("m", "What does this discrete PID step print?", "2.6", ["2.5", "3.0", "2.1"], "P = 2 x 1 = 2; the integral sums 12 x 0.1 = 1.2, times ki 0.5 = 0.6; total 2.6.",
      chk="run", code="kp, ki, dt = 2.0, 0.5, 0.1\nintegral = 0.0\nfor err in [1.0] * 12:\n    integral += err * dt\nout = kp * err + ki * integral\nprint(round(out, 2))"),
    Q("m", "A motor moves 90 degrees with peak speed 180 degrees/s and a triangular profile. How long does the move take?", "1 s", ["0.5 s", "2 s", "0.25 s"],
      "Area under a triangle = 0.5 x peak x time, so time = 2 x 90 / 180.", chk="F(2 * 90, 180)"),
    Q("m", "What does this print (a simple low-pass filter)?", "5.0", ["10.0", "2.5", "7.5"], "Each step moves half way: 0 -> 5.", chk="run",
      code="alpha = 0.5\ny = 0.0\nfor x in [10.0]:\n    y = alpha * x + (1 - alpha) * y\nprint(y)"),
    Q("m", "Why add anti-windup to a motor PID?", "The integral grows while the motor is saturated", ["It makes the encoder more accurate",
      "It removes the need for a P term", "It doubles the motor's top speed"], "Windup causes big overshoot when the limit clears."),
    Q("h", "What does this print?", "[0.0, 0.5, 1.0, 1.0]", ["[0.0, 0.5, 1.0, 1.5]", "[0.5, 1.0, 1.0, 1.0]", "[0.0, 1.0, 1.0, 1.0]"],
      "Speed ramps by 0.5 per step and is clamped at the 1.0 limit.", chk="run",
      code="v, out = 0.0, []\nfor _ in range(4):\n    out.append(v)\n    v = min(v + 0.5, 1.0)\nprint(out)"),
    Q("h", "A Kalman filter is mainly used to...", "Combine a motion model and noisy sensors", ["Plan a path around walls", "Detect faces in images",
      "Tune PID gains by itself"], "It weighs prediction and measurement by their uncertainty."),
])
QS["s5"] = ("robros", [
    Q("e", "In ROS 2, a node is...", "A process that does one job and talks to others", ["A message type used for camera images", "A network cable between two robots",
      "A Linux user account for the robot"], "Nodes talk over topics, services and actions."),
    Q("e", "Topics in ROS 2 are used for...", "Streams of messages from publishers to subscribers", ["One-off requests that wait for a reply", "Long tasks that send feedback and a result",
      "Storing parameters on disk"], "Services give request-reply; actions handle long tasks with feedback."),
    Q("e", "Which command lists the active topics?", "ros2 topic list", ["ros2 node kill", "colcon list topics", "ros2 launch list"],
      "ros2 topic echo prints the messages on one topic."),
    Q("e", "colcon is used to...", "Build the packages in a ROS 2 workspace", ["Draw robot models in 3D", "Drive the motors directly", "Record camera video"],
      "After building, source install/setup.bash."),
    Q("m", "Which ROS 2 feature fits 'move the arm to a pose and report progress, with the option to cancel'?", "An action", ["A topic", "A parameter",
      "A launch file"], "Actions have a goal, feedback and a result, and can be cancelled."),
    Q("m", "What does rclpy.spin(node) do?", "Keeps the node running and handles callbacks", ["Rotates the robot in place on the spot", "Builds the workspace with colcon",
      "Deletes the node once it is idle"], "Without spinning, subscriptions and timers never fire."),
    Q("m", "tf2 in ROS 2 keeps track of...", "Transforms between coordinate frames over time", ["Battery charge levels for each motor", "Wi-Fi signal strength across the map",
      "The build cache of the workspace"], "For example base_link to camera_link."),
    Q("m", "A URDF file describes...", "A robot's links, joints and shapes", ["The robot's map of a room", "A Python node's callbacks",
      "Network QoS rules"], "RViz and Gazebo use it to show and simulate the robot."),
    Q("h", "A camera publishes with 'best effort' QoS but your subscriber asks for 'reliable'. What happens?", "Incompatible: no messages arrive",
      ["Messages arrive twice as fast as sent", "ROS 2 converts it to reliable", "Only every second message arrives"], "QoS must be compatible; check it with ros2 topic info -v."),
    Q("h", "Why use a launch file?", "To start many nodes with set parameters together", ["To compile C++ code much faster", "To upload code to a microcontroller board",
      "To draw the robot in RViz only"], "It replaces opening many terminals by hand."),
])
QS["s6"] = ("robnav", [
    Q("e", "SLAM stands for...", "Simultaneous localisation and mapping", ["Single laser area measurement", "Slow linear arm motion",
      "Sensor log and memory"], "The robot builds a map and finds itself in it at the same time."),
    Q("e", "Odometry estimates position from...", "Wheel and motion sensor data over time", ["Only GPS satellites overhead", "The camera's colour settings",
      "Wi-Fi signal strength alone"], "It drifts, so it is fused with other sensors."),
    Q("e", "Gazebo is used to...", "Simulate robots and sensors", ["Edit photos and videos of robots", "Write PLC ladder logic for cells", "Charge robot batteries"],
      "Test code safely before real hardware."),
    Q("e", "In Nav2, a costmap shows...", "Where it is cheap or costly to drive", ["The price of the robot parts", "The battery's charge level",
      "The list of ROS topics"], "Obstacles and inflation areas have high cost."),
    Q("m", "What does this BFS print (shortest steps from S to G, 1 = wall)?", "6", ["4", "5", "8"], "The path must go around the wall in the middle column.",
      chk="run", code="from collections import deque\ngrid = [[0, 1, 0],\n        [0, 1, 0],\n        [0, 0, 0]]\nstart, goal = (0, 0), (0, 2)\nq, seen = deque([(start, 0)]), {start}\nwhile q:\n    (r, c), d = q.popleft()\n    if (r, c) == goal:\n        print(d)\n        break\n    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):\n        nr, nc = r + dr, c + dc\n        if 0 <= nr < 3 and 0 <= nc < 3 and grid[nr][nc] == 0 and (nr, nc) not in seen:\n            seen.add((nr, nc))\n            q.append(((nr, nc), d + 1))"),
    Q("m", "A* differs from Dijkstra by...", "A heuristic estimate to the goal", ["Ignoring all obstacles on the map", "Only working on 3D maps", "Searching cells in random order"],
      "A good heuristic explores fewer cells."),
    Q("m", "What does this print (Manhattan heuristic)?", "7", ["5", "25", "3"], "|4 - 0| + |3 - 0| = 7.", chk="run",
      code="def h(a, b):\n    return abs(a[0] - b[0]) + abs(a[1] - b[1])\nprint(h((0, 0), (4, 3)))"),
    Q("m", "AMCL localises a robot using...", "A particle filter on a known map", ["A camera and face detection", "GPS only",
      "A PID loop on the wheels"], "Particles that match the laser scan survive."),
    Q("h", "What does this odometry update print?", "1.0 0.0", ["0.0 1.0", "1.0 1.0", "0.5 0.0"], "Heading 0, speed 0.5 m/s for 2 s moves 1 m along x.",
      chk="run", code="import math\nx = y = th = 0.0\nv, w, dt = 0.5, 0.0, 2.0\nx += v * math.cos(th) * dt\ny += v * math.sin(th) * dt\nth += w * dt\nprint(round(x, 3), round(y, 3))"),
    Q("h", "Why fuse IMU data with wheel odometry?", "The IMU corrects heading when wheels slip", ["The IMU measures position exactly",
      "Wheels cannot measure distance", "It removes the need for a map"], "Each sensor covers the other's weakness."),
])
QS["s7"] = ("robvis", [
    Q("e", "What does camera calibration estimate?", "The lens's focal length, centre and distortion", ["The camera's price, brand and model", "The robot's battery level over time",
      "The wattage of the room lights"], "Needed to turn pixels into real positions."),
    Q("e", "An end effector is...", "The tool at the end of the arm", ["The robot's base plate", "The battery charger", "The safety fence"],
      "Grippers, suction cups and welding torches."),
    Q("e", "MoveIt 2 is used to...", "Plan collision-free arm motions", ["Build maps of rooms with a laser", "Flash firmware to microcontrollers", "Edit URDF colours only"],
      "It handles IK, planning and collision checks."),
    Q("e", "An AprilTag is...", "A printed marker whose pose a camera can find", ["A tag stuck on a motor's nameplate", "A Wi-Fi network name for robots",
      "A type of rotary encoder"], "Used for calibration and simple localisation."),
    Q("m", "What does this print (count of bright pixels)?", "2", ["3", "1", "0"], "Only 200 and 255 are above 127.", chk="run",
      code="import numpy as np\nimg = np.array([[10, 200], [255, 90]])\nprint(int((img > 127).sum()))"),
    Q("m", "What does this print (pinhole projection)?", "320.0", ["32.0", "0.32", "3200.0"], "u = f x X / Z + cx = 500 x 0 / 2 + 320.", chk="run",
      code="f, cx = 500.0, 320.0\nX, Z = 0.0, 2.0\nprint(f * X / Z + cx)"),
    Q("m", "A depth camera gives...", "A distance value for each pixel", ["Only colour with no depth", "Sound from the scene",
      "The robot's joint angles"], "Often turned into a point cloud."),
    Q("m", "Hand-eye calibration finds...", "The camera-to-robot transform", ["The robot's top joint speed", "The camera's frame rate and exposure",
      "The gripper's force limit"], "Needed so a detected object can be picked."),
    Q("h", "What does this print (centre of a detected blob)?", "(1.5, 0.5)", ["(0.5, 1.5)", "(1.0, 1.0)", "(2.0, 1.0)"],
      "White pixels are at columns 1 and 2 of row 0, and columns 1 and 2 of row 1: mean column 1.5, mean row 0.5.", chk="run",
      code="import numpy as np\nmask = np.array([[0, 1, 1], [0, 1, 1], [0, 0, 0]])\nrows, cols = np.nonzero(mask)\nprint((float(cols.mean()), float(rows.mean())))"),
    Q("h", "A camera is at Z = 2 m with focal length 500 px. A 100 px shift in the image is how far in the world?", "0.4 m", ["0.2 m", "4 m", "40 m"],
      "X = shift x Z / f = 100 x 2 / 500.", chk="F(100 * 2, 500)"),
])
QS["s8"] = ("robind", [
    Q("e", "A teach pendant is used to...", "Jog the robot and record points", ["Charge the robot battery", "Weld parts by hand", "Measure floor flatness"],
      "Operators and programmers use it in teach mode."),
    Q("e", "A cobot is...", "A robot designed to work near people", ["A robot with no motors", "A robot that only paints cars", "A remote-controlled toy"],
      "It has force and speed limits, but still needs a risk assessment."),
    Q("e", "Cycle time in a robot cell is...", "Time to finish one part from start to start", ["The robot's age in years", "Time to charge or warm up the robot",
      "Time between two maintenance visits"], "Lower cycle time means more parts per hour."),
    Q("e", "The tool frame (TCP) of a robot is...", "The tool point the robot moves", ["The base of the robot on the floor", "The PLC's IP address",
      "The safety fence corner"], "Set it right or every path will be off."),
    Q("m", "A cell makes one part every 45 s. How many parts in an 8-hour shift with no stops?", "640", ["480", "800", "360"], "8 x 3600 / 45.",
      chk="F(8 * 3600, 45)"),
    Q("m", "In a PLC-robot handshake, the robot usually waits for...", "A 'part ready' signal before it picks", ["The operator to clap",
      "A random timer to expire", "The HMI to change colour"], "Signals like ready, start, busy and done keep both in step."),
    Q("m", "ISO 10218 is about...", "Safety of industrial robots and robot systems", ["Battery charging connectors for AGVs", "Paint colours for robots in plants",
      "Camera lens sizes for vision systems"], "It covers robot and cell design for safety."),
    Q("m", "A light curtain in a robot cell...", "Stops or slows the robot when someone enters", ["Lights up the cell for the cameras", "Charges the robot while it is idle",
      "Counts the parts that pass only"], "Wired into the safety circuit."),
    Q("h", "A cell takes 50 s per part. Removing a 5 s wait raises output per hour by how much?", "8 parts", ["5 parts", "10 parts", "72 parts"],
      "3600 / 45 - 3600 / 50 = 80 - 72 = 8.", chk="F(3600, 45) - F(3600, 50)"),
    Q("h", "Before entering a robot cell to adjust a fixture, you should...", "Stop the robot, lock out power and use the safe mode", ["Slow the robot to half speed and go in",
      "Ask the robot to wait using the HMI", "Enter quickly between cycles"], "Never rely on the robot pausing."),
])
QS["s9"] = ("robproj", [
    Q("e", "Your differential drive robot drifts left when told to go straight. What should you check first?", "Each wheel's encoder and PID gains",
      ["The colour and size of the chassis", "The Wi-Fi password on the board", "The robot's name in the code"], "Unequal wheel speeds cause drift."),
    Q("m", "Your 2-link arm (L1 = 0.3 m, L2 = 0.2 m) gets a target 0.6 m away. What should your IK do?", "Report it as out of reach",
      ["Return any random angles", "Make the links longer in code", "Crash without any message"], "Maximum reach is L1 + L2 = 0.5 m."),
    Q("m", "Your Nav2 robot hits a table edge the laser cannot see. What is a good fix?", "Add a depth camera costmap layer",
      ["Drive faster so it passes the table", "Turn off the costmap layers", "Remove the laser and use odometry"], "Fuse sensors that see the obstacle's height."),
    Q("h", "In your pick-and-place project the gripper misses by 2 cm in one direction every time. Likely cause?", "A camera-to-robot calibration offset",
      ["The robot needs more RAM", "The object is too colourful", "ROS 2 is out of date"], "A constant offset points to a transform error."),
    Q("e", "What makes a robotics project convincing when you share the link?", "Code, a README and a demo video", ["Only a list of tools",
      "A photo of a robot kit box", "A copied tutorial"], "It shows you can build and explain it."),
])

TASKS = {
    "s1": ["Write a NumPy script that rotates and translates a list of 2D points and plots before and after.",
           "Set up Ubuntu, Git and a GitHub repo, and commit a small Python project with a README."],
    "s2": ["Wire a DC motor with an encoder to an Arduino or ESP32 and print speed in rpm every 100 ms.",
           "Make a table of 8 robot sensors and actuators with interface (PWM, I2C, SPI, UART), voltage and a typical use."],
    "s3": ["Write Python FK and IK for a planar 2-link arm and plot its reachable workspace.",
           "Write DH parameters for a 3-joint arm you sketch and compute its end pose for two sets of angles."],
    "s4": ["Simulate a DC motor position loop with PID in Python and plot step responses for 3 sets of gains.",
           "Write a trapezoidal velocity profile generator and plot position, velocity and acceleration."],
    "s5": ["Write a ROS 2 publisher and subscriber in Python, then add a parameter and a launch file.",
           "Write a URDF for a simple 2-wheel robot and show it in RViz with working joints."],
    "s6": ["Run SLAM on a simulated robot in Gazebo and save the map; then navigate to 3 goals with Nav2.",
           "Write an A* planner in Python on a grid map and compare its path with BFS."],
    "s7": ["Detect a coloured object with OpenCV and print its centre in pixels and in metres using your calibration.",
           "Plan a pick-and-place motion with MoveIt 2 for a simulated arm and record a short video."],
    "s8": ["Draw a robot cell layout with fixtures, conveyor, safety fence, light curtain and the PLC-robot signal list.",
           "Break down a robot cycle into steps with times and suggest two ways to cut the cycle time."],
}


if __name__ == "__main__":
    main(ROLE, road, QS, TASKS)
