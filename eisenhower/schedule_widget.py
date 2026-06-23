"""Week plan and Day focus views built from the scheduler output."""
from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import theme
from .models import QUADRANT_META, Task
from .scheduler import DEFAULT_DAILY_HOURS, DayPlan, Schedule

WEEKDAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


class LoadBar(QWidget):
    """Thin neon capacity bar."""

    def __init__(self, ratio: float, color: str, parent=None):
        super().__init__(parent)
        self._ratio = max(0.0, min(1.0, ratio))
        self._color = color
        self.setFixedHeight(5)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self.rect().adjusted(0, 0, -1, 0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.LINE))
        p.drawRoundedRect(r, 2.5, 2.5)
        fill = r.adjusted(0, 0, -int(r.width() * (1 - self._ratio)), 0)
        p.setBrush(QColor(self._color))
        p.drawRoundedRect(fill, 2.5, 2.5)
        p.end()


class DraggableBlock(QFrame):
    """A scheduled task block that can be dragged onto another day."""

    def __init__(self, task: Task, hours: float, day: date, today: date, parent=None):
        super().__init__(parent)
        self._task = task
        self._day = day
        self._press = None

        meta = QUADRANT_META[task.quadrant(today)]
        color = theme.QUADRANT_COLORS[meta["key"]]
        self.setStyleSheet(
            f"background:{theme.PANEL_2}; border:none; border-left:3px solid {color};"
            f"border-radius:7px;"
        )
        self.setCursor(Qt.OpenHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(9, 6, 8, 6)
        lay.setSpacing(1)
        title = QLabel(task.title)
        title.setStyleSheet("background:transparent; border:none; font-weight:600;")
        title.setWordWrap(True)
        sub = QLabel(
            f"{hours:g}h · imp {task.importance:.0f} · due {task.deadline.strftime('%d %b')}"
        )
        sub.setStyleSheet(f"background:transparent;border:none;color:{theme.TEXT_DIM};font-size:11px;")
        lay.addWidget(title)
        lay.addWidget(sub)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press = event.position().toPoint()

    def mouseMoveEvent(self, event):
        if self._press is None:
            return
        if (event.position().toPoint() - self._press).manhattanLength() < \
                QApplication.startDragDistance():
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(f"{self._task.id}|{self._day.isoformat()}")
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())
        drag.exec(Qt.MoveAction)
        self._press = None


class DayColumn(QFrame):
    """One day card in the week strip; accepts dropped task blocks."""

    def __init__(self, dp: DayPlan, today: date, on_move, parent=None):
        super().__init__(parent)
        self._date = dp.day
        self._on_move = on_move
        self.setAcceptDrops(True)

        is_today = dp.day == today
        self.setObjectName("DayCardToday" if is_today else "DayCard")
        self.setMinimumWidth(168)
        self.setMaximumWidth(320)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(8)

        head = QHBoxLayout()
        name = QLabel("TODAY" if is_today else WEEKDAYS[dp.day.weekday()])
        name.setObjectName("DayName")
        if is_today:
            name.setStyleSheet(f"color:{theme.CYAN}; background:transparent;")
        d = QLabel(dp.day.strftime("%d %b"))
        d.setObjectName("DayDate")
        head.addWidget(name)
        head.addStretch(1)
        head.addWidget(d)
        lay.addLayout(head)

        ratio = dp.fill_ratio
        bar_color = theme.GREEN if ratio < 0.85 else (theme.AMBER if ratio <= 1.0 else theme.RED)
        lay.addWidget(LoadBar(ratio, bar_color))
        load_lbl = QLabel(f"{dp.load:g} / {dp.capacity:g} h")
        load_lbl.setStyleSheet(f"color:{theme.TEXT_DIM}; background:transparent; font-size:11px;")
        lay.addWidget(load_lbl)

        if dp.blocks:
            for task, hours in dp.blocks:
                lay.addWidget(DraggableBlock(task, hours, dp.day, today))
        else:
            empty = QLabel("free")
            empty.setStyleSheet(f"color:{theme.LINE}; background:transparent; font-style:italic;")
            empty.setAlignment(Qt.AlignCenter)
            lay.addWidget(empty)
        lay.addStretch(1)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        text = event.mimeData().text()
        if "|" not in text:
            return
        task_id, from_iso = text.split("|", 1)
        if from_iso != self._date.isoformat():
            self._on_move(task_id, from_iso, self._date.isoformat())
        event.acceptProposedAction()


