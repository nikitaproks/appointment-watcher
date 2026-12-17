from __future__ import annotations

import datetime
import pathlib

import pytest

from appointment_watcher import client
from appointment_watcher import config
from appointment_watcher import notify
from appointment_watcher import state as state_module
from appointment_watcher import watcher

TYPE_ID = "95257356672172034"


def make_opening(iso_date: str, names: str = "Dr. med. Nathalie Ritter") -> client.Opening:
    return client.Opening.model_validate({"date": iso_date, "displayStringNames": names})


class FakeClient:
    def __init__(self, openings: list[client.Opening]) -> None:
        self.openings = openings

    def fetch_openings(self, termin_type_id: str) -> list[client.Opening]:
        return self.openings


class RecordingNotifier:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    def send(self, title: str, message: str) -> None:
        self.messages.append((title, message))


@pytest.fixture
def state(tmp_path: pathlib.Path) -> state_module.SlotState:
    return state_module.SlotState(tmp_path / "state.json")


def make_watcher(
    openings: list[client.Opening],
    state: state_module.SlotState,
    notifier: RecordingNotifier,
    **config_overrides: object,
) -> watcher.TerminWatcher:
    watcher_config = config.WatcherConfig(termin_types={TYPE_ID: "gesetzlich"}, **config_overrides)
    return watcher.TerminWatcher(watcher_config, FakeClient(openings), state, notifier)


def test_no_openings_sends_nothing(state: state_module.SlotState) -> None:
    notifier = RecordingNotifier()
    assert make_watcher([], state, notifier).check_once() == []
    assert notifier.messages == []


def test_new_opening_notifies_once(state: state_module.SlotState) -> None:
    notifier = RecordingNotifier()
    openings = [make_opening("2027-01-14T07:45:00.000Z")]
    make_watcher(openings, state, notifier).check_once()
    make_watcher(openings, state, notifier).check_once()
    assert len(notifier.messages) == 1
    assert "14.01.2027 08:45" in notifier.messages[0][1]


def test_slot_that_disappears_and_returns_notifies_again(state: state_module.SlotState) -> None:
    notifier = RecordingNotifier()
    openings = [make_opening("2027-01-14T07:45:00.000Z")]
    make_watcher(openings, state, notifier).check_once()
    make_watcher([], state, notifier).check_once()
    make_watcher(openings, state, notifier).check_once()
    assert len(notifier.messages) == 2


def test_before_date_filters_late_slots(state: state_module.SlotState) -> None:
    notifier = RecordingNotifier()
    openings = [make_opening("2027-01-14T07:45:00.000Z"), make_opening("2027-03-01T07:45:00.000Z")]
    new_lines = make_watcher(openings, state, notifier, before_date=datetime.date(2027, 2, 1)).check_once()
    assert len(new_lines) == 1


def test_doctor_filter_is_case_insensitive_substring(state: state_module.SlotState) -> None:
    notifier = RecordingNotifier()
    openings = [make_opening("2027-01-14T07:45:00Z", "Dr. med. Clara Balzer"), make_opening("2027-01-15T07:45:00Z")]
    new_lines = make_watcher(openings, state, notifier, doctors=["balzer"]).check_once()
    assert len(new_lines) == 1
    assert "Balzer" in new_lines[0]


def test_parse_termin_types_with_and_without_labels() -> None:
    assert config.parse_termin_types("1=A, 2 ,") == {"1": "A", "2": "2"}
    assert config.parse_termin_types("") == {}


def test_notifier_without_channel_raises() -> None:
    notifier = notify.Notifier(config.WatcherConfig(termin_types={}))
    with pytest.raises(RuntimeError, match="No notification channel"):
        notifier.send("t", "m")
