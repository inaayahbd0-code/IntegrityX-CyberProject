import hashlib
import os
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader
from sqlalchemy import text

from server.db import engine

admin_header = APIKeyHeader(name="X-Admin-Token", scheme_name="AdminToken")
machine_header = APIKeyHeader(name="X-API-Key", scheme_name="MachineKey")


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def require_admin(token: str = Depends(admin_header)):
    if not secrets.compare_digest(token.encode(), os.environ["ADMIN_TOKEN"].encode()):
        raise HTTPException(401, "Invalid admin token")


def current_machine(key: str = Depends(machine_header)) -> int:
    query = text("SELECT id FROM machines WHERE api_key_hash = :hash")
    with engine.connect() as conn:
        machine_id = conn.execute(query, {"hash": hash_key(key)}).scalar()
    if machine_id is None:
        raise HTTPException(401, "Invalid API key")
    return machine_id