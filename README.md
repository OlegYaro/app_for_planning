# Eisenhower — Neon Planner

A small desktop task planner built with Python and Qt (PySide6). It organizes
your tasks on the classic **Eisenhower matrix**: every task has

- an **importance** (the Y axis — you set it with a slider), and
- an **urgency** (the X axis — derived automatically from the deadline).

From those two numbers it sorts work into the four quadrants, builds a
**weekly plan** and a **daily focus list**, and lets you drag tasks around the
week by hand.

Runs on macOS, Linux and Windows (anywhere PySide6 runs).

## Install & run

You need Python 3.10 or newer.

```bash
git clone <your-repo-url>
cd Plan

python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py
```

On macOS/Linux you can also just run `./run.sh` after installing the
dependencies.

## How it works

For each task with deadline `D`, importance `I` (1–10) and an effort estimate
`E` (hours):

**Urgency** (X axis, 0–10) rises as the deadline approaches, over a 14-day
horizon:

```
urgency = 10 · (1 − days_left / 14)        # overdue or due today → 10
```

**Priority** — a composite score; importance counts a little more than
urgency, with a small bonus for quick wins:

```
priority = 0.50·importance + 0.40·urgency + 0.10·quick_win
quick_win = max(0, 10 − 2·hours)
```

**Quadrant** — split at 5/5 on both axes:

| | urgent (X ≥ 5) | not urgent (X < 5) |
|---|---|---|
| **important (Y ≥ 5)** | 🔴 **DO** — do it now | 🔵 **SCHEDULE** — plan it |
| **not important (Y < 5)** | 🟡 **DELEGATE** — delegate / batch | ⚪ **ELIMINATE** — drop / later |

**Weekly plan** — a greedy scheduler pours each task's effort into the
earliest free days (up to 8 h/day), never past its deadline. Tasks that don't
fit before their deadline are flagged as *at risk*. You can also split a big
task evenly across a date range, or drag a block onto another day.

## The three views

- **Day** — today's focus list with check-off boxes.
- **Week** — seven day cards with load bars; page between weeks and drag tasks
  from one day to another.
- **Matrix** — a scatter plot of urgency × importance, colored by quadrant.
  Double-click a dot to edit; the panel on the right lists every task.

## Data

Tasks are stored as plain JSON in `~/.eisenhower-planner/tasks.json`.

## Project layout

```
main.py                  entry point
eisenhower/
  models.py              Task + the urgency / priority / quadrant formulas
  scheduler.py           weekly & daily planning
  storage.py             JSON persistence
  theme.py               color palette + Qt stylesheet
  matrix_widget.py       the matrix (custom QPainter drawing)
  schedule_widget.py     Day and Week views (with drag-and-drop)
  task_dialog.py         add / edit dialog (calendar + time + splitting)
  main_window.py         window assembly
```

## License

MIT — see `LICENSE`.
