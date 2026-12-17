# user_dialogs.py
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout

from career_dialogs import ApiDialog

ROLES = (("Administrateur", "administrateur"), ("Gestionnaire RH", "gestionnaire_rh"), ("Responsable des titres", "responsable_titres"), ("Consultation seule", "consultation"))


def password_field():
    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setMaxLength(128)
    return field


def role_field(value=None):
    field = QComboBox()
    for label, role in ROLES:
        field.addItem(label, role)
    if value:
        field.setCurrentIndex(field.findData(value))
    return field


class UserDialog(ApiDialog):
    updated = Signal()

    def __init__(self, client, user=None, parent=None):
        super().__init__(client, parent)
        self.user = user
        self.setWindowTitle("Modifier un utilisateur" if user else "Créer un utilisateur")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.username = QLineEdit(user["username"] if user else "")
        self.username.setEnabled(user is None)
        self.role = role_field(user["role"] if user else "consultation")
        self.active = QCheckBox("Compte actif")
        self.active.setChecked(user["active"] if user else True)
        self.active.setEnabled(user is not None)
        self.password = password_field()
        self.confirm = password_field()
        form.addRow("Identifiant", QLabel(user.get("identifiant", f"USER-{user['id']:03d}") if user else "Attribué automatiquement"))
        form.addRow("Nom de connexion", self.username)
        form.addRow("Rôle", self.role)
        if user:
            form.addRow("Statut", self.active)
        else:
            form.addRow("Mot de passe", self.password)
            form.addRow("Confirmer", self.confirm)
        layout.addLayout(form)
        self.save_button = QPushButton("Enregistrer")
        self.save_button.clicked.connect(self.save)
        layout.addWidget(self.save_button)
        layout.addWidget(self.status)

    def save(self):
        if self.user:
            method = "PUT"
            path = f"/users/{self.user['id']}"
            payload = {"role": self.role.currentData(), "active": self.active.isChecked()}
        else:
            if not self.username.text().strip() or len(self.password.text()) < 12 or self.password.text() != self.confirm.text():
                self.status.setText("Indiquez un identifiant et deux mots de passe identiques d’au moins 12 caractères.")
                return
            method = "POST"
            path = "/users"
            payload = {"username": self.username.text().strip(), "role": self.role.currentData(), "password": self.password.text()}
        self.save_button.setEnabled(False)
        self.request(method, path, payload, self.saved)

    def saved(self, success, payload, status):
        self.save_button.setEnabled(True)
        if not success:
            self.show_failure(payload)
            return
        self.password.clear()
        self.confirm.clear()
        self.updated.emit()
        self.accept()


class PasswordDialog(ApiDialog):
    updated = Signal()

    def __init__(self, client, user=None, parent=None):
        super().__init__(client, parent)
        self.user = user
        self.setWindowTitle("Réinitialiser le mot de passe" if user else "Changer mon mot de passe")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.current = password_field()
        self.password = password_field()
        self.confirm = password_field()
        if user:
            form.addRow("Utilisateur", QLabel(user["username"]))
        else:
            form.addRow("Mot de passe actuel", self.current)
        form.addRow("Nouveau mot de passe", self.password)
        form.addRow("Confirmer", self.confirm)
        layout.addLayout(form)
        self.save_button = QPushButton("Enregistrer")
        self.save_button.clicked.connect(self.save)
        layout.addWidget(self.save_button)
        layout.addWidget(self.status)

    def save(self):
        if len(self.password.text()) < 12 or self.password.text() != self.confirm.text():
            self.status.setText("Saisissez deux mots de passe identiques d’au moins 12 caractères.")
            return
        if self.user:
            path = f"/users/{self.user['id']}/reset-password"
            payload = {"password": self.password.text()}
        else:
            path = "/users/me/password"
            payload = {"current_password": self.current.text(), "new_password": self.password.text()}
        self.save_button.setEnabled(False)
        self.request("POST", path, payload, self.saved)

    def saved(self, success, payload, status):
        self.save_button.setEnabled(True)
        if not success:
            self.show_failure(payload)
            return
        self.current.clear()
        self.password.clear()
        self.confirm.clear()
        self.updated.emit()
        self.accept()


class PermissionsDialog(ApiDialog):
    def __init__(self, client, parent=None):
        super().__init__(client, parent)
        self.setWindowTitle("Droits par rôle")
        self.resize(820, 400)
        layout = QVBoxLayout(self)
        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        layout.addWidget(self.status)

    def start(self):
        self.request("GET", "/permissions", None, self.loaded)

    def loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        roles = payload["roles"]
        labels = dict((code, label) for label, code in ROLES)
        self.table.setColumnCount(len(roles) + 1)
        self.table.setHorizontalHeaderLabels(["Ressource"] + [labels.get(role, role) for role in roles])
        self.table.setRowCount(len(payload["resources"]))
        for row, resource in enumerate(payload["resources"]):
            self.table.setItem(row, 0, QTableWidgetItem(resource["resource"]))
            for col, role in enumerate(roles, 1):
                allowed = []
                if role in resource["consulter"]:
                    allowed.append("Consulter")
                if role in resource["modifier"]:
                    allowed.append("Modifier")
                self.table.setItem(row, col, QTableWidgetItem(" / ".join(allowed) or "Aucun"))
        self.table.resizeColumnsToContents()
        self.status.setText("Droits prédéfinis par le serveur.")
