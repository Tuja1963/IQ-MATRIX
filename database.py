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
                    pending_question TEXT,
                    updated_at INTEGER NOT NULL,
                    PRIMARY KEY (channel_id, user_id)
                )"""
            )
            # Migrate databases created by earlier IQ MATRIX versions.
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(user_context)")
            }
            if "pending_question" not in columns:
                connection.execute("ALTER TABLE user_context ADD COLUMN pending_question TEXT")

    def _connect(self):
        return sqlite3.connect(self.path)

    def save(
        self,
        channel_id: int,
        user_id: int,
        game: str | None,
        entry_id: str | None,
        pending_question: str | None = None,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO user_context
                   (channel_id, user_id, game, entry_id, pending_question, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(channel_id, user_id) DO UPDATE SET
                   game=excluded.game, entry_id=excluded.entry_id,
                   pending_question=excluded.pending_question,
                   updated_at=excluded.updated_at""",
                (channel_id, user_id, game, entry_id, pending_question, int(time.time())),
            )

    def get(self, channel_id: int, user_id: int, max_age_seconds: int = 1800):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT game, entry_id, pending_question, updated_at FROM user_context WHERE channel_id=? AND user_id=?",
                (channel_id, user_id),
            ).fetchone()
        if not row or int(time.time()) - row[3] > max_age_seconds:
            return None
        return {
            "game": row[0],
            "entry_id": row[1],
            "pending_question": row[2],
        }
