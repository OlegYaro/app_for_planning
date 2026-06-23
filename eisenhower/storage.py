"""JSON persistence for tasks (stored under the user's home directory)."""
from __future__ import annotations

import json
from pathlib import Path

from .models import Task

APP_DIR = Path.home() / ".eisenhower-planner"
TASKS_FILE = APP_DIR / "tasks.json"


def _ensure_dir() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)


def load_tasks() -> list[Task]:
    if not TASKS_FILE.exists():
        return []
    try:
        raw = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        return [Task.from_dict(item) for item in raw]
    except (json.JSONDecodeError, KeyError, ValueError):
        return []


def save_tasks(tasks: list[Task]) -> None:
    _ensure_dir()
    data = [t.to_dict() for t in tasks]
    TASKS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
