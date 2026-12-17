# career_dialogs.py
from urllib.parse import urlencode

from shiboken6 import isValid

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QHeaderView,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QSpinBox,
)


def error_text(payload):
    if not isinstance(payload, dict):
        return "Réponse invalide du serveur."
    detail = payload.get("detail", "Impossible de terminer l’opération.")
    if isinstance(detail, str):
        return detail
    if isinstance(detail, dict):
        missing = detail.get("diplomes_manquants", [])
        missing_titles = detail.get("titres_manquants", [])
        message = detail.get("message", "Conditions non satisfaites.")
        if missing:
            message += "\nDiplômes manquants : " + ", ".join(item["intitule"] for item in missing)
        if missing_titles:
            message += "\nTitres manquants : " + ", ".join(item["libelle"] for item in missing_titles)
        return message
    if isinstance(detail, list):
        return "\n".join(str(item.get("msg", "Valeur invalide")) for item in detail)
    return "Impossible de terminer l’opération."


def date_field():
    field = QDateEdit(QDate.currentDate())
    field.setCalendarPopup(True)
    field.setDisplayFormat("dd/MM/yyyy")
    return field


def iso_date(field):
    return field.date().toString("yyyy-MM-dd")


class ApiDialog(QDialog):
    def __init__(self, client, parent=None):
        super().__init__(parent)
        self.client = client
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.status = QLabel()
        self.status.setWordWrap(True)

    def request(self, method, path, data, callback):
        def finished(success, payload, status):
            if isValid(self) and self.isVisible():
                callback(success, payload, status)
        self.client.request_with_status(method, path, data, finished)

    def show_failure(self, payload):
        self.status.setText(error_text(payload))


