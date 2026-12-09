# UC-02 create assignment: spec and implementation prompt

**User story.** As a signed-in student, I want to save an assignment with its deadline so it appears in my Upcoming list.

**Source IDs.** FR-05, UC-02, NFR-03. The SRS uses FR- for functional requirements rather than REQ-.

## Rules and examples

1. Title, course, local due date/time, and IANA time zone are required. A missing field produces a field-specific error and no record (FR-05, UC-02).
2. The server derives the owner from the authenticated session. The request cannot choose the owner (NFR-03).
3. After a successful database commit, the new Pending assignment appears in the student's Upcoming list (UC-02).
4. A connection failure before the request reaches the server shows no success. A lost response after commit has an unconfirmed outcome; the student should check the list before retrying. The local prototype does not simulate a lost response.

| Example | Input | Expected result |
| --- | --- | --- |
| Valid | Final report, CS445, 2026-12-12 17:00, America/Chicago | One owned Pending record |
| Missing title | Empty title, remaining fields valid | Title error; zero new records |
| Other account | Student B requests Student A's record | No read or update |

## Acceptance scenarios

**Given** a signed-in student and all four valid fields, **when** they select Save, **then** the server commits one Pending record owned by that student and shows it in Upcoming.

**Given** any required field is missing, **when** the student selects Save, **then** the form names the missing field and saves nothing.

**Given** a signed-in student requests another student's assignment, **when** the server handles the read or status update, **then** it denies access and leaves the record unchanged.

## Prompt used for this AI-generated prototype

> Build a local, runnable Student Assignment Tracker prototype from the UC-02 spec above and the SRS's UC-01 and UC-03 flows. Use Python's standard library and SQLite, with tzdata where the operating system lacks an IANA time zone database. Implement sign-in, create assignment, Upcoming sorted by due time, Overdue display for late Pending items, and a Pending/Completed toggle. Derive owner identity from the session and scope every query and update by owner. Show field-specific errors for missing UC-02 fields. Add HTTP-level tests for valid save, missing fields, ordering, and cross-account denial. Use FR-05, FR-08, FR-09, FR-11, UC-01, UC-02, UC-03, and NFR-03 identifiers in documentation. Do not claim reminder delivery, backup recovery, TLS, availability, browser coverage, or the 50-user performance target without measuring or implementing them.

The initial generated code and tests are in `server.py` and `test_server.py`. The first run found that the host Python lacked time zone data. We added tzdata and later fixed the server's listen queue after the first 50-user load run failed. The implementation was then expanded against the full SRS: `test_features.py` covers edit, confirmed delete, reminders, disabled accounts, progress counts, and backup/restore; `reminders.py` implements one-time reminder attempts; `maintenance.py` provides account and backup operations.

Latest local evidence is in `TEST_EVIDENCE.md` and the raw terminal run in `pytest_run.txt`. The source remains AI-generated and should be reviewed by the student before describing the code as human-verified (X until review). Deployment-related NFRs and real user testing are still open.
