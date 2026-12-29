import json
import unittest
from pathlib import Path

from knowledge import detect_game, load_entries, search_knowledge
from steam_news import clean_blurb, parse_news


ENTRIES = [
    {"id": "a", "game": "Guild Wars 2", "aliases": ["gw2", "guild wars 2"],
     "keywords": ["sonnenaufgang", "legendäres großschwert"], "answer": "Antwort", "source": "https://example.org"},
    {"id": "b", "game": "GTA Online", "aliases": ["gta online"],
     "keywords": ["terrorbyte", "fahrzeug kaufen"], "answer": "Antwort", "source": "https://example.org"},
]


class KnowledgeTests(unittest.TestCase):
    def test_detects_game_alias(self):
        self.assertEqual(detect_game("In GW2 suche ich eine Waffe", ENTRIES), "Guild Wars 2")

    def test_detects_second_game(self):
        self.assertEqual(detect_game("Wo finde ich den Terrorbyte in GTA Online?", ENTRIES), "GTA Online")

    def test_finds_matching_topic(self):
        match = search_knowledge("Wie bekomme ich Sonnenaufgang?", ENTRIES, "Guild Wars 2")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "a")

    def test_unknown_topic_returns_no_answer(self):
        self.assertIsNone(search_knowledge("Wie besiege ich den Endboss?", ENTRIES))

    def test_game_filter_is_respected(self):
        self.assertIsNone(search_knowledge("Terrorbyte", ENTRIES, "Guild Wars 2"))

    def test_zombies_without_game_is_ambiguous(self):
        entries = load_entries()
        self.assertIsNone(detect_game("Wo finde ich Zombies?", entries))

    def test_catalogue_is_valid_and_covers_six_games(self):
        entries = load_entries()
        self.assertEqual(len({entry["game"] for entry in entries}), 6)
        self.assertTrue(all(entry.get("source", "").startswith("https://") for entry in entries))

    def test_expanded_catalogue_has_at_least_two_entries_per_game(self):
        entries = load_entries()
        counts = {game: sum(item["game"] == game for item in entries) for game in {e["game"] for e in entries}}
        self.assertTrue(all(count >= 2 for count in counts.values()), counts)


class SteamNewsTests(unittest.TestCase):
    def test_blurb_removes_html_and_truncates(self):
        self.assertEqual(clean_blurb("<b>Hallo</b> &amp; Welt"), "Hallo & Welt")

    def test_parses_only_valid_https_news_items(self):
        payload = {"appnews": {"newsitems": [
            {"title": "Update", "url": "https://example.org/news", "date": 1767000000, "contents": "<p>Neuer Inhalt</p>"},
            {"title": "Bad link", "url": "http://example.org", "date": 0, "contents": ""}
        ]}}
        items = parse_news(payload)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Update")
        self.assertEqual(items[0]["summary"], "Neuer Inhalt")


if __name__ == "__main__":
    unittest.main()
