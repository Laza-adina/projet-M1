# icons.py
"""Consistent monochrome line icons drawn with Qt's native painter APIs."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


_ICON_KEYS = {
	"dashboard", "personnel", "titres", "postes", "diplomes", "attribution",
	"carriere", "utilisateurs", "audit", "corbeille", "notifications", "settings",
	"collapse", "expand", "profile",
}


def icon_for(name: str, *, active: bool = False, light: bool = False) -> QIcon:
	if name not in _ICON_KEYS:
		raise ValueError(f"Icône inconnue : {name}")

	pixmap = QPixmap(24, 24)
	pixmap.fill(QColor(0, 0, 0, 0))
	painter = QPainter(pixmap)
	painter.setRenderHint(QPainter.RenderHint.Antialiasing)
	pen = QPen(QColor("#FFFFFF" if light else "#777777"), 1.7)
	pen.setCapStyle(Qt.PenCapStyle.RoundCap)
	pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
	painter.setPen(pen)
	painter.setBrush(QColor(0, 0, 0, 0))

	if name == "dashboard":
		for x, y in ((4, 4), (13, 4), (4, 13), (13, 13)):
			painter.drawRoundedRect(QRectF(x, y, 7, 7), 1, 1)
	elif name in {"personnel", "profile"}:
		painter.drawEllipse(QRectF(8, 3, 8, 8))
		painter.drawArc(QRectF(3, 12, 18, 11), 0, 180 * 16)
	elif name == "titres":
		painter.drawRoundedRect(QRectF(5, 3, 14, 18), 2, 2)
		painter.drawLine(8, 8, 16, 8)
		painter.drawLine(8, 12, 16, 12)
		painter.drawLine(8, 16, 13, 16)
	elif name == "postes":
		painter.drawRoundedRect(QRectF(3, 8, 18, 12), 2, 2)
		painter.drawRoundedRect(QRectF(8, 4, 8, 5), 1, 1)
		painter.drawLine(3, 13, 21, 13)
		painter.drawLine(10, 13, 14, 13)
	elif name == "diplomes":
		path = QPainterPath()
		path.moveTo(2.5, 8)
		path.lineTo(12, 3.5)
		path.lineTo(21.5, 8)
		path.lineTo(12, 12.5)
		path.closeSubpath()
		painter.drawPath(path)
		painter.drawLine(6, 10, 6, 16)
		painter.drawArc(QRectF(6, 12, 12, 8), 180 * 16, 180 * 16)
		painter.drawLine(21, 8, 21, 15)
	elif name == "attribution":
		painter.drawEllipse(QRectF(3, 3, 18, 18))
		painter.drawLine(7.5, 12, 10.5, 15)
		painter.drawLine(10.5, 15, 16.5, 8.5)
	elif name == "carriere":
		painter.drawLine(5, 4, 5, 20)
		for y in (6, 12, 18):
			painter.drawEllipse(QRectF(3.5, y - 1.5, 3, 3))
			painter.drawLine(8, y, 20, y)
	elif name == "utilisateurs":
		painter.drawEllipse(QRectF(4, 4, 7, 7))
		painter.drawEllipse(QRectF(14, 6, 6, 6))
		painter.drawArc(QRectF(1, 12, 14, 10), 0, 180 * 16)
		painter.drawArc(QRectF(12, 14, 11, 8), 0, 180 * 16)
	elif name == "audit":
		painter.drawRoundedRect(QRectF(4, 3, 16, 18), 2, 2)
		painter.drawLine(8, 8, 16, 8)
		painter.drawLine(8, 12, 16, 12)
		painter.drawLine(8, 16, 13, 16)
	elif name == "corbeille":
		painter.drawLine(4, 6, 20, 6)
		painter.drawLine(9, 3.5, 15, 3.5)
		painter.drawRoundedRect(QRectF(6, 7, 12, 14), 2, 2)
		painter.drawLine(10, 10, 10, 18)
		painter.drawLine(14, 10, 14, 18)
	elif name == "notifications":
		painter.drawArc(QRectF(5, 3, 14, 17), 0, 180 * 16)
		painter.drawLine(5, 12, 3.5, 18)
		painter.drawLine(18, 12, 20.5, 18)
		painter.drawLine(4, 18, 20, 18)
		painter.drawArc(QRectF(9, 18, 6, 4), 180 * 16, 180 * 16)
	elif name == "settings":
		painter.drawEllipse(QRectF(6, 6, 12, 12))
		painter.drawEllipse(QRectF(10, 10, 4, 4))
		for x1, y1, x2, y2 in ((12, 2, 12, 5), (12, 19, 12, 22), (2, 12, 5, 12), (19, 12, 22, 12), (4.9, 4.9, 7, 7), (17, 17, 19.1, 19.1), (17, 7, 19.1, 4.9), (4.9, 19.1, 7, 17)):
			painter.drawLine(x1, y1, x2, y2)
	elif name in {"collapse", "expand"}:
		path = QPainterPath()
		if name == "collapse":
			path.moveTo(14, 5)
			path.lineTo(8, 12)
			path.lineTo(14, 19)
		else:
			path.moveTo(10, 5)
			path.lineTo(16, 12)
			path.lineTo(10, 19)
		painter.drawPath(path)

	painter.end()
	return QIcon(pixmap)


def icon_size() -> QSize:
	return QSize(18, 18)
