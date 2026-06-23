"""Planning algorithm.

A schedule is built once over a long rolling horizon so the week view can
page forward and backward without re-planning:

  * Tasks with a manual ``plan`` (set by splitting or by drag-and-drop) are
    placed on their exact days, untouched.
  * Every other task is auto-distributed greedily: sorted by deadline
    (soonest first) then priority, its effort poured into the earliest days
    with free capacity, starting no sooner than its ``start`` day and never
    past its deadline.
  * Tasks that cannot fit before their deadline are reported as "at risk".
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from .models import Task

# Fixed daily working budget (the old user-facing hours/day knob was removed).
DEFAULT_DAILY_HOURS = 8.0


@dataclass
class DayPlan:
    day: date
    blocks: list = field(default_factory=list)  # list[tuple[Task, float hours]]
    capacity: float = DEFAULT_DAILY_HOURS

    @property
    def load(self) -> float:
        return round(sum(h for _, h in self.blocks), 2)

    @property
    def free(self) -> float:
        return round(self.capacity - self.load, 2)

    @property
    def fill_ratio(self) -> float:
        if self.capacity <= 0:
            return 0.0
        return min(1.0, self.load / self.capacity)


@dataclass
class Schedule:
    blocks_by_date: dict      # dict[date, list[tuple[Task, float]]]
    at_risk: list = field(default_factory=list)  # list[tuple[Task, float missing]]

    def day(self, d: date) -> DayPlan:
        return DayPlan(day=d, blocks=list(self.blocks_by_date.get(d, [])))


def build_schedule(
    tasks: list[Task],
    today: date | None = None,
    horizon_days: int = 120,
) -> Schedule:
    today = today or date.today()
    auto_days = [today + timedelta(days=i) for i in range(horizon_days)]
    free = {d: DEFAULT_DAILY_HOURS for d in auto_days}
    blocks_by_date: dict = defaultdict(list)
    at_risk: list = []

    active = [t for t in tasks if not t.done]

    # 1) Manual / split plans first so they reserve their capacity.
    for task in active:
        if not task.plan:
            continue
        for iso, hours in task.plan.items():
            d = date.fromisoformat(iso)
            blocks_by_date[d].append((task, round(hours, 2)))
            if d in free:
                free[d] = max(0.0, free[d] - hours)

    # 2) Auto-distribute the rest by deadline, then priority.
    autos = [t for t in active if not t.plan]
    autos.sort(key=lambda t: (t.deadline, -t.priority(today)))
    for task in autos:
        remaining = max(0.0, task.effort_hours)
        start_day = task.start or today
        for d in auto_days:
            if remaining <= 1e-6:
                break
            if d < start_day:
                continue
            if d > task.deadline.date():        # never schedule after deadline
                break
            if free[d] <= 1e-6:
                continue
            take = min(free[d], remaining)
            blocks_by_date[d].append((task, round(take, 2)))
            free[d] -= take
            remaining -= take
        if remaining > 1e-6:
            at_risk.append((task, round(remaining, 2)))

    # Inside each day, surface the most important work first.
    for d in blocks_by_date:
        blocks_by_date[d].sort(key=lambda b: -b[0].priority(today))

    return Schedule(blocks_by_date=dict(blocks_by_date), at_risk=at_risk)
