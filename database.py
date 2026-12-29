"""Small SQLite store for short-lived per-user follow-up context."""
import sqlite3
import time
from pathlib import Path


class ContextStore:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True) if Path(path).parent != Path(".") else None
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS user_context (
                    channel_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    game TEXT,
                    entry_id TEXT,
                    updated_at INTEGER NOT NULL,
                    PRIMARY KEY (channel_id, user_id)
                )"""
            )

    def _connect(self):
        return sqlite3.connect(self.path)

    def save(self, channel_id: int, user_id: int, game: str | None, entry_id: str | None) -> None:
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO user_context VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(channel_id, user_id) DO UPDATE SET
                   game=excluded.game, entry_id=excluded.entry_id, updated_at=excluded.updated_at""",
                (channel_id, user_id, game, entry_id, int(time.time())),
            )

    def get(self, channel_id: int, user_id: int, max_age_seconds: int = 1800):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT game, entry_id, updated_at FROM user_context WHERE channel_id=? AND user_id=?",
                (channel_id, user_id),
            ).fetchone()
        if not row or int(time.time()) - row[2] > max_age_seconds:
            return None
        return {"game": row[0], "entry_id": row[1]}
