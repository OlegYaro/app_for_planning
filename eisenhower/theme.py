"""Neon-minimal color palette and global stylesheet."""

# Core palette
BG        = "#0a0a12"   # window background
PANEL     = "#11111c"   # cards / panels
PANEL_2   = "#161624"   # raised panels
LINE      = "#23233a"   # hairline borders
TEXT      = "#e6e6f0"   # primary text
TEXT_DIM  = "#7a7a96"   # secondary text

# Neon accents
CYAN      = "#22d3ee"
MAGENTA   = "#ff2d8e"
PURPLE    = "#a855f7"
GREEN     = "#22ff99"
AMBER     = "#ffb020"
RED       = "#ff3b6b"

# Quadrant colors (match models.QUADRANT_META keys)
QUADRANT_COLORS = {
    "do":        RED,
    "schedule":  CYAN,
    "delegate":  AMBER,
    "eliminate": TEXT_DIM,
}

FONT_FAMILY = "SF Pro Display, Segoe UI, Helvetica Neue, Arial, sans-serif"
MONO_FAMILY = "SF Mono, Cascadia Code, Menlo, Consolas, monospace"


def stylesheet() -> str:
    return f"""
    QWidget {{
        background: {BG};
        color: {TEXT};
        font-family: {FONT_FAMILY};
        font-size: 13px;
    }}

    /* ---- top bar ---- */
    #TopBar {{
        background: {BG};
        border-bottom: 1px solid {LINE};
    }}
    #AppTitle {{
        font-size: 17px;
        font-weight: 700;
        letter-spacing: 3px;
        color: {CYAN};
    }}
    #AppSub {{
        color: {TEXT_DIM};
        letter-spacing: 2px;
        font-size: 11px;
    }}

    /* ---- buttons ---- */
    QPushButton {{
        background: {PANEL_2};
        color: {TEXT};
        border: 1px solid {LINE};
        border-radius: 9px;
        padding: 8px 16px;
        font-weight: 600;
    }}
    QPushButton:hover {{
        border: 1px solid {CYAN};
        color: {CYAN};
    }}
    QPushButton#Primary {{
        background: transparent;
        border: 1px solid {CYAN};
        color: {CYAN};
        font-weight: 700;
    }}
    QPushButton#Primary:hover {{
        background: {CYAN};
        color: {BG};
    }}
    QPushButton#Danger:hover {{
        border: 1px solid {RED};
        color: {RED};
    }}
    QPushButton:flat {{ background: transparent; border: none; }}

    /* ---- tabs ---- */
    QTabWidget::pane {{ border: none; top: -1px; }}
    QTabBar::tab {{
        background: transparent;
        color: {TEXT_DIM};
        padding: 9px 22px;
        margin-right: 4px;
        border: none;
        border-bottom: 2px solid transparent;
        font-weight: 600;
        letter-spacing: 1px;
    }}
    QTabBar::tab:selected {{
        color: {CYAN};
        border-bottom: 2px solid {CYAN};
    }}
    QTabBar::tab:hover {{ color: {TEXT}; }}

    /* ---- cards / panels ---- */
    #Card {{
        background: {PANEL};
        border: 1px solid {LINE};
        border-radius: 14px;
    }}
    #DayCard {{
        background: {PANEL};
        border: 1px solid {LINE};
        border-radius: 14px;
    }}
    #DayCardToday {{
        background: {PANEL_2};
        border: 1px solid {CYAN};
        border-radius: 14px;
    }}

    QLabel#DayName {{ font-weight: 700; letter-spacing: 1px; }}
    QLabel#DayDate {{ color: {TEXT_DIM}; font-size: 11px; }}
    QLabel#Dim {{ color: {TEXT_DIM}; }}
    QLabel#SectionTitle {{
        color: {TEXT_DIM};
        letter-spacing: 2px;
        font-size: 11px;
        font-weight: 700;
    }}

    /* ---- inputs ---- */
    QLineEdit, QDateEdit, QDoubleSpinBox, QSpinBox {{
        background: {PANEL_2};
        border: 1px solid {LINE};
        border-radius: 9px;
        padding: 8px 10px;
        color: {TEXT};
        selection-background-color: {CYAN};
        selection-color: {BG};
    }}
    QLineEdit:focus, QDateEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {{
        border: 1px solid {CYAN};
    }}
    QDateEdit::drop-down, QTimeEdit::drop-down {{ border: none; width: 18px; }}

    /* ---- calendar ---- */
    QCalendarWidget QWidget {{ background: {PANEL_2}; alternate-background-color: {PANEL}; }}
    QCalendarWidget QToolButton {{
        background: transparent; color: {TEXT};
        border: none; border-radius: 7px; padding: 4px 8px; font-weight: 600;
    }}
    QCalendarWidget QToolButton:hover {{ background: {LINE}; color: {CYAN}; }}
    QCalendarWidget QMenu {{ background: {PANEL_2}; color: {TEXT}; }}
    QCalendarWidget QSpinBox {{ background: {PANEL_2}; color: {TEXT}; }}
    QCalendarWidget #qt_calendar_navigationbar {{ background: {PANEL_2}; }}
    QCalendarWidget QAbstractItemView:enabled {{
        background: {PANEL}; color: {TEXT};
        selection-background-color: {CYAN}; selection-color: {BG};
        outline: none;
    }}
    QCalendarWidget QAbstractItemView:disabled {{ color: {LINE}; }}

    /* ---- slider ---- */
    QSlider::groove:horizontal {{
        height: 4px; border-radius: 2px; background: {LINE};
    }}
    QSlider::sub-page:horizontal {{
        height: 4px; border-radius: 2px; background: {CYAN};
    }}
    QSlider::handle:horizontal {{
        width: 16px; margin: -7px 0; border-radius: 8px;
        background: {CYAN}; border: 2px solid {BG};
    }}

    /* ---- checkbox ---- */
    QCheckBox::indicator {{
        width: 18px; height: 18px;
        border: 1px solid {LINE}; border-radius: 5px; background: {PANEL_2};
    }}
    QCheckBox::indicator:checked {{
        background: {GREEN}; border: 1px solid {GREEN};
    }}

    /* ---- scrollbars ---- */
    QScrollBar:vertical, QScrollBar:horizontal {{
        background: transparent; border: none;
    }}
    QScrollBar:vertical {{ width: 8px; }}
    QScrollBar:horizontal {{ height: 8px; }}
    QScrollBar::handle {{ background: {LINE}; border-radius: 4px; }}
    QScrollBar::handle:hover {{ background: {PURPLE}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollArea {{ border: none; }}

    QToolTip {{
        background: {PANEL_2}; color: {TEXT};
        border: 1px solid {CYAN}; border-radius: 6px; padding: 6px;
    }}
    """
