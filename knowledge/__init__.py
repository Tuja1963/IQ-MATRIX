"""Deterministic search over IQ MATRIX's curated game knowledge."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_STOP_WORDS = {
    "hallo", "hey", "hi", "bot", "bitte", "ich", "du", "mir", "mich", "mein",
    "meine", "einen", "eine", "einer", "einem", "der", "die", "das", "den",
    "dem", "des", "ein", "und", "oder", "wie", "wo", "was", "wer", "wann",
    "warum", "finde", "finden", "bekomme", "bekommen", "kriege", "krieg",
    "kann", "kannst", "ist", "sind", "geht", "gehen", "gibt", "es", "zum",
    "zur", "für", "auf", "in", "im", "am", "an", "mit", "von", "zu", "nach",
    "noch", "mal", "denn", "das", "dann", "genau", "eigentlich",
}
_FOLLOW_UP_PHRASES = (
    "und wie geht das", "wie geht das", "und dann", "was nun", "wie weiter",
    "und wie weiter", "was muss ich dann machen", "wie mache ich das",
    "und wo", "welcher schritt", "was brauche ich dafür",
)


@dataclass(frozen=True)
class KnowledgeMatch:
    entry: dict[str, Any]
    score: int


def load_entries(path: str | Path = "knowledge/games.json") -> list[dict[str, Any]]:
    with Path(path).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Die Wissensdatei muss eine Liste enthalten.")
    required = {"id", "game", "keywords", "answer", "source"}
    for index, entry in enumerate(data):
        if not isinstance(entry, dict) or not required.issubset(entry):
            raise ValueError(f"Wissenseintrag {index} ist unvollständig.")
        if not entry["source"].startswith(("https://", "http://")):
            raise ValueError(f"Wissenseintrag {entry['id']} hat keine gültige Quellen-URL.")
    return data


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]+", " ", text.lower()).strip()


def detect_game(message: str, entries: list[dict[str, Any]]) -> str | None:
    text = normalize(message)
    counts: dict[str, int] = {}
    for entry in entries:
        game = entry["game"]
        for alias in entry.get("aliases", []):
            normalized = normalize(alias)
            if normalized and f" {normalized} " in f" {text} ":
                counts[game] = max(counts.get(game, 0), len(normalized.split()))
    if not counts:
        return None
    highest = max(counts.values())
    winners = [game for game, score in counts.items() if score == highest]
    return winners[0] if len(winners) == 1 else None


def is_bare_game_name(message: str, game: str, entries: list[dict[str, Any]]) -> bool:
    """Return True when the message only names the selected game."""
    text = normalize(message)
    aliases = {normalize(game)}
    aliases.update(
        normalize(alias)
        for entry in entries if entry["game"] == game
        for alias in entry.get("aliases", [])
    )
    return text in aliases


def find_entry(entry_id: str | None, entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not entry_id:
        return None
    return next((entry for entry in entries if entry["id"] == entry_id), None)


def is_follow_up(message: str) -> bool:
    text = normalize(message)
    return any(text == phrase or text.startswith(phrase + " ") for phrase in _FOLLOW_UP_PHRASES)


def format_follow_up(entry: dict[str, Any]) -> str:
    """Keep the topic in context without repeating the previous answer."""
    topic = entry["id"].replace("-", " ")
    return (
        f"Wir waren gerade bei **{entry['game']}** – Thema: **{topic}**.\n"
        "Was möchtest du dazu als Nächstes wissen? Zum Beispiel die Zutaten, "
        "den genauen Fundort oder die Voraussetzungen."
    )


def search_knowledge(message: str, entries: list[dict[str, Any]], game: str | None = None) -> KnowledgeMatch | None:
    text = normalize(message)
    # A message that only names the game is not a knowledge question.
    # Otherwise game-name words inside broad keywords can trigger an unrelated answer.
    if game:
        game_aliases = {normalize(game)}
        game_aliases.update(
            normalize(alias)
            for entry in entries if entry["game"] == game
            for alias in entry.get("aliases", [])
        )
        if text in game_aliases:
            return None

    words = {word for word in text.split() if word not in _STOP_WORDS and len(word) > 2}
    if not words:
        return None

    ranked: list[KnowledgeMatch] = []
    for entry in entries:
        if game and entry["game"] != game:
            continue

        # Score each keyword independently and keep the strongest signal.
        # Summing every alias inflated entries that merely had many synonyms.
        best_score = 0
        for keyword in entry.get("keywords", []):
            normalized = normalize(keyword)
            if not normalized:
                continue
            keyword_words = {
                word for word in normalized.split()
                if word not in _STOP_WORDS and len(word) > 2
            }
            if not keyword_words:
                continue

            if f" {normalized} " in f" {text} ":
                score = 30 + 6 * len(keyword_words)
            elif keyword_words.issubset(words):
                # Handles natural word order and inserted game/class names:
                # "Waffe für den Waldläufer in GW2" still matches the
                # specific "Waldläufer-Waffe" knowledge, not generic weapons.
                score = 30 + 4 * len(keyword_words) + 2 * len(normalized.split())
            else:
                overlap = words & keyword_words
                if not overlap:
                    continue
                coverage = len(overlap) / len(keyword_words)
                score = 4 * len(overlap) + int(4 * coverage)

            best_score = max(best_score, score)

        if best_score:
            ranked.append(KnowledgeMatch(entry=entry, score=best_score))

    if not ranked:
        return None
    ranked.sort(key=lambda match: match.score, reverse=True)
    if len(ranked) > 1 and ranked[0].score == ranked[1].score:
        return None
    # A weak shared word is not enough to pretend we understood the question.
    if ranked[0].score < 8:
        return None
    return ranked[0]
