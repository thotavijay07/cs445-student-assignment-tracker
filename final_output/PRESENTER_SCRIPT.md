# Student Assignment Tracker: 15-minute presenter script

Use this with `Student_Assignment_Tracker_Final_Presentation.pptx`. The times below add to exactly **15:00**. The separate Q&A period is 5 minutes. Rehearse with a timer and keep the localhost app open before the presentation starts.

The SRS labels functional requirements **FR-**, not REQ-. Keep those exact IDs on slides and when speaking. Slides marked **X** describe AI-generated code that has not been independently reviewed by the student; do not call it human-verified.

## 0:00–2:00 — Slide 1–2: project and requirements

**Say:** “Our project is the Student Assignment Tracker. It helps a student keep course assignments, due dates, and completion status in one private place. Students enter their own work; the app is not connected to Canvas and does not change official course deadlines.”

“The central create rule is FR-05: title, course, due date and time, and time zone are required. FR-06 lets a student edit their own assignment. FR-08 changes status between Pending and Completed. FR-09 sorts pending work by closest due time. FR-12 and FR-13 cover an optional reminder 24 hours before a deadline, and FR-14 shows progress counts.”

“Two quality requirements shaped the implementation. NFR-01 sets the list speed target: 95 percent of list requests within two seconds at 50 concurrent users with up to 500 assignments each. NFR-03 requires that a student never access another student’s assignments. The use cases are UC-01 Sign in, UC-02 Create assignment, UC-03 View upcoming assignments, and UC-04 Configure reminders.”

**Transition:** “Those requirements define the behaviors and ownership boundaries shown in the models.”

## 2:00–4:00 — Slides 3–5: models and design

### Slide 3 — 0:45

**Say:** “These use case diagrams show the student’s main workflows. The student signs in, manages assignments, views the upcoming list, and configures reminders. The administrator can disable an account but does not get access to its coursework. That separation supports NFR-03.”

### Slide 4 — 0:45

**Say:** “Phase 1 was human-led. The sequence and activity diagrams scored 2 out of 2, and the data-flow diagram scored 1.5 out of 2. In Phase 2, AI helped revise the models and the final diagrams scored 2 out of 2. We caught a sequencing mistake in the first AI sequence: it showed the server processing before checking that the request arrived. We moved the connection failure branch before processing. A lost response after the database commit is still a separate edge case; a client may need to check the list before retrying.”

### Slide 5 — 0:30

**Say:** “The proposed architecture uses a web interface, application services, a repository, a database, and a reminder worker behind an email provider interface. NFR-03 drove owner-scoped access. NFR-01 drove indexed list queries. The current working application is a local Python server with SQLite; the proposal is not a deployed production architecture.”

**Transition:** “We used one of those requirements to create a precise spec and prompt.”

## 4:00–7:00 — Slides 6–7: spec, prompt, and trace

### Slide 6 — 2:15

**Say:** “The UC-02 story is: as a signed-in student, I want to save an assignment and see it in Upcoming. The rules make the behavior testable. Title, course, local due date and time, and IANA time zone are required. If any is missing, the page names the field and saves nothing. The server takes the owner from the authenticated session instead of trusting a submitted owner ID.”

“For the valid example, a student enters ‘Final report,’ course CS445, a deadline, and America/Chicago. The result should be exactly one Pending assignment belonging to that student. For a blank title, the result should be a title error and no saved record.”

“The acceptance test is: Given a signed-in student and valid fields, when they select Save, then one owned Pending assignment appears in Upcoming. Given a missing field, when they select Save, then the form shows its error and saves nothing.”

“The implementation prompt asked the AI to use Python and SQLite, derive ownership from the session, scope queries to the owner, validate the required fields, and add HTTP tests for successful save, missing fields, order, and cross-account access. The AI produced the initial server and tests. We added time-zone data after the first run failed on this machine and increased the server listen queue after a 50-client load run reset connections. Later work added the other SRS workflows. The code is still marked X pending student review.”

### Slide 7 — 0:45

**Say:** “Here is one complete trace. FR-05 maps to UC-02, then to the assignment service and repository in the model. The spec says a missing title returns an error and saves nothing. The prompt asked for that rule and a test. The code is `tracker_app/server.py`; the test is `test_server.py::test_uc02_required_fields_rejected_without_save`. In the live demo, we will submit a blank title and show that the saved list does not change.”

