"""Deterministic search over IQ MATRIX's curated game knowledge."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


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


def search_knowledge(message: str, entries: list[dict[str, Any]], game: str | None = None) -> KnowledgeMatch | None:
    text = normalize(message)
    words = set(text.split())
    best: KnowledgeMatch | None = None
    for entry in entries:
        if game and entry["game"] != game:
            continue
        score = 0
        for keyword in entry.get("keywords", []):
            normalized = normalize(keyword)
            if normalized and normalized in text:
                score += 4 + len(normalized.split())
            else:
                score += sum(1 for word in normalized.split() if len(word) > 2 and word in words)
        if score and (best is None or score > best.score):
            best = KnowledgeMatch(entry=entry, score=score)
    return best
