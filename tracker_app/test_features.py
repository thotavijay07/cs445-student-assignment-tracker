"""End-to-end checks for the remaining SRS feature requirements."""

from __future__ import annotations

import http.cookiejar
import logging
import sqlite3
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from maintenance import backup_database, restore_database
from reminders import process_due_reminders
from server import TrackerHTTPServer, connect, init_db, make_handler


class Scenario:
    def __init__(self, base: str, db_path: Path) -> None:
        self.base, self.db_path = base, db_path
        self.client = self.new_client()

    @staticmethod
    def new_client():
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def request(self, path: str, data: dict[str, str] | None = None,
                client=None):
        client = client or self.client
        payload = urllib.parse.urlencode(data).encode() if data is not None else None
        request = urllib.request.Request(
            self.base + path, data=payload,
            method="POST" if data is not None else "GET",
        )
        try:
            response = client.open(request)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, response.read().decode(), response.geturl()

    def login(self, client=None, email="demo@example.com", password="DemoPass123!"):
        return self.request("/login", {"email": email, "password": password}, client)

    def add(self, title="Final report", due=None, reminder=False):
        due = due or (datetime.now(timezone.utc) + timedelta(days=3)).strftime(
            "%Y-%m-%dT%H:%M"
        )
        return self.request("/assignments", {
            "title": title, "course": "CS445", "due": due, "time_zone": "UTC",
            "notes": "First draft", "reminder_enabled": "yes" if reminder else "",
        })

    def item_id(self):
        with connect(self.db_path) as db:
            return db.execute("SELECT id FROM assignments ORDER BY id DESC LIMIT 1").fetchone()[0]


@pytest.fixture
def scenario(tmp_path):
    path = tmp_path / "tracker.sqlite3"
    init_db(path)
    server = TrackerHTTPServer(("127.0.0.1", 0), make_handler(path))
    server.RequestHandlerClass.log_message = lambda *args: None
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield Scenario(f"http://127.0.0.1:{server.server_address[1]}", path)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_fr06_edit_notes_due_and_validation(scenario):
    scenario.login()
    scenario.add()
    item = scenario.item_id()
    next_due = (datetime.now(timezone.utc) + timedelta(days=4)).strftime(
        "%Y-%m-%dT%H:%M"
    )
    status, body, _ = scenario.request(f"/assignments/{item}/edit")
    assert status == 200 and "First draft" in body
    status, body, _ = scenario.request(f"/assignments/{item}", {
        "title": "Revised report", "course": "CS446", "due": next_due,
        "time_zone": "UTC", "notes": "Revised notes", "reminder_enabled": "yes",
    })
    assert status == 200 and "Assignment updated." in body
    with connect(scenario.db_path) as db:
        row = db.execute("SELECT * FROM assignments WHERE id=?", (item,)).fetchone()
    assert row["title"] == "Revised report"
    assert row["course"] == "CS446"
    assert row["notes"] == "Revised notes"
    assert row["reminder_enabled"] == 1
    status, body, _ = scenario.request(f"/assignments/{item}", {
        "title": "", "course": "CS446", "due": next_due,
        "time_zone": "UTC", "notes": "Kept notes",
    })
    assert status == 400 and "Title is required." in body
    assert "Kept notes" in body
    with connect(scenario.db_path) as db:
        assert db.execute("SELECT title FROM assignments WHERE id=?", (item,)).fetchone()[0] == "Revised report"


def test_fr07_delete_requires_confirmation(scenario):
    scenario.login()
    scenario.add()
    item = scenario.item_id()
    status, _, _ = scenario.request(f"/assignments/{item}/delete", {})
    assert status == 400
    status, body, _ = scenario.request(f"/assignments/{item}/delete")
    assert status == 200 and "Yes, delete assignment" in body
    status, body, _ = scenario.request(f"/assignments/{item}/delete", {"confirm": "yes"})
    assert status == 200 and "Assignment deleted." in body
    with connect(scenario.db_path) as db:
        assert db.execute("SELECT COUNT(*) FROM assignments").fetchone()[0] == 0


