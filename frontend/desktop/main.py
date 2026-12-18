"""Launch the SIGPCU PySide6 desktop front-end."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from main_window import MainWindow


def main() -> int:
	app = QApplication(sys.argv)
	app.setApplicationName("SIGPCU")
	app.setOrganizationName("SIGPCU")
	stylesheet = Path(__file__).with_name("theme.qss")
	if stylesheet.exists():
		app.setStyleSheet(stylesheet.read_text(encoding="utf-8"))
	window = MainWindow()
	window.show()
	return app.exec()


if __name__ == "__main__":
	raise SystemExit(main())
