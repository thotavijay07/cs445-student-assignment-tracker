"""Account operations and SQLite backup/restore for the tracker."""

from __future__ import annotations

import argparse
import getpass
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from server import DEFAULT_DB, connect, init_db, password_hash


DEFAULT_BACKUPS = Path(__file__).resolve().parent / "backups"


def backup_database(db_path: Path, backup_dir: Path = DEFAULT_BACKUPS,
                    now: datetime | None = None) -> Path:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    backup_dir.mkdir(parents=True, exist_ok=True)
    destination = backup_dir / f"tracker-{now:%Y%m%d-%H%M%S}.sqlite3"
    with sqlite3.connect(db_path) as source, sqlite3.connect(destination) as target:
        source.backup(target)
        if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Backup integrity check failed")
    cutoff = now - timedelta(days=7)
    for old in backup_dir.glob("tracker-*.sqlite3"):
        try:
            stamp = datetime.strptime(old.stem[8:], "%Y%m%d-%H%M%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            continue
        if stamp < cutoff:
            old.unlink()
    return destination


def restore_database(backup_path: Path, db_path: Path) -> None:
    if not backup_path.is_file():
        raise FileNotFoundError(backup_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(backup_path) as source:
        if source.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Backup integrity check failed")
        with sqlite3.connect(db_path) as target:
            source.backup(target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add-student")
    add.add_argument("email")
    for command in ("disable-student", "enable-student"):
        sub.add_parser(command).add_argument("email")
    sub.add_parser("backup").add_argument("--dir", type=Path, default=DEFAULT_BACKUPS)
    sub.add_parser("restore").add_argument("backup_path", type=Path)
    args = parser.parse_args()
    if args.command == "restore":
        restore_database(args.backup_path, args.db)
        print(f"Restored {args.db}; keep the server stopped during restore.")
        return
    init_db(args.db)
    if args.command == "backup":
        print(backup_database(args.db, args.dir))
        return
    email = args.email.strip().lower()
    if args.command == "add-student":
        password = getpass.getpass("New student password: ")
        if len(password) < 12:
            raise SystemExit("Password must contain at least 12 characters")
        with connect(args.db) as db:
            db.execute(
                "INSERT INTO students(email,password_hash) VALUES(?,?)",
                (email, password_hash(password)),
            )
        print(f"Added student {email}")
    else:
        enabled = int(args.command == "enable-student")
        with connect(args.db) as db:
            result = db.execute(
                "UPDATE students SET enabled=? WHERE email=?", (enabled, email)
            )
            if result.rowcount != 1:
                raise SystemExit("Student not found")
            if not enabled:
                db.execute(
                    "DELETE FROM sessions WHERE student_id=(SELECT id FROM students WHERE email=?)",
                    (email,),
                )
        print(f"{'Enabled' if enabled else 'Disabled'} {email}")


if __name__ == "__main__":
    main()