class DegreeDialog(ApiDialog):
    def __init__(self, client, person, can_edit, parent=None, *, is_admin=False):
        super().__init__(client, parent)
        self.person = person
        self.can_edit = can_edit
        self.is_admin = is_admin
        self.new_attachment = None
        self.setWindowTitle(f"Diplômes — {person['nom']} {person['prenoms']}")
        self.resize(760, 500)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Diplôme", "Obtention", "Statut"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        form = QFormLayout()
        self.degree = QComboBox()
        self.obtained = date_field()
        for label, field in (("Diplôme", self.degree), ("Date d’obtention", self.obtained)):
            form.addRow(label, field)
            field.setEnabled(False)
        layout.addLayout(form)
        self.choose_piece_button = QPushButton("Choisir la pièce justificative")
        self.choose_piece_button.setEnabled(can_edit)
        self.choose_piece_button.clicked.connect(self.choose_new_piece)
        layout.addWidget(self.choose_piece_button)
        self.new_piece_label = QLabel("Aucune pièce sélectionnée (PDF, PNG ou JPEG).")
        layout.addWidget(self.new_piece_label)
        buttons = QHBoxLayout()
        self.add_button = QPushButton("Ajouter le diplôme")
        self.validated = QCheckBox("Diplôme validé par l’administrateur")
        self.validated.setEnabled(False)
        layout.addWidget(self.validated)
        self.verify_button = QPushButton("Enregistrer la validation")
        self.reject_button = QPushButton("Rejeter")
        for button in (self.add_button, self.verify_button, self.reject_button):
            button.setEnabled(False)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.attachment_label = QLabel("Sélectionnez un diplôme pour gérer sa pièce justificative.")
        self.attachment_label.setWordWrap(True)
        layout.addWidget(self.attachment_label)
        attachment_buttons = QHBoxLayout()
        self.upload_button = QPushButton("Déposer ou remplacer la pièce")
        self.download_button = QPushButton("Télécharger la pièce")
        self.upload_button.setEnabled(False)
        self.download_button.setEnabled(False)
        attachment_buttons.addWidget(self.upload_button)
        attachment_buttons.addWidget(self.download_button)
        layout.addLayout(attachment_buttons)
        layout.addWidget(self.status)
        self.upload_button.clicked.connect(self.upload_piece)
        self.download_button.clicked.connect(self.download_piece)
        self.attachment = None
        self.attachment_record_id = None
        self.add_button.clicked.connect(self.add_degree)
        self.verify_button.clicked.connect(lambda: self.verify("verifie"))
        self.reject_button.clicked.connect(lambda: self.verify("rejete"))
        self.table.itemSelectionChanged.connect(self.update_buttons)
        self.records = {}

    def start(self):
        self.request("GET", "/diplomes", None, self.catalogue_loaded)
        self.refresh()

    def catalogue_loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.degree.clear()
        for item in payload:
            self.degree.addItem(f"{item['code']} — {item['intitule']}", item["id"])
        for field in (self.degree, self.obtained):
            field.setEnabled(self.can_edit)
        self.add_button.setEnabled(self.can_edit and bool(payload))
        if not payload:
            self.status.setText("Ajoutez d’abord un diplôme au catalogue.")

    def refresh(self):
        self.request("GET", f"/personnel/{self.person['id']}/diplomes", None, self.loaded)

    def loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.records = {item["id"]: item for item in payload}
        self.table.setRowCount(len(payload))
        for row, item in enumerate(payload):
            for column, key in enumerate(("intitule", "date_obtention", "statut")):
                cell = QTableWidgetItem(str(item[key]))
                cell.setData(Qt.ItemDataRole.UserRole, item["id"])
                self.table.setItem(row, column, cell)
        self.update_buttons()

    def update_buttons(self):
        selected = self.table.selectedItems()
        record = self.records.get(selected[0].data(Qt.ItemDataRole.UserRole)) if selected else None
        allowed = bool(self.is_admin and record and record["statut"] == "declare")
        self.validated.setChecked(bool(record and record["statut"] == "verifie"))
        self.validated.setEnabled(allowed)
        self.verify_button.setEnabled(allowed)
        self.reject_button.setEnabled(allowed)
        self.load_attachment(record)

    def load_attachment(self, record):
        self.attachment = None
        self.attachment_record_id = record["id"] if record else None
        self.upload_button.setEnabled(False)
        self.download_button.setEnabled(False)
        if not record:
            self.attachment_label.setText("Sélectionnez un diplôme pour gérer sa pièce justificative.")
            return
        if not self.can_edit:
            self.attachment_label.setText("L’accès aux pièces justificatives est réservé aux gestionnaires autorisés.")
            return
        record_id = record["id"]
        self.attachment_label.setText("Chargement de la pièce justificative…")
        self.request("GET", f"/diplomes-obtenus/{record_id}/justificatif", None,
                     lambda success, payload, status: self.attachment_loaded(record_id, success, payload, status))

    def attachment_loaded(self, record_id, success, payload, status):
        if self.attachment_record_id != record_id:
            return
        if not success and status != 404:
            self.attachment_label.setText(error_text(payload))
            return
        self.attachment = payload if success else None
        self.attachment_label.setText(f"Pièce : {payload['nom_fichier']} ({payload['taille']} octets)" if success else "Aucune pièce justificative enregistrée.")
        self.upload_button.setEnabled(True)
        self.download_button.setEnabled(success)

    def upload_piece(self):
        record_id = self.attachment_record_id
        record = self.records.get(record_id)
        if not record:
            return
        filename, _ = QFileDialog.getOpenFileName(self, "Choisir une pièce justificative", "", "Documents (*.pdf *.png *.jpg *.jpeg)")
        if not filename:
            return
        if record["statut"] in ("verifie", "rejete"):
            message = "Le dépôt remettra ce diplôme en attente de vérification. Les titres déjà attribués restent enregistrés. Continuer ?"
        elif self.attachment:
            message = "Remplacer la pièce justificative actuelle ?"
        else:
            message = None
        if message and QMessageBox.question(self, "Pièce justificative", message) != QMessageBox.StandardButton.Yes:
            return
        self.upload_button.setEnabled(False)
        self.download_button.setEnabled(False)
        def finished(success, payload, status):
            if isValid(self) and self.isVisible():
                self.attachment_operation_finished(record_id, success, payload, status)
        self.client.upload_attachment(record_id, filename, finished)

    def attachment_operation_finished(self, record_id, success, payload, status):
        if not success:
            self.show_failure(payload)
        else:
            message = "Pièce enregistrée. Une nouvelle vérification est requise." if payload.get("reverification_requise") else "Pièce enregistrée."
            if payload.get("titres_concernes"):
                message += " Titres concernés : " + ", ".join(payload["titres_concernes"]) + "."
            self.status.setText(message)
        self.refresh()
        if self.attachment_record_id == record_id:
            self.load_attachment(self.records.get(record_id))

    def download_piece(self):
        record_id = self.attachment_record_id
        if not record_id or not self.attachment:
            return
        filename, _ = QFileDialog.getSaveFileName(self, "Enregistrer la pièce", self.attachment["nom_fichier"])
        if not filename:
            return
        self.download_button.setEnabled(False)
        def finished(success, payload, status):
            if isValid(self) and self.isVisible():
                if self.attachment_record_id == record_id:
                    self.download_button.setEnabled(True)
                self.status.setText("Pièce enregistrée." if success else error_text(payload))
        self.client.download_attachment(record_id, filename, finished)

    def add_degree(self):
        if self.degree.currentData() is None or not self.new_attachment:
            self.status.setText("Sélectionnez un diplôme et sa pièce justificative.")
            return
        self.add_button.setEnabled(False)
        payload = {"diplome_id": self.degree.currentData(), "date_obtention": iso_date(self.obtained)}
        self.request("POST", f"/personnel/{self.person['id']}/diplomes", payload, self.degree_created)

    def choose_new_piece(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Choisir la pièce justificative", "", "Documents (*.pdf *.png *.jpg *.jpeg)")
        if filename:
            from pathlib import Path
            self.new_attachment = filename
            self.new_piece_label.setText(f"Pièce sélectionnée : {Path(filename).name}")

    def degree_created(self, success, payload, status):
        if not success:
            self.saved(success, payload, status)
            return
        record_id = payload["id"]
        def finished(uploaded, result, upload_status):
            if not isValid(self) or not self.isVisible():
                return
            self.add_button.setEnabled(self.can_edit and self.degree.count() > 0)
            if uploaded:
                self.new_attachment = None
                self.new_piece_label.setText("Aucune pièce sélectionnée (PDF, PNG ou JPEG).")
                self.status.setText("Diplôme ajouté avec sa pièce. Il attend la validation de l’administrateur.")
            else:
                self.status.setText("Diplôme créé, mais la pièce n’a pas été déposée. Sélectionnez le diplôme puis utilisez « Déposer ou remplacer la pièce ». " + error_text(result))
            self.refresh()
        self.client.upload_attachment(record_id, self.new_attachment, finished)

    def verify(self, state):
        if state == "verifie" and not self.validated.isChecked():
            self.status.setText("Cochez la case de validation après avoir vérifié la pièce.")
            return
        selected = self.table.selectedItems()
        if not selected:
            return
        reason = ""
        if state == "rejete":
            from PySide6.QtWidgets import QInputDialog
            reason, accepted = QInputDialog.getText(self, "Rejet du diplôme", "Motif du rejet :")
            if not accepted:
                return
            if not reason.strip():
                self.status.setText("Le motif de rejet est obligatoire.")
                return
        record_id = selected[0].data(Qt.ItemDataRole.UserRole)
        self.verify_button.setEnabled(False)
        self.reject_button.setEnabled(False)
        self.request("POST", f"/diplomes-obtenus/{record_id}/verification", {"statut": state, "motif": reason}, self.saved)

    def saved(self, success, payload, status):
        self.add_button.setEnabled(self.can_edit and self.degree.count() > 0)
        if not success:
            self.show_failure(payload)
            self.update_buttons()
            return
        self.status.setText("Opération enregistrée.")
        self.refresh()


class RequirementsDialog(ApiDialog):
    def __init__(self, client, title, role, parent=None):
        super().__init__(client, parent)
        self.title = title
        self.role = role
        self.setWindowTitle(f"Exigences — {title['libelle']}")
        self.resize(500, 450)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Diplômes obligatoires"))
        self.list = QListWidget()
        self.list.setEnabled(False)
        layout.addWidget(self.list)
        form = QFormLayout()
        self.effective = date_field()
        form.addRow("Date d’effet", self.effective)
        layout.addLayout(form)
        self.no_requirements = QCheckBox("Confirmer qu’aucun diplôme n’est exigé")
        self.no_requirements.setEnabled(role == "administrateur")
        layout.addWidget(self.no_requirements)
        self.save_button = QPushButton("Enregistrer une nouvelle version")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save)
        layout.addWidget(self.save_button)
        layout.addWidget(self.status)

    def start(self):
        self.request("GET", "/diplomes", None, self.catalogue_loaded)

    def catalogue_loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        for degree in payload:
            item = QListWidgetItem(f"{degree['code']} — {degree['intitule']}")
            item.setData(Qt.ItemDataRole.UserRole, degree["id"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.list.addItem(item)
        self.request("GET", f"/titres/{self.title['id']}/exigences", None, self.requirements_loaded)

    def requirements_loaded(self, success, payload, status):
        if not success and status != 404:
            self.show_failure(payload)
            return
        ids = set(payload.get("diplome_ids", [])) if success else set()
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in ids else Qt.CheckState.Unchecked)
        displayed_ids = {self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())}
        if ids - displayed_ids:
            self.status.setText("Des diplômes exigés ne figurent plus dans le catalogue actif. Modification impossible.")
            return
        self.status.setText(f"Version actuelle : {payload['version']}" if success else "Aucune exigence définie.")
        self.list.setEnabled(True)
        self.save_button.setEnabled(True)

    def save(self):
        ids = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count()) if self.list.item(i).checkState() == Qt.CheckState.Checked]
        if not ids and not self.no_requirements.isChecked():
            self.status.setText("Sélectionnez un diplôme ou confirmez l’absence d’exigence.")
            return
        self.save_button.setEnabled(False)
        payload = {"diplome_ids": ids, "date_effet": iso_date(self.effective), "confirmer_sans_diplome": self.no_requirements.isChecked()}
        self.request("PUT", f"/titres/{self.title['id']}/exigences", payload, self.saved)

    def saved(self, success, payload, status):
        self.save_button.setEnabled(True)
        if not success:
            self.show_failure(payload)
            return
        self.status.setText(f"Version {payload['version']} enregistrée.")


