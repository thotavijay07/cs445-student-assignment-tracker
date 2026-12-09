# Final demo test evidence

Run date: 9 December 2026. Environment: Windows Python 3.14.5, SQLite, loopback HTTP, pytest 9.2.0, pytest-cov 7.1.0. Tests were run by the AI; student review remains necessary before presenting code as independently verified.

## Functional tests

Command: `python -m pytest -v --cov=server --cov=reminders --cov=maintenance --cov-report=term-missing`

Result: 13 tests passed. They exercise UC-01 sign-in/out, FR-02 generic login failure, FR-04 disabled accounts, UC-02/FR-05 required create fields, FR-06 edit fields and due changes, FR-07 confirmation-gated deletion, FR-08 status, UC-03/FR-09 ordering, FR-10 filtering, FR-11 Overdue labels, FR-12/13 reminder preference/timing/one-attempt delivery/failure logging, FR-14 progress counts, and NFR-03 owner isolation for read/update/delete. NFR-06 backup integrity/retention and restore are also checked.

The suite checks a reminder provider failure: the outcome is stored as failed, the timestamp and assignment ID appear in the log, the failure category is recorded, and provider text that could contain sensitive details is not logged. Editing a due time resets its reminder schedule. Enabling a reminder after its 24-hour send time shows a warning and does not send it retroactively.

`server.py` statement coverage: 82%; `reminders.py`: 63%; `maintenance.py`: 44%. Combined coverage is 74%. The lower maintenance coverage is chiefly the interactive command-line entry point and SMTP provider configuration; the backup/restore and student-disable flows have direct tests.

## NFR-01 local load check

Command: `python benchmark.py`

Workload: 50 concurrent simulated student accounts, 500 assignments per account, 150 list requests in three waves. Result: p95 1.595 seconds; max 1.601 seconds; 150/150 requests under 2 seconds. This passes the stated local test threshold. It is not a deployed service measurement.

## Remaining requirements needing an environment or people

- NFR-02: HTTPS requires a deployed TLS 1.2+ reverse proxy. The local app binds only to loopback and refuses direct network HTTP.
- NFR-04: conduct the moderated test with 10 first-time students; no participant results are claimed.
- NFR-05: monthly 99.5% availability requires production hosting and monitoring; not measured locally.
- NFR-07: run the latest two major Chrome, Edge, Firefox, and Safari versions at 375px and 1280px; not yet executed.
- SMTP email delivery is configurable, but a real provider account and integration run are required to verify delivery. Local preview mode sends no email.

The separate *Student Assignment Tracker Vibe Coding Workshop.docx* is an incomplete worksheet. Its mention of 11 tests refers to an earlier exercise whose source and run output were not included. The results above come from the current application tests.
