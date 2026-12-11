"""Saves every job you check, in a small local database."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "history.db"


def _connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY, created TEXT, report TEXT)")
    return con


def save(report: dict) -> None:
    with closing(_connect()) as con, con:
        con.execute("INSERT INTO jobs (created, report) VALUES (?, ?)",
                    (datetime.now().strftime("%Y-%m-%d %H:%M"), json.dumps(report)))


def history() -> list:
    with closing(_connect()) as con:
        rows = con.execute("SELECT id, created, report FROM jobs ORDER BY id DESC").fetchall()
    return [{"id": i, "created": c, **json.loads(r)} for i, c, r in rows]
