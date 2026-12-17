"""Command-line entry point."""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

import dotenv
import pydantic
import requests

from appointment_watcher import client
from appointment_watcher import config
from appointment_watcher import notify
from appointment_watcher import state
from appointment_watcher import watcher


def main() -> int:
    parser = argparse.ArgumentParser(description="Notify about free arzt-direkt appointments.")
    parser.add_argument("--once", action="store_true", help="run a single check and exit")
    parser.add_argument("--test-notify", action="store_true", help="send a test notification and exit")
    args = parser.parse_args()

    dotenv.load_dotenv(dotenv.find_dotenv(usecwd=True))
    watcher_config = config.WatcherConfig.from_env()
    notifier = notify.Notifier(watcher_config)
    if args.test_notify:
        notifier.send("Termin-Watcher Test", f"Notifications work.\n\n{config.BOOKING_URL}")
        print("Test notification sent")
        return 0

    termin_watcher = watcher.TerminWatcher(
        watcher_config,
        client.ArztDirektClient(),
        state.SlotState(pathlib.Path(watcher_config.state_file)),
        notifier,
    )
    if args.once:
        termin_watcher.check_once()
        return 0
    while True:
        try:
            termin_watcher.check_once()
        except (requests.RequestException, RuntimeError, pydantic.ValidationError) as error:
            print(f"Check failed: {error}", file=sys.stderr)
        time.sleep(config.POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
