"""One-attempt reminder worker with an SMTP provider and a local preview provider."""

from __future__ import annotations

import logging
import argparse
import os
import smtplib
import sqlite3
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol
from zoneinfo import ZoneInfo


class EmailProvider(Protocol):
    def send(self, recipient: str, title: str, course: str, due_at: str,
             time_zone: str) -> str: ...


class LocalOutboxProvider:
    """Records a preview outcome. It does not claim an email was delivered."""

    def send(self, recipient: str, title: str, course: str, due_at: str,
             time_zone: str) -> str:
        return "preview"


class SMTPEmailProvider:
    def __init__(self, host: str, port: int, sender: str,
                 username: str = "", password: str = "") -> None:
        self.host, self.port, self.sender = host, port, sender
        self.username, self.password = username, password

    def send(self, recipient: str, title: str, course: str, due_at: str,
             time_zone: str) -> str:
        local_due = datetime.fromisoformat(due_at).astimezone(ZoneInfo(time_zone))
        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = recipient
        message["Subject"] = f"Assignment reminder: {title}"
        message.set_content(
            f"{title} for {course} is due {local_due:%d %b %Y at %H:%M} "
            f"({time_zone}).\nThis reminder does not change your official course deadline."
        )
        with smtplib.SMTP(self.host, self.port, timeout=15) as smtp:
            smtp.starttls()
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(message)
        return "sent"


def provider_from_environment() -> EmailProvider:
    host = os.environ.get("TRACKER_SMTP_HOST", "")
    sender = os.environ.get("TRACKER_SMTP_FROM", "")
    if host and sender:
        return SMTPEmailProvider(
            host, int(os.environ.get("TRACKER_SMTP_PORT", "587")), sender,
            os.environ.get("TRACKER_SMTP_USER", ""),
            os.environ.get("TRACKER_SMTP_PASSWORD", ""),
        )
    return LocalOutboxProvider()


def process_due_reminders(db_path: Path, provider: EmailProvider,
                          now: datetime | None = None) -> list[tuple[int, str]]:
    """Attempt each due reminder once for its current due date, recording the outcome."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    current = now.isoformat()
    upper = now.isoformat()
    db = sqlite3.connect(db_path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        rows = db.execute(
            """SELECT a.id, a.title, a.course, a.due_at, a.time_zone, s.email
               FROM assignments a JOIN students s ON s.id=a.owner_id
               WHERE a.reminder_enabled=1 AND a.status='Pending'
               AND a.reminder_attempted_at IS NULL AND s.enabled=1
               AND a.reminder_at IS NOT NULL AND a.reminder_at<=?
               ORDER BY a.due_at, a.id""",
            (current,),
        ).fetchall()
        outcomes: list[tuple[int, str]] = []
        for row in rows:
            claim = db.execute(
                """UPDATE assignments SET reminder_attempted_at=?
                   WHERE id=? AND due_at=? AND reminder_enabled=1
                   AND reminder_at IS NOT NULL AND reminder_at<=?
                   AND status='Pending' AND reminder_attempted_at IS NULL""",
                (current, row["id"], row["due_at"], current),
            )
            db.commit()
            if claim.rowcount != 1:
                continue
            category = ""
            try:
                outcome = provider.send(
                    row["email"], row["title"], row["course"],
                    row["due_at"], row["time_zone"],
                )
                if outcome not in ("sent", "preview"):
                    raise ValueError("Unsupported provider outcome")
            except Exception as error:
                outcome = "failed"
                category = type(error).__name__
                logging.error(
                    "Reminder delivery failed at %s for assignment %s: %s",
                    current, row["id"], category,
                )
            db.execute(
                """INSERT INTO reminder_attempts
                   (assignment_id, due_at, attempted_at, outcome, failure_category)
                   VALUES(?,?,?,?,?)""",
                (row["id"], row["due_at"], current, outcome, category),
            )
            db.commit()
            outcomes.append((row["id"], outcome))
        return outcomes
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Process reminders that have reached their 24-hour send time.")
    parser.add_argument("--db", type=Path, default=Path(__file__).resolve().parent / "tracker.sqlite3")
    args = parser.parse_args()
    outcomes = process_due_reminders(args.db, provider_from_environment())
    print(f"Processed {len(outcomes)} reminder(s): {outcomes}")


if __name__ == "__main__":
    main()