def test_nfr03_owner_isolation_for_edit_delete(scenario):
    scenario.login()
    scenario.add("Private coursework")
    item = scenario.item_id()
    other = scenario.new_client()
    scenario.login(other, "other@example.com", "OtherPass123!")
    assert scenario.request(f"/assignments/{item}/edit", client=other)[0] == 404
    assert scenario.request(f"/assignments/{item}/delete", client=other)[0] == 404
    assert scenario.request(f"/assignments/{item}", {
        "title": "Stolen", "course": "CS445", "due": "2026-12-20T12:00",
        "time_zone": "UTC",
    }, other)[0] == 404
    assert scenario.request(f"/assignments/{item}/delete", {"confirm": "yes"}, other)[0] == 404
    with connect(scenario.db_path) as db:
        assert db.execute("SELECT title FROM assignments WHERE id=?", (item,)).fetchone()[0] == "Private coursework"


def test_fr14_progress_counts_pending_completed_overdue(scenario):
    scenario.login()
    scenario.add("Future")
    future_id = scenario.item_id()
    scenario.add("Past", (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"))
    scenario.request(f"/assignments/{future_id}/status", {"status": "Completed"})
    status, body, _ = scenario.request("/progress")
    assert status == 200
    assert "Pending:</strong> 1" in body
    assert "Completed:</strong> 1" in body
    assert "Overdue:</strong> 1" in body


class FakeProvider:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def send(self, *args):
        self.calls.append(args)
        if self.fail:
            raise ConnectionError("provider unavailable")
        return "sent"


def test_fr12_fr13_reminder_once_failure_log_and_due_change(scenario, caplog):
    scenario.login()
    due = (datetime.now(timezone.utc) + timedelta(hours=24, minutes=5)).strftime("%Y-%m-%dT%H:%M")
    scenario.add("Reminder task", due, reminder=True)
    item = scenario.item_id()
    provider = FakeProvider()
    now = datetime.fromisoformat(due).replace(tzinfo=timezone.utc) - timedelta(hours=24)
    assert process_due_reminders(scenario.db_path, provider, now) == [(item, "sent")]
    assert process_due_reminders(scenario.db_path, provider, now) == []
    assert len(provider.calls) == 1
    with connect(scenario.db_path) as db:
        attempt = db.execute("SELECT * FROM reminder_attempts WHERE assignment_id=?", (item,)).fetchone()
    assert attempt["outcome"] == "sent"
    changed = (now + timedelta(hours=25)).strftime("%Y-%m-%dT%H:%M")
    scenario.request(f"/assignments/{item}", {
        "title": "Reminder task", "course": "CS445", "due": changed,
        "time_zone": "UTC", "reminder_enabled": "yes",
    })
    failed = FakeProvider(fail=True)
    with caplog.at_level(logging.ERROR):
        assert process_due_reminders(scenario.db_path, failed, now + timedelta(hours=1)) == [(item, "failed")]
    with connect(scenario.db_path) as db:
        attempts = db.execute("SELECT * FROM reminder_attempts WHERE assignment_id=? ORDER BY id", (item,)).fetchall()
    assert [row["outcome"] for row in attempts] == ["sent", "failed"]
    assert attempts[1]["failure_category"] == "ConnectionError"
    assert str(item) in caplog.text and "ConnectionError" in caplog.text
    assert "provider unavailable" not in caplog.text


def test_fr12_disabled_and_past_reminder_time(scenario):
    scenario.login()
    due = (datetime.now(timezone.utc) + timedelta(hours=23)).strftime("%Y-%m-%dT%H:%M")
    _, body, _ = scenario.add("Too late", due, reminder=True)
    assert "no reminder will be sent" in body
    provider = FakeProvider()
    assert process_due_reminders(scenario.db_path, provider) == []
    scenario.add("Disabled", (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"))
    assert process_due_reminders(scenario.db_path, provider, datetime.now(timezone.utc) + timedelta(days=1)) == []
    assert provider.calls == []


def test_fr04_disabled_account_denies_login_and_active_session(scenario):
    scenario.login()
    with connect(scenario.db_path) as db:
        db.execute("UPDATE students SET enabled=0 WHERE email='demo@example.com'")
    _, body, _ = scenario.login()
    assert "Invalid email or password." in body
    _, _, url = scenario.request("/upcoming")
    assert url.endswith("/login")


def test_nfr06_backup_restore_and_retention(scenario, tmp_path):
    scenario.login()
    scenario.add("Recover me")
    backups = tmp_path / "backups"
    old = backups / "tracker-20200101-000000.sqlite3"
    backups.mkdir()
    old.write_bytes(b"old")
    path = backup_database(scenario.db_path, backups)
    assert path.exists() and not old.exists()
    restored = tmp_path / "restored.sqlite3"
    restore_database(path, restored)
    with sqlite3.connect(restored) as db:
        assert db.execute("SELECT title FROM assignments").fetchone()[0] == "Recover me"
