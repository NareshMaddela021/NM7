import sys; sys.path.insert(0, "src")
from fastapi.testclient import TestClient
from app import app
OK = dict(size=1200, metro_km=2, age=5)
BAD = dict(size="big", metro_km=2, age=5)

def test_api():
    with TestClient(app) as c:
        r = c.post("/predict", json=OK)
        assert r.status_code == 200
        assert 60 < r.json()["price_lakh"] < 80

        r = c.post("/predict", json=BAD)
        assert r.status_code == 422
