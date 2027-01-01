# IntegrityX
![Tests](https://github.com/inaayahbd0-code/IntegrityX-CyberProject/actions/workflows/tests.yml/badge.svg)

A backend service for file integrity monitoring. Machines submit SHA-256 hashes of their files, and the API reports what differs from an admin-approved baseline.

**Live API docs:** https://integrityx-cyberproject.onrender.com/docs

The service runs on a free tier, so the first request after 15 minutes of inactivity can take about a minute.

## Features
- Per-machine API keys, stored only as SHA-256 hashes
- Separate admin token for registering machines and approving scans
- Detects `NEW`, `MODIFIED`, `DELETED` and `UNREADABLE` files
- Idempotent scan submission: retrying with the same `scan_key` returns the saved result
- Row locking so scans from one machine are processed one at a time
- Only the latest scan can be approved
- Command-line agent that scans a folder and reports changes

## Tech stack
Python, FastAPI, PostgreSQL (Neon), SQLAlchemy, Pydantic, Render

## How it works
1. An admin registers a machine and receives its API key.
2. The machine's first scan becomes the baseline.
3. Later scans are compared with the baseline.
4. An admin approves expected changes, which updates the baseline.

## API

| Endpoint | Auth header | Purpose |
|---|---|---|
| `GET /health` | none | Check the app and database |
| `POST /machines` | `X-Admin-Token` | Register a machine |
| `GET /me` | `X-API-Key` | Check a machine key |
| `POST /scans` | `X-API-Key` | Submit a scan and get changes |
| `POST /scans/{scan_id}/approve` | `X-Admin-Token` | Approve the latest scan |

Example body for `POST /scans`:

```json
{
  "scan_key": "11111111-1111-1111-1111-111111111111",
  "files": {"config.ini": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
  "unreadable": []
}
```
## Run the agent
`agent.py` hashes every file in a folder and sends the result to the API. It needs no extra packages.

Register a machine through the API first (use the admin token), then set its key.

```powershell
$env:INTEGRITYX_API_KEY = "your-machine-key"
python agent.py C:\path\to\folder
```
## Run with Docker
```bash
docker compose up --build
```
Open http://localhost:8000/docs and use `local-dev-token` as the admin token. This token is for local use only.

## Run locally
```bash
git clone https://github.com/inaayahbd0-code/IntegrityX-CyberProject.git
cd IntegrityX-CyberProject
pip install -r requirements.txt
```

Create the tables by running `schema.sql` on an empty PostgreSQL database. Then add a `.env` file:

```
Set the DATABASE_URL and ADMIN_TOKEN environment variables, for example in a .env file.
```

`server/db.py` loads this file. Start the server:

```bash
uvicorn server.main:app --reload
```
