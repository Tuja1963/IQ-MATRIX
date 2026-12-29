import json
import tempfile
import unittest
from pathlib import Path

from gw2_items import extract_item_query, format_item_results, load_item_index, normalize_name, search_items


class GW2ItemSearchTests(unittest.TestCase):
    ITEMS = [
        {"id": 1, "name_de": "Sonnenaufgang", "name_en": "Sunrise"},
        {"id": 2, "name_de": "Großschwert des Berserkers", "name_en": "Berserker's Greatsword"},
        {"id": 3, "name_de": "Sonnenstein", "name_en": "Sunstone"},
    ]

    def test_normalizes_case_and_punctuation(self):
        self.assertEqual(normalize_name("  Großschwert! "), "grossschwert")

    def test_finds_german_and_english_names(self):
        self.assertEqual(search_items("sonnenaufgang", self.ITEMS)[0]["id"], 1)
        self.assertEqual(search_items("Sunrise", self.ITEMS)[0]["id"], 1)

    def test_extracts_german_and_english_search_phrases(self):
        self.assertEqual(extract_item_query("Wie finde ich Sonnenaufgang?"), "Sonnenaufgang")
        self.assertEqual(extract_item_query("How do I find Sunrise?"), "Sunrise")
        self.assertEqual(extract_item_query("Suche nach Großschwert in GW2"), "Großschwert")

    def test_exact_match_ranks_above_partial_match(self):
        self.assertEqual(search_items("Sonnenaufgang", self.ITEMS)[0]["id"], 1)

    def test_short_or_unknown_query_returns_no_results(self):
        self.assertEqual(search_items("x", self.ITEMS), [])
        self.assertEqual(search_items("nicht vorhanden", self.ITEMS), [])

    def test_loads_valid_index_and_ignores_invalid_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "items.json"
            path.write_text(json.dumps([{"id": 7, "name_de": "Test"}, {"id": "bad"}, "bad"]), encoding="utf-8")
            self.assertEqual([item["id"] for item in load_item_index(path)], [7])

    def test_formats_result_without_claiming_drop_location(self):
        text = format_item_results([{"id": 1, "name": "Sonnenaufgang", "type": "Weapon", "rarity": "Legendary", "level": 80}])
        self.assertIn("Sonnenaufgang", text)
        self.assertIn("nicht automatisch den Fundort", text)


if __name__ == "__main__":
    unittest.main()
