from contextlib import asynccontextmanager
import joblib, pandas as pd, time, logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

class Flat(BaseModel):
    size: float = Field(ge=300, le=5000, description="square feet")
    metro_km: float = Field(ge=0, le=50)
    age: int = Field(ge=0, le=100)

box = {}

@asynccontextmanager
async def start(app):
    box["model"] = joblib.load("models/model.joblib")
    yield

app = FastAPI(lifespan=start)

@app.get("/health")
def health():
    return {"ok": "model" in box}

@app.post("/predict")
def predict(f: Flat):
    x = pd.DataFrame([f.model_dump()])
    return {"price_lakh": round(float(box["model"].predict(x)[0]), 1), "version": "1"}
