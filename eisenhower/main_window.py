"""Main application window — wires the day, week and matrix views together."""
from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from . import storage, theme
from .matrix_widget import MatrixWidget
from .models import QUADRANT_META, Task
from .scheduler import build_schedule
from .schedule_widget import DayView, WeekView
from .task_dialog import TaskDialog


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Eisenhower — neon planner")
        self.setMinimumSize(820, 560)
        self.resize(1180, 760)

        self.tasks: list[Task] = storage.load_tasks()
        self.schedule = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_topbar())

        self.tabs = QTabWidget()
        self.matrix = MatrixWidget()
        self.matrix.taskActivated.connect(self.edit_task)
        self.week = WeekView()
        self.week.blockMoved.connect(self.move_block)
        self.day = DayView()
        self.day.taskToggled.connect(self.toggle_done)

        # Order requested: Day first, then Week, then Matrix.
        self.tabs.addTab(self.day, "DAY")
        self.tabs.addTab(self.week, "WEEK")
        self.tabs.addTab(self._build_matrix_tab(), "MATRIX")
        root.addWidget(self.tabs, 1)

        self.refresh()

    # ---- top bar ---------------------------------------------------------

    def _build_topbar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(64)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(22, 0, 22, 0)
        lay.setSpacing(10)

        titles = QVBoxLayout()
        titles.setSpacing(0)
        t = QLabel("◆ EISENHOWER")
        t.setObjectName("AppTitle")
        s = QLabel("NEON PLANNER")
        s.setObjectName("AppSub")
        titles.addWidget(t)
        titles.addWidget(s)
        lay.addLayout(titles)
        lay.addStretch(1)

        add = QPushButton("＋ New task")
        add.setObjectName("Primary")
        add.clicked.connect(self.add_task)
        lay.addWidget(add)
        return bar

    # ---- matrix tab (matrix + task list) --------------------------------

    def _build_matrix_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(16)

        card = QFrame()
        card.setObjectName("Card")
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(16, 16, 16, 16)
        card_lay.addWidget(self.matrix)
        lay.addWidget(card, 3)

        # right: scrollable task list
        side = QFrame()
        side.setObjectName("Card")
        side.setMinimumWidth(240)
        side.setMaximumWidth(380)
        side_lay = QVBoxLayout(side)
        side_lay.setContentsMargins(16, 16, 12, 12)
        side_lay.setSpacing(8)
        head = QLabel("ALL TASKS")
        head.setObjectName("SectionTitle")
        side_lay.addWidget(head)

        self.list_scroll = QScrollArea()
        self.list_scroll.setWidgetResizable(True)
        self.list_host = QWidget()
        self.list_lay = QVBoxLayout(self.list_host)
        self.list_lay.setContentsMargins(0, 0, 6, 0)
        self.list_lay.setSpacing(8)
        self.list_scroll.setWidget(self.list_host)
        side_lay.addWidget(self.list_scroll, 1)
        lay.addWidget(side, 2)
        return page

    def _rebuild_task_list(self):
        while self.list_lay.count():
            item = self.list_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        active = sorted(
            [t for t in self.tasks if not t.done],
            key=lambda t: -t.priority(),
        )
        if not active:
            empty = QLabel("No tasks yet.\nClick “New task”.")
            empty.setObjectName("Dim")
            empty.setAlignment(Qt.AlignCenter)
            self.list_lay.addWidget(empty)
        for t in active:
            self.list_lay.addWidget(self._task_list_row(t))
        self.list_lay.addStretch(1)

    def _task_list_row(self, task: Task) -> QWidget:
        meta = QUADRANT_META[task.quadrant()]
        color = theme.QUADRANT_COLORS[meta["key"]]
        row = QFrame()
        row.setStyleSheet(
            f"background:{theme.PANEL_2}; border:1px solid {theme.LINE};"
            f"border-radius:10px;"
        )
        lay = QVBoxLayout(row)
        lay.setContentsMargins(12, 9, 10, 9)
        lay.setSpacing(4)

        top = QHBoxLayout()
        chip = QLabel("●")
        chip.setStyleSheet(f"color:{color}; background:transparent; border:none;")
        name = QLabel(task.title)
        name.setStyleSheet("background:transparent; border:none; font-weight:600;")
        name.setWordWrap(True)
        top.addWidget(chip)
        top.addWidget(name, 1)
        lay.addLayout(top)

        split_note = "  ·  split" if task.plan else ""
        sub = QLabel(
            f"{meta['title']} · due {task.deadline.strftime('%d %b %H:%M')} · "
            f"{task.effort_hours:g}h · priority {task.priority():.2f}{split_note}"
        )
        sub.setStyleSheet(f"background:transparent;border:none;color:{theme.TEXT_DIM};font-size:11px;")
        lay.addWidget(sub)

        compact = "padding:4px 10px; font-size:11px; border-radius:7px;"
        actions = QHBoxLayout()
        actions.setSpacing(6)
        actions.addStretch(1)
        edit = QPushButton("Edit")
        edit.setStyleSheet(compact)
        edit.clicked.connect(lambda _=False, t=task: self.edit_task(t))
        done = QPushButton("Done")
        done.setStyleSheet(compact)
        done.clicked.connect(lambda _=False, t=task: self.toggle_done(t, True))
        rm = QPushButton("Delete")
        rm.setObjectName("Danger")
        rm.setStyleSheet(compact)
        rm.clicked.connect(lambda _=False, t=task: self.delete_task(t))
        for b in (edit, done, rm):
            actions.addWidget(b)
        lay.addLayout(actions)
        return row

    # ---- data ops --------------------------------------------------------

    def _persist(self):
        storage.save_tasks(self.tasks)

    def _find(self, task_id: str) -> Task | None:
        return next((t for t in self.tasks if t.id == task_id), None)

    def refresh(self):
        today = date.today()
        self.schedule = build_schedule(self.tasks, today=today)
        self.matrix.set_tasks(self.tasks)
        self.week.set_schedule(self.schedule, today)
        self.day.set_data(self.schedule, self.tasks, today)
        self._rebuild_task_list()

    def add_task(self):
        dlg = TaskDialog(self)
        if dlg.exec():
            self.tasks.append(dlg.result_task())
            self._persist()
            self.refresh()

    def edit_task(self, task: Task):
        dlg = TaskDialog(self, task=task)
        if dlg.exec():
            dlg.result_task()
            self._persist()
            self.refresh()

    def delete_task(self, task: Task):
        confirm = QMessageBox(self)
        confirm.setWindowTitle("Delete task")
        confirm.setText(f"Delete “{task.title}”?")
        confirm.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        confirm.setDefaultButton(QMessageBox.No)
        if confirm.exec() == QMessageBox.Yes:
            self.tasks = [t for t in self.tasks if t.id != task.id]
            self._persist()
            self.refresh()

    def toggle_done(self, task: Task, done: bool):
        task.done = done
        self._persist()
        self.refresh()

    def move_block(self, task_id: str, from_iso: str, to_iso: str):
        """Drag-and-drop: move a task's scheduled hours to another day."""
        task = self._find(task_id)
        if task is None or self.schedule is None:
            return
        # Materialise the task's current distribution into an explicit plan,
        # so both auto-scheduled and split tasks become editable by hand.
        if not task.plan:
            dist: dict[str, float] = {}
            for d, blocks in self.schedule.blocks_by_date.items():
                for t, h in blocks:
                    if t.id == task.id:
                        dist[d.isoformat()] = round(dist.get(d.isoformat(), 0.0) + h, 2)
            task.plan = dist
        moved = task.plan.pop(from_iso, None)
        if moved is None:
            return
        task.plan[to_iso] = round(task.plan.get(to_iso, 0.0) + moved, 2)
        self._persist()
        self.refresh()
