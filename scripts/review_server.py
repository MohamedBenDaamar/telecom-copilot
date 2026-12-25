"""Loopback-only reviewer with versioned SQLite backups outside tracked data."""

import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/cache/review/history.sqlite3"
HOST = "127.0.0.1:18771"


def snapshot(path, expected=None, body=None):
    path.parent.mkdir(exist_ok=True, parents=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY, state TEXT NOT NULL, saved_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        db.execute("BEGIN IMMEDIATE")
        version, raw = db.execute(
            "SELECT id,state FROM revisions ORDER BY id DESC LIMIT 1"
        ).fetchone() or (0, None)
        if body is None:
            return version, raw
        if expected != version:
            raise ValueError("Another tab has newer decisions")
        value = json.loads(body)
        if (
            not isinstance(value, dict)
            or value.get("version") != "telecom.relecture.20261225.v1"
            or not isinstance(value.get("rows"), dict)
        ):
            raise ValueError("Invalid review")
        if raw != body:
            version = db.execute("INSERT INTO revisions(state) VALUES (?)", (body,)).lastrowid
        return version, body


class Review(BaseHTTPRequestHandler):
    # Browsers may open a spare connection before requesting the page.
    timeout = 10

    def respond(self, status, body, content_type="text/plain"):
        data = str(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != HOST:
            return self.respond(404, "")
        version, state = snapshot(DB)
        page = (ROOT / "docs/review/Evaluer.html").read_text()
        initial = json.dumps(dict(version=version, state=state)).replace("<", "\\u003c")
        self.respond(
            200, page.replace("<script>", f"<script>window.reviewBackup={initial};", 1), "text/html"
        )

    def do_POST(self):
        if (
            self.path != "/backup"
            or self.headers.get("Host") != HOST
            or self.headers.get("Origin") != "http://" + HOST
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.respond(403, "")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 512000:
                return self.respond(413, "")
            version, _ = snapshot(
                DB, int(self.headers.get("If-Match", "-1")), self.rfile.read(length).decode()
            )
            self.respond(200, version)
        except ValueError:
            self.respond(409, "")


def review_server(*, bind_and_activate=True):
    return ThreadingHTTPServer(("127.0.0.1", 18771), Review, bind_and_activate=bind_and_activate)


if __name__ == "__main__":
    with review_server() as server:
        snapshot(DB)
        print(f"Relecture prête sur http://{HOST}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
