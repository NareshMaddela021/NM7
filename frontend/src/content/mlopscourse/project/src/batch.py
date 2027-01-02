import sys, os, datetime, joblib, pandas as pd
src, out = sys.argv[1], sys.argv[2]
model = joblib.load("models/model.joblib")
df = pd.read_csv(src)
cols = ["size", "metro_km", "age"]
good = df["size"].between(300, 5000) & df["metro_km"].between(0, 50) & df["age"].between(0, 100)
df[~good].to_csv(out + ".rejected.csv", index=False)
ok = df[good].copy()
if len(ok) < 0.95 * len(df):
    sys.exit("too many bad rows, stop")
ok["price_lakh"] = model.predict(ok[cols]).round(1)
ok["model"] = "1"
ok["made_on"] = datetime.date.today().isoformat()
ok.to_csv(out + ".tmp", index=False)
os.replace(out + ".tmp", out)
print(len(df), "read,", len(ok), "priced,", len(df) - len(ok), "rejected")
