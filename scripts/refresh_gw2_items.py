"""Build the German/English GW2 item-name index from the public official API."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

import aiohttp

API = "https://api.guildwars2.com/v2"
OUTPUT = Path("data/gw2_items.json")
BATCH_SIZE = 200
PAUSE_SECONDS = 0.12


async def get_json(session: aiohttp.ClientSession, url: str, params=None):
    for attempt in range(5):
        try:
            async with session.get(url, params=params) as response:
                if response.status == 429 or response.status >= 500:
                    await asyncio.sleep(min(2 ** attempt, 15))
                    continue
                response.raise_for_status()
                return await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError):
            if attempt == 4:
                raise
            await asyncio.sleep(min(2 ** attempt, 15))
    raise RuntimeError(f"API-Anfrage fehlgeschlagen: {url}")


async def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    timeout = aiohttp.ClientTimeout(total=30)
    headers = {"User-Agent": "IQ-MATRIX-GW2-Index/1.0"}
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        ids = await get_json(session, f"{API}/items")
        if not isinstance(ids, list) or not ids:
            raise RuntimeError("Die GW2-API hat keine Gegenstands-IDs geliefert.")
        records = {}
        for offset in range(0, len(ids), BATCH_SIZE):
            batch = ids[offset:offset + BATCH_SIZE]
            params = {"ids": ",".join(map(str, batch))}
            localized = {}
            for language in ("de", "en"):
                payload = await get_json(session, f"{API}/items", {**params, "lang": language})
                for item in payload if isinstance(payload, list) else []:
                    localized.setdefault(int(item["id"]), {})[f"name_{language}"] = item.get("name", "")
                await asyncio.sleep(PAUSE_SECONDS)
            for item_id, names in localized.items():
                record = records.setdefault(item_id, {"id": item_id})
                record.update(names)
            if offset % 2000 == 0:
                logging.info("Gegenstände verarbeitet: %s/%s", min(offset + BATCH_SIZE, len(ids)), len(ids))
            await asyncio.sleep(PAUSE_SECONDS)
    output = sorted(records.values(), key=lambda item: item["id"])
    if len(output) < len(ids) * 0.95:
        raise RuntimeError(f"Index unvollständig: {len(output)} von {len(ids)} Einträgen.")
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(output, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(OUTPUT)
    logging.info("GW2-Index geschrieben: %s Gegenstände", len(output))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(main())
