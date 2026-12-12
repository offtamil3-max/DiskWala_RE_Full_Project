"""Simple SQLite storage for download statistics."""

import os
import sqlite3
import time


class StatsDB:
    def __init__(self, path=None):
        self.path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot_stats.db")
        self.path = os.path.abspath(self.path)
        self._conn = None

    def _connect(self):
        if self._conn is None:
            self._conn = sqlite3.connect(self.path)
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS downloads ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "chat_id INTEGER NOT NULL,"
                "filename TEXT NOT NULL,"
                "size INTEGER NOT NULL,"
                "kind TEXT NOT NULL,"
                "created_at INTEGER NOT NULL)"
            )
            self._conn.commit()
        return self._conn

    def record(self, chat_id, filename, size, kind):
        conn = self._connect()
        conn.execute(
            "INSERT INTO downloads (chat_id, filename, size, kind, created_at) VALUES (?,?,?,?,?)",
            (chat_id, filename, size, kind, int(time.time())),
        )
        conn.commit()

    def stats(self):
        conn = self._connect()
        total = conn.execute("SELECT COUNT(*), COALESCE(SUM(size),0) FROM downloads").fetchone()
        by_kind = conn.execute("SELECT kind, COUNT(*) FROM downloads GROUP BY kind").fetchall()
        return {
            "total": total[0],
            "total_size": total[1],
            "by_kind": dict(by_kind),
        }

    def close(self):
        if self._conn is not None:
            self._conn.close()
            self._conn = None
