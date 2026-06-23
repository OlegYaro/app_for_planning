#!/usr/bin/env python3
"""Eisenhower neon planner — application entry point."""
import sys

from PySide6.QtWidgets import QApplication

from eisenhower import theme
from eisenhower.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Eisenhower Planner")
    app.setApplicationDisplayName("Eisenhower Planner")
    app.setStyleSheet(theme.stylesheet())

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
