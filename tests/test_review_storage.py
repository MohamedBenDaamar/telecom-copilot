import json
import sqlite3
import pytest
from scripts.review_server import snapshot


def test_restart_stale_tab_and_recovery(tmp_path):
    db = tmp_path / "review.sqlite3"
    assert snapshot(db) == (0, None)
    doc = {"version": "telecom.relecture.20261225.v1", "rows": {"SMS-01": {"answer": "A"}}}
    one = json.dumps(doc)
    assert snapshot(db, 0, one) == (1, one)
    assert snapshot(db, 1, one) == snapshot(db) == (1, one)
    with pytest.raises(ValueError):
        snapshot(db, 0, one)
    with pytest.raises(ValueError):
        snapshot(db, 1, "{}")
    doc["rows"] = {}
    assert snapshot(db, 1, json.dumps(doc))[0] == 2
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT state FROM revisions WHERE id=1").fetchone()[0] == one
