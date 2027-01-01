from server.compare import compare


def test_unchanged_files_report_nothing():
    assert compare({"a.txt": "1"}, {"a.txt": "1"}, set()) == []


def test_new_file():
    assert compare({}, {"a.txt": "1"}, set()) == [
        {"path": "a.txt", "change": "NEW", "sha256": "1"}
    ]


def test_modified_file():
    assert compare({"a.txt": "1"}, {"a.txt": "2"}, set()) == [
        {"path": "a.txt", "change": "MODIFIED", "sha256": "2"}
    ]


def test_deleted_file():
    assert compare({"a.txt": "1"}, {}, set()) == [
        {"path": "a.txt", "change": "DELETED", "sha256": None}
    ]


def test_unreadable_file_is_not_reported_as_deleted():
    assert compare({"a.txt": "1"}, {}, {"a.txt"}) == [
        {"path": "a.txt", "change": "UNREADABLE", "sha256": None}
    ]