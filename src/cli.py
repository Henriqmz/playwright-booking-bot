from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from demo_portal.server import DemoPortalServer
from src.notifier import send_notification
from src.rules import BookingPolicy
from src.runner import run_playwright_booking


def load_policy() -> BookingPolicy:
    target = Path("schedule.json") if Path("schedule.json").exists() else Path("schedule.example.json")
    raw = json.loads(target.read_text(encoding="utf-8"))
    return BookingPolicy(
        preferred_rooms=list(raw.get("preferred_rooms", [])),
        preferred_times=list(raw.get("preferred_times", [])),
        avoid_times=list(raw.get("avoid_times", [])),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Playwright Resilient Booking Bot")
    parser.add_argument("--demo", action="store_true", help="Sobe o portal local de coworking e executa a reserva")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    policy = load_policy()

    demo_server = None
    try:
        if args.demo:
            demo_server = DemoPortalServer()
            portal_url = demo_server.start()
            user, pwd = "demo@coworking.example", "demo-password"
        else:
            portal_url = os.getenv("PORTAL_URL", "http://127.0.0.1:8099")
            user = os.getenv("PORTAL_USERNAME", "")
            pwd = os.getenv("PORTAL_PASSWORD", "")

        outcome = run_playwright_booking(
            portal_url=portal_url,
            username=user,
            password=pwd,
            policy=policy,
            headless=os.getenv("HEADLESS", "true").lower() != "false",
        )
        send_notification(outcome.message)
        print(outcome.message)
    finally:
        if demo_server:
            demo_server.stop()


if __name__ == "__main__":
    main()
