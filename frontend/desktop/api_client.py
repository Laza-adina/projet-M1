# api_client.py

from __future__ import annotations

import os
import json
from urllib.parse import urlencode

from PySide6.QtCore import QFile, QIODevice, QObject, QSaveFile, QUrl, Signal, QTimer
from PySide6.QtNetwork import QHttpMultiPart, QHttpPart, QNetworkAccessManager, QNetworkReply, QNetworkRequest


class ApiClient(QObject):
	"""Reports backend availability without inventing module data or behavior."""

	health_changed = Signal(bool, str)
	dashboard_loaded = Signal(bool, object)
	users_loaded = Signal(bool, object)
	security_events_loaded = Signal(bool, object)
	login_finished = Signal(bool, object)
	personnel_loaded = Signal(bool, object)
	personnel_saved = Signal(bool, object)
	personnel_archived = Signal(bool, object)
	history_loaded = Signal(bool, object)
	catalogue_loaded = Signal(str, bool, object)
	catalogue_saved = Signal(str, bool, object)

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
		self._token = ""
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

	def _request(self, method: str, path: str, data, callback, *, include_status: bool = False) -> None:
		request = QNetworkRequest(QUrl(f"{self._base_url}{path}"))
		request.setTransferTimeout(10_000)
		request.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
		request_token = self._token
		if request_token:
			request.setRawHeader(b"Authorization", f"Bearer {request_token}".encode())
		body = json.dumps(data).encode("utf-8") if data is not None else b""
		if method == "POST":
			reply = self._network.post(request, body)
		elif method == "PUT":
			reply = self._network.put(request, body)
		elif method == "DELETE":
			reply = self._network.deleteResource(request)
		else:
			reply = self._network.get(request)
		def finished():
			status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) or 0
			try:
				raw = bytes(reply.readAll()).decode("utf-8")
				payload = json.loads(raw) if raw else {}
			except (ValueError, UnicodeDecodeError):
				payload = {"detail": "Le serveur ne répond pas ou sa réponse est invalide."}
			reply.deleteLater()
			if request_token and request_token != self._token:
				return
			if include_status:
				callback(200 <= status < 300, payload, status)
			else:
				callback(200 <= status < 300, payload)
		reply.finished.connect(finished)

	def login(self, username: str, password: str) -> None:
		def completed(success, payload):
			if success:
				self._token = payload["access_token"]
			self.login_finished.emit(success, payload)
		self._request("POST", "/auth/login", {"username": username, "password": password}, completed)

	def logout(self) -> None:
		if self._token:
			self._request("POST", "/auth/logout", None, lambda success, payload: None)
		self._token = ""

	def load_personnel(self, query: str = "", offset: int = 0, limit: int = 25) -> None:
		parameters = urlencode({"q": query, "offset": offset, "limit": limit})
		self._request("GET", f"/personnel?{parameters}", None, self.personnel_loaded.emit)

	def create_personnel(self, data: dict) -> None:
		self._request("POST", "/personnel", data, self.personnel_saved.emit)

	def update_personnel(self, personnel_id: int, data: dict) -> None:
		self._request("PUT", f"/personnel/{personnel_id}", data, self.personnel_saved.emit)

	def archive_personnel(self, personnel_id: int) -> None:
		self._request("DELETE", f"/personnel/{personnel_id}", None, self.personnel_archived.emit)

	def load_history(self, personnel_id: int) -> None:
		self._request("GET", f"/personnel/{personnel_id}/history", None, self.history_loaded.emit)

	def load_catalogue(self, name: str) -> None:
		self._request("GET", f"/{name}", None, lambda success, payload: self.catalogue_loaded.emit(name, success, payload))

	def save_catalogue(self, name: str, data: dict, record_id: int | None = None) -> None:
		path = f"/{name}/{record_id}" if record_id is not None else f"/{name}"
		method = "PUT" if record_id is not None else "POST"
		self._request(method, path, data, lambda success, payload: self.catalogue_saved.emit(name, success, payload))

	def request_with_status(self, method: str, path: str, data, callback) -> None:
		self._request(method, path, data, callback, include_status=True)

	def load_dashboard(self) -> None:
		self._request("GET", "/dashboard", None, self.dashboard_loaded.emit)

	def load_users(self, query: str = "", offset: int = 0) -> None:
		parameters = urlencode({"q": query, "offset": offset, "limit": 25})
		self._request("GET", f"/users?{parameters}", None, self.users_loaded.emit)

	def load_security_events(self, offset: int = 0) -> None:
		self._request("GET", f"/security-events?offset={offset}&limit=50", None, self.security_events_loaded.emit)

	def upload_attachment(self, record_id: int, filename: str, callback) -> None:
		file = QFile(filename)
		if not file.open(QIODevice.OpenModeFlag.ReadOnly):
			callback(False, {"detail": "Impossible d’ouvrir le fichier."}, 0)
			return
		if file.size() > 10 * 1024 * 1024:
			file.close()
			callback(False, {"detail": "La pièce dépasse 10 Mo."}, 0)
			return
		name = os.path.basename(filename).replace('"', "_").replace("\r", "_").replace("\n", "_")
		multipart = QHttpMultiPart(QHttpMultiPart.ContentType.FormDataType)
		part = QHttpPart()
		part.setHeader(QNetworkRequest.KnownHeaders.ContentDispositionHeader, f'form-data; name="fichier"; filename="{name}"')
		part.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/octet-stream")
		part.setBodyDevice(file)
		file.setParent(multipart)
		multipart.append(part)
		request = QNetworkRequest(QUrl(f"{self._base_url}/diplomes-obtenus/{record_id}/justificatif"))
		request.setTransferTimeout(30000)
		request_token = self._token
		if request_token:
			request.setRawHeader(b"Authorization", f"Bearer {request_token}".encode())
		reply = self._network.post(request, multipart)
		multipart.setParent(reply)
		def finished():
			status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) or 0
			try:
				payload = json.loads(bytes(reply.readAll()).decode("utf-8"))
			except (ValueError, UnicodeDecodeError):
				payload = {"detail": "Réponse invalide ou serveur indisponible."}
			reply.deleteLater()
			if request_token and request_token == self._token:
				callback(200 <= status < 300, payload, status)
		reply.finished.connect(finished)

	def download_attachment(self, record_id: int, destination: str, callback) -> None:
		output = QSaveFile(destination)
		if not output.open(QIODevice.OpenModeFlag.WriteOnly):
			callback(False, {"detail": "Impossible de créer le fichier de destination."}, 0)
			return
		request = QNetworkRequest(QUrl(f"{self._base_url}/diplomes-obtenus/{record_id}/justificatif/telechargement"))
		request.setTransferTimeout(30000)
		request_token = self._token
		if request_token:
			request.setRawHeader(b"Authorization", f"Bearer {request_token}".encode())
		reply = self._network.get(request)
		state = {"size": 0, "failed": False}
		def write_chunk():
			data = reply.readAll()
			state["size"] += data.size()
			if state["size"] > 10 * 1024 * 1024 or output.write(data) != data.size():
				state["failed"] = True
				reply.abort()
		def finished():
			write_chunk()
			status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) or 0
			success = status == 200 and not state["failed"] and reply.error() == QNetworkReply.NetworkError.NoError and request_token and request_token == self._token
			if success:
				success = output.commit()
			else:
				output.cancelWriting()
			reply.deleteLater()
			if request_token and request_token == self._token:
				callback(bool(success), {} if success else {"detail": "Téléchargement impossible ou fichier invalide."}, status)
		reply.readyRead.connect(write_chunk)
		reply.finished.connect(finished)