class AttributionDialog(ApiDialog):
    def __init__(self, client, person, can_edit, parent=None):
        super().__init__(client, parent)
        self.person = person
        self.can_edit = can_edit
        self.setWindowTitle(f"Attribution — {person['nom']} {person['prenoms']}")
        self.resize(500, 300)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.title = QComboBox()
        self.effective = date_field()
        self.reference = QLineEdit()
        form.addRow("Titre", self.title)
        form.addRow("Date d’attribution", self.effective)
        form.addRow("Référence de décision", self.reference)
        layout.addLayout(form)
        self.check_button = QPushButton("Contrôler l’éligibilité")
        self.award_button = QPushButton("Attribuer le titre")
        self.check_button.setEnabled(False)
        self.award_button.setEnabled(False)
        layout.addWidget(self.check_button)
        layout.addWidget(self.award_button)
        layout.addWidget(self.status)
        self.check_button.clicked.connect(self.check)
        self.award_button.clicked.connect(self.award)
        self.title.currentIndexChanged.connect(self.invalidate)
        self.effective.dateChanged.connect(self.invalidate)

    def start(self):
        self.request("GET", "/titres", None, self.titles_loaded)

    def titles_loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        for title in payload:
            self.title.addItem(f"{title['code']} — {title['libelle']}", title["id"])
        self.check_button.setEnabled(bool(payload))
        if not payload:
            self.status.setText("Ajoutez d’abord un titre au catalogue.")

    def invalidate(self, *args):
        self.award_button.setEnabled(False)
        self.status.clear()

    def check(self):
        self.award_button.setEnabled(False)
        self.check_button.setEnabled(False)
        self._checked_selection = (self.title.currentData(), iso_date(self.effective))
        query = urlencode({"personnel_id": self.person["id"], "titre_id": self._checked_selection[0], "date_effet": self._checked_selection[1]})
        self.request("GET", f"/eligibilite?{query}", None, self.checked)

    def checked(self, success, payload, status):
        self.check_button.setEnabled(self.title.count() > 0)
        if self._checked_selection != (self.title.currentData(), iso_date(self.effective)):
            return
        if not success:
            self.show_failure(payload)
            return
        if payload["deja_attribue"]:
            self.status.setText("Ce titre est déjà attribué à cette personne.")
        elif payload["diplomes_manquants"]:
            self.status.setText("Diplômes manquants ou non vérifiés : " + ", ".join(item["intitule"] for item in payload["diplomes_manquants"]))
        else:
            self.status.setText(f"Éligible selon la version {payload['version_exigences']}.")
            self.award_button.setEnabled(self.can_edit and payload["eligible"])

    def award(self):
        if not self.reference.text().strip():
            self.status.setText("La référence de décision est obligatoire.")
            return
        self.award_button.setEnabled(False)
        payload = {"personnel_id": self.person["id"], "titre_id": self.title.currentData(), "date_attribution": iso_date(self.effective), "reference_decision": self.reference.text().strip()}
        self.request("POST", "/attributions", payload, self.awarded)

    def awarded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.status.setText(f"Titre attribué selon la version {payload['version_exigences']}.")


