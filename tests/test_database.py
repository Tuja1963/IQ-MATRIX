import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import ContextStore


class ContextStorePersistenceTests(unittest.TestCase):
    def test_context_survives_a_new_store_instance(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = str(Path(directory) / "iq_matrix.sqlite3")

            first_run = ContextStore(database_path)
            first_run.save(123, 456, "Guild Wars 2", "gw2-sunrise")

            # A fresh instance simulates the bot starting again after a restart.
            after_restart = ContextStore(database_path)
            self.assertEqual(
                after_restart.get(123, 456),
                {"game": "Guild Wars 2", "entry_id": "gw2-sunrise"},
            )

    def test_context_is_separated_by_channel_and_user(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ContextStore(str(Path(directory) / "iq_matrix.sqlite3"))
            store.save(123, 456, "Guild Wars 2", "gw2-sunrise")

            self.assertIsNone(store.get(999, 456))
            self.assertIsNone(store.get(123, 789))

    def test_expired_context_is_not_returned(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ContextStore(str(Path(directory) / "iq_matrix.sqlite3"))
            store.save(123, 456, "Guild Wars 2", "gw2-sunrise")

            with patch("database.time.time", return_value=2_000_000_000):
                self.assertIsNone(store.get(123, 456, max_age_seconds=1800))


if __name__ == "__main__":
    unittest.main()
