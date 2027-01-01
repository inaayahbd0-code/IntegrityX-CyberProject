CREATE TABLE machines (
    id           SERIAL PRIMARY KEY,
    name         TEXT NOT NULL,
    api_key_hash TEXT NOT NULL UNIQUE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- what you have approved as correct
CREATE TABLE baseline_files (
    machine_id INT  NOT NULL REFERENCES machines(id),
    path       TEXT NOT NULL,
    sha256     CHAR(64) NOT NULL,
    PRIMARY KEY (machine_id, path)
);

-- every scan an agent sends
CREATE TABLE scans (
    id         SERIAL PRIMARY KEY,
    machine_id INT  NOT NULL REFERENCES machines(id),
    scan_key   UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (machine_id, scan_key)
);

-- how a scan differed from the baseline
CREATE TABLE scan_changes (
    scan_id INT  NOT NULL REFERENCES scans(id),
    path    TEXT NOT NULL,
    change  TEXT NOT NULL CHECK (change IN ('NEW','MODIFIED','DELETED','UNREADABLE')),
    sha256  CHAR(64),
    PRIMARY KEY (scan_id, path)
);