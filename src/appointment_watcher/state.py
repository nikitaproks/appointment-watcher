"""Persistence of the slots seen in the previous check."""

from __future__ import annotations

import json
import pathlib


class SlotState:
    def __init__(self, path: pathlib.Path) -> None:
        self.path = path

    def load(self) -> set[str]:
        if not self.path.exists():
            return set()
        return set(json.loads(self.path.read_text()))

    def save(self, keys: set[str]) -> None:
        self.path.write_text(json.dumps(sorted(keys), indent=2))