**Transition:** “Now I’ll run that behavior in the real local application.”

## 7:00–10:00 — Slide 8: live demo (3 minutes)

Before presenting, start the app from the `tracker_app` folder with `python server.py`. Open `http://127.0.0.1:8000` and make sure the login page works. If the app has existing demo data, use a distinctive assignment title so it is easy to find.

### 7:00–7:25 — UC-01 sign in

Sign in with the local demo account shown on the slide. **Say:** “UC-01 validates the credentials and opens the student’s private Upcoming list.”

### 7:25–8:10 — UC-02 create

Open **New assignment**. Enter a distinctive title, `CS445`, a future due date/time, and `America/Chicago`. Save. Show the assignment in Upcoming. **Say:** “This is UC-02 and FR-05. The saved item is Pending, and the list orders it by due time under FR-09.”

### 8:10–8:45 — boundary case

Open **New assignment** again. Leave title blank and fill the other required fields. Save. Show the title error. Return to Upcoming and show the valid item remains. **Say:** “This boundary case follows the spec. The form identifies the missing title, and no second record was created.”

### 8:45–9:30 — edit and status

Edit the valid assignment. Change its due time or notes and save. Mark it Completed, then filter to Completed. **Say:** “FR-06 updates only the owner’s record. FR-08 changes its status, and FR-10 filters by status.”

### 9:30–10:00 — progress and reminder gap

Open **Progress** and show the counts. **Say:** “FR-14 shows Pending, Completed, and Overdue counts. Reminder configuration is implemented, but this local demo has no SMTP credentials. It records a preview rather than sending an email, so we do not claim delivery.”

If a step fails, state the visible result and move to the test evidence. Do not say the live step succeeded if it did not.

## 10:00–13:00 — Slide 9: testing

**Say:** “We ran 13 pytest tests against the HTTP application and supporting modules. The mapping covers sign-in and disabled accounts, required create fields, editing, confirmed deletion, status changes, ordering, filtering, overdue labels, reminder timing and failure logs, progress counts, owner isolation, and backup and restore.”

“The blank-title test checks both the field-specific error and that the database remains unchanged. Cross-account tests sign in as a second student and check that private records cannot be read, edited, or deleted. Reminder tests verify that a reminder is attempted only once at its scheduled time, that a late-enabled reminder is not sent retroactively, and that a provider failure is logged without exposing the provider’s error text.”

“For NFR-01, the local load harness created 50 simulated accounts with 500 assignments each and ran 150 list requests. The measured p95 was 1.595 seconds, and all 150 requests completed within two seconds. That passes the stated local test. It does not prove production performance.”

“Still unverified: NFR-02 TLS deployment, NFR-04 the moderated test with ten first-time students, NFR-05 monthly availability, NFR-07 the browser/version and viewport matrix, and delivery through a real SMTP account. The code is AI-generated and must be reviewed by the student before it can be tagged A.”

**Transition:** “I’ll close with where AI helped and what should remain human-led.”

## 13:00–15:00 — Slide 10: human vs AI

**Say:** “AI helped draft code, tests, the performance harness, and Phase 2 model revisions. Human review caught the sequence-model mistake before presenting it. Testing also caught the load-test connection resets, which led us to increase the listen queue and rerun the workload. A reminder boundary test caught a timing error: being due within 24 hours does not mean the reminder should be sent immediately.”

“Next time, people should remain responsible for deciding and validating requirements, reviewing privacy and security, conducting usability tests with real students, configuring any email service, and approving a release. Our simulated stakeholder input is not real user research. The local tests do not establish deployment security or uptime.”

“That concludes the 15-minute presentation. We’re ready for questions.”

## Setup checklist for the presenter

- Get the instructor-accessible repository link ready; it is not configured in this workspace yet.
- Start the local application and test one complete sign-in, create, and blank-title case before the presentation.
- Keep a clean browser window ready; use a distinctive demo assignment title.
- Rehearse slide handoffs and the three-minute live demo with a timer. The 15-minute limit includes that demo.
- Every team member must present a part, and any member may be asked about any slide in Q&A. Edit the speaker assignments to match the actual team.
- The optional backup video must show the same demo and be no longer than five minutes. No backup video has been created here.
- Use the updated PPTX. The older PDF in this folder predates the completed code and should not be submitted.
