from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from server.auth import require_admin
from server.db import engine

router = APIRouter()


@router.post("/scans/{scan_id}/approve", dependencies=[Depends(require_admin)])
def approve_scan(scan_id: int):
    params = {"scan": scan_id}

    with engine.begin() as conn:
        machine_id = conn.execute(
            text("SELECT machine_id FROM scans WHERE id = :scan"), params
        ).scalar()
        if machine_id is None:
            raise HTTPException(404, "Scan not found")
        params["machine"] = machine_id

        # same lock as submit_scan, so no new scan can slip in
        conn.execute(text("SELECT id FROM machines WHERE id = :machine FOR UPDATE"), params)

        latest = conn.execute(
            text("SELECT max(id) FROM scans WHERE machine_id = :machine"), params
        ).scalar()
        if scan_id != latest:
            raise HTTPException(409, "Only the latest scan can be approved")

        conn.execute(
            text("""
                INSERT INTO baseline_files (machine_id, path, sha256)
                SELECT :machine, path, sha256 FROM scan_changes
                WHERE scan_id = :scan AND change IN ('NEW', 'MODIFIED')
                ON CONFLICT (machine_id, path) DO UPDATE SET sha256 = EXCLUDED.sha256
            """),
            params,
        )
        conn.execute(
            text("""
                DELETE FROM baseline_files
                WHERE machine_id = :machine AND path IN (
                    SELECT path FROM scan_changes
                    WHERE scan_id = :scan AND change = 'DELETED'
                )
            """),
            params,
        )

    return {"approved_scan_id": scan_id}