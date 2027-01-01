import os
import uuid

import pytest

TEST_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_URL:
    pytest.skip("TEST_DATABASE_URL is not set", allow_module_level=True)

# refuse to run against anything that isn't a test database
if not TEST_URL.split("?")[0].endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to a database ending in _test")


os.environ["DATABASE_URL"] = TEST_URL
os.environ["ADMIN_TOKEN"] = "test-admin-token"

from fastapi.testclient import TestClient

from server.main import app

client = TestClient(app)
ADMIN = {"X-Admin-Token": "test-admin-token"}
OLD, NEW = "a" * 64, "b" * 64


@pytest.fixture
def machine():
    """Register a fresh machine and return its auth header."""
    response = client.post("/machines", json={"name": "test"}, headers=ADMIN)
    assert response.status_code == 201
    return {"X-API-Key": response.json()["api_key"]}


def scan(machine, digest, key=None):
    body = {"scan_key": key or str(uuid.uuid4()), "files": {"config.ini": digest}}
    response = client.post("/scans", json=body, headers=machine)
    assert response.status_code == 201
    return response.json()


def approve(scan_id):
    return client.post(f"/scans/{scan_id}/approve", headers=ADMIN)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_wrong_admin_token_is_rejected():
    response = client.post("/machines", json={"name": "x"},
                           headers={"X-Admin-Token": "wrong"})
    assert response.status_code == 401


def test_wrong_api_key_is_rejected():
    assert client.get("/me", headers={"X-API-Key": "wrong"}).status_code == 401


def test_first_scan_becomes_the_baseline(machine):
    assert scan(machine, OLD)["changes"] == []


def test_change_is_reported_until_approved(machine):
    scan(machine, OLD)
    changed = scan(machine, NEW)
    assert changed["changes"][0]["change"] == "MODIFIED"
    assert scan(machine, NEW)["changes"][0]["change"] == "MODIFIED"

    latest = scan(machine, NEW)
    assert approve(latest["scan_id"]).status_code == 200
    assert scan(machine, NEW)["changes"] == []


def test_only_the_latest_scan_can_be_approved(machine):
    first = scan(machine, OLD)
    scan(machine, NEW)
    assert approve(first["scan_id"]).status_code == 409


def test_retrying_a_scan_does_not_duplicate_it(machine):
    key = str(uuid.uuid4())
    assert scan(machine, OLD, key)["scan_id"] == scan(machine, OLD, key)["scan_id"]
