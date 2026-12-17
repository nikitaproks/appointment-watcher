"""Runtime configuration read from environment variables."""

from __future__ import annotations

import datetime
import os

import pydantic

API_BASE = "https://onlinetermine.arzt-direkt.com/api"
INSTANCE_ID = "62a060ce9c41707aeda343e4"
BOOKING_URL = "https://app.arzt-direkt.de/hautlaserzentrum-glockenbach/booking"
DEFAULT_TERMIN_TYPES = {"95257356672172034": "Sprechstunde (gesetzlich)"}
DEFAULT_STATE_FILE = ".termin_state.json"
POLL_INTERVAL_SECONDS = 600
REQUEST_TIMEOUT_SECONDS = 30


class WatcherConfig(pydantic.BaseModel):
    termin_types: dict[str, str]
    before_date: datetime.date | None = None
    doctors: list[str] = []
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    ntfy_topic: str = ""
    state_file: str = DEFAULT_STATE_FILE

    @classmethod
    def from_env(cls) -> WatcherConfig:
        return cls(
            termin_types=parse_termin_types(os.environ.get("TERMIN_TYPES", "")) or DEFAULT_TERMIN_TYPES,
            before_date=os.environ.get("BEFORE_DATE") or None,
            doctors=[name.strip() for name in os.environ.get("DOCTORS", "").split(",") if name.strip()],
            telegram_bot_token=os.environ.get("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.environ.get("TELEGRAM_CHAT_ID", ""),
            ntfy_topic=os.environ.get("NTFY_TOPIC", ""),
            state_file=os.environ.get("STATE_FILE") or DEFAULT_STATE_FILE,
        )


def parse_termin_types(raw: str) -> dict[str, str]:
    """Parse "id=label,id2=label2" (label optional) into a dict."""
    termin_types: dict[str, str] = {}
    for entry in raw.split(","):
        entry = entry.strip()
        if not entry:
            continue
        termin_type_id, _, label = entry.partition("=")
        termin_types[termin_type_id.strip()] = label.strip() or termin_type_id.strip()
    return termin_types
