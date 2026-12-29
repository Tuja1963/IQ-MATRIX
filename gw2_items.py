"""Bilingual Guild Wars 2 item search backed by a local name index and live API details."""
from __future__ import annotations

import json
import logging
import re
import unicodedata
from pathlib import Path
from typing import Any

import aiohttp

log = logging.getLogger("iq-matrix.gw2")
API_BASE = "https://api.guildwars2.com/v2"
DEFAULT_INDEX = Path(__file__).parent / "data" / "gw2_items.json"


def normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return re.sub(r"[^\w]+", " ", value, flags=re.UNICODE).strip()


def load_item_index(path: str | Path = DEFAULT_INDEX) -> list[dict[str, Any]]:
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError:
        log.warning("GW2-Gegenstandsindex fehlt: %s", path)
        return []
    if not isinstance(payload, list):
        log.error("GW2-Gegenstandsindex hat ein ungültiges Format.")
        return []
    return [
        item for item in payload
        if isinstance(item, dict) and str(item.get("id", "")).isdigit()
        and (item.get("name_de") or item.get("name_en"))
    ]



def extract_item_query(message: str) -> str:
    """Extract a likely item name from common German and English search phrasing."""
    value = str(message or "").strip().strip("?!.,")
    patterns = (
        r"^(?:wie\\s+)?finde\\s+ich\\s+(.+)$",
        r"^(?:wo\\s+)?finde\\s+(.+)$",
        r"^(?:wie\\s+)?suche\\s+ich\\s+(?:nach\\s+)?(.+)$",
        r"^suche\\s+(?:nach\\s+)?(.+)$",
        r"^(?:how\\s+do\\s+i\\s+)?find\\s+(.+)$",
        r"^(?:how\\s+do\\s+i\\s+)?search\\s+for\\s+(.+)$",
        r"^look\\s+for\\s+(.+)$",
    )
    for pattern in patterns:
        match = re.match(pattern, value, flags=re.IGNORECASE)
        if match:
            value = match.group(1).strip(" ?!.")
            break
    value = re.sub(r"\\s+(?:in\\s+)?(?:gw2|guild\\s+wars\\s*2)$", "", value, flags=re.IGNORECASE).strip()
    return value



def search_items(query: str, items: list[dict[str, Any]], limit: int = 5) -> list[dict[str, Any]]:
    needle = normalize_name(query)
    if len(needle) < 2:
        return []
    words = needle.split()
    ranked: list[tuple[int, dict[str, Any]]] = []
    for item in items:
        names = [normalize_name(item.get(key, "")) for key in ("name_de", "name_en")]
        names = [name for name in names if name]
        if not names:
            continue
        score = 0
        for name in names:
            if name == needle:
                score = max(score, 100)
            elif name.startswith(needle):
                score = max(score, 70)
            elif needle in name:
                score = max(score, 55)
            else:
                matched = sum(word in name.split() for word in words)
                if matched == len(words):
                    score = max(score, 35 + matched)
        if score:
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (-pair[0], normalize_name(pair[1].get("name_de") or pair[1].get("name_en", ""))))
    return [item for _, item in ranked[:max(1, min(limit, 10))]]


async def fetch_item_details(
    item_ids: list[int], lang: str = "de",
    session: aiohttp.ClientSession | None = None,
) -> list[dict[str, Any]]:
    ids = list(dict.fromkeys(int(item_id) for item_id in item_ids if int(item_id) > 0))[:200]
    if not ids or lang not in {"de", "en"}:
        return []
    owns_session = session is None
    client = session or aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=12),
        headers={"User-Agent": "IQ-MATRIX-DiscordBot/1.0 (GW2 item lookup)"},
    )
    try:
        async with client.get(f"{API_BASE}/items", params={"ids": ",".join(map(str, ids)), "lang": lang}) as response:
            response.raise_for_status()
            payload = await response.json(content_type=None)
        return payload if isinstance(payload, list) else []
    finally:
        if owns_session:
            await client.close()


def format_item_results(results: list[dict[str, Any]], lang: str = "de") -> str:
    if not results:
        return "Dazu finde ich im GW2-Gegenstandsindex keinen passenden Treffer. Versuch bitte einen genaueren deutschen oder englischen Namen."
    lines = ["**Guild Wars 2 – Gegenstandssuche**"]
    for item in results[:5]:
        name = str(item.get("name") or "Unbekannter Gegenstand")
        item_type = str(item.get("type") or "Typ unbekannt")
        rarity = str(item.get("rarity") or "")
        level = item.get("level")
        details = " · ".join(part for part in (item_type, rarity, f"Stufe {level}" if isinstance(level, int) else "") if part)
        lines.append(f"• **{name}** (ID {item.get('id')})\n  {details}")
    lines.append("Die Suche liefert Gegenstandsdaten, aber nicht automatisch den Fundort oder den besten Farmweg.")
    return "\n".join(lines)
