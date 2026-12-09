"""Local NFR-01 load check: 50 users, 500 assignments each."""

from __future__ import annotations

import hashlib
import math
import secrets
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from server import TrackerHTTPServer, connect, init_db, make_handler, password_hash


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "benchmark.sqlite3"
        init_db(path)
        now = datetime.now(timezone.utc)
        expires = (now + timedelta(hours=1)).isoformat()
        credentials: list[str] = []
        shared_hash = password_hash("not-used-for-benchmark")
        with connect(path) as db:
            for user_number in range(50):
                user_id = db.execute(
                    "INSERT INTO students(email,password_hash) VALUES(?,?)",
                    (f"load{user_number}@example.test", shared_hash),
                ).lastrowid
                token = secrets.token_urlsafe(24)
                credentials.append(token)
                db.execute(
                    "INSERT INTO sessions(token_hash,student_id,expires_at) VALUES(?,?,?)",
                    (hashlib.sha256(token.encode()).hexdigest(), user_id, expires),
                )
                db.executemany(
                    """INSERT INTO assignments(owner_id,title,course,due_at,time_zone)
                    VALUES(?,?,?,?,?)""",
                    [
                        (user_id, f"Task {i}", "CS445",
                         (now + timedelta(days=i % 30)).isoformat(), "UTC")
                        for i in range(500)
                    ],
                )
        server = TrackerHTTPServer(("127.0.0.1", 0), make_handler(path))
        server.RequestHandlerClass.log_message = lambda *args: None
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        address = f"http://127.0.0.1:{server.server_address[1]}/upcoming"
        elapsed: list[float] = []
        try:
            for _ in range(3):
                barrier = threading.Barrier(50)

                def fetch(token: str) -> float:
                    barrier.wait()
                    start = time.perf_counter()
                    request = urllib.request.Request(
                        address, headers={"Cookie": f"tracker_session={token}"}
                    )
                    with urllib.request.urlopen(request, timeout=10) as response:
                        body = response.read()
                        if response.status != 200 or body.count(b"<tr>") < 501:
                            raise RuntimeError("Incomplete Upcoming response")
                    return time.perf_counter() - start

                with ThreadPoolExecutor(max_workers=50) as pool:
                    elapsed.extend(pool.map(fetch, credentials))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
        ordered = sorted(elapsed)
        p95 = ordered[math.ceil(0.95 * len(ordered)) - 1]
        within = sum(value <= 2 for value in elapsed)
        print("NFR-01 local load check")
        print("Users: 50 concurrent; assignments per user: 500; requests: 150")
        print(f"p95: {p95:.3f} s; max: {max(elapsed):.3f} s")
        print(f"Requests within 2 s: {within}/{len(elapsed)}")
        print("Result: " + ("PASS" if within >= 0.95 * len(elapsed) else "FAIL"))


if __name__ == "__main__":
    main()
