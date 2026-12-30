"""IQ MATRIX Discord bot."""
import logging

import aiohttp
import discord
from discord.ext import commands

from config import load_config
from database import ContextStore
from gw2_items import fetch_item_details, format_item_results, load_item_index, search_items, extract_item_query
from knowledge import detect_game, find_entry, format_follow_up, is_bare_game_name, is_follow_up, load_entries, search_knowledge
from knowledge.sources import detect_source_topic, format_source_directory
from source_research import format_live_results, search_live_sources
from steam_news import fetch_latest_news

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("iq-matrix")


class IQMatrixBot(commands.Bot):
    def __init__(self, channel_id: int, database_path: str):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)
        self.knowledge_channel_id = channel_id
        self.entries = load_entries()
        self.gw2_items = load_item_index()
        self.context = ContextStore(database_path)

    async def safe_reply(self, message: discord.Message, content: str, **kwargs) -> bool:
        """Send long replies in Discord-safe chunks (max. 1900 characters each)."""
        limit = 1900
        chunks = []
        remaining = content

        while remaining:
            if len(remaining) <= limit:
                chunks.append(remaining)
                break

            split_at = remaining.rfind("\\n", 0, limit + 1)
            if split_at <= 0:
                split_at = remaining.rfind(" ", 0, limit + 1)
            if split_at <= 0:
                split_at = limit

            chunks.append(remaining[:split_at].rstrip())
            remaining = remaining[split_at:].lstrip()

        if not chunks:
            chunks = [""]

        try:
            await message.reply(chunks[0], **kwargs)
            follow_up_kwargs = {
                key: value for key, value in kwargs.items()
                if key != "mention_author"
            }
            for chunk in chunks[1:]:
                await message.channel.send(chunk, **follow_up_kwargs)
            return True
        except discord.Forbidden:
            log.error("Keine Berechtigung zum Antworten in Kanal %s.", message.channel.id)
        except discord.HTTPException:
            log.exception("Discord konnte die Antwort in Kanal %s nicht senden.", message.channel.id)
        return False

    async def on_connect(self):
        log.info("IQ MATRIX ist mit Discord verbunden.")

    async def on_ready(self):
        # Discord may dispatch on_ready again after a reconnect. Keep this
        # handler side-effect free: no background jobs or duplicate tasks here.
        log.info("IQ MATRIX angemeldet als %s", self.user)

    async def on_disconnect(self):
        log.warning("Verbindung zu Discord unterbrochen; Wiederverbindung läuft.")

    async def on_resumed(self):
        log.info("Discord-Sitzung erfolgreich fortgesetzt.")

    async def on_message(self, message: discord.Message):
        # Diagnostic: log every delivered message so channel-ID and intent issues are distinguishable.
        log.info(
            "Discord-Nachricht empfangen: Kanal=%s Autor=%s Bot=%s Inhalt_vorhanden=%s Zielkanal=%s",
            message.channel.id,
            message.author.id,
            message.author.bot,
            bool(message.content.strip()),
            message.channel.id == self.knowledge_channel_id,
        )

        if message.author.bot or message.channel.id != self.knowledge_channel_id:
            return

        content = message.content.strip()
        if not content:
            return

        try:
            previous = self.context.get(message.channel.id, message.author.id)
        except Exception:
            log.exception("Kontext konnte nicht aus der Datenbank gelesen werden.")
            previous = None
        game = detect_game(content, self.entries)
        pending_question = previous.get("pending_question") if previous else None
        if game is None and previous and previous.get("game"):
            game = previous["game"]
        elif game and pending_question:
            # The user answered our "which game?" question. Combine both
            # messages so the original topic is not lost.
            content = f"{pending_question} {content}"

        if any(term in content.casefold() for term in ("neuigkeiten", "neueste news", "news", "updates", "patchnotes")):
            if game is None:
                await self.safe_reply(message, 
                    "Zu welchem Spiel möchtest du die neuesten Meldungen? "
                    "Nenne mir GTA Online, Cold War, MW3, Battlefield 6, FS25 oder GW2.",
                    mention_author=False,
                )
                return
            try:
                items = await fetch_latest_news(game)
            except Exception:
                log.exception("Steam-News-Abfrage für %s fehlgeschlagen", game)
                await self.safe_reply(message, 
                    f"Die aktuellen Steam-Meldungen für **{game}** sind gerade nicht erreichbar. "
                    "Ich versuche es später erneut.",
                    mention_author=False,
                )
                return
            if not items:
                await self.safe_reply(message, 
                    f"Ich finde gerade keine aktuellen Steam-Meldungen für **{game}**.",
                    mention_author=False,
                )
                return
            lines = [f"**Neuigkeiten – {game}**"]
            for item in items:
                lines.append(f"• **{item['title']}** ({item['date']})\n{item['url']}")
            try:
                self.context.save(message.channel.id, message.author.id, game, "steam-news")
            except Exception:
                log.exception("News-Kontext konnte nicht gespeichert werden.")
            await self.safe_reply(message, 
                "\n".join(lines),
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return

        if game is None:
            try:
                self.context.save(
                    message.channel.id, message.author.id, None, None,
                    pending_question=content,
                )
            except Exception:
                log.exception("Rückfrage-Kontext konnte nicht gespeichert werden.")
            await self.safe_reply(message,
                "Welches Spiel meinst du? Ich unterstütze GTA Online, Cold War, MW3, "
                "Battlefield 6, Farming Simulator 25 und Guild Wars 2.",
                mention_author=False,
            )
            return

        if previous and previous["game"] == game and is_follow_up(content):
            previous_entry = find_entry(previous.get("entry_id"), self.entries)
            if previous_entry:
                await self.safe_reply(
                    message,
                    format_follow_up(previous_entry),
                    mention_author=False,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                return

        match = search_knowledge(content, self.entries, game)

        # Curated knowledge always takes priority over broad item-name matches.
        # The item index is a fallback for concrete items without a knowledge entry.
        if match is None and game == "Guild Wars 2" and self.gw2_items:
            item_query = extract_item_query(content)
            generic_queries = {"eine waffe", "waffe", "gegenstand", "item", "eine item", "einen gegenstand", "guild wars 2", "gw2"}
            if item_query.casefold() not in generic_queries:
                matches = search_items(item_query, self.gw2_items)
                if matches:
                    try:
                        details = await fetch_item_details([int(item["id"]) for item in matches], lang="de")
                        if details:
                            await self.safe_reply(
                                message, format_item_results(details, lang="de"),
                                mention_author=False,
                                allowed_mentions=discord.AllowedMentions.none(),
                            )
                            try:
                                self.context.save(message.channel.id, message.author.id, game, "gw2-item-search")
                            except Exception:
                                log.exception("GW2-Gegenstandssuch-Kontext konnte nicht gespeichert werden.")
                            return
                    except Exception:
                        log.exception("GW2-Gegenstandssuche fehlgeschlagen.")
                        await self.safe_reply(
                            message,
                            "Die Live-Abfrage der GW2-Gegenstandsdaten ist gerade nicht erreichbar. Versuch es bitte später erneut.",
                            mention_author=False,
                        )
                        return

        if match is None:
            try:
                live_results = [] if is_bare_game_name(content, game, self.entries) else await search_live_sources(game, content)
            except (aiohttp.ClientError, TimeoutError, ValueError):
                log.exception("Live-Recherche für %s fehlgeschlagen.", game)
                live_results = []
            except Exception:
                log.exception("Unerwarteter Fehler bei der Live-Recherche für %s.", game)
                live_results = []

            if live_results:
                await self.safe_reply(
                    message,
                    format_live_results(game, live_results),
                    mention_author=False,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                return

            if previous and previous["game"] == game:
                await self.safe_reply(message, 
                    f"Wir sind noch bei **{game}**. Für diese konkrete Frage fehlt mir aber "
                    "noch ein geprüfter Wissenseintrag. Nenne mir bitte den Gegenstand, die Karte "
                    "oder das genaue Ziel – ich erfinde dir keinen Fundweg.",
                    mention_author=False,
                )
            else:
                await self.safe_reply(message, 
                    f"Ich habe dazu noch keinen geprüften Eintrag für **{game}**. "
                    "Nenn mir bitte den Gegenstand, die Karte oder das konkrete Problem etwas genauer.\n\n"
                    f"{format_source_directory(game, topic=detect_source_topic(content))}",
                    mention_author=False,
                )
            return

        entry = match.entry
        try:
            self.context.save(message.channel.id, message.author.id, entry["game"], entry["id"])
        except Exception:
            log.exception("Wissenskontext konnte nicht gespeichert werden.")
        source_label = entry.get("source_type", "Quelle")
        await self.safe_reply(message, 
            f"**{entry['game']}**\n{entry['answer']}\n\n"
            f"Quelle ({source_label}): {entry['source']}",
            mention_author=False,
            allowed_mentions=discord.AllowedMentions.none(),
        )


def main():
    config = load_config()
    bot = IQMatrixBot(config.knowledge_channel_id, config.database_path)
    # discord.py reconnects automatically; make the behavior explicit here.
    bot.run(config.token, reconnect=True)


if __name__ == "__main__":
    main()
