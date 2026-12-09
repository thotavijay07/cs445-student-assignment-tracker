# Friend setup and demo guide

## Download

After the project is pushed, install Git and Python 3.11 or newer. In a terminal:

```powershell
git clone <repository-url>
cd <repository-folder>\tracker_app
```

Alternatively, on GitHub choose **Code → Download ZIP**, extract it, and open the `tracker_app` folder in a terminal.

## Install and start

```powershell
python -m pip install -r requirements-dev.txt
python server.py
```

Open `http://127.0.0.1:8000`. Keep the terminal running while presenting. To stop the app, press `Ctrl+C` in that terminal. The local SQLite database is created automatically.

## Demo accounts

- Student A: `demo@example.com` / `DemoPass123!`
- Student B: `other@example.com` / `OtherPass123!`

These are seeded demo-only accounts. Never reuse these passwords elsewhere.

## Three-minute demo

1. Sign in as Student A.
2. Create a CS445 assignment with a title, future date/time, and `America/Chicago` time zone.
3. Show it in Upcoming. Try creating another with a blank title to show the validation error.
4. Edit the saved assignment, mark it Completed, filter to Completed, and open Progress.
5. Optionally open the edit page and show the reminder checkbox. Without SMTP credentials, it records a preview and sends no email.

For a privacy check, sign in as Student B in a private browser window. Student B should not see Student A's assignment.

## Run the tests

```powershell
python -m pytest -v
```

For details, read `README.md` and `TEST_EVIDENCE.md` in this folder. The project is local-only; do not expose it directly to a public network.
