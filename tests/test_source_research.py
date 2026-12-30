import unittest

from source_research import (
    MEDIAWIKI_SOURCES,
    build_article_url,
    clean_wiki_text,
    format_live_results,
    parse_search_payload,
    search_live_sources,
)


class SourceResearchFormattingTests(unittest.TestCase):
    def test_clean_wiki_text_removes_markup_and_decodes_entities(self):
        self.assertEqual(
            clean_wiki_text("<b>Reittier</b> &amp; Sammlung"),
            "Reittier & Sammlung",
        )

    def test_article_url_encodes_title_without_losing_parentheses(self):
        self.assertEqual(
            build_article_url("https://wiki.example/wiki/", "Greif (Reittier)"),
            "https://wiki.example/wiki/Greif_(Reittier)",
        )

    def test_parse_search_payload_keeps_source_attribution(self):
        source = MEDIAWIKI_SOURCES["Guild Wars 2"]
        payload = {
            "query": {
                "pages": {
                    "42": {
                        "title": "Greif",
                        "extract": "Ein <b>Reittier</b> in Tyria.",
                    }
                }
            }
        }
        results = parse_search_payload(payload, source)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Greif")
        self.assertEqual(results[0]["excerpt"], "Ein Reittier in Tyria.")
        self.assertEqual(results[0]["source_type"], "Community-Wiki")
        self.assertTrue(results[0]["url"].endswith("/Greif"))

    def test_empty_extract_uses_honest_fallback_not_invented_details(self):
        source = MEDIAWIKI_SOURCES["Guild Wars 2"]
        results = parse_search_payload(
            {"query": {"pages": {"1": {"title": "Unbekannt"}}}},
            source,
        )
        self.assertIn("Artikel", results[0]["excerpt"])
        self.assertNotIn("Fundort", results[0]["excerpt"])

    def test_format_results_labels_community_source_and_limits_count(self):
        results = [
            {
                "title": f"Treffer {index}",
                "excerpt": "Kurzer Auszug.",
                "url": f"https://example.org/{index}",
                "source": "GW2 Wiki",
                "source_type": "Community-Wiki",
            }
            for index in range(3)
        ]
        formatted = format_live_results("Guild Wars 2", results)
        self.assertIn("Live-Recherche", formatted)
        self.assertIn("Community-Wiki", formatted)
        self.assertIn("Treffer 0", formatted)
        self.assertIn("Treffer 1", formatted)
        self.assertNotIn("Treffer 2", formatted)
        self.assertIn("keine vollständig geprüfte", formatted)


class UnsupportedSourceTests(unittest.IsolatedAsyncioTestCase):
    async def test_unsupported_game_returns_no_results_without_fallback(self):
        results = await search_live_sources("GTA Online", "Fahrzeug Fundort")
        self.assertEqual(results, [])

    async def test_too_short_query_returns_no_results(self):
        results = await search_live_sources("Guild Wars 2", "  ")
        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
