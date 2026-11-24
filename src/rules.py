from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BookingSlot:
    slot_id: str
    room: str
    time: str
    status: str


@dataclass(frozen=True)
class BookingPolicy:
    preferred_rooms: list[str]
    preferred_times: list[str]
    avoid_times: list[str]


def select_best_slot(slots: list[BookingSlot], policy: BookingPolicy) -> BookingSlot | None:
    """Selects the highest-priority AVAILABLE slot matching room/time preferences."""
    available = [
        s for s in slots if s.status.upper() == "AVAILABLE" and s.time not in set(policy.avoid_times)
    ]
    if not available:
        return None

    def score(slot: BookingSlot) -> tuple[int, int]:
        room_rank = (
            policy.preferred_rooms.index(slot.room)
            if slot.room in policy.preferred_rooms
            else len(policy.preferred_rooms) + 1
        )
        time_rank = (
            policy.preferred_times.index(slot.time)
            if slot.time in policy.preferred_times
            else len(policy.preferred_times) + 1
        )
        # Prefer time priority first, then room priority
        return (time_rank, room_rank)

    return min(available, key=score)
