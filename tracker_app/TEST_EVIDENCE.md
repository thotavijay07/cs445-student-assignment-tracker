# Final demo test evidence

Run date: 9 December 2026. Environment: local Windows Python 3.14, SQLite, loopback HTTP server. This is AI-run verification; student review remains pending.

## Functional and boundary tests

Command: `python -m pytest -v --cov=server --cov-report=term-missing`

Result: 5 tests passed in 4.82 seconds; `server.py` statement coverage was 85% (205 of 240 statements). Run on 9 December 2026 with Python 3.14.5, pytest 9.2.0, and pytest-cov 7.1.0. The unedited terminal output is saved in `pytest_run.txt`. This is test execution evidence for the local prototype, not proof that all SRS features are complete.

| Test | IDs | Observed result |
| --- | --- | --- |
| Invalid sign-in and sign-out | UC-01, FR-02, FR-03 | Generic error; session ended |
| Missing create fields | UC-02, FR-05 | HTTP 400, field-specific errors, zero records |
| Valid create | UC-02, FR-05, NFR-03 | Pending record saved under session owner |
| Due order and Overdue display | UC-03, FR-09, FR-11 | Earlier due item first; late Pending item labeled Overdue |
| Cross-account read/update | NFR-03 | Other account saw no private item; update returned 404; record unchanged |

The interactive browser check also completed sign-in, valid save, missing-title error, and Pending-to-Completed update. The Completed filter displayed the saved item.

## NFR-01 local load check

Command: python benchmark.py

Workload: 50 concurrent simulated student accounts, 500 Pending assignments per account, 3 waves of requests (150 total).

Observed on the final repeat run: p95 = 1.429 seconds; maximum = 1.448 seconds; 150/150 requests finished within 2 seconds. Result: PASS for this local test environment. An earlier passing run measured p95 = 1.518 seconds.

The first load run failed with a connection reset because the default HTTP server listen queue was too small for 50 simultaneous connections. The server queue was increased to 128, then the same check passed. This measurement does not establish deployed availability, HTTPS, or cross-browser behavior.

## Workshop worksheet status

The separate *Student Assignment Tracker Vibe Coding Workshop.docx* describes intended create/edit and reminder slices and mentions 11 passing tests for an earlier in-memory exercise. Its acceptance-criteria decisions and completion checkboxes are blank, and the associated 11-test code or run output was not found in the supplied project materials. This evidence file therefore reports only the five tests run against this repository's prototype. Edit and reminder behavior remain gaps.
