from fastapi import FastAPI
from sqlalchemy import text

from server.db import engine

app = FastAPI(title="IntegrityX")


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}