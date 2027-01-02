import pandas as pd, yaml, sys
sys.path.insert(0, "src")
from train import train

cfg = yaml.safe_load(open("config.yaml"))
df = pd.read_csv(cfg["data"])
model, err = train(cfg)

def price(size, metro_km=2, age=5):
    return model.predict(pd.DataFrame([dict(size=size, metro_km=metro_km, age=age)]))[0]

def test_size_makes_sense():
    assert df["size"].between(300, 5000).all()

def test_price_is_in_lakh():
    assert df["price"].between(5, 500).all()

def test_nothing_missing():
    assert df.isna().sum().sum() == 0

def test_bigger_costs_more():
    assert price(1500) > price(1000)

def test_error_is_small():
    assert err < 4
