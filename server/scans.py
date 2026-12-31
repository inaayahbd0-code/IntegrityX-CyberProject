from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import text

from server.auth import current_machine
from server.compare import compare
from server.db import engine

router = APIRouter()

Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class ScanIn(BaseModel):
    scan_key: UUID
    files: dict[str, Sha256] = Field(max_length=10_000)
    unreadable: set[str] = Field(default_factory=set, max_length=10_000)

    @model_validator(mode="after")
    def no_overlap(self):
        if self.files.keys() & self.unreadable:
            raise ValueError("a path cannot be both hashed and unreadable")
        return self


@router.post("/scans", status_code=201)
def submit_scan(body: ScanIn, machine_id: int = Depends(current_machine)):
    params = {"machine": machine_id, "key": body.scan_key}

    with engine.begin() as conn:
        # one scan at a time per machine
        conn.execute(text("SELECT id FROM machines WHERE id = :machine FOR UPDATE"), params)

        scan_id = conn.execute(
            text("SELECT id FROM scans WHERE machine_id = :machine AND scan_key = :key"),
            params,
        ).scalar()

        if scan_id is None:
            is_first = conn.execute(
                text("SELECT 1 FROM scans WHERE machine_id = :machine LIMIT 1"), params
            ).scalar() is None

            scan_id = conn.execute(
                text("INSERT INTO scans (machine_id, scan_key) "
                     "VALUES (:machine, :key) RETURNING id"),
                params,
            ).scalar_one()

            if is_first:
                baseline = body.files
                if baseline:
                    conn.execute(
                        text("INSERT INTO baseline_files (machine_id, path, sha256) "
                             "VALUES (:machine, :path, :sha256)"),
                        [{"machine": machine_id, "path": p, "sha256": h}
                         for p, h in baseline.items()],
                    )
            else:
                baseline = dict(conn.execute(
                    text("SELECT path, sha256 FROM baseline_files "
                         "WHERE machine_id = :machine"),
                    params,
                ).all())

            changes = compare(baseline, body.files, body.unreadable)
            if changes:
                conn.execute(
                    text("INSERT INTO scan_changes (scan_id, path, change, sha256) "
                         "VALUES (:scan, :path, :change, :sha256)"),
                    [{"scan": scan_id, **c} for c in changes],
                )

        rows = conn.execute(
            text("SELECT path, change, sha256 FROM scan_changes "
                 "WHERE scan_id = :scan ORDER BY path"),
            {"scan": scan_id},
        ).mappings().all()

    return {"scan_id": scan_id, "changes": [dict(r) for r in rows]}