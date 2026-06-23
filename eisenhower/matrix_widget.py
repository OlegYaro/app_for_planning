"""The Eisenhower matrix — custom-painted neon scatter plot.

X axis = urgency (0..10), Y axis = importance (0..10).
Each task is a glowing dot colored by its quadrant. Double-click a dot
to edit; hover shows details.
"""
from __future__ import annotations

from datetime import date

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from . import theme
from .models import QUADRANT_META, Task

PAD_L, PAD_R, PAD_T, PAD_B = 56, 24, 28, 48
DOT_R = 9


class MatrixWidget(QWidget):
    taskActivated = Signal(object)  # Task

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        self.setMouseTracking(True)
        self._tasks: list[Task] = []
        self._hits: list[tuple[QPointF, Task]] = []
        self._hover: Task | None = None
        self._today = date.today()

    def set_tasks(self, tasks: list[Task]):
        self._tasks = [t for t in tasks if not t.done]
        self._today = date.today()
        self.update()

    # ---- geometry --------------------------------------------------------

    def _plot_rect(self) -> QRectF:
        return QRectF(
            PAD_L, PAD_T,
            max(10, self.width() - PAD_L - PAD_R),
            max(10, self.height() - PAD_T - PAD_B),
        )

    def _to_xy(self, urgency: float, importance: float) -> QPointF:
        r = self._plot_rect()
        x = r.left() + (urgency / 10.0) * r.width()
        y = r.bottom() - (importance / 10.0) * r.height()
        return QPointF(x, y)

    # ---- painting --------------------------------------------------------

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self._plot_rect()
        cx, cy = r.center().x(), r.center().y()

        # quadrant background tints (very subtle)
        tints = {
            "do":        (theme.RED,      QRectF(cx, r.top(), r.right() - cx, cy - r.top())),
            "schedule":  (theme.CYAN,     QRectF(r.left(), r.top(), cx - r.left(), cy - r.top())),
            "delegate":  (theme.AMBER,    QRectF(cx, cy, r.right() - cx, r.bottom() - cy)),
            "eliminate": (theme.TEXT_DIM, QRectF(r.left(), cy, cx - r.left(), r.bottom() - cy)),
        }
        for color, rect in tints.values():
            c = QColor(color); c.setAlpha(18)
            p.fillRect(rect, c)

        # outer frame
        p.setPen(QPen(QColor(theme.LINE), 1))
        p.drawRoundedRect(r, 12, 12)

        # neon center cross
        cross = QColor(theme.PURPLE); cross.setAlpha(150)
        p.setPen(QPen(cross, 1.4, Qt.DashLine))
        p.drawLine(QPointF(cx, r.top()), QPointF(cx, r.bottom()))
        p.drawLine(QPointF(r.left(), cy), QPointF(r.right(), cy))

        # quadrant labels
        self._draw_quadrant_labels(p, r, cx, cy)
        # axis labels
        self._draw_axes(p, r)
        # tasks
        self._hits.clear()
        for t in self._tasks:
            self._draw_task(p, t)

        p.end()

    def _draw_quadrant_labels(self, p: QPainter, r: QRectF, cx: float, cy: float):
        f = QFont(theme.FONT_FAMILY, 11, QFont.Bold)
        p.setFont(f)
        labels = {
            "schedule":  QRectF(r.left() + 10, r.top() + 8, cx - r.left() - 16, 20),
            "do":        QRectF(cx + 10, r.top() + 8, r.right() - cx - 16, 20),
            "eliminate": QRectF(r.left() + 10, cy + 6, cx - r.left() - 16, 20),
            "delegate":  QRectF(cx + 10, cy + 6, r.right() - cx - 16, 20),
        }
        aligns = {
            "schedule": Qt.AlignLeft, "do": Qt.AlignRight,
            "eliminate": Qt.AlignLeft, "delegate": Qt.AlignRight,
        }
        title_by_key = {m["key"]: m["title"] for m in QUADRANT_META.values()}
        for key, rect in labels.items():
            c = QColor(theme.QUADRANT_COLORS[key]); c.setAlpha(180)
            p.setPen(c)
            p.drawText(rect, aligns[key] | Qt.AlignVCenter, title_by_key[key])

    def _draw_axes(self, p: QPainter, r: QRectF):
        p.setFont(QFont(theme.FONT_FAMILY, 9))
        p.setPen(QColor(theme.TEXT_DIM))
        # X axis caption
        p.drawText(
            QRectF(r.left(), r.bottom() + 10, r.width(), 18),
            Qt.AlignHCenter, "URGENCY  ·  deadline →",
        )
        # Y axis caption (rotated)
        p.save()
        p.translate(16, r.center().y())
        p.rotate(-90)
        p.drawText(QRectF(-r.height() / 2, -8, r.height(), 16),
                   Qt.AlignHCenter, "IMPORTANCE  ↑")
        p.restore()

    def _draw_task(self, p: QPainter, t: Task):
        pos = self._to_xy(t.urgency(self._today), t.importance)
        meta = QUADRANT_META[t.quadrant(self._today)]
        color = QColor(theme.QUADRANT_COLORS[meta["key"]])
        is_hover = t is self._hover
        radius = DOT_R + (3 if is_hover else 0)

        # glow halo
        glow = QRadialGradient(pos, radius * 2.6)
        gc = QColor(color); gc.setAlpha(170 if is_hover else 110)
        glow.setColorAt(0.0, gc)
        edge = QColor(color); edge.setAlpha(0)
        glow.setColorAt(1.0, edge)
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(pos, radius * 2.6, radius * 2.6)

        # core dot
        p.setBrush(color)
        p.setPen(QPen(QColor(theme.BG), 1.5))
        p.drawEllipse(pos, radius, radius)

        # label — flip to the left side when too close to the right edge
        p.setPen(QColor(theme.TEXT if is_hover else theme.TEXT_DIM))
        font = QFont(theme.FONT_FAMILY, 9, QFont.Bold if is_hover else QFont.Normal)
        p.setFont(font)
        label = t.title if len(t.title) <= 22 else t.title[:21] + "…"
        text_w = p.fontMetrics().horizontalAdvance(label)
        r = self._plot_rect()
        if pos.x() + radius + 8 + text_w > r.right() - 4:
            p.drawText(QPointF(pos.x() - radius - 8 - text_w, pos.y() + 4), label)
        else:
            p.drawText(QPointF(pos.x() + radius + 6, pos.y() + 4), label)

        self._hits.append((pos, t))

    # ---- interaction -----------------------------------------------------

    def _task_at(self, point) -> Task | None:
        for pos, t in reversed(self._hits):
            if (pos.x() - point.x()) ** 2 + (pos.y() - point.y()) ** 2 <= (DOT_R + 6) ** 2:
                return t
        return None

    def mouseMoveEvent(self, event):
        hit = self._task_at(event.position())
        if hit is not self._hover:
            self._hover = hit
            if hit:
                self.setToolTip(
                    f"{hit.title}\n"
                    f"deadline: {hit.deadline.strftime('%d %b %Y %H:%M')}  ·  "
                    f"{hit.days_left(self._today)} day(s) left\n"
                    f"importance {hit.importance:.0f}/10  ·  urgency {hit.urgency(self._today):.1f}/10\n"
                    f"estimate: {hit.effort_hours:g}h  ·  priority {hit.priority(self._today):.2f}"
                )
            else:
                self.setToolTip("")
            self.setCursor(Qt.PointingHandCursor if hit else Qt.ArrowCursor)
            self.update()

    def mouseDoubleClickEvent(self, event):
        hit = self._task_at(event.position())
        if hit:
            self.taskActivated.emit(hit)
