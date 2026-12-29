"""Public Steam news feed integration. Only short blurbs and links are shown."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from html import unescape
from typing import Any

import aiohttp


STEAM_APP_IDS = {
    "GTA Online": 3240220,
    "Call of Duty: Black Ops Cold War": 1985810,
    "Call of Duty: Modern Warfare III": 3595270,
    "Battlefield 6": 2807960,
    "Farming Simulator 25": 2300320,
    "Guild Wars 2": 1284210,
}


def clean_blurb(value: str, limit: int = 280) -> str:
    text = re.sub(r"<[^>]+>", " ", value or "")
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: limit - 1].rsplit(" ", 1)[0] + "…"
    return text


def parse_news(payload: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    items = payload.get("appnews", {}).get("newsitems", [])
    results = []
    for item in items[:limit]:
        title = clean_blurb(str(item.get("title", "")), 160)
        url = str(item.get("url", ""))
        if not title or not url.startswith("https://"):
            continue
        published = int(item.get("date", 0) or 0)
        date_text = (
            datetime.fromtimestamp(published, tz=timezone.utc).strftime("%d.%m.%Y")
            if published > 0 else "Datum unbekannt"
        )
        results.append({
            "title": title,
            "url": url,
            "date": date_text,
            "summary": clean_blurb(str(item.get("contents", ""))),
        })
    return results


async def fetch_latest_news(game: str, session: aiohttp.ClientSession | None = None) -> list[dict[str, Any]]:
    app_id = STEAM_APP_IDS.get(game)
    if app_id is None:
        return []
    url = "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
    params = {"appid": app_id, "count": 3, "maxlength": 300}
    owns_session = session is None
    client = session or aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=12),
        headers={"User-Agent": "IQ-MATRIX-DiscordBot/1.0"},
    )
    try:
        async with client.get(url, params=params) as response:
            response.raise_for_status()
            payload = await response.json(content_type=None)
        return parse_news(payload)
    finally:
        if owns_session:
            await client.close()
