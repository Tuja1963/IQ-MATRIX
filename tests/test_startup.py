import unittest
from types import SimpleNamespace
from unittest.mock import patch

import bot


class StartupTests(unittest.TestCase):
    def test_main_builds_bot_and_enables_reconnect(self):
        config = SimpleNamespace(
            token="test-token",
            knowledge_channel_id=123,
            database_path="/data/iq_matrix.sqlite3",
        )
        with patch("bot.load_config", return_value=config), \
             patch("bot.IQMatrixBot") as bot_class:
            instance = bot_class.return_value
            bot.main()

        bot_class.assert_called_once_with(123, "/data/iq_matrix.sqlite3")
        instance.run.assert_called_once_with("test-token", reconnect=True)


if __name__ == "__main__":
    unittest.main()
