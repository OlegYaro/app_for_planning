"""Add / edit task dialog."""
from __future__ import annotations

from datetime import date, datetime, time

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtWidgets import (
    QApplication,
    QCalendarWidget,
    QCheckBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from . import theme
from .models import QUADRANT_META, Task, split_evenly


def _to_qdate(d: date) -> QDate:
    return QDate(d.year, d.month, d.day)


def _from_qdate(qd: QDate) -> date:
    return date(qd.year(), qd.month(), qd.day())


class TaskDialog(QDialog):
    def __init__(self, parent=None, task: Task | None = None):
        super().__init__(parent)
        self.setWindowTitle("New task" if task is None else "Edit task")
        self.setMinimumWidth(440)
        self._task = task

        # The dialog scrolls so it stays usable on short screens.
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        root = QVBoxLayout(content)
        root.setContentsMargins(22, 22, 22, 14)
        root.setSpacing(14)

        title = QLabel("NEW TASK" if task is None else "EDIT TASK")
        title.setObjectName("SectionTitle")
        root.addWidget(title)

        # title
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("What needs to be done…")
        root.addWidget(self.title_edit)

        # ---- deadline: interactive calendar + time ----
        dl_lbl = QLabel("DEADLINE")
        dl_lbl.setObjectName("SectionTitle")
        root.addWidget(dl_lbl)

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.calendar.setFirstDayOfWeek(Qt.Monday)
        self.calendar.setSelectedDate(QDate.currentDate())   # default: today
        self.calendar.setMaximumHeight(250)
        root.addWidget(self.calendar)

        time_row = QHBoxLayout()
        time_row.setSpacing(8)
        time_row.addWidget(QLabel("Time"))
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime(18, 0))
        time_row.addWidget(self.time_edit)
        time_row.addStretch(1)
        root.addLayout(time_row)

        # ---- importance + effort ----
        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignLeft)

        imp_row = QHBoxLayout()
        self.importance = QSlider(Qt.Horizontal)
        self.importance.setRange(1, 10)
        self.importance.setValue(5)
        self.importance_val = QLabel("5")
        self.importance_val.setFixedWidth(22)
        self.importance.valueChanged.connect(lambda v: self.importance_val.setText(str(v)))
        imp_row.addWidget(self.importance)
        imp_row.addWidget(self.importance_val)
        form.addRow("Importance (Y)", imp_row)

        self.effort = QDoubleSpinBox()
        self.effort.setRange(0.25, 200.0)
        self.effort.setSingleStep(0.5)
        self.effort.setValue(1.0)
        self.effort.setSuffix("  h")
        form.addRow("Estimated time", self.effort)
        root.addLayout(form)

        # ---- split a big task across a period ----
        split_box = QFrame()
        split_box.setObjectName("Card")
        sb = QVBoxLayout(split_box)
        sb.setContentsMargins(14, 12, 14, 12)
        sb.setSpacing(8)

        self.split_cb = QCheckBox("Split this task evenly across several days")
        sb.addWidget(self.split_cb)

        self.split_row = QFrame()
        sr = QHBoxLayout(self.split_row)
        sr.setContentsMargins(0, 0, 0, 0)
        sr.setSpacing(8)
        sr.addWidget(QLabel("Start from"))
        self.start_edit = QDateEdit()
        self.start_edit.setCalendarPopup(True)
        self.start_edit.setDisplayFormat("dd MMM yyyy")
        self.start_edit.setDate(QDate.currentDate())
        sr.addWidget(self.start_edit)
        sr.addStretch(1)
        sb.addWidget(self.split_row)

        self.split_info = QLabel()
        self.split_info.setObjectName("Dim")
        self.split_info.setWordWrap(True)
        sb.addWidget(self.split_info)
        root.addWidget(split_box)

        # ---- live quadrant preview ----
        self.quadrant_hint = QLabel()
        self.quadrant_hint.setObjectName("Dim")
        self.quadrant_hint.setWordWrap(True)
        root.addWidget(self.quadrant_hint)
        root.addStretch(1)

        # ---- buttons (fixed at the bottom, outside the scroll area) ----
        btn_bar = QWidget()
        btns = QHBoxLayout(btn_bar)
        btns.setContentsMargins(22, 10, 22, 16)
        btns.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Save")
        save.setObjectName("Primary")
        save.clicked.connect(self._on_save)
        btns.addWidget(cancel)
        btns.addWidget(save)
        outer.addWidget(btn_bar)

        # keep the dialog within the screen on small displays
        avail = QApplication.primaryScreen().availableGeometry()
        self.setMaximumHeight(avail.height() - 60)
        self.resize(460, min(760, avail.height() - 80))

        # signals
        self.importance.valueChanged.connect(self._update_hint)
        self.calendar.selectionChanged.connect(self._update_all)
        self.split_cb.toggled.connect(self._update_all)
        self.start_edit.dateChanged.connect(self._update_split_info)
        self.effort.valueChanged.connect(self._update_split_info)

        if task is not None:
            self.title_edit.setText(task.title)
            self.calendar.setSelectedDate(_to_qdate(task.deadline.date()))
            self.time_edit.setTime(QTime(task.deadline.hour, task.deadline.minute))
            self.importance.setValue(int(round(task.importance)))
            self.importance_val.setText(str(int(round(task.importance))))
            self.effort.setValue(task.effort_hours)
            if task.plan:
                self.split_cb.setChecked(True)
                if task.start:
                    self.start_edit.setDate(_to_qdate(task.start))

        self._update_all()

    # ---- helpers ---------------------------------------------------------

    def _deadline_dt(self) -> datetime:
        d = _from_qdate(self.calendar.selectedDate())
        t = self.time_edit.time()
        return datetime.combine(d, time(t.hour(), t.minute()))

    def _current_preview(self) -> Task:
        return Task(
            title=self.title_edit.text().strip() or "—",
            deadline=self._deadline_dt(),
            importance=float(self.importance.value()),
            effort_hours=float(self.effort.value()),
        )

    def _update_all(self):
        self.split_row.setVisible(self.split_cb.isChecked())
        self.split_info.setVisible(self.split_cb.isChecked())
        self._update_split_info()
        self._update_hint()

    def _update_split_info(self):
        if not self.split_cb.isChecked():
            return
        start = _from_qdate(self.start_edit.date())
        end = self._deadline_dt().date()
        if end < start:
            self.split_info.setText("⚠ Deadline is before the start date.")
            return
        plan = split_evenly(float(self.effort.value()), start, end)
        per = next(iter(plan.values()))
        self.split_info.setText(
            f"≈ {per:g} h/day over {len(plan)} day(s) "
            f"({start.strftime('%d %b')} → {end.strftime('%d %b')})."
        )

    def _update_hint(self):
        t = self._current_preview()
        meta = QUADRANT_META[t.quadrant()]
        color = theme.QUADRANT_COLORS[meta["key"]]
        self.quadrant_hint.setText(
            f"Lands in quadrant:  "
            f"<b style='color:{color}'>{meta['title']}</b> — {meta['hint']}<br>"
            f"<span style='color:{theme.TEXT_DIM}'>urgency {t.urgency():.1f}/10 · "
            f"importance {t.importance:.0f}/10 · priority {t.priority():.2f}</span>"
        )

    def _on_save(self):
        if not self.title_edit.text().strip():
            self.title_edit.setStyleSheet(f"border:1px solid {theme.RED};")
            return
        self.accept()

    # ---- result ----------------------------------------------------------

    def _build_plan_and_start(self, deadline: datetime):
        """Return (start_date, plan) honoring the split toggle."""
        if not self.split_cb.isChecked():
            return None, {}
        start = _from_qdate(self.start_edit.date())
        plan = split_evenly(float(self.effort.value()), start, deadline.date())
        return start, plan

    def result_task(self) -> Task:
        deadline = self._deadline_dt()
        start, plan = self._build_plan_and_start(deadline)
        if self._task is None:
            return Task(
                title=self.title_edit.text().strip(),
                deadline=deadline,
                importance=float(self.importance.value()),
                effort_hours=float(self.effort.value()),
                start=start,
                plan=plan,
            )
        # edit in place, keep id / created / done
        self._task.title = self.title_edit.text().strip()
        self._task.deadline = deadline
        self._task.importance = float(self.importance.value())
        self._task.effort_hours = float(self.effort.value())
        self._task.start = start
        self._task.plan = plan
        return self._task