class StatisticsDialog(ApiDialog):
    def __init__(self, client, parent=None):
        super().__init__(client, parent)
        self.setWindowTitle("Fréquence observée")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.successes = QSpinBox()
        self.successes.setRange(0, 1000000000)
        self.observations = QSpinBox()
        self.observations.setRange(1, 1000000000)
        form.addRow("Nombre de cas observés", self.successes)
        form.addRow("Nombre total d’observations", self.observations)
        layout.addLayout(form)
        self.calculate = QPushButton("Calculer")
        self.calculate.clicked.connect(self.submit)
        layout.addWidget(self.calculate)
        self.status.setText("Cette fréquence décrit les observations saisies.")
        layout.addWidget(self.status)

    def submit(self):
        if self.successes.value() > self.observations.value():
            self.status.setText("Le nombre de cas ne peut pas dépasser le nombre total d’observations.")
            return
        self.calculate.setEnabled(False)
        self.request("POST", "/statistics/rate", {"successes": self.successes.value(), "observations": self.observations.value()}, self.calculated)

    def calculated(self, success, payload, status):
        self.calculate.setEnabled(True)
        if success:
            self.status.setText(f"Fréquence observée : {payload['rate'] * 100:.2f} %")
        else:
            self.show_failure(payload)


class AssignmentDialog(ApiDialog):
    def __init__(self, client, person, can_edit, parent=None):
        super().__init__(client, parent)
        self.person = person
        self.can_edit = can_edit
        self.setWindowTitle(f"Affectations — {person['nom']} {person['prenoms']}")
        self.resize(700, 400)
        layout = QVBoxLayout(self)
        explanation = QLabel("Choisissez un poste : les diplômes validés et les titres requis seront vérifiés automatiquement.")
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Poste", "Département", "Début", "Fin"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        form = QFormLayout()
        self.position = QComboBox()
        self.position.setEnabled(False)
        self.effective = date_field()
        self.effective.setEnabled(False)
        form.addRow("Poste", self.position)
        form.addRow("Date d’effet (aujourd’hui)", self.effective)
        layout.addLayout(form)
        actions = QHBoxLayout()
        self.assign_button = QPushButton("Affecter ou changer de poste")
        self.end_button = QPushButton("Retirer l’affectation")
        self.assign_button.setEnabled(False)
        self.end_button.setEnabled(False)
        actions.addWidget(self.assign_button)
        actions.addWidget(self.end_button)
        layout.addLayout(actions)
        layout.addWidget(self.status)
        self.assign_button.clicked.connect(self.assign)
        self.end_button.clicked.connect(self.end_assignment)
        self.active = False
        self.in_flight = False

    def start(self):
        self.request("GET", "/postes", None, self.positions_loaded)
        self.refresh()

    def positions_loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.position.clear()
        for poste in payload:
            self.position.addItem(f"{poste['code']} — {poste['intitule']} ({poste['departement']})", poste["id"])
        self.position.setEnabled(self.can_edit and bool(payload))
        self.update_actions()
        if not payload:
            self.status.setText("Ajoutez d’abord un poste au catalogue.")

    def refresh(self):
        self.request("GET", f"/personnel/{self.person['id']}/affectations", None, self.loaded)

    def loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.table.setRowCount(len(payload))
        self.active = any(item["date_fin"] is None for item in payload)
        for row, item in enumerate(payload):
            for column, value in enumerate((item["intitule"], item["departement"], item["date_debut"], item["date_fin"] or "En cours")):
                self.table.setItem(row, column, QTableWidgetItem(str(value)))
        self.update_actions()

    def update_actions(self):
        self.assign_button.setEnabled(self.can_edit and self.position.count() > 0 and not self.in_flight)
        self.end_button.setEnabled(self.can_edit and self.active and not self.in_flight)

    def assign(self):
        if self.position.currentData() is None:
            return
        self.in_flight = True
        self.update_actions()
        self.request("POST", f"/personnel/{self.person['id']}/affectations", {"poste_id": self.position.currentData(), "date_effet": iso_date(self.effective)}, self.saved)

    def end_assignment(self):
        if QMessageBox.question(self, "Retirer l’affectation", "Confirmer le retrait de l’affectation actuelle ?") != QMessageBox.StandardButton.Yes:
            return
        self.in_flight = True
        self.update_actions()
        self.request("POST", f"/personnel/{self.person['id']}/affectations/fin", {"date_effet": iso_date(self.effective)}, self.saved)

    def saved(self, success, payload, status):
        self.in_flight = False
        self.update_actions()
        if not success:
            self.show_failure(payload)
            return
        self.status.setText("Affectation enregistrée.")
        self.refresh()


