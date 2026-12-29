import os
import unittest
from unittest.mock import patch

from config import load_config


class ConfigTests(unittest.TestCase):
    def test_missing_token_is_rejected(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": "", "KNOWLEDGE_CHANNEL_ID": "123"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "DISCORD_TOKEN fehlt"):
                load_config()

    def test_invalid_channel_id_is_rejected(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": "test-token", "KNOWLEDGE_CHANNEL_ID": "abc"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "KNOWLEDGE_CHANNEL_ID"):
                load_config()

    def test_valid_config_uses_default_database_path(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": " test-token ", "KNOWLEDGE_CHANNEL_ID": "123"}, clear=True):
            config = load_config()

        self.assertEqual(config.token, "test-token")
        self.assertEqual(config.knowledge_channel_id, 123)
        self.assertEqual(config.database_path, "iq_matrix.sqlite3")

    def test_custom_database_path_is_preserved(self):
        values = {
            "DISCORD_TOKEN": "test-token",
            "KNOWLEDGE_CHANNEL_ID": "123",
            "DATABASE_PATH": "/data/iq_matrix.sqlite3",
        }
        with patch.dict(os.environ, values, clear=True):
            config = load_config()

        self.assertEqual(config.database_path, "/data/iq_matrix.sqlite3")


if __name__ == "__main__":
    unittest.main()
