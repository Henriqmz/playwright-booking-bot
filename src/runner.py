from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path

from .rules import BookingPolicy, BookingSlot, select_best_slot

logger = logging.getLogger(__name__)


@dataclass
class BookingOutcome:
    success: bool
    booked_slot: BookingSlot | None
    attempts: int
    message: str
    screenshot_path: str | None = None


def run_playwright_booking(
    portal_url: str,
    username: str,
    password: str,
    policy: BookingPolicy,
    headless: bool = True,
    max_retries: int = 3,
    artifacts_dir: Path = Path("artifacts"),
) -> BookingOutcome:
    """Executes the end-to-end Playwright login, slot discovery, and booking flow with retries."""
    from playwright.sync_api import sync_playwright

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    last_error = ""

    for attempt in range(1, max_retries + 1):
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=headless)
                page = browser.new_page()
                try:
                    page.goto(f"{portal_url.rstrip('/')}/login", timeout=15000)
                    page.fill("#username", username)
                    page.fill("#password", password)
                    page.click("#login-btn")
                    page.wait_for_selector("table tr", timeout=10000)

                    rows = page.query_selector_all("table tr[data-slot-id]")
                    discovered = [
                        BookingSlot(
                            slot_id=r.get_attribute("data-slot-id") or "",
                            room=r.get_attribute("data-room") or "",
                            time=r.get_attribute("data-time") or "",
                            status=r.get_attribute("data-status") or "",
                        )
                        for r in rows
                    ]
                    chosen = select_best_slot(discovered, policy)
                    if not chosen:
                        return BookingOutcome(
                            success=False,
                            booked_slot=None,
                            attempts=attempt,
                            message="Nenhum horário disponível compatível com a política configurada.",
                        )

                    page.click(f'tr[data-slot-id="{chosen.slot_id}"] button[type="submit"]')
                    page.wait_for_selector(f'tr[data-slot-id="{chosen.slot_id}"][data-status="BOOKED"]', timeout=10000)
                    return BookingOutcome(
                        success=True,
                        booked_slot=chosen,
                        attempts=attempt,
                        message=f"Reserva confirmada: {chosen.room} às {chosen.time} (slot {chosen.slot_id}).",
                    )
                except Exception as exc:
                    shot = artifacts_dir / f"error_attempt_{attempt}.png"
                    try:
                        page.screenshot(path=str(shot))
                    except Exception:
                        shot = None
                    raise RuntimeError(f"{exc} (screenshot={shot})") from exc
                finally:
                    browser.close()
        except Exception as exc:
            last_error = str(exc)
            logger.warning("Tentativa %d/%d falhou: %s", attempt, max_retries, last_error)
            if attempt < max_retries:
                time.sleep(attempt)

    return BookingOutcome(
        success=False,
        booked_slot=None,
        attempts=max_retries,
        message=f"Falha após {max_retries} tentativas: {last_error}",
    )
