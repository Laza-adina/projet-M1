"""Sign-in screen for the SIGPCU desktop client."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
	QFrame,
	QLabel,
	QLineEdit,
	QPushButton,
	QSizePolicy,
	QVBoxLayout,
	QWidget,
)


class LoginPage(QWidget):
	login_requested = Signal(str, str)

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("loginPage")
		outer = QVBoxLayout(self)
		outer.setContentsMargins(28, 28, 28, 28)
		outer.addStretch(1)

		card = QFrame()
		card.setObjectName("loginCard")
		card.setMaximumWidth(440)
		card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
		form = QVBoxLayout(card)
		form.setContentsMargins(34, 32, 34, 30)
		form.setSpacing(12)

		eyebrow = QLabel("ESPACE ADMINISTRATIF")
		eyebrow.setObjectName("eyebrow")
		form.addWidget(eyebrow)
		title = QLabel("Connexion")
		title.setObjectName("pageTitle")
		form.addWidget(title)
		description = QLabel("Connectez-vous pour accéder à l’espace de gestion.")
		description.setObjectName("pageDescription")
		description.setWordWrap(True)
		form.addWidget(description)
		form.addSpacing(8)

		form.addWidget(QLabel("Identifiant"))
		self.username_input = QLineEdit()
		self.username_input.setObjectName("loginUsername")
		self.username_input.setText("admin")
		self.username_input.setPlaceholderText("Votre identifiant")
		self.username_input.setClearButtonEnabled(True)
		form.addWidget(self.username_input)

		form.addWidget(QLabel("Mot de passe"))
		self.password_input = QLineEdit()
		self.password_input.setObjectName("loginPassword")
		self.password_input.setText("admin")
		self.password_input.setPlaceholderText("Votre mot de passe")
		self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
		form.addWidget(self.password_input)

		self.error_label = QLabel()
		self.error_label.setObjectName("loginError")
		self.error_label.setWordWrap(True)
		self.error_label.hide()
		form.addWidget(self.error_label)

		self.login_button = QPushButton("Se connecter")
		self.login_button.setObjectName("primaryButton")
		self.login_button.setMinimumHeight(42)
		self.login_button.clicked.connect(self._submit)
		form.addWidget(self.login_button)
		self.password_input.returnPressed.connect(self._submit)
		self.username_input.returnPressed.connect(self._submit)

		outer.addWidget(card, 0, Qt.AlignmentFlag.AlignHCenter)
		outer.addStretch(1)

	def _submit(self) -> None:
		self.error_label.hide()
		self.login_requested.emit(self.username_input.text().strip(), self.password_input.text())

	def show_error(self, message: str) -> None:
		self.error_label.setText(message)
		self.error_label.show()
		self.password_input.setFocus()
		self.password_input.selectAll()
