import sys, yaml, joblib, pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

def train(cfg):
    df = pd.read_csv(cfg["data"])
    X, y = df[cfg["features"]], df["price"]
    a, b, c, d = train_test_split(X, y, test_size=cfg["test_size"], random_state=cfg["seed"])
    m = LinearRegression().fit(a, c)
    err = abs(m.predict(b) - d).mean()
    joblib.dump(m, cfg["model_path"])
    return m, err

if __name__ == "__main__":
    cfg = yaml.safe_load(open(sys.argv[1] if len(sys.argv) > 1 else "config.yaml"))
    print("error", round(train(cfg)[1], 2), "lakh")
