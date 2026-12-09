# Student Assignment Tracker demo

This local prototype supports UC-01 sign-in, UC-02 create assignment, and UC-03 Upcoming. It also supports FR-08 status changes and FR-11 Overdue display.

## Run

From this folder, run: python -m pip install -r requirements.txt, then python server.py

Open http://127.0.0.1:8000. The demo accounts are demo@example.com / DemoPass123! and other@example.com / OtherPass123!. These credentials are for local demonstration only. The server binds to localhost.

## Tests

From this folder, run `python -m pip install -r requirements-dev.txt`, then
`python -m pytest -v`. To include the coverage report, run
`python -m pytest -v --cov=server --cov-report=term-missing`.

The tests use Python's `unittest.TestCase` assertions, which pytest collects.
Jest is for JavaScript projects and is not needed for this Python prototype.

The SQLite database is created as tracker.sqlite3 when the server first runs. Delete that file to reset the demo data.

## Demo path (3 minutes)

1. Sign in as the demo student (UC-01).
2. Add a valid CS445 assignment with a due time and America/Chicago time zone (UC-02, FR-05). Show it in Upcoming (UC-03, FR-09).
3. Try to save another assignment with a blank title. Show the field error and the unchanged list (UC-02 boundary).
4. Mark the valid item Completed, then filter to Completed (FR-08).

## Current gaps

The prototype has no reminder scheduler or delivery (FR-12/13), edit/delete screens (FR-06/07), progress summary (FR-14), admin disable workflow (FR-04), backup/restore procedure (NFR-06), deployed HTTPS (NFR-02), or browser usability study (NFR-04/07). The architecture document describes proposed components; this demo uses one local Python server and SQLite. Do not present the proposed deployment as running software.
