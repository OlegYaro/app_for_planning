"""Task model and the Eisenhower scoring formulas.

Coordinate system used everywhere in the app:
    X axis  -> urgency      (0..10) derived from the deadline
    Y axis  -> importance   (0..10) set by the user

The matrix is split at 5/5 into the four classic quadrants:
    Q1  urgent + important       -> DO        (do it now)
    Q2  not urgent + important   -> SCHEDULE  (plan it)
    Q3  urgent + not important   -> DELEGATE  (offload / batch)
    Q4  not urgent + not import. -> ELIMINATE (drop / later)
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

# How many days ahead a deadline can be before its urgency hits 0.
# Inside this window urgency rises linearly as the deadline approaches.
URGENCY_HORIZON_DAYS = 14

# Quadrant identifiers.
DO, SCHEDULE, DELEGATE, ELIMINATE = 1, 2, 3, 4

QUADRANT_META = {
    DO:        {"key": "do",        "title": "DO",        "hint": "Urgent & important — do it now"},
    SCHEDULE:  {"key": "schedule",  "title": "SCHEDULE",  "hint": "Important, not urgent — plan it"},
    DELEGATE:  {"key": "delegate",  "title": "DELEGATE",  "hint": "Urgent, not important — delegate / batch"},
    ELIMINATE: {"key": "eliminate", "title": "ELIMINATE", "hint": "Neither urgent nor important — drop / later"},
}


def split_evenly(total_hours: float, start: date, end: date) -> dict[str, float]:
    """Spread ``total_hours`` evenly over every day in ``[start, end]``.

    Returns a mapping ``{iso_date: hours}`` used as a task's manual plan.
    """
    if end < start:
        start, end = end, start
    span = (end - start).days + 1
    days = [start + timedelta(days=i) for i in range(span)]
    per = round(total_hours / len(days), 2)
    return {d.isoformat(): per for d in days}


def _parse_deadline(raw: str) -> datetime:
    """Accept both new datetime strings and legacy date-only strings."""
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return datetime.combine(date.fromisoformat(raw), time(18, 0))


@dataclass
class Task:
    """A single planned task."""

    title: str
    deadline: datetime           # X axis source — date + time of day
    importance: float = 5.0      # Y axis, 1..10
    effort_hours: float = 1.0    # estimated time to complete (drives scheduling)
    start: date | None = None    # earliest day work may begin (for splitting)
    plan: dict = field(default_factory=dict)  # manual distribution {iso_date: hours}
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    done: bool = False
    created: date = field(default_factory=date.today)

    # ---- derived metrics -------------------------------------------------

    def days_left(self, today: date | None = None) -> int:
        today = today or date.today()
        return (self.deadline.date() - today).days

    def urgency(self, today: date | None = None) -> float:
        """Map the deadline to a 0..10 urgency value (the X axis).

        Overdue or due-today -> 10. Linearly decays to 0 at the horizon.
        """
        d = self.days_left(today)
        if d <= 0:
            return 10.0
        if d >= URGENCY_HORIZON_DAYS:
            return 0.0
        return round(10.0 * (1.0 - d / URGENCY_HORIZON_DAYS), 2)

    def quick_bonus(self) -> float:
        """Small reward for fast tasks (quick wins clear the board)."""
        return max(0.0, 10.0 - self.effort_hours * 2.0)

    def priority(self, today: date | None = None) -> float:
        """Composite score used to order work.

        priority = 0.50*importance + 0.40*urgency + 0.10*quick_win
        """
        return round(
            0.50 * self.importance
            + 0.40 * self.urgency(today)
            + 0.10 * self.quick_bonus(),
            3,
        )

    def quadrant(self, today: date | None = None) -> int:
        urgent = self.urgency(today) >= 5.0
        important = self.importance >= 5.0
        if urgent and important:
            return DO
        if not urgent and important:
            return SCHEDULE
        if urgent and not important:
            return DELEGATE
        return ELIMINATE

    # ---- (de)serialisation ----------------------------------------------

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "deadline": self.deadline.isoformat(),
            "importance": self.importance,
            "effort_hours": self.effort_hours,
            "start": self.start.isoformat() if self.start else None,
            "plan": self.plan,
            "done": self.done,
            "created": self.created.isoformat(),
        }

    @classmethod
    def from_dict(cls, raw: dict) -> "Task":
        return cls(
            id=raw.get("id", uuid.uuid4().hex[:8]),
            title=raw["title"],
            deadline=_parse_deadline(raw["deadline"]),
            importance=float(raw.get("importance", 5.0)),
            effort_hours=float(raw.get("effort_hours", 1.0)),
            start=date.fromisoformat(raw["start"]) if raw.get("start") else None,
            plan={k: float(v) for k, v in (raw.get("plan") or {}).items()},
            done=bool(raw.get("done", False)),
            created=date.fromisoformat(raw["created"]) if raw.get("created") else date.today(),
        )
