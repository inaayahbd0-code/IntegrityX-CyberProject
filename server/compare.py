def compare(baseline: dict, files: dict, unreadable: set) -> list[dict]:
    """List how a scan differs from the approved baseline."""
    changes = []
    for path, digest in files.items():
        if path not in baseline:
            changes.append({"path": path, "change": "NEW", "sha256": digest})
        elif baseline[path] != digest:
            changes.append({"path": path, "change": "MODIFIED", "sha256": digest})
    for path in baseline.keys() - files.keys() - unreadable:
        changes.append({"path": path, "change": "DELETED", "sha256": None})
    for path in unreadable:
        changes.append({"path": path, "change": "UNREADABLE", "sha256": None})
    return changes