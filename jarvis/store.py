import sqlite3
import threading
import time
from pathlib import Path

from . import paths

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, payload TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS todos (id INTEGER PRIMARY KEY, text TEXT NOT NULL, due TEXT, done INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY, text TEXT NOT NULL, due REAL NOT NULL, repeat TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY, fact TEXT NOT NULL UNIQUE, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, amount REAL NOT NULL, category TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS timetable (id INTEGER PRIMARY KEY, day INTEGER NOT NULL, start TEXT NOT NULL, finish TEXT NOT NULL, subject TEXT NOT NULL, place TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS missions (id INTEGER PRIMARY KEY, title TEXT NOT NULL, goal TEXT NOT NULL, status TEXT NOT NULL, steps TEXT NOT NULL DEFAULT '[]', result TEXT NOT NULL DEFAULT '', created REAL NOT NULL, finished REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS protocols (name TEXT PRIMARY KEY, steps TEXT NOT NULL, created REAL NOT NULL);
CREATE INDEX IF NOT EXISTS reminders_due ON reminders(active, due);
"""


class Store:
    def __init__(self, path=None):
        self.path = Path(path or paths.DATABASE)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        try:
            self.open()
        except sqlite3.DatabaseError:
            self.conn.close()
            stamp = time.strftime("%Y%m%d-%H%M%S")
            for suffix in ("", "-wal", "-shm"):
                old = Path(str(self.path) + suffix)
                if old.exists():
                    old.replace(old.with_name(f"{self.path.stem}.eski-{stamp}{self.path.suffix}{suffix}"))
            self.open()

    def open(self):
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        with self.lock:
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.executescript(SCHEMA)
            self.conn.commit()

    def rows(self, sql: str, params=()) -> list:
        with self.lock:
            return [dict(row) for row in self.conn.execute(sql, params).fetchall()]

    def row(self, sql: str, params=()):
        found = self.rows(sql, params)
        return found[0] if found else None

    def run(self, sql: str, params=()) -> int:
        with self.lock:
            cursor = self.conn.execute(sql, params)
            self.conn.commit()
            return cursor.lastrowid if sql.lstrip().upper().startswith("INSERT") else cursor.rowcount

    def close(self):
        with self.lock:
            self.conn.close()
