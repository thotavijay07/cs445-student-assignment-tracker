"""HTTP-level tests for the local tracker demo."""

from __future__ import annotations

import http.cookiejar
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

from server import connect, init_db, make_handler


class TrackerHTTPTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "test.sqlite3"
        init_db(self.db_path)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.db_path))
        self.server.RequestHandlerClass.log_message = lambda *args: None
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.client = self.new_client()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    @staticmethod
    def new_client() -> urllib.request.OpenerDirector:
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def get(self, path: str, client: urllib.request.OpenerDirector | None = None):
        client = client or self.client
        try:
            response = client.open(self.base + path)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, response.read().decode("utf-8"), response.geturl()

    def post(self, path: str, values: dict[str, str],
             client: urllib.request.OpenerDirector | None = None):
        client = client or self.client
        request = urllib.request.Request(
            self.base + path,
            data=urllib.parse.urlencode(values).encode(),
            method="POST",
        )
        try:
            response = client.open(request)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, response.read().decode("utf-8"), response.geturl()

    def login(self, email: str = "demo@example.com",
              password: str = "DemoPass123!",
              client: urllib.request.OpenerDirector | None = None) -> None:
        status, body, url = self.post(
            "/login", {"email": email, "password": password}, client
        )
        self.assertEqual(status, 200, body)
        self.assertTrue(url.endswith("/upcoming"), url)

    def test_uc01_invalid_login_and_signout(self) -> None:
        _, body, _ = self.post(
            "/login", {"email": "demo@example.com", "password": "wrong"}
        )
        self.assertIn("Invalid email or password.", body)
        self.login()
        self.post("/logout", {})
        _, _, url = self.get("/upcoming")
        self.assertTrue(url.endswith("/login"))

    def test_uc02_required_fields_rejected_without_save(self) -> None:
        self.login()
        status, body, _ = self.post(
            "/assignments",
            {"title": "", "course": "CS445", "due": "", "time_zone": ""},
        )
        self.assertEqual(status, 400)
        self.assertIn("Title is required.", body)
        self.assertIn("Due date and time is required.", body)
        self.assertIn("Time zone is required.", body)
        with connect(self.db_path) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM assignments").fetchone()[0], 0)

    def test_uc02_valid_create_and_owner_set_from_session(self) -> None:
        self.login()
        due = (datetime.now() + timedelta(days=3)).replace(
            hour=17, minute=0, second=0, microsecond=0
        ).isoformat(timespec="minutes")
        _, body, _ = self.post(
            "/assignments",
            {"title": "Final report", "course": "CS445", "due": due,
             "time_zone": "America/Chicago", "owner_id": "999"},
        )
        self.assertIn("Assignment saved.", body)
        self.assertIn("Final report", body)
        with connect(self.db_path) as db:
            record = db.execute("SELECT owner_id,status FROM assignments").fetchone()
            owner = db.execute(
                "SELECT id FROM students WHERE email='demo@example.com'"
            ).fetchone()[0]
        self.assertEqual(record["owner_id"], owner)
        self.assertEqual(record["status"], "Pending")

    def test_uc03_due_order_and_overdue_display(self) -> None:
        self.login()
        with connect(self.db_path) as db:
            owner = db.execute(
                "SELECT id FROM students WHERE email='demo@example.com'"
            ).fetchone()[0]
            for title, days in [("Later", 2), ("Earlier", -1)]:
                db.execute(
                    """INSERT INTO assignments(owner_id,title,course,due_at,time_zone)
                    VALUES(?,?,?,?,?)""",
                    (owner, title, "CS445",
                     (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
                     "UTC"),
                )
        _, body, _ = self.get("/upcoming")
        self.assertLess(body.index("Earlier"), body.index("Later"))
        self.assertIn("Overdue", body)

    def test_nfr03_cross_account_update_denied(self) -> None:
        self.login()
        with connect(self.db_path) as db:
            owner = db.execute(
                "SELECT id FROM students WHERE email='demo@example.com'"
            ).fetchone()[0]
            assignment_id = db.execute(
                """INSERT INTO assignments(owner_id,title,course,due_at,time_zone)
                VALUES(?,?,?,?,?)""",
                (owner, "Private task", "CS445",
                 (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(), "UTC"),
            ).lastrowid
        other = self.new_client()
        self.login("other@example.com", "OtherPass123!", other)
        _, body, _ = self.get("/upcoming", other)
        self.assertNotIn("Private task", body)
        status, _, _ = self.post(
            f"/assignments/{assignment_id}/status", {"status": "Completed"}, other
        )
        self.assertEqual(status, 404)
        with connect(self.db_path) as db:
            saved = db.execute(
                "SELECT status FROM assignments WHERE id=?", (assignment_id,)
            ).fetchone()[0]
        self.assertEqual(saved, "Pending")


if __name__ == "__main__":
    unittest.main()
