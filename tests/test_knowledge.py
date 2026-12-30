import json
import unittest
from pathlib import Path

from knowledge import detect_game, format_follow_up, is_bare_game_name, load_entries, search_knowledge
from knowledge.sources import detect_source_topic, format_source_directory, get_sources_for_game, load_source_registry
from steam_news import STEAM_APP_IDS, clean_blurb, parse_news
from source_research import build_article_url, clean_wiki_text, format_live_results, parse_search_payload


ENTRIES = [
    {"id": "a", "game": "Guild Wars 2", "aliases": ["gw2", "guild wars 2"],
     "keywords": ["sonnenaufgang", "legendäres großschwert"], "answer": "Antwort", "source": "https://example.org"},
    {"id": "b", "game": "GTA Online", "aliases": ["gta online"],
     "keywords": ["terrorbyte", "fahrzeug kaufen"], "answer": "Antwort", "source": "https://example.org"},
]


class KnowledgeTests(unittest.TestCase):

    def test_bare_game_name_is_not_a_live_research_query(self):
        entries = load_entries()
        self.assertTrue(is_bare_game_name("Guild Wars 2", "Guild Wars 2", entries))
        self.assertTrue(is_bare_game_name("GW2", "Guild Wars 2", entries))
        self.assertFalse(is_bare_game_name("Welche Karten gibt es in GW2?", "Guild Wars 2", entries))

    def test_source_registry_covers_all_six_games(self):
        registry = load_source_registry()
        self.assertEqual(len(registry), 6)
        self.assertEqual(set(registry), {
            "Guild Wars 2", "GTA Online",
            "Call of Duty: Black Ops Cold War",
            "Call of Duty: Modern Warfare III",
            "Battlefield 6", "Farming Simulator 25",
        })

    def test_official_sources_are_prioritized(self):
        registry = load_source_registry()
        for game, sources in registry.items():
            with self.subTest(game=game):
                self.assertEqual(sources, sorted(sources, key=lambda item: item["priority"]))
                self.assertTrue(sources[0]["type"].startswith("official"))

    def test_topic_routing_prefers_matching_sources(self):
        sources = get_sources_for_game("Guild Wars 2", topic="gegenstaende")
        self.assertEqual(sources[0]["id"], "gw2-api")
        self.assertIn("gw2-wiki-de", [source["id"] for source in sources])

    def test_source_topic_detects_map_questions(self):
        self.assertEqual(detect_source_topic("Welche Karten gibt es in GW2?"), "karten")

    def test_source_topic_detects_weapon_questions(self):
        self.assertEqual(detect_source_topic("Wo finde ich ein Gewehr?"), "waffen")

    def test_source_topic_avoids_ambiguous_questions(self):
        self.assertIsNone(detect_source_topic("Was soll ich machen?"))

    def test_source_directory_uses_detected_topic(self):
        response = format_source_directory("Guild Wars 2", topic="karten")
        self.assertIn("Thema **karten**", response)
        self.assertIn("Guild Wars 2 Wiki (Deutsch)", response)

    def test_live_research_result_parser_cleans_and_attributes_wiki_extracts(self):
        payload = {"query": {"pages": {"1": {
            "title": "Greif",
            "extract": "<p>Der <b>Greif</b> ist ein Reittier.</p>",
        }}}}
        source = {
            "article_base": "https://wiki-de.guildwars2.com/wiki/",
            "label": "Guild Wars 2 Wiki (Deutsch)",
            "source_type": "Community-Wiki",
        }
        results = parse_search_payload(payload, source)
        self.assertEqual(results[0]["excerpt"], "Der Greif ist ein Reittier.")
        self.assertEqual(results[0]["url"], "https://wiki-de.guildwars2.com/wiki/Greif")
        self.assertEqual(results[0]["source_type"], "Community-Wiki")

    def test_live_research_rejects_empty_extract_without_inventing_content(self):
        payload = {"query": {"pages": {"2": {"title": "Unbekannt", "extract": ""}}}}
        source = {
            "article_base": "https://wiki-de.guildwars2.com/wiki/",
            "label": "Guild Wars 2 Wiki (Deutsch)",
            "source_type": "Community-Wiki",
        }
        results = parse_search_payload(payload, source)
        self.assertIn("Artikel", results[0]["excerpt"])

    def test_wiki_text_and_article_url_are_safely_formatted(self):
        self.assertEqual(clean_wiki_text("A &amp; B <i>Test</i>"), "A & B Test")
        self.assertEqual(
            build_article_url("https://wiki-de.guildwars2.com/wiki/", "Himmelsschuppe"),
            "https://wiki-de.guildwars2.com/wiki/Himmelsschuppe",
        )

    def test_live_research_results_are_labeled_as_unverified_excerpts(self):
        result = {
            "title": "Greif",
            "excerpt": "Ein Reittier.",
            "url": "https://wiki-de.guildwars2.com/wiki/Greif",
            "source": "Guild Wars 2 Wiki (Deutsch)",
            "source_type": "Community-Wiki",
        }
        formatted = format_live_results("Guild Wars 2", [result])
        self.assertIn("Community-Wiki", formatted)
        self.assertIn("keine vollständig geprüfte", formatted)

    def test_unknown_game_has_no_sources(self):
        self.assertEqual(get_sources_for_game("Nicht unterstütztes Spiel"), [])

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


    def test_gta_entries_use_gta_specific_source_urls(self):
        entries = load_entries()
        gta_entries = [entry for entry in entries if entry["game"] == "GTA Online"]
        for entry in gta_entries:
            with self.subTest(entry=entry["id"]):
                self.assertNotIn("/reddeadonline/", entry["source"])
        expected_sources = {
            "gta-online-basics": "https://www.rockstargames.com/de/gta-online/guides/7772",
            "gta-online-private-session": "https://support.rockstargames.com/articles/31APtkE7eAcCvMko89u0Hl/accessing-a-new-invite-only-session",
            "gta-online-diamond-casino-heist-start": "https://support.rockstargames.com/articles/4OEcGkGmIzcLWeuIAjkgiJ/gtav-title-update-1-49-notes-ps4-xbox-one-pc",
            "gta-online-cayo-perico-start": "https://support.rockstargames.com/articles/40DXx9Wwayl0N9Hzk8x1hS/gtav-title-update-1-52-notes-ps4-xbox-one-pc",
        }
        for entry_id, source in expected_sources.items():
            entry = next(item for item in gta_entries if item["id"] == entry_id)
            self.assertEqual(entry["source"], source)

    def test_expanded_catalogue_has_at_least_two_entries_per_game(self):
        entries = load_entries()
        counts = {game: sum(item["game"] == game for item in entries) for game in {e["game"] for e in entries}}
        self.assertTrue(all(count >= 2 for count in counts.values()), counts)

    def test_greeting_and_generic_words_do_not_create_match(self):
        entries = load_entries()
        self.assertIsNone(search_knowledge("Hallo Bot, wie finde ich etwas?", entries, "Guild Wars 2"))

    def test_weapon_question_matches_weapon_entry(self):
        entries = load_entries()
        match = search_knowledge("Hallo Bot, wie finde ich eine Waffe?", entries, "Guild Wars 2")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-weapon-search")

    def test_zombies_question_needs_game_context(self):
        entries = load_entries()
        self.assertIsNone(search_knowledge("Wie finde ich Zombies?", entries))

    def test_bare_game_name_does_not_match_unrelated_knowledge(self):
        entries = load_entries()
        self.assertIsNone(search_knowledge("Guild Wars 2", entries, "Guild Wars 2"))

    def test_gw2_first_mount_question_matches_raptor_entry(self):
        entries = load_entries()
        match = search_knowledge(
            "Guild Wars 2 wie bekomme ich ein reitier",
            entries,
            "Guild Wars 2",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-first-mount-raptor")

    def test_cold_war_ray_gun_question_uses_specific_entry(self):
        entries = load_entries()
        match = search_knowledge("Wie bekomme ich die Ray Gun?", entries, "Call of Duty: Black Ops Cold War")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "cold-war-raygun")

    def test_follow_up_is_recognized(self):
        from knowledge import find_entry, is_follow_up
        entries = load_entries()
        self.assertTrue(is_follow_up("Und wie geht das?"))
        self.assertFalse(is_follow_up("Wo finde ich Zombies?"))
        self.assertEqual(find_entry("gw2-sunrise", entries)["id"], "gw2-sunrise")

    def test_realistic_questions_for_all_supported_games(self):
        entries = load_entries()
        examples = [
            ("Hallo Bot, wie finde ich eine Waffe?", "Guild Wars 2", "gw2-weapon-search"),
            ("Wie finde ich Zombies?", "Call of Duty: Black Ops Cold War", "cold-war-zombies"),
            ("Wo finde ich bestimmte Baupläne?", "Call of Duty: Modern Warfare III", "mw3-zombies"),
            ("Welche Klasse eignet sich als Sanitäter?", "Battlefield 6", "battlefield6-medic"),
            ("Wie funktioniert die Tierzucht?", "Farming Simulator 25", "fs25-animal-husbandry"),
            ("Wo finde ich den Terrorbyte?", "GTA Online", "gta-online-terrorbyte"),
            ("Wie funktioniert das Lager im Nachtclub?", "GTA Online", "gta-nightclub-warehouse"),
            ("Was fressen Schafe und was geben sie?", "Farming Simulator 25", "fs25-sheep"),
            ("Wie trainiere ich Pferde?", "Farming Simulator 25", "fs25-horses"),
            ("Welche Aufgaben hat der Engineer?", "Battlefield 6", "bf6-engineer"),
            ("Was macht Recon in BF6?", "Battlefield 6", "bf6-recon"),
            ("Wie kann ich Teamkameraden wiederbeleben?", "Battlefield 6", "battlefield6-medic"),
            ("Wie funktioniert Tierhaltung?", "Farming Simulator 25", "fs25-animal-husbandry"),
            ("Wie verbessere ich Perks in Cold War Zombies?", "Call of Duty: Black Ops Cold War", "cold-war-upgrades"),
            ("Wie verdiene ich Essence durch Verträge in MW3 Zombies?", "Call of Duty: Modern Warfare III", "mw3-zombies-contract-essence"),
            ("Wie funktionieren Meisterschaften in GW2?", "Guild Wars 2", "gw2-mastery"),
            ("Wie funktionieren Produktionsketten in FS25?", "Farming Simulator 25", "fs25-production-chains-basics"),
            ("Wie funktioniert die Produktion im Bunker?", "GTA Online", "gta-bunker"),
            ("Was macht die Assault-Klasse in BF6?", "Battlefield 6", "bf6-assault"),
        ]
        for question, game, expected_id in examples:
            with self.subTest(question=question, game=game):
                match = search_knowledge(question, entries, game)
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)


    def test_overlapping_keywords_resolve_to_the_specific_topic(self):
        entries = load_entries()
        cases = [
            ("Waffe finden", "Guild Wars 2", "gw2-weapon-search"),
            ("Schafe", "Farming Simulator 25", "fs25-sheep"),
            ("schematic", "Call of Duty: Modern Warfare III", "mw3-zombies"),
        ]
        for question, game, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, game)
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)

    def test_follow_up_keeps_topic_without_repeating_answer(self):
        entry = {"id": "gw2-sunrise", "game": "Guild Wars 2", "answer": "Lange vorige Antwort"}
        reply = format_follow_up(entry)
        self.assertIn("\n", reply)
        self.assertIn("gw2 sunrise", reply)
        self.assertNotIn("Lange vorige Antwort", reply)

    def test_mw3_schematic_entry_uses_specific_official_guide(self):
        entry = next(item for item in load_entries() if item["id"] == "mw3-schematic-exfil")
        self.assertEqual(
            entry["source"],
            "https://www.callofduty.com/guides/zombies/call-of-duty-guides-modern-warfare-zombies-acquisitions",
        )


    def test_gta5_alias_is_detected(self):
        entries = load_entries()
        self.assertEqual(detect_game("Kannst du mir GTA5 erklären?", entries), "GTA Online")



    def test_casino_heist_prerequisite_question_has_one_clear_match(self):
        entries = load_entries()
        match = search_knowledge(
            "Welche Voraussetzung brauche ich für den Casino Heist?",
            entries,
            "GTA Online",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gta-online-diamond-casino-heist-start")

    def test_ranger_answer_explains_expansion_weapon_unlocks(self):
        entries = load_entries()
        entry = next(item for item in entries if item["id"] == "gw2-ranger-weapons-and-pet")
        answer = entry["answer"]
        self.assertIn("Expanded Weapon Proficiency", answer)
        self.assertIn("Janthir Wilds", answer)
        self.assertIn("Weaponmaster Training", answer)
        self.assertIn("Ungezähmter", answer)
        self.assertIn("Dolch ist über die Elite-Spezialisierung Seelenwandler", answer)
        self.assertIn("Haupthand:** Schwert und Axt", answer)
        self.assertIn("Nebenhand:** Axt, Dolch", answer)
        self.assertIn("Streitkolben wird über Expanded Weapon Proficiency freigeschaltet", answer)
        self.assertIn("Streitkolben ist ebenfalls über Expanded Weapon Proficiency verfügbar", answer)
        self.assertIn("Tiefland-Speerausbildung", answer)
        self.assertIn("Druide", answer)
        self.assertIn("Seelenwandler", answer)

    def test_ranger_weapon_question_returns_a_real_answer(self):
        entries = load_entries()
        match = search_knowledge(
            "Welche Waffe kann ich mit dem Waldläufer in Guild Wars 2 nutzen?",
            entries,
            "Guild Wars 2",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-ranger-weapons-and-pet")
        self.assertIn("Langbogen", match.entry["answer"])
        self.assertIn("Großschwert", match.entry["answer"])

    def test_gw2_mount_questions_route_to_the_right_guides(self):
        entries = load_entries()
        cases = [
            ("Welche Reittiere gibt es in GW2?", "gw2-mounts-overview"),
            ("Wie bekomme ich alle Reittiere in Guild Wars 2?", "gw2-mounts-overview"),
            ("Wie bekomme ich Springer, Skimmer und Schakal?", "gw2-path-of-fire-mounts"),
            ("Wie bekomme ich Greif, Rollkäfer und Himmelsschuppe?", "gw2-advanced-mounts"),
            ("Wie schalte ich die Kriegsklaue für PvE frei?", "gw2-warclaw-unlock"),
            ("Wie bekomme ich die Belagerungsschildkröte?", "gw2-siege-turtle-unlock"),
            ("Wie schalte ich den Skimmer über Visions of Eternity frei?", "gw2-skimmer-visions-of-eternity"),
            ("Wie bekomme ich ein Reittier in Guild Wars 2?", "gw2-first-mount-raptor"),
        ]
        for question, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, "Guild Wars 2")
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)

    def test_new_knowledge_entries_match_realistic_questions(self):
        entries = load_entries()
        cases = [
            ("Wie fange ich in Cold War Zombies an?", "Call of Duty: Black Ops Cold War", "cold-war-zombies-getting-started"),
            ("Wie schalte ich einen MW3-Zombies-Bauplan dauerhaft frei?", "Call of Duty: Modern Warfare III", "mw3-zombies-schematic-basics"),
            ("Wie funktionieren geschlossene Waffen in BF6?", "Battlefield 6", "bf6-weapon-class-rules"),
            ("Wie ist die Reihenfolge bei der Feldarbeit in FS25?", "Farming Simulator 25", "fs25-fieldwork-basics"),
            ("Wie funktioniert der Diamond Casino Heist?", "GTA Online", "gta-casino-heist-overview"),
        ]
        for question, game, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, game)
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)


    def test_specific_ranger_question_beats_generic_weapon_entry(self):
        entries = load_entries()
        match = search_knowledge(
            "Welche Waffe kann ich mit dem Waldläufer in Guild Wars 2 nutzen?",
            entries,
            "Guild Wars 2",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-ranger-weapons-and-pet")

    def test_generic_weapon_question_keeps_generic_weapon_entry(self):
        entries = load_entries()
        match = search_knowledge("Welche Waffe kann ich nutzen?", entries, "Guild Wars 2")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-weapon-search")

    def test_many_synonyms_do_not_outvote_a_specific_exact_topic(self):
        entries = [
            {"id": "generic", "game": "Test", "keywords": ["waffe", "waffen", "waffe finden", "waffe suchen"],
             "answer": "Generisch", "source": "https://example.org"},
            {"id": "specific", "game": "Test", "keywords": ["waldläufer waffe"],
             "answer": "Spezifisch", "source": "https://example.org"},
        ]
        match = search_knowledge("Welche Waffe nutzt der Waldläufer?", entries, "Test")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "specific")

    def test_specific_mw3_schematic_question_beats_generic_zombies_entry(self):
        entries = load_entries()
        match = search_knowledge(
            "Wie schalte ich einen MW3-Zombies-Bauplan dauerhaft frei?",
            entries,
            "Call of Duty: Modern Warfare III",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "mw3-zombies-schematic-basics")


    def test_cold_war_multiplayer_loadout_question_uses_loadout_entry(self):
        entries = load_entries()
        match = search_knowledge(
            "Wie erstelle ich ein Loadout in Cold War Multiplayer?",
            entries,
            "Call of Duty: Black Ops Cold War",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "cold-war-multiplayer-loadouts")
        self.assertIn("Create-a-Class", match.entry["answer"])
        self.assertIn("Rang 4", match.entry["answer"])

    def test_mw3_multiplayer_loadout_question_uses_loadout_entry(self):
        entries = load_entries()
        match = search_knowledge(
            "Wie baue ich ein Multiplayer-Loadout in MW3?",
            entries,
            "Call of Duty: Modern Warfare III",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "mw3-multiplayer-loadouts")
        self.assertIn("Spielerstufe 4", match.entry["answer"])
        self.assertIn("Weste", match.entry["answer"])


    def test_bf6_vehicle_question_uses_vehicle_guide(self):
        entries = load_entries()
        match = search_knowledge(
            "Wie kann ich in Battlefield 6 Fahrzeuge anpassen?",
            entries,
            "Battlefield 6",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "bf6-vehicles-basics")
        self.assertIn("Ausrüstungen > Fahrzeuge", match.entry["answer"])
        self.assertIn("Pionier", match.entry["answer"])


    def test_cold_war_campaign_question_uses_campaign_entry(self):
        entries = load_entries()
        match = search_knowledge(
            "Wie ändere ich den Schwierigkeitsgrad in der Cold War Kampagne?",
            entries,
            "Call of Duty: Black Ops Cold War",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "cold-war-campaign-basics")
        self.assertIn("Pausenmenü", match.entry["answer"])
        self.assertIn("Nowhere Left to Run", match.entry["answer"])

    def test_mw3_open_combat_question_uses_campaign_entry(self):
        entries = load_entries()
        match = search_knowledge(
            "Wie funktionieren die Open Combat Missions in MW3?",
            entries,
            "Call of Duty: Modern Warfare III",
        )
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "mw3-campaign-open-combat")
        self.assertIn("mehrere Wege", match.entry["answer"])
        self.assertIn("Ausrüstung", match.entry["answer"])


    def test_common_follow_up_phrasings_route_to_specific_entries(self):
        entries = load_entries()
        cases = [
            ("Wie verbessere ich meine Fähigkeiten in Cold War Zombies?", "Call of Duty: Black Ops Cold War", "cold-war-zombies-progression"),
            ("Wie bekomme ich Baupläne in MW3 Zombies dauerhaft?", "Call of Duty: Modern Warfare III", "mw3-zombies-schematic-basics"),
            ("Welche Waffenregeln gibt es in BF6?", "Battlefield 6", "bf6-weapon-class-rules"),
        ]
        for question, game, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, game)
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)


    def test_gw2_dodge_question_uses_practical_dodge_entry(self):
        entries = load_entries()
        match = search_knowledge("Wie weiche ich Angriffen in GW2 aus?", entries, "Guild Wars 2")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-dodging-basics")
        self.assertIn("50 Ausdauer", match.entry["answer"])

    def test_gw2_downed_state_question_has_revival_guidance(self):
        entries = load_entries()
        match = search_knowledge("Was passiert, wenn ich in GW2 sterbe?", entries, "Guild Wars 2")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-downed-state")
        self.assertIn("wiederbeleben", match.entry["answer"])

    def test_fs25_crop_calendar_question_uses_seasonal_growth_entry(self):
        entries = load_entries()
        match = search_knowledge("Wann kann ich in FS25 welche Feldfrucht säen?", entries, "Farming Simulator 25")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "fs25-crop-calendar-seasons")
        self.assertIn("Saisonales Wachstum", match.entry["answer"])

    def test_fs25_rain_harvest_question_uses_weather_entry(self):
        entries = load_entries()
        match = search_knowledge("Warum kann ich bei Regen in FS25 nicht ernten?", entries, "Farming Simulator 25")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "fs25-weather-harvest")
        self.assertIn("Regen oder Schnee", match.entry["answer"])


    def test_every_knowledge_entry_has_at_least_one_retrievable_keyword(self):
        entries = load_entries()
        unreachable = []
        for entry in entries:
            reachable = any(
                (match := search_knowledge(keyword, entries, entry["game"])) is not None
                and match.entry["id"] == entry["id"]
                for keyword in entry["keywords"]
            )
            if not reachable:
                unreachable.append(entry["id"])
        self.assertEqual(
            unreachable,
            [],
            "Diese Einträge lassen sich mit keinem ihrer eigenen Suchbegriffe gezielt finden.",
        )



    def test_gw2_everyday_basics_are_retrievable(self):
        entries = load_entries()
        cases = [
          [
                    "Welche Hauptstadt hat das Volk der Asura?",
                    "gw2-races-capitals"
          ],
          [
                    "Wo starten die Sylvari?",
                    "gw2-race-starting-areas"
          ],
          [
                    "Welche Klassen gibt es in Guild Wars 2?",
                    "gw2-professions-basics"
          ],
          [
                    "Kann ich mein Volk später wechseln?",
                    "gw2-character-race-choice"
          ],
          [
                    "Was ist eine Heimatinstanz?",
                    "gw2-home-instance"
          ],
          [
                    "Was gibt es in Löwenstein?",
                    "gw2-lions-arch-hub"
          ],
          [
                    "Wie funktionieren Wegmarken?",
                    "gw2-waypoints-travel"
          ],
          [
                    "Wie fange ich mit Handwerk an?",
                    "gw2-crafting-basics"
          ],
          [
                    "Was ist der Unterschied zwischen exotischer und aufgestiegener Ausrüstung?",
                    "gw2-equipment-basics"
          ],
          [
                    "Was ist der Unterschied zwischen Heldenpunkten und Beherrschungspunkten?",
                    "gw2-hero-points-vs-mastery"
          ],
          [
                    "Was bringen Sprungrätsel?",
                    "gw2-jumping-puzzles-purpose"
          ],
          [
                    "Wie funktioniert der Kartenabschluss?",
                    "gw2-map-exploration-basics"
          ],
          [
                    "Wo finde ich geheime Höhlen und Mini-Dungeons?",
                    "gw2-secret-areas-and-mini-dungeons"
          ]
]
        for question, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, "Guild Wars 2")
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)


    def test_gw2_map_goal_guides_route_to_practical_events_and_currencies(self):
        entries = load_entries()
        cases = [
            ("Wo farme ich Banditenwappen in GW2?", "gw2-silverwastes-riba"),
            ("Was bringt die Octovine im Aurischen Becken?", "gw2-auric-basin-octovine"),
            ("Wo bekomme ich Chak-Eier?", "gw2-tangled-depths-chak-gerent"),
            ("Wie farme ich in Dragonfall?", "gw2-dragonfall-farm"),
            ("Was sind Kriegsvorräte in Drizzlewood?", "gw2-drizzlewood-coast-meta"),
            ("Wo bekomme ich Ewige Eisscherben?", "gw2-bjora-marches-drakkar"),
            ("Welche Karten eignen sich für aufgestiegenen Schmuck?", "gw2-map-currencies-ascended-trinkets"),
        ]
        for question, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, "Guild Wars 2")
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)


    def test_gw2_canthan_raptor_taxi(self):
        entries = load_entries()
        cases = [
            ("Wo finde ich ein Raptor-Taxi?", "gw2-raptor-taxi-cantha"),
            ("Wie komme ich mit dem Raptor Taxi nach Zen Daijun?", "gw2-raptor-taxi-cantha"),
        ]
        for question, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, "Guild Wars 2")
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)

    def test_gw2_eye_of_the_north_services(self):
        entries = load_entries()
        cases = [
            ("Was gibt es im Auge des Nordens?", "gw2-eye-of-the-north-services"),
            ("Wie funktioniert das neue Schnellreise-Portal im Auge des Nordens?", "gw2-eye-of-the-north-services"),
        ]
        for question, expected_id in cases:
            with self.subTest(question=question):
                match = search_knowledge(question, entries, "Guild Wars 2")
                self.assertIsNotNone(match)
                self.assertEqual(match.entry["id"], expected_id)

    def test_gw2_mount_special_abilities(self):
        entries = load_entries()
        match = search_knowledge("Was sind die Besonderheiten der Mounts?", entries, "Guild Wars 2")
        self.assertIsNotNone(match)
        self.assertEqual(match.entry["id"], "gw2-mount-special-abilities")
        self.assertIn("Belagerungsschildkröte", match.entry["answer"])

class SteamNewsTests(unittest.TestCase):
    def test_all_supported_games_have_the_expected_steam_app_ids(self):
        self.assertEqual(STEAM_APP_IDS, {
            "GTA Online": 3240220,
            "Call of Duty: Black Ops Cold War": 1985810,
            "Call of Duty: Modern Warfare III": 3595270,
            "Battlefield 6": 2807960,
            "Farming Simulator 25": 2300320,
            "Guild Wars 2": 1284210,
        })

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