class PositionRequirementsDialog(ApiDialog):
    def __init__(self, client, position, parent=None):
        super().__init__(client, parent)
        self.position = position
        self.initial_ids = set()
        self.initial_degree_ids = set()
        self.setWindowTitle(f"Conditions du poste — {position['intitule']}")
        self.resize(650, 620)
        layout = QVBoxLayout(self)
        description = QLabel("Tous les diplômes validés et titres cochés sont obligatoires pour les nouvelles affectations. Les affectations existantes sont conservées.")
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addWidget(QLabel("Titres requis"))
        self.list = QListWidget()
        self.list.setEnabled(False)
        layout.addWidget(self.list)
        layout.addWidget(QLabel("Diplômes requis"))
        self.degree_list = QListWidget()
        self.degree_list.setEnabled(False)
        layout.addWidget(self.degree_list)
        self.save_button = QPushButton("Enregistrer les conditions")
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save)
        layout.addWidget(self.save_button)
        layout.addWidget(self.status)

    def start(self):
        self.request("GET", "/titres", None, self.titles_loaded)

    def titles_loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        for title in payload:
            item = QListWidgetItem(f"{title['code']} — {title['libelle']}")
            item.setData(Qt.ItemDataRole.UserRole, title["id"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.list.addItem(item)
        self.request("GET", "/diplomes", None, self.degrees_loaded)

    def degrees_loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        for degree in payload:
            item = QListWidgetItem(f"{degree['code']} — {degree['intitule']}")
            item.setData(Qt.ItemDataRole.UserRole, degree["id"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.degree_list.addItem(item)
        self.request("GET", f"/postes/{self.position['id']}/exigences", None, self.requirements_loaded)

    def requirements_loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.initial_ids = {item["id"] for item in payload["titres"]}
        self.initial_degree_ids = {item["id"] for item in payload.get("diplomes", [])}
        displayed_ids = {self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())}
        if self.initial_ids - displayed_ids:
            self.status.setText("Des titres requis ne figurent plus dans le catalogue actif. Modification impossible.")
            return
        displayed_degrees = {self.degree_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.degree_list.count())}
        if self.initial_degree_ids - displayed_degrees:
            self.status.setText("Des diplômes requis ne figurent plus dans le catalogue actif. Modification impossible.")
            return
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in self.initial_ids else Qt.CheckState.Unchecked)
        for index in range(self.degree_list.count()):
            item = self.degree_list.item(index)
            item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in self.initial_degree_ids else Qt.CheckState.Unchecked)
        self.status.setText("Sélectionnez les diplômes et titres obligatoires.")
        self.list.setEnabled(True)
        self.degree_list.setEnabled(True)
        self.save_button.setEnabled(True)

    def save(self):
        ids = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count()) if self.list.item(i).checkState() == Qt.CheckState.Checked]
        degree_ids = [self.degree_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.degree_list.count()) if self.degree_list.item(i).checkState() == Qt.CheckState.Checked]
        if (self.initial_ids and not ids) or (self.initial_degree_ids and not degree_ids):
            if QMessageBox.question(self, "Modifier les conditions", "Certaines conditions ne seront plus exigées pour les nouvelles affectations. Confirmer ?") != QMessageBox.StandardButton.Yes:
                return
        self.save_button.setEnabled(False)
        self.request("PUT", f"/postes/{self.position['id']}/exigences", {"titre_ids": ids, "diplome_ids": degree_ids}, self.saved)

    def saved(self, success, payload, status):
        self.save_button.setEnabled(True)
        if not success:
            self.show_failure(payload)
            return
        self.initial_ids = {item["id"] for item in payload["titres"]}
        self.initial_degree_ids = {item["id"] for item in payload.get("diplomes", [])}
        self.status.setText("Contraintes du poste enregistrées.")
