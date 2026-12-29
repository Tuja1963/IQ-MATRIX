"""Environment-based configuration for IQ MATRIX."""
from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Config:
    token: str
    knowledge_channel_id: int
    database_path: str


def load_config() -> Config:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    raw_channel_id = os.getenv("KNOWLEDGE_CHANNEL_ID", "").strip()
    if not token:
        raise RuntimeError("DISCORD_TOKEN fehlt.")
    if not raw_channel_id.isdigit() or int(raw_channel_id) <= 0:
        raise RuntimeError("KNOWLEDGE_CHANNEL_ID muss eine gültige Discord-Kanal-ID sein.")
    return Config(
        token=token,
        knowledge_channel_id=int(raw_channel_id),
        database_path=os.getenv("DATABASE_PATH", "iq_matrix.sqlite3").strip() or "iq_matrix.sqlite3",
    )
