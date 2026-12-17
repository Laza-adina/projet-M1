"""Thin asynchronous client for the endpoints that currently exist in the API."""

from __future__ import annotations

import os

from PySide6.QtCore import QObject, QUrl, Signal, QTimer
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest


class ApiClient(QObject):
	"""Reports backend availability without inventing module data or behavior."""

	health_changed = Signal(bool, str)

	def __init__(
		self,
		parent: QObject | None = None,
		*,
		base_url: str | None = None,
		auto_check: bool = True,
	) -> None:
		super().__init__(parent)
		self._base_url = (base_url or os.getenv("SIGPCU_API_URL", "http://127.0.0.1:8000/api")).rstrip("/")
		self._network = QNetworkAccessManager(self)
		self._timer = QTimer(self)
		self._timer.setInterval(30_000)
		self._timer.timeout.connect(self.check_health)
		if auto_check:
			self.check_health()
			self._timer.start()

	def check_health(self) -> None:
		request = QNetworkRequest(QUrl(f"{self._base_url}/health"))
		request.setTransferTimeout(3_000)
		reply = self._network.get(request)
		reply.finished.connect(lambda: self._handle_health_reply(reply))

	def _handle_health_reply(self, reply: QNetworkReply) -> None:
		if reply.error() != QNetworkReply.NetworkError.NoError:
			message = reply.errorString()
			reply.deleteLater()
			self.health_changed.emit(False, message)
			return

		status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
		payload = bytes(reply.readAll())
		reply.deleteLater()
		if status != 200 or b'"status":"ok"' not in payload.replace(b" ", b""):
			self.health_changed.emit(False, "Réponse de santé invalide")
			return
		self.health_changed.emit(True, "API disponible")
