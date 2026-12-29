"""IQ MATRIX Discord bot."""
import logging

import discord
from discord.ext import commands

from config import load_config
from database import ContextStore
from knowledge import detect_game, load_entries, search_knowledge

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("iq-matrix")


class IQMatrixBot(commands.Bot):
    def __init__(self, channel_id: int, database_path: str):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)
        self.knowledge_channel_id = channel_id
        self.entries = load_entries()
        self.context = ContextStore(database_path)

    async def on_ready(self):
        log.info("IQ MATRIX angemeldet als %s", self.user)

    async def on_message(self, message: discord.Message):
        if message.author.bot or message.channel.id != self.knowledge_channel_id:
            return

        content = message.content.strip()
        if not content:
            return

        previous = self.context.get(message.channel.id, message.author.id)
        game = detect_game(content, self.entries)
        if game is None and previous:
            game = previous["game"]

        match = search_knowledge(content, self.entries, game)
        if match is None:
            if previous:
                previous_entry = next(
                    (item for item in self.entries if item["id"] == previous["entry_id"]),
                    None,
                )
                if previous_entry:
                    await message.reply(
                        f"Wir sind noch bei **{previous_entry['game']}** und deinem letzten Thema. "
                        "Ich habe deine Nachfrage zugeordnet, aber für den nächsten Schritt brauche "
                        "ich den konkreten Gegenstand, die Karte oder das Ziel.",
                        mention_author=False,
                    )
                    return
            if game is None:
                await message.reply(
                    "Welches Spiel meinst du? Ich unterstütze GTA Online, Cold War, MW3, "
                    "Battlefield 6, Farming Simulator 25 und Guild Wars 2.",
                    mention_author=False,
                )
            else:
                await message.reply(
                    f"Ich habe dazu noch keinen geprüften Eintrag für **{game}**. "
                    "Nenn mir bitte den Gegenstand, die Karte oder das konkrete Problem etwas genauer.",
                    mention_author=False,
                )
            return

        entry = match.entry
        self.context.save(message.channel.id, message.author.id, entry["game"], entry["id"])
        source_label = entry.get("source_type", "Quelle")
        await message.reply(
            f"**{entry['game']}**\n{entry['answer']}\n\n"
            f"Quelle ({source_label}): {entry['source']}",
            mention_author=False,
            allowed_mentions=discord.AllowedMentions.none(),
        )


def main():
    config = load_config()
    bot = IQMatrixBot(config.knowledge_channel_id, config.database_path)
    bot.run(config.token)


if __name__ == "__main__":
    main()
