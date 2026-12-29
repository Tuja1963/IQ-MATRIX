import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from bot import IQMatrixBot


class FakeContext:
    def __init__(self, value=None):
        self.value = value
        self.saved = []

    def get(self, channel_id, user_id):
        return self.value

    def save(self, channel_id, user_id, game, entry_id):
        self.saved.append((channel_id, user_id, game, entry_id))


def make_message(content, channel_id=123, author_id=456, author_bot=False):
    return SimpleNamespace(
        content=content,
        channel=SimpleNamespace(id=channel_id),
        author=SimpleNamespace(id=author_id, bot=author_bot),
        reply=AsyncMock(),
    )


class BotRoutingTests(unittest.IsolatedAsyncioTestCase):
    def make_bot(self, context=None):
        with patch("bot.ContextStore", return_value=context or FakeContext()):
            bot = IQMatrixBot(channel_id=123, database_path=":memory:")
        return bot

    async def test_ignores_messages_outside_knowledge_channel(self):
        bot = self.make_bot()
        message = make_message("Wie bekomme ich Sonnenaufgang?", channel_id=999)
        await bot.on_message(message)
        message.reply.assert_not_awaited()
        await bot.close()

    async def test_ignores_messages_from_bots(self):
        bot = self.make_bot()
        message = make_message("Wie bekomme ich Sonnenaufgang?", author_bot=True)
        await bot.on_message(message)
        message.reply.assert_not_awaited()
        await bot.close()

    async def test_answers_known_question_and_saves_context(self):
        context = FakeContext()
        bot = self.make_bot(context)
        message = make_message("Wie bekomme ich Sonnenaufgang in GW2?")
        await bot.on_message(message)
        message.reply.assert_awaited_once()
        reply = message.reply.await_args.args[0]
        self.assertIn("Guild Wars 2", reply)
        self.assertIn("Quelle", reply)
        self.assertEqual(context.saved[0][2], "Guild Wars 2")
        self.assertEqual(context.saved[0][3], "gw2-sunrise")
        await bot.close()

    async def test_follow_up_uses_previous_topic(self):
        context = FakeContext({"game": "Guild Wars 2", "entry_id": "gw2-sunrise"})
        bot = self.make_bot(context)
        message = make_message("Und wie geht das?")
        await bot.on_message(message)
        message.reply.assert_awaited_once()
        self.assertIn("gw2 sunrise", message.reply.await_args.args[0].lower())
        await bot.close()

    async def test_unknown_question_does_not_invent_answer(self):
        bot = self.make_bot()
        message = make_message("Wie besiege ich den geheimen Endboss in GW2?")
        await bot.on_message(message)
        message.reply.assert_awaited_once()
        self.assertIn("keinen geprüften Eintrag", message.reply.await_args.args[0])
        await bot.close()

    async def test_ambiguous_zombies_question_asks_for_game(self):
        bot = self.make_bot()
        message = make_message("Wie finde ich Zombies?")
        await bot.on_message(message)
        message.reply.assert_awaited_once()
        self.assertIn("Welches Spiel meinst du?", message.reply.await_args.args[0])
        await bot.close()


if __name__ == "__main__":
    unittest.main()
