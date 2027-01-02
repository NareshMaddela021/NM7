import json, sys
new = json.load(open("metrics.json"))
old = json.load(open("live_metrics.json"))
fails = []
if new["error"] > 4: fails.append(f"error {new['error']} is above the limit 4")
if new["error"] > old["error"] + 0.1: fails.append(f"error {new['error']} is worse than live {old['error']}")
if new["worst"] > 15: fails.append(f"worst answer {new['worst']} is above 15")
for name, e in new["by_group"].items():
    if e > 5: fails.append(f"group {name}: error {e} is above 5")
for f in fails: print("FAIL", f)
print("gate closed" if fails else "gate open")
sys.exit(1 if fails else 0)
