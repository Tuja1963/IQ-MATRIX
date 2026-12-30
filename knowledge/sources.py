"""Trusted source directory and per-game source routing for IQ MATRIX."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_SOURCE_PATH = Path(__file__).with_name("sources.json")
SUPPORTED_GAMES = {
    "Guild Wars 2",
    "GTA Online",
    "Call of Duty: Black Ops Cold War",
    "Call of Duty: Modern Warfare III",
    "Battlefield 6",
    "Farming Simulator 25",
}


def load_source_registry(path: str | Path = DEFAULT_SOURCE_PATH) -> dict[str, list[dict[str, Any]]]:
    """Load and validate the trusted source directory."""
    with Path(path).open("r", encoding="utf-8") as handle:
        records = json.load(handle)
    if not isinstance(records, list):
        raise ValueError("Das Quellenverzeichnis muss eine Liste enthalten.")

    registry: dict[str, list[dict[str, Any]]] = {}
    seen_ids: set[str] = set()
    for record in records:
        if not isinstance(record, dict) or not record.get("game") or not isinstance(record.get("sources"), list):
            raise ValueError("Ein Spieleintrag im Quellenverzeichnis ist unvollständig.")
        game = record["game"]
        if game in registry:
            raise ValueError(f"Doppelter Spieleintrag im Quellenverzeichnis: {game}")
        sources = []
        for source in record["sources"]:
            required = {"id", "label", "url", "type", "priority", "topics", "method", "note"}
            if not isinstance(source, dict) or not required.issubset(source):
                raise ValueError(f"Unvollständige Quelle für {game}.")
            if source["id"] in seen_ids:
                raise ValueError(f"Doppelte Quellen-ID: {source['id']}")
            if not source["url"].startswith("https://"):
                raise ValueError(f"Ungültige Quellen-URL: {source['id']}")
            seen_ids.add(source["id"])
            sources.append(source)
        registry[game] = sorted(sources, key=lambda item: item["priority"])

    missing = SUPPORTED_GAMES - set(registry)
    if missing:
        raise ValueError("Quellen fehlen für unterstützte Spiele: " + ", ".join(sorted(missing)))
    return registry


def get_sources_for_game(
    game: str,
    registry: dict[str, list[dict[str, Any]]] | None = None,
    topic: str | None = None,
) -> list[dict[str, Any]]:
    """Return sources in priority order; topic matches are preferred, never exclusive."""
    sources = (registry if registry is not None else load_source_registry()).get(game, [])
    if not topic:
        return list(sources)

    normalized_topic = topic.casefold()
    matched = [
        source for source in sources
        if any(normalized_topic in tag.casefold() or tag.casefold() in normalized_topic
               for tag in source.get("topics", []))
    ]
    unmatched = [source for source in sources if source not in matched]
    return matched + unmatched


_TOPIC_HINTS = {
    "karten": ("karte", "karten", "gebiet", "gebiete", "map", "maps", "region"),
    "klassen": ("klasse", "klassen", "profession", "beruf", "spezialisierung"),
    "waffen": ("waffe", "waffen", "gewehr", "pistole", "bogen", "schwert"),
    "gegenstaende": ("gegenstand", "gegenstände", "item", "items", "ausrüstung", "ruestung"),
    "fundorte": ("fundort", "fundorte", "finden", "wo bekomme", "wo finde"),
    "events": ("event", "events", "meta", "weltboss", "weltbosse"),
    "freischaltungen": ("freischalten", "freischaltung", "unlock", "voraussetzung"),
    "haendler": ("händler", "haendler", "vendor", "verkäufer", "verkaeufer"),
    "maschinen": ("maschine", "maschinen", "traktor", "gerät", "geräte"),
    "zombies": ("zombies", "wunderwaffe", "schematic", "schema", "bauplan"),
    "heists": ("heist", "raubüberfall", "raubueberfall"),
}


def detect_source_topic(message: str) -> str | None:
    """Infer a broad research topic from ordinary player wording."""
    text = message.casefold()
    matches = [
        topic for topic, hints in _TOPIC_HINTS.items()
        if any(hint in text for hint in hints)
    ]
    return matches[0] if len(matches) == 1 else None


def format_source_directory(game: str, limit: int = 3, topic: str | None = None) -> str:
    """Format relevant source links without claiming a live search was performed."""
    sources = get_sources_for_game(game, topic=topic)[:limit]
    if not sources:
        return ""
    topic_label = f" zum Thema **{topic}**" if topic else ""
    lines = [f"**Geprüfte Anlaufstellen für die Recherche{topic_label}:**"]
    for source in sources:
        label = "Offiziell" if source["type"].startswith("official") else "Community"
        lines.append(f"• [{label}] {source['label']}: {source['url']}")
    lines.append("Diese Links sind Recherchequellen; für diese Frage wurde dort noch keine Live-Suche durchgeführt.")
    return "\n".join(lines)
