# Student Assignment Tracker

Runnable Python and SQLite implementation of the student workflows in the CS445 SRS. Functional requirement identifiers use the SRS prefix `FR-`.

## Run locally

```powershell
python -m pip install -r requirements-dev.txt
python server.py
```

Open `http://127.0.0.1:8000`. Local demo accounts: `demo@example.com` / `DemoPass123!` and `other@example.com` / `OtherPass123!`. These seeded credentials are for local demo use only. The application refuses to bind directly to a non-local address. A deployed instance requires a configured TLS 1.2+ reverse proxy (NFR-02).

The tracker creates `tracker.sqlite3` at startup and takes a daily SQLite online backup in `backups/`, retaining seven days. Use `python maintenance.py backup` for an on-demand backup. With the server stopped, restore using `python maintenance.py restore path\to\backup.sqlite3` (NFR-06).

## Functional coverage

| SRS IDs | Behavior |
| --- | --- |
| FR-01–04 | Sign in/out; generic invalid-login errors; disabled accounts blocked. Manage accounts with `python maintenance.py add-student EMAIL`, `disable-student EMAIL`, or `enable-student EMAIL`. |
| FR-05–08 | Create with required title/course/local due date/time/IANA zone; edit title, course, due date/time, and notes; confirm before delete; change Pending/Completed. |
| FR-09–11 | Upcoming Pending assignments sorted by due time; filter by course/status; Overdue label for late Pending items only. |
| FR-12–13 | Optional one-time 24-hour reminder; worker records outcomes. SMTP settings enable delivery; without them, the local outbox records a preview and sends no email. |
| FR-14 | Per-account Pending, Completed, and Overdue counts. |
| NFR-03 | Assignment reads, updates, and deletes are scoped by the signed-in owner. |

### Reminder configuration

Without SMTP environment settings, the reminder worker records a `preview` outcome and does not claim delivery. To send email, set `TRACKER_SMTP_HOST`, `TRACKER_SMTP_FROM`, and optionally `TRACKER_SMTP_PORT` (default 587), `TRACKER_SMTP_USER`, and `TRACKER_SMTP_PASSWORD`. The provider uses STARTTLS. Keep credentials in the deployment secret store; do not commit them. Run the worker with `python reminders.py --db tracker.sqlite3` if the scheduler is operated separately from the web server.

### Operations

`maintenance.py` supports add/disable/enable student accounts and backup/restore. Disabled students cannot sign in, existing sessions are revoked, and assignment contents remain inaccessible to administrators. Backups use SQLite's online backup API and are integrity-checked before use. Test a restore before any production deployment.

## Tests

Run `python -m pytest -v` or include coverage with:

```powershell
python -m pytest -v --cov=server --cov=reminders --cov=maintenance --cov-report=term-missing
```

The suite exercises the HTTP application, owner isolation, validation, edit/delete flows, reminder timing and failure logging, disabled accounts, progress, and backup/restore. `python benchmark.py` runs the local NFR-01 workload: 50 concurrent accounts, 500 assignments each, 150 list requests.

## Demo path

1. Sign in and add an assignment with a due date/time and time zone (UC-01, UC-02, FR-05).
2. Show it in Upcoming sorted by deadline (UC-03, FR-09).
3. Submit a blank title to show the validation error and unchanged record set.
4. Edit the due time, mark Completed, filter to Completed, and show Progress (FR-06, FR-08, FR-10, FR-14).
5. Explain local reminder preview or configure SMTP for an actual delivery (FR-12, FR-13).

## Remaining verification before production

This is a local runnable educational application. HTTPS deployment and NFR-05 monthly availability need a real host and monitoring. NFR-04 needs the moderated test with 10 first-time students; NFR-07 needs the named browser/version and viewport matrix. SMTP delivery needs an authorized mail account and integration check. The SRS's performance target is checked only with the included local workload, not a production deployment.