class WeekView(QWidget):
    """Header with week paging + a horizontal strip of 7 day cards."""

    blockMoved = Signal(str, str, str)  # task_id, from_iso, to_iso

    def __init__(self, parent=None):
        super().__init__(parent)
        self._schedule: Schedule | None = None
        self._today = date.today()
        self._offset = 0  # weeks away from the current week

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(52)
        hb = QHBoxLayout(bar)
        hb.setContentsMargins(20, 0, 20, 0)
        hb.setSpacing(8)
        self.range_lbl = QLabel("")
        self.range_lbl.setObjectName("SectionTitle")
        hb.addWidget(self.range_lbl)
        hb.addStretch(1)
        prev = QPushButton("‹ Prev")
        prev.clicked.connect(lambda: self._shift(-1))
        this = QPushButton("This week")
        this.clicked.connect(self._reset)
        nxt = QPushButton("Next ›")
        nxt.clicked.connect(lambda: self._shift(1))
        for b in (prev, this, nxt):
            hb.addWidget(b)
        root.addWidget(bar)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._host = QWidget()
        self._scroll.setWidget(self._host)
        self._row = QHBoxLayout(self._host)
        self._row.setContentsMargins(16, 16, 16, 16)
        self._row.setSpacing(14)
        self._row.setAlignment(Qt.AlignTop)
        root.addWidget(self._scroll, 1)

    # ---- paging ----------------------------------------------------------

    def _week_start(self) -> date:
        monday = self._today - timedelta(days=self._today.weekday())
        return monday + timedelta(weeks=self._offset)

    def _shift(self, delta: int):
        self._offset += delta
        self._render()

    def _reset(self):
        self._offset = 0
        self._render()

    # ---- data ------------------------------------------------------------

    def set_schedule(self, schedule: Schedule, today: date):
        self._schedule = schedule
        self._today = today
        self._render()

    def _render(self):
        while self._row.count():
            item = self._row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if self._schedule is None:
            return

        start = self._week_start()
        days = [start + timedelta(days=i) for i in range(7)]
        end = days[-1]
        self.range_lbl.setText(
            f"{start.strftime('%d %b')} – {end.strftime('%d %b %Y')}"
            + ("  ·  drag blocks between days" if self._offset == 0 else "")
        )
        for d in days:
            dp = self._schedule.day(d)
            self._row.addWidget(DayColumn(dp, self._today, self._emit_move), 1)

    def _emit_move(self, task_id: str, from_iso: str, to_iso: str):
        self.blockMoved.emit(task_id, from_iso, to_iso)


class DayView(QScrollArea):
    """Focus list for today — checkable tasks ordered by priority."""

    taskToggled = Signal(object, bool)  # Task, done

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._host = QWidget()
        self.setWidget(self._host)
        self._lay = QVBoxLayout(self._host)
        self._lay.setContentsMargins(22, 20, 22, 20)
        self._lay.setSpacing(10)

    def set_data(self, schedule: Schedule, tasks: list[Task], today: date):
        while self._lay.count():
            item = self._lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        dp = schedule.day(today)
        title = QLabel("TODAY'S FOCUS")
        title.setObjectName("SectionTitle")
        self._lay.addWidget(title)

        if dp.blocks:
            for task, hours in dp.blocks:
                self._lay.addWidget(self._task_row(task, hours, today))
        else:
            none = QLabel("Nothing scheduled for today — add a task.")
            none.setObjectName("Dim")
            self._lay.addWidget(none)

        done_tasks = [t for t in tasks if t.done]
        if done_tasks:
            dtitle = QLabel("DONE")
            dtitle.setObjectName("SectionTitle")
            self._lay.addSpacing(8)
            self._lay.addWidget(dtitle)
            for t in done_tasks:
                self._lay.addWidget(self._task_row(t, t.effort_hours, today))

        self._lay.addStretch(1)

    def _task_row(self, task: Task, hours: float, today: date) -> QWidget:
        meta = QUADRANT_META[task.quadrant(today)]
        color = theme.QUADRANT_COLORS[meta["key"]]
        row = QFrame()
        row.setObjectName("Card")
        lay = QHBoxLayout(row)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(12)

        cb = QCheckBox()
        cb.setChecked(task.done)
        cb.toggled.connect(lambda checked, t=task: self.taskToggled.emit(t, checked))
        lay.addWidget(cb)

        col = QVBoxLayout()
        col.setSpacing(2)
        name = QLabel(task.title)
        style = "background:transparent;border:none;font-weight:600;font-size:14px;"
        if task.done:
            style += f"color:{theme.TEXT_DIM};text-decoration:line-through;"
        name.setStyleSheet(style)
        col.addWidget(name)
        sub = QLabel(
            f"{meta['title']} · {hours:g}h · priority {task.priority(today):.2f} · "
            f"due {task.deadline.strftime('%d %b %H:%M')}"
        )
        sub.setStyleSheet(f"background:transparent;border:none;color:{theme.TEXT_DIM};font-size:11px;")
        col.addWidget(sub)
        lay.addLayout(col, 1)

        chip = QLabel("●")
        chip.setStyleSheet(f"color:{color}; background:transparent; border:none; font-size:16px;")
        lay.addWidget(chip)
        return row
