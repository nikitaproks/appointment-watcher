"""Telegram and ntfy notifications."""

from __future__ import annotations

import requests

from appointment_watcher import config


class Notifier:
    def __init__(self, watcher_config: config.WatcherConfig) -> None:
        self.config = watcher_config

    def has_channel(self) -> bool:
        return self._has_telegram() or bool(self.config.ntfy_topic)

    def send(self, title: str, message: str) -> None:
        if not self.has_channel():
            raise RuntimeError("No notification channel: set TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID or NTFY_TOPIC")
        if self._has_telegram():
            self._send_telegram(title, message)
        if self.config.ntfy_topic:
            self._send_ntfy(title, message)

    def _has_telegram(self) -> bool:
        return bool(self.config.telegram_bot_token and self.config.telegram_chat_id)

    def _send_telegram(self, title: str, message: str) -> None:
        response = requests.post(
            f"https://api.telegram.org/bot{self.config.telegram_bot_token}/sendMessage",
            json={"chat_id": self.config.telegram_chat_id, "text": f"{title}\n\n{message}"},
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()

    def _send_ntfy(self, title: str, message: str) -> None:
        response = requests.post(
            f"https://ntfy.sh/{self.config.ntfy_topic}",
            data=message.encode(),
            headers={"Title": title, "Click": config.BOOKING_URL, "Priority": "high"},
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()

