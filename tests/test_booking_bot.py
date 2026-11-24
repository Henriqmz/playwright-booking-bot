import json
import urllib.request

from demo_portal.server import DemoPortalServer
from src.rules import BookingPolicy, BookingSlot, select_best_slot


def test_select_best_slot_prefers_time_and_fallback_room():
    slots = [
        BookingSlot("s1", "Sala Paulista", "09:00", "OCCUPIED"),
        BookingSlot("s2", "Sala Paulista", "10:00", "AVAILABLE"),
        BookingSlot("s3", "Sala Faria Lima", "09:00", "AVAILABLE"),
        BookingSlot("s4", "Cabine Silenciosa", "12:00", "AVAILABLE"),
    ]
    policy = BookingPolicy(
        preferred_rooms=["Sala Paulista", "Sala Faria Lima"],
        preferred_times=["09:00", "10:00"],
        avoid_times=["12:00"],
    )
    chosen = select_best_slot(slots, policy)
    assert chosen is not None
    # 09:00 on Sala Paulista is occupied, so fallback room at preferred time 09:00 wins
    assert chosen.slot_id == "s3"
    assert chosen.room == "Sala Faria Lima"


def test_select_best_slot_respects_avoid_times():
    slots = [BookingSlot("s4", "Cabine Silenciosa", "12:00", "AVAILABLE")]
    policy = BookingPolicy(preferred_rooms=["Cabine Silenciosa"], preferred_times=["12:00"], avoid_times=["12:00"])
    assert select_best_slot(slots, policy) is None


def test_demo_portal_serves_slots_json():
    portal = DemoPortalServer()
    url = portal.start()
    try:
        with urllib.request.urlopen(f"{url}/api/slots", timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        assert len(data) == 4
        assert any(s["status"] == "AVAILABLE" for s in data)
    finally:
        portal.stop()
