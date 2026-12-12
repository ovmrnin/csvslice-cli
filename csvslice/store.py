"""SQLite-backed cache for slice results keyed by a caller fingerprint."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS slices (
    fingerprint TEXT PRIMARY KEY,
    source      TEXT NOT NULL,
    columns     TEXT NOT NULL,
    rows        TEXT NOT NULL,
    row_count   INTEGER NOT NULL
);
"""


class SliceStore:
    """Small wrapper that keeps repeated slices off the filesystem."""

    def __init__(self, path: str) -> None:
        self.path = Path(path)
        parent = self.path.parent
        if str(parent) and not parent.exists():
            parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def __enter__(self) -> "SliceStore":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def put(self, fingerprint: str, source: str, columns, rows) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO slices"
            " (fingerprint, source, columns, rows, row_count)"
            " VALUES (?, ?, ?, ?, ?)",
            (fingerprint, source, json.dumps(columns), json.dumps(rows), len(rows)),
        )
        self._conn.commit()

    def get(self, fingerprint: str):
        cursor = self._conn.execute(
            "SELECT columns, rows FROM slices WHERE fingerprint = ?",
            (fingerprint,),
        )
        record = cursor.fetchone()
        if record is None:
            return None
        return json.loads(record[0]), json.loads(record[1])

    def count(self) -> int:
        cursor = self._conn.execute("SELECT COUNT(*) FROM slices")
        return int(cursor.fetchone()[0])

    def forget(self, fingerprint: str) -> None:
        self._conn.execute("DELETE FROM slices WHERE fingerprint = ?", (fingerprint,))
        self._conn.commit()
