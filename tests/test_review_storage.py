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


def test_idle_browser_connection_does_not_block_form_or_backup(tmp_path, monkeypatch):
    import socket
    from http.client import HTTPResponse
    from concurrent.futures import ThreadPoolExecutor
    from scripts import review_server as review

    monkeypatch.setattr(review, "DB", tmp_path / "review.sqlite3")
    monkeypatch.setattr(review.ThreadingHTTPServer, "address_family", socket.AF_UNIX)
    address = ("127.0.0.1", 12345)
    with review.review_server(bind_and_activate=False) as server, ThreadPoolExecutor(1) as accept:

        def request(method, path, body=b""):
            client, peer = socket.socketpair()
            with client:
                client.settimeout(2)
                accept.submit(server.process_request, peer, address)
                client.sendall(
                    (
                        f"{method} {path} HTTP/1.0\r\nHost: {review.HOST}\r\n"
                        f"Origin: http://{review.HOST}\r\nContent-Type: application/json\r\n"
                        f"If-Match: 0\r\nContent-Length: {len(body)}\r\n\r\n"
                    ).encode()
                    + body
                )
                with HTTPResponse(client) as response:
                    response.begin()
                    return response.status, response.read()

        idle, peer = socket.socketpair()
        with idle:
            accept.submit(server.process_request, peer, address)
            status, page = request("GET", "/")
            assert status == 200 and b"window.reviewBackup=" in page
            draft = b'{"version":"telecom.relecture.20261225.v1","rows":{}}'
            assert request("POST", "/backup", draft) == (200, b"1")
            assert request("POST", "/backup", draft)[0] == 409
            assert snapshot(review.DB) == (1, draft.decode())
