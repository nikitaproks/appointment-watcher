"""Compare current openings with the last check and notify about new ones."""

from __future__ import annotations

import datetime
import zoneinfo
from typing import Protocol

from appointment_watcher import client
from appointment_watcher import config
from appointment_watcher import state

LOCAL_TIMEZONE = zoneinfo.ZoneInfo("Europe/Berlin")


class OpeningSource(Protocol):
    def fetch_openings(self, termin_type_id: str) -> list[client.Opening]: ...


class MessageSink(Protocol):
    def send(self, title: str, message: str) -> None: ...


class OpeningFilter:
    def __init__(self, before_date: datetime.date | None, doctors: list[str]) -> None:
        self.before_date = before_date
        self.doctors = [doctor.lower() for doctor in doctors]

    def matches(self, opening: client.Opening) -> bool:
        if self.before_date and opening.date.astimezone(LOCAL_TIMEZONE).date() >= self.before_date:
            return False
        if self.doctors:
            names = opening.display_string_names.lower()
            return any(doctor in names for doctor in self.doctors)
        return True


class TerminWatcher:
    def __init__(
        self,
        watcher_config: config.WatcherConfig,
        source: OpeningSource,
        slot_state: state.SlotState,
        notifier: MessageSink,
    ) -> None:
        self.config = watcher_config
        self.source = source
        self.slot_state = slot_state
        self.notifier = notifier
        self.opening_filter = OpeningFilter(watcher_config.before_date, watcher_config.doctors)

    def check_once(self) -> list[str]:
        """Check all types, notify about new slots, and return the new slot lines."""
        previous_keys = self.slot_state.load()
        current_keys: set[str] = set()
        new_lines: list[str] = []
        for termin_type_id, label in self.config.termin_types.items():
            openings = [o for o in self.source.fetch_openings(termin_type_id) if self.opening_filter.matches(o)]
            print(f"{label}: {len(openings)} free slot(s)")
            for opening in openings:
                key = opening.key(termin_type_id)
                current_keys.add(key)
                if key not in previous_keys:
                    new_lines.append(format_slot(label, opening))
        if new_lines:
            message = "\n".join(new_lines) + f"\n\n{config.BOOKING_URL}"
            self.notifier.send(f"{len(new_lines)} neue Termin(e) frei", message)
        self.slot_state.save(current_keys)
        return new_lines


def format_slot(label: str, opening: client.Opening) -> str:
    local_time = opening.date.astimezone(LOCAL_TIMEZONE)
    return f"{label}: {local_time:%a %d.%m.%Y %H:%M} – {opening.display_string_names or '?'}"
