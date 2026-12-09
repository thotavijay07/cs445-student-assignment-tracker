"""Local Student Assignment Tracker prototype for the CS445 final demo."""

from __future__ import annotations

import hashlib
import hmac
import html
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Iterator
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


BASE = Path(__file__).resolve().parent
DEFAULT_DB = BASE / "tracker.sqlite3"
SESSION_HOURS = 8


class TrackerHTTPServer(ThreadingHTTPServer):
    request_queue_size = 128


@contextmanager
def connect(db_path: Path) -> Iterator[sqlite3.Connection]:
    db = sqlite3.connect(db_path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return f"{salt.hex()}:{digest.hex()}"


def password_matches(password: str, stored: str) -> bool:
    salt_hex, _ = stored.split(":", 1)
    return hmac.compare_digest(password_hash(password, bytes.fromhex(salt_hex)), stored)


def init_db(db_path: Path = DEFAULT_DB) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(id),
                expires_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY,
                owner_id INTEGER NOT NULL REFERENCES students(id),
                title TEXT NOT NULL,
                course TEXT NOT NULL,
                due_at TEXT NOT NULL,
                time_zone TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK(status IN ('Pending', 'Completed'))
            );
            CREATE INDEX IF NOT EXISTS idx_assignments_owner_status_due
                ON assignments(owner_id, status, due_at);
            """
        )
        for email, password in [
            ("demo@example.com", "DemoPass123!"),
            ("other@example.com", "OtherPass123!"),
        ]:
            db.execute(
                "INSERT OR IGNORE INTO students(email, password_hash) VALUES (?, ?)",
                (email, password_hash(password)),
            )


CSS = """
<style>
*{box-sizing:border-box}body{font-family:Arial,sans-serif;margin:0;background:#f4f7f8;color:#163044}
header{background:#10263a;color:white;padding:18px max(24px,calc((100% - 1000px)/2))}
header strong{font-size:22px}nav{display:flex;gap:20px;margin-top:14px;align-items:center}
a{color:#0b827b}header a{color:#c9f3ec}main{max-width:1000px;margin:32px auto;padding:0 24px}
.panel{background:white;border:1px solid #d8e3e6;border-radius:10px;padding:26px;margin-bottom:20px}
h1{font-size:30px;margin:0 0 10px}h2{font-size:21px;margin:0 0 16px}
p{line-height:1.5}.muted{color:#617584}.flash{background:#e5f5ef;border-left:5px solid #0b9188;padding:14px}
.error{color:#a3272a;font-size:14px;margin:5px 0 0}label{display:block;font-weight:bold;margin:16px 0 6px}
input,select{width:100%;padding:11px;border:1px solid #aabec6;border-radius:5px;font:inherit}
button,.button{display:inline-block;background:#0b827b;color:white;border:0;border-radius:5px;padding:11px 18px;
font:inherit;font-weight:bold;cursor:pointer;text-decoration:none}button:hover,.button:hover{background:#086f69}
.inline{display:inline}.inline button{padding:5px 9px;font-size:14px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:0 18px}.toolbar{display:flex;gap:12px;align-items:end}
.toolbar>*{flex:1}.toolbar button{flex:0 0 auto}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:13px 8px;border-bottom:1px solid #e0e9ec}
th{color:#526879;font-size:14px}.overdue{color:#a3272a;font-weight:bold}
@media(max-width:700px){.grid,.toolbar{display:block}table{font-size:14px}th,td{padding:8px 4px}}
</style>
"""


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


class TrackerHandler(BaseHTTPRequestHandler):
    db_path = DEFAULT_DB

    def log_message(self, format: str, *args: object) -> None:
        # Avoid logging cookies, credentials, and student coursework.
        print(f"{self.address_string()} - {format % args}")

    def send_html(self, body: str, status: HTTPStatus = HTTPStatus.OK,
                  headers: dict[str, str] | None = None) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location: str, headers: dict[str, str] | None = None) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()

    def page(self, title: str, content: str, user: sqlite3.Row | None = None) -> str:
        nav = (
            '<nav><a href="/upcoming">Upcoming</a><a href="/new">New assignment</a>'
            '<form class="inline" action="/logout" method="post"><button>Sign out</button></form></nav>'
            if user else ""
        )
        return (
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)} · Student Assignment Tracker</title>{CSS}'
            f'<header><strong>Student Assignment Tracker</strong>{nav}</header>'
            f'<main>{content}</main></html>'
        )

    def form_data(self) -> dict[str, str]:
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 20_000)
        except ValueError:
            length = 0
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        return {key: values[0] for key, values in parse_qs(raw, keep_blank_values=True).items()}

    def session_token(self) -> str | None:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except Exception:
            return None
        item = cookie.get("tracker_session")
        return item.value if item else None

    def current_user(self) -> sqlite3.Row | None:
        token = self.session_token()
        if not token:
            return None
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with connect(self.db_path) as db:
            return db.execute(
                """SELECT students.id, students.email FROM sessions
                JOIN students ON students.id=sessions.student_id
                WHERE sessions.token_hash=? AND sessions.expires_at>?
                AND students.enabled=1""",
                (token_hash, datetime.now(timezone.utc).isoformat()),
            ).fetchone()

    def require_user(self) -> sqlite3.Row | None:
        user = self.current_user()
        if not user:
            self.redirect("/login")
        return user

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/":
            self.redirect("/upcoming" if self.current_user() else "/login")
        elif path == "/login":
            self.show_login()
        elif path == "/new":
            user = self.require_user()
            if user:
                self.show_new(user, {}, {})
        elif path == "/upcoming":
            user = self.require_user()
            if user:
                self.show_upcoming(user, parse_qs(parsed.query))
        elif path == "/health":
            self.send_html("ok")
        else:
            self.send_html(self.page("Not found", "<h1>Page not found</h1>"),
                           HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        data = self.form_data()
        if path == "/login":
            self.handle_login(data)
        elif path == "/logout":
            self.handle_logout()
        elif path == "/assignments":
            user = self.require_user()
            if user:
                self.handle_create(user, data)
        elif path.startswith("/assignments/") and path.endswith("/status"):
            user = self.require_user()
            if user:
                self.handle_status(user, path, data)
        else:
            self.send_html(self.page("Not found", "<h1>Page not found</h1>"),
                           HTTPStatus.NOT_FOUND)

    def show_login(self, error: str = "") -> None:
        alert = f'<p class="error">{esc(error)}</p>' if error else ""
        body = (
            '<div class="panel" style="max-width:520px;margin:auto"><h1>Sign in</h1>'
            '<p class="muted">Use a local demo account.</p>'
            f'{alert}<form method="post" action="/login">'
            '<label>Email</label><input name="email" type="email" required>'
            '<label>Password</label><input name="password" type="password" required>'
            '<p><button>Sign in</button></p></form></div>'
        )
        self.send_html(self.page("Sign in", body))

    def handle_login(self, data: dict[str, str]) -> None:
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        with connect(self.db_path) as db:
            user = db.execute(
                "SELECT * FROM students WHERE email=? AND enabled=1", (email,)
            ).fetchone()
            if not user or not password_matches(password, user["password_hash"]):
                self.show_login("Invalid email or password.")
                return
            token = secrets.token_urlsafe(32)
            db.execute(
                "INSERT INTO sessions(token_hash,student_id,expires_at) VALUES(?,?,?)",
                (hashlib.sha256(token.encode()).hexdigest(), user["id"],
                 (datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)).isoformat()),
            )
        self.redirect("/upcoming", {
            "Set-Cookie": f"tracker_session={token}; HttpOnly; SameSite=Lax; Path=/; Max-Age={SESSION_HOURS * 3600}"
        })

    def handle_logout(self) -> None:
        token = self.session_token()
        if token:
            with connect(self.db_path) as db:
                db.execute("DELETE FROM sessions WHERE token_hash=?",
                           (hashlib.sha256(token.encode()).hexdigest(),))
        self.redirect("/login", {
            "Set-Cookie": "tracker_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
        })

    def show_new(self, user: sqlite3.Row, values: dict[str, str],
                 errors: dict[str, str]) -> None:
        def field(label: str, name: str, kind: str = "text",
                  extra: str = "") -> str:
            error = f'<p class="error">{esc(errors[name])}</p>' if name in errors else ""
            return (
                f'<div><label for="{name}">{label}</label>'
                f'<input id="{name}" name="{name}" type="{kind}" '
                f'value="{esc(values.get(name, ""))}" {extra}>{error}</div>'
            )
        body = (
            '<div class="panel"><h1>New assignment</h1>'
            '<p class="muted">All four fields are required (FR-05, UC-02).</p>'
            '<form method="post" action="/assignments"><div class="grid">'
            + field("Title", "title", extra="maxlength=200")
            + field("Course", "course", extra="maxlength=100")
            + field("Due date and time", "due", "datetime-local")
            + field("Time zone", "time_zone", extra='placeholder="America/Chicago"')
            + '</div><p><button>Save assignment</button></p></form></div>'
        )
        self.send_html(self.page("New assignment", body, user),
                       HTTPStatus.BAD_REQUEST if errors else HTTPStatus.OK)

    def handle_create(self, user: sqlite3.Row, data: dict[str, str]) -> None:
        values = {key: data.get(key, "").strip()
                  for key in ("title", "course", "due", "time_zone")}
        errors = {key: f"{label} is required."
                  for key, label in [
                      ("title", "Title"), ("course", "Course"),
                      ("due", "Due date and time"), ("time_zone", "Time zone")
                  ] if not values[key]}
        if not errors:
            if len(values["title"]) > 200 or len(values["course"]) > 100:
                errors["title"] = "Title or course is too long."
            try:
                zone = ZoneInfo(values["time_zone"])
                local = datetime.fromisoformat(values["due"])
                if local.tzinfo is not None:
                    raise ValueError("Local date/time required")
                due_at = local.replace(tzinfo=zone).astimezone(timezone.utc).isoformat()
            except (ValueError, ZoneInfoNotFoundError):
                errors["due"] = "Enter a valid due date/time and IANA time zone."
        if errors:
            self.show_new(user, values, errors)
            return
        with connect(self.db_path) as db:
            db.execute(
                """INSERT INTO assignments
                (owner_id,title,course,due_at,time_zone,status)
                VALUES(?,?,?,?,?,'Pending')""",
                (user["id"], values["title"], values["course"],
                 due_at, values["time_zone"]),
            )
        self.redirect("/upcoming?created=1")

    def show_upcoming(self, user: sqlite3.Row, query: dict[str, list[str]]) -> None:
        course = query.get("course", [""])[0].strip()
        status = query.get("status", ["Pending"])[0]
        if status not in ("Pending", "Completed"):
            status = "Pending"
        params: list[object] = [user["id"], status]
        sql = "SELECT * FROM assignments WHERE owner_id=? AND status=?"
        if course:
            sql += " AND course=?"
            params.append(course)
        sql += " ORDER BY due_at ASC"
        with connect(self.db_path) as db:
            rows = db.execute(sql, params).fetchall()
            courses = [
                row["course"] for row in db.execute(
                    "SELECT DISTINCT course FROM assignments WHERE owner_id=? ORDER BY course",
                    (user["id"],),
                )
            ]
        opts = '<option value="">All courses</option>' + "".join(
            f'<option value="{esc(c)}" {"selected" if c == course else ""}>{esc(c)}</option>'
            for c in courses
        )
        status_opts = "".join(
            f'<option value="{s}" {"selected" if s == status else ""}>{s}</option>'
            for s in ("Pending", "Completed")
        )
        now = datetime.now(timezone.utc)
        items = ""
        for row in rows:
            due = datetime.fromisoformat(row["due_at"])
            local = due.astimezone(ZoneInfo(row["time_zone"]))
            overdue = status == "Pending" and due < now
            badge = '<span class="overdue">Overdue</span>' if overdue else esc(status)
            next_status = "Completed" if status == "Pending" else "Pending"
            action = (
                f'<form class="inline" action="/assignments/{row["id"]}/status" method="post">'
                f'<input type="hidden" name="status" value="{next_status}">'
                f'<button>Mark {next_status}</button></form>'
            )
            items += (
                f'<tr><td>{esc(row["title"])}</td><td>{esc(row["course"])}</td>'
                f'<td>{esc(local.strftime("%d %b %Y, %H:%M"))} '
                f'({esc(row["time_zone"])})</td><td>{badge}</td><td>{action}</td></tr>'
            )
        if not items:
            items = '<tr><td colspan="5">No matching assignments.</td></tr>'
        flash = '<p class="flash">Assignment saved.</p>' if "created" in query else ""
        body = (
            '<div class="panel"><h1>Upcoming assignments</h1>'
            '<p class="muted">Your assignments appear in due-date order. '
            'Overdue is a display label for late Pending work.</p>'
            f'{flash}<form class="toolbar" method="get" action="/upcoming">'
            f'<div><label>Course</label><select name="course">{opts}</select></div>'
            f'<div><label>Status</label><select name="status">{status_opts}</select></div>'
            '<button>Filter</button></form></div>'
            '<div class="panel"><h2>Assignment list</h2>'
            '<table><thead><tr><th>Title</th><th>Course</th><th>Due</th>'
            '<th>Status</th><th>Action</th></tr></thead>'
            f'<tbody>{items}</tbody></table></div>'
        )
        self.send_html(self.page("Upcoming", body, user))

    def handle_status(self, user: sqlite3.Row, path: str,
                      data: dict[str, str]) -> None:
        try:
            assignment_id = int(path.split("/")[2])
        except (ValueError, IndexError):
            self.send_html(self.page("Not found", "<h1>Assignment not found</h1>", user),
                           HTTPStatus.NOT_FOUND)
            return
        status = data.get("status", "")
        if status not in ("Pending", "Completed"):
            self.send_html(self.page("Invalid status", "<h1>Invalid status</h1>", user),
                           HTTPStatus.BAD_REQUEST)
            return
        with connect(self.db_path) as db:
            result = db.execute(
                "UPDATE assignments SET status=? WHERE id=? AND owner_id=?",
                (status, assignment_id, user["id"]),
            )
        if result.rowcount != 1:
            self.send_html(self.page("Not found", "<h1>Assignment not found</h1>", user),
                           HTTPStatus.NOT_FOUND)
            return
        self.redirect("/upcoming")


def make_handler(db_path: Path) -> type[TrackerHandler]:
    class BoundHandler(TrackerHandler):
        pass
    BoundHandler.db_path = db_path
    return BoundHandler


def serve(host: str = "127.0.0.1", port: int = 8000,
          db_path: Path = DEFAULT_DB) -> None:
    init_db(db_path)
    server = TrackerHTTPServer((host, port), make_handler(db_path))
    print(f"Student Assignment Tracker: http://{host}:{server.server_address[1]}")
    server.serve_forever()


if __name__ == "__main__":
    serve(port=int(os.environ.get("TRACKER_PORT", "8000")))
