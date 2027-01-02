import sys, glob, pandas as pd, mlflow
from mlflow import MlflowClient
from sklearn.linear_model import LinearRegression

F = ["size", "metro_km", "age"]
mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("flat-retrain")
NAME = "flat-price-auto"

def step(text): print(">", text)
def stop(text): print("> STOP:", text); sys.exit(1)

# 1 collect: the last 4 months of sales
files = sorted(glob.glob(sys.argv[1] + "/*.csv"))[-4:]
new = [pd.read_csv(f) for f in files]
step(f"1 collect   {len(files)} months, {sum(map(len, new))} flats")

# 2 check
d = pd.concat(new)
bad = ~(d["size"].between(300, 5000) & d["price"].between(5, 500))
if bad.mean() > 0.02: stop(f"2 check     {bad.mean():.0%} bad rows")
step(f"2 check     {bad.sum()} bad rows")

# 3 train on 3 months, test on the newest
train = pd.concat(new[:-1]); test = new[-1]
with mlflow.start_run() as run:
    m = LinearRegression().fit(train[F], train["price"])
    err = abs(test["price"] - m.predict(test[F])).mean()
    mlflow.log_metric("error", err)
    mlflow.sklearn.log_model(m, name="model")
step(f"3 train     new model error {err:.2f}")

# 4 gate: compare with the live model on the SAME newest month
c = MlflowClient()
try:
    live = mlflow.sklearn.load_model(f"models:/{NAME}@live")
    old = abs(test["price"] - live.predict(test[F])).mean()
    step(f"4 gate      live model error {old:.2f}")
    if err > old - 0.05: stop("new is not better, keep the live model")
except mlflow.exceptions.MlflowException:
    step("4 gate      no live model yet")

# 5 publish
v = mlflow.register_model(f"runs:/{run.info.run_id}/model", NAME).version
c.set_registered_model_alias(NAME, "live", v)
step(f"5 publish   version {v} is live")
