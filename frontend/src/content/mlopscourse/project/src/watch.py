import sys, json, pandas as pd, numpy as np
ref = pd.read_csv("data/flats.csv"); today = pd.read_csv(sys.argv[1])
def psi(a, b):
    e = np.quantile(a, np.linspace(0, 1, 6)); e[0], e[-1] = -1e9, 1e9
    p = np.histogram(a, e)[0] / len(a); q = (np.histogram(b, e)[0] / len(b)).clip(1e-4)
    return float(((q - p) * np.log(q / p)).sum())
hit = []
for c in ["size", "metro_km", "age"]:
    s = psi(ref[c], today[c]); mark = "ALERT" if s > 0.2 else "watch" if s > 0.1 else "ok"
    print(f"{c:9} PSI {s:.2f}  {mark}")
    if s > 0.2: hit.append(c)
if "size" in hit and today["size"].median() < 300: print("first check: is size in square metres?")
print("rows", len(today), "| missing", int(today.isna().sum().sum()))
sys.exit(1 if hit else 0)
