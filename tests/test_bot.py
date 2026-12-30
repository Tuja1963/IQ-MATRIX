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

    def save(self, channel_id, user_id, game, entry_id, pending_question=None):
        self.saved.append((channel_id, user_id, game, entry_id, pending_question))
        self.value = {
            "game": game,
            "entry_id": entry_id,
            "pending_question": pending_question,
        }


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
        self.assertEqual(context.saved[0][3], "gw2-sunrise-recipe")
        await bot.close()

    async def test_game_clarification_keeps_original_question(self):
        context = FakeContext()
        bot = self.make_bot(context)
        first = make_message("Kannst du mir den Casino Heist erklären?")
        await bot.on_message(first)
        first.reply.assert_awaited_once()
        self.assertEqual(context.saved[-1][2], None)
        self.assertEqual(context.saved[-1][4], "Kannst du mir den Casino Heist erklären?")

        second = make_message("GTA Online")
        await bot.on_message(second)
        second.reply.assert_awaited_once()
        reply = second.reply.await_args.args[0]
        self.assertIn("Casino-Heist", reply)
        self.assertIn("Diamond", reply)
        self.assertEqual(context.saved[-1][2], "GTA Online")
        self.assertIsNone(context.saved[-1][4])
        await bot.close()

    async def test_follow_up_uses_previous_topic(self):
        context = FakeContext({"game": "Guild Wars 2", "entry_id": "gw2-sunrise"})
        bot = self.make_bot(context)
        message = make_message("Und wie geht das?")
        await bot.on_message(message)
        message.reply.assert_awaited_once()
        reply = message.reply.await_args.args[0]
        self.assertIn("guild wars 2", reply.lower())
        self.assertIn("Was möchtest du dazu als Nächstes wissen?", reply)
        self.assertNotIn("Die vier Bestandteile", reply)
        await bot.close()

    async def test_unknown_question_does_not_invent_answer(self):
        bot = self.make_bot()
        message = make_message("Wie besiege ich den geheimen Endboss in GW2?")
        with patch("bot.search_live_sources", new_callable=AsyncMock) as live_search:
            live_search.return_value = []
            await bot.on_message(message)
        live_search.assert_awaited_once_with("Guild Wars 2", "Wie besiege ich den geheimen Endboss in GW2?")
        message.reply.assert_awaited_once()
        reply = message.reply.await_args.args[0]
        self.assertIn("keinen geprüften Eintrag", reply)
        self.assertIn("Guild Wars 2 Wiki", reply)
        self.assertIn("noch keine Live-Suche", reply)
        await bot.close()

    async def test_curated_gw2_knowledge_precedes_item_search(self):
        bot = self.make_bot()
        message = make_message("Wie bekomme ich Sonnenaufgang in GW2?")
        with patch("bot.search_items") as item_search, patch("bot.fetch_item_details", new_callable=AsyncMock) as fetch_details:
            await bot.on_message(message)
        item_search.assert_not_called()
        fetch_details.assert_not_awaited()
        message.reply.assert_awaited_once()
        self.assertIn("vier Bestandteile", message.reply.await_args.args[0])
        await bot.close()

    async def test_unknown_gw2_question_uses_live_research_results(self):
        bot = self.make_bot()
        question = "Wie bekomme ich den Greif in GW2?"
        message = make_message(question)
        results = [{
            "title": "Greif",
            "excerpt": "Der Greif ist ein Reittier.",
            "url": "https://wiki-de.guildwars2.com/wiki/Greif",
            "source": "Guild Wars 2 Wiki (Deutsch)",
            "source_type": "Community-Wiki",
        }]
        with patch("bot.search_live_sources", new_callable=AsyncMock) as live_search:
            live_search.return_value = results
            await bot.on_message(message)
        live_search.assert_awaited_once_with("Guild Wars 2", question)
        reply = message.reply.await_args.args[0]
        self.assertIn("Live-Recherche", reply)
        self.assertIn("Community-Wiki", reply)
        self.assertIn("Der Greif ist ein Reittier", reply)
        await bot.close()

    async def test_bare_gw2_name_does_not_trigger_item_search(self):
        bot = self.make_bot()
        message = make_message("Guild Wars 2")
        with patch("bot.search_items") as item_search, patch("bot.search_live_sources", new_callable=AsyncMock) as live_search:
            await bot.on_message(message)
        item_search.assert_not_called()
        live_search.assert_not_awaited()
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

    async def test_news_request_uses_detected_game_and_saves_news_context(self):
        context = FakeContext()
        bot = self.make_bot(context)
        message = make_message("Gibt es Neuigkeiten zu GTA Online?")
        with patch("bot.fetch_latest_news", new_callable=AsyncMock) as fetch_news:
            fetch_news.return_value = [{
                "title": "Neues Update",
                "url": "https://example.org/news",
                "date": "29.12.2026",
                "summary": "Kurzmeldung",
            }]
            await bot.on_message(message)
        fetch_news.assert_awaited_once_with("GTA Online")
        message.reply.assert_awaited_once()
        self.assertIn("Neues Update", message.reply.await_args.args[0])
        self.assertIn("https://example.org/news", message.reply.await_args.args[0])
        self.assertEqual(context.saved[0][2:4], ("GTA Online", "steam-news"))
        await bot.close()

    async def test_news_request_without_game_asks_for_game(self):
        bot = self.make_bot()
        message = make_message("Was gibt es an Neuigkeiten?")
        with patch("bot.fetch_latest_news", new_callable=AsyncMock) as fetch_news:
            await bot.on_message(message)
        fetch_news.assert_not_awaited()
        message.reply.assert_awaited_once()
        self.assertIn("Zu welchem Spiel", message.reply.await_args.args[0])
        await bot.close()

    async def test_news_request_handles_api_failure_without_crashing(self):
        bot = self.make_bot()
        message = make_message("Gibt es Neuigkeiten zu GTA Online?")
        with patch("bot.fetch_latest_news", new_callable=AsyncMock) as fetch_news:
            fetch_news.side_effect = RuntimeError("temporary API failure")
            await bot.on_message(message)
        message.reply.assert_awaited_once()
        self.assertIn("gerade nicht erreichbar", message.reply.await_args.args[0])
        self.assertFalse(bot.context.saved)
        await bot.close()


    async def test_database_read_failure_does_not_block_known_answer(self):
        class BrokenReadContext(FakeContext):
            def get(self, channel_id, user_id):
                raise OSError("database unavailable")

        bot = self.make_bot(BrokenReadContext())
        message = make_message("Wie bekomme ich Sonnenaufgang in GW2?")
        await bot.on_message(message)
        message.reply.assert_awaited_once()
        self.assertIn("Guild Wars 2", message.reply.await_args.args[0])
        await bot.close()

    async def test_database_write_failure_does_not_block_known_answer(self):
        class BrokenWriteContext(FakeContext):
            def save(self, channel_id, user_id, game, entry_id):
                raise OSError("database is read-only")

        bot = self.make_bot(BrokenWriteContext())
        message = make_message("Wie bekomme ich Sonnenaufgang in GW2?")
        await bot.on_message(message)
        message.reply.assert_awaited_once()
        self.assertIn("Quelle", message.reply.await_args.args[0])
        await bot.close()

    async def test_reply_uses_real_line_breaks(self):
        bot = self.make_bot()
        message = make_message("Wie bekomme ich Sonnenaufgang in GW2?")
        await bot.on_message(message)
        reply = message.reply.await_args.args[0]
        self.assertIn("\n", reply)
        self.assertNotIn("\\n", reply)
        await bot.close()

    async def test_repeated_ready_event_is_safe_after_reconnect(self):
        bot = self.make_bot()
        # on_ready can fire again after reconnect; it must not create/reset
        # state or schedule duplicate background work.
        await bot.on_ready()
        await bot.on_ready()
        self.assertIsNotNone(bot.context)
        await bot.close()

    async def test_resumed_event_is_safe(self):
        bot = self.make_bot()
        await bot.on_resumed()
        self.assertIsNotNone(bot.context)
        await bot.close()


if __name__ == "__main__":
    unittest.main()
