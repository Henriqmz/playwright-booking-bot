from __future__ import annotations

import logging
import os

import requests

logger = logging.getLogger(__name__)


def send_notification(message: str) -> bool:
    """Sends a status notification via Telegram Bot API if configured, otherwise logs to console."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if token and chat_id:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message},
            timeout=10,
        )
        resp.raise_for_status()
        return True
    logger.info("[NOTIFICAÇÃO CONSOLE] %s", message)
    return False
