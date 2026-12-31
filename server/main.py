import secrets

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field
from sqlalchemy import text

from server.auth import current_machine, hash_key, require_admin
from server.db import engine
from server.scans import router
from server.approve import router as approve_router


app = FastAPI(title="IntegrityX")
app.include_router(router)
app.include_router(approve_router)



class MachineIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post("/machines", status_code=201, dependencies=[Depends(require_admin)])
def register_machine(body: MachineIn):
    key = secrets.token_urlsafe(32)
    query = text(
        "INSERT INTO machines (name, api_key_hash) VALUES (:name, :hash) RETURNING id"
    )
    with engine.begin() as conn:
        machine_id = conn.execute(
            query, {"name": body.name, "hash": hash_key(key)}
        ).scalar_one()
    return {"id": machine_id, "api_key": key}


@app.get("/me")
def me(machine_id: int = Depends(current_machine)):
    return {"machine_id": machine_id}