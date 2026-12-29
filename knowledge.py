"""Simple deterministic search over curated knowledge entries."""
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
    return data


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]+", " ", text.lower()).strip()


def detect_game(message: str, entries: list[dict[str, Any]]) -> str | None:
    text = normalize(message)
    counts: dict[str, int] = {}
    for entry in entries:
        game = entry["game"]
        for alias in entry.get("aliases", []):
            if normalize(alias) and normalize(alias) in text:
                counts[game] = counts.get(game, 0) + len(normalize(alias).split())
    return max(counts, key=counts.get) if counts else None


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
                score += sum(1 for word in normalized.split() if word in words)
        if score and (best is None or score > best.score):
            best = KnowledgeMatch(entry=entry, score=score)
    return best
