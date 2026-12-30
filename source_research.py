"""Bounded live research adapters for trusted game sources.

Only explicitly allow-listed APIs are queried. Unsupported games return no
results rather than silently falling back to arbitrary web scraping.
"""
from __future__ import annotations

import html
import logging
import re
from typing import Any
from urllib.parse import quote

import aiohttp

log = logging.getLogger("iq-matrix.research")

MEDIAWIKI_SOURCES = {
    "Guild Wars 2": {
        "api": "https://wiki-de.guildwars2.com/api.php",
        "article_base": "https://wiki-de.guildwars2.com/wiki/",
        "label": "Guild Wars 2 Wiki (Deutsch)",
        "source_type": "Community-Wiki",
    },
}

USER_AGENT = "IQ-MATRIX/1.0 (Discord game knowledge bot; respectful read-only API client)"
MAX_QUERY_LENGTH = 160
MAX_RESULTS = 2
MAX_EXCERPT_LENGTH = 650


def clean_wiki_text(value: str) -> str:
    """Remove HTML markup from MediaWiki snippets and extracts."""
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = html.unescape(value)
    return re.sub(r"\\s+", " ", value).strip()


def build_article_url(base: str, title: str) -> str:
    """Build a wiki article URL from a title returned by the allow-listed API."""
    return base + quote(title.replace(" ", "_"), safe="()'_,.-")


def parse_search_payload(payload: dict[str, Any], source: dict[str, str]) -> list[dict[str, str]]:
    """Convert MediaWiki search/extract JSON into small, attributed results."""
    pages = payload.get("query", {}).get("pages", {})
    results: list[dict[str, str]] = []
    for page in pages.values():
        title = str(page.get("title", "")).strip()
        if not title:
            continue
        excerpt = clean_wiki_text(str(page.get("extract") or page.get("snippet") or ""))
        if not excerpt:
            excerpt = "Ein passender Wiki-Artikel wurde gefunden. Bitte den Artikel für die Details öffnen."
        results.append({
            "title": title,
            "excerpt": excerpt[:MAX_EXCERPT_LENGTH],
            "url": build_article_url(source["article_base"], title),
            "source": source["label"],
            "source_type": source["source_type"],
        })
        if len(results) >= MAX_RESULTS:
            break
    return results


async def search_live_sources(game: str, query: str, limit: int = MAX_RESULTS) -> list[dict[str, str]]:
    """Search an explicitly supported source adapter; currently the German GW2 Wiki."""
    source = MEDIAWIKI_SOURCES.get(game)
    query = " ".join(query.split())[:MAX_QUERY_LENGTH]
    if source is None or len(query) < 3:
        return []

    timeout = aiohttp.ClientTimeout(total=12)
    headers = {"User-Agent": USER_AGENT}
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": str(max(1, min(limit, MAX_RESULTS))),
        "utf8": "1",
        "format": "json",
    }
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async with session.get(source["api"], params=params) as response:
            response.raise_for_status()
            search_payload = await response.json(content_type=None)

        hits = search_payload.get("query", {}).get("search", [])
        page_ids = [str(hit["pageid"]) for hit in hits if hit.get("pageid") is not None]
        if not page_ids:
            return []

        extract_params = {
            "action": "query",
            "pageids": "|".join(page_ids),
            "prop": "extracts",
            "exintro": "1",
            "explaintext": "1",
            "exchars": str(MAX_EXCERPT_LENGTH),
            "format": "json",
        }
        async with session.get(source["api"], params=extract_params) as response:
            response.raise_for_status()
            extract_payload = await response.json(content_type=None)

    results = parse_search_payload(extract_payload, source)
    if results:
        return results[:max(1, min(limit, MAX_RESULTS))]

    # Some wiki installations may omit extracts. Keep the search titles and
    # snippets, but never invent article content.
    fallback = {
        "query": {
            "pages": {
                str(hit.get("pageid")): {
                    "title": hit.get("title", ""),
                    "snippet": hit.get("snippet", ""),
                }
                for hit in hits
            }
        }
    }
    return parse_search_payload(fallback, source)[:max(1, min(limit, MAX_RESULTS))]


def format_live_results(game: str, results: list[dict[str, str]]) -> str:
    """Format short search results with explicit community-source attribution."""
    lines = [f"**Live-Recherche – {game}**"]
    for result in results[:MAX_RESULTS]:
        lines.append(
            f"• **{result['title']}**\n"
            f"{result['excerpt']}\n"
            f"Quelle ({result['source_type']}): {result['url']}"
        )
    lines.append("Das sind gefundene Quellen-Auszüge, keine vollständig geprüfte Schritt-für-Schritt-Anleitung.")
    return "\n\n".join(lines)
