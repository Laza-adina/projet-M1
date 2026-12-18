# main_window.py

from __future__ import annotations

import os
import json
from pathlib import Path
from shiboken6 import isValid

from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
	QApplication,
	QDialog,
	QDialogButtonBox,
	QComboBox,
	QDateEdit,
	QFormLayout,
	QMessageBox,
	QTableWidgetItem,
	QTableWidget,
	QHeaderView,
	QPlainTextEdit,
	QFrame,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QMainWindow,
	QPushButton,
	QScrollArea,
	QSizePolicy,
	QSpinBox,
	QStackedWidget,
	QToolButton,
	QVBoxLayout,
	QWidget,
)

from api_client import ApiClient
from career_dialogs import AssignmentDialog, AttributionDialog, DegreeDialog, PositionRequirementsDialog, RequirementsDialog, StatisticsDialog
from career_report_dialog import CareerReportDialog
from perspectives_dialog import PerspectivesDialog
from icons import icon_for, icon_size
from login_page import LoginPage
from user_dialogs import PasswordDialog, PermissionsDialog, UserDialog
from pages import DashboardPage, InstructionPage, PAGE_SPECS, WorkspacePage


NAVIGATION_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
	("ESPACE DE TRAVAIL", ("personnel", "titres", "postes", "diplomes", "attribution", "carriere")),
	("ADMINISTRATION", ("utilisateurs", "audit", "corbeille", "notifications")),
)

class Sidebar(QFrame):
	def __init__(self, navigate, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("sidebar")
		self.is_collapsed = False
		self._navigate = navigate
		self._nav_buttons: dict[str, QToolButton] = {}
		self._section_labels: list[QLabel] = []

		layout = QVBoxLayout(self)
		layout.setContentsMargins(15, 17, 15, 14)
		layout.setSpacing(5)

		top_row = QHBoxLayout()
		brand_mark = QLabel("S")
		brand_mark.setObjectName("brandMark")
		brand_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
		brand_mark.setFixedSize(36, 36)
		brand_text_layout = QVBoxLayout()
		brand_text_layout.setSpacing(1)
		self.brand_name = QLabel("SIGPCU")
		self.brand_name.setObjectName("brandName")
		self.brand_subtitle = QLabel("GESTION DES CARRIÈRES")
		self.brand_subtitle.setObjectName("brandSubtitle")
		self.brand_subtitle.setStyleSheet("font-size: 7pt; letter-spacing: 0.6px;")
		brand_text_layout.addWidget(self.brand_name)
		brand_text_layout.addWidget(self.brand_subtitle)
		top_row.addWidget(brand_mark)
		top_row.addSpacing(9)
		top_row.addLayout(brand_text_layout, 1)
		self.collapse_button = QToolButton()
		self.collapse_button.setObjectName("collapseButton")
		self.collapse_button.setIcon(icon_for("collapse"))
		self.collapse_button.setIconSize(icon_size())
		self.collapse_button.setToolTip("Réduire la navigation")
		self.collapse_button.clicked.connect(self.toggle_collapsed)
		top_row.addWidget(self.collapse_button)
		layout.addLayout(top_row)
		layout.addSpacing(19)

		self.dashboard_caption = QLabel("VUE GÉNÉRALE")
		self._section_labels.append(self.dashboard_caption)
		self.dashboard_caption.setObjectName("sectionCaption")
		layout.addWidget(self.dashboard_caption)
		self._add_navigation_button(layout, "dashboard")

		for caption, page_ids in NAVIGATION_GROUPS:
			section = QLabel(caption)
			section.setObjectName("sectionCaption")
			section.setContentsMargins(0, 9, 0, 1)
			self._section_labels.append(section)
			layout.addWidget(section)
			for page_id in page_ids:
				self._add_navigation_button(layout, page_id)

		layout.addStretch(1)
		separator = QFrame()
		separator.setFrameShape(QFrame.Shape.HLine)
		separator.setStyleSheet("color: #E5E5E5;")
		layout.addWidget(separator)

		self.settings_button = self._add_navigation_button(layout, "settings")
		self.account_title = QLabel("Compte utilisateur")
		self.account_title.setStyleSheet("font-weight: 600; font-size: 9pt;")
		self.account_role = QLabel("Rôle non fourni par l’API")
		self.account_role.setObjectName("mutedText")
		self.account_role.setStyleSheet("font-size: 8pt;")
		self._account_widgets = [self.account_title, self.account_role]
		layout.addSpacing(8)
		layout.addWidget(self.account_title)
		layout.addWidget(self.account_role)
		self.logout_button = QPushButton("Déconnexion")
		self.logout_button.setObjectName("quietButton")
		self.logout_button.setIcon(icon_for("profile"))
		self.logout_button.setEnabled(True)
		self.logout_button.setToolTip("Terminer la session")
		layout.addWidget(self.logout_button)

		self.setFixedWidth(264)
		self.set_active_page("dashboard")

	def _add_navigation_button(self, layout: QVBoxLayout, page_id: str) -> QToolButton:
		spec = PAGE_SPECS[page_id]
		button = QToolButton(self)
		button.setObjectName(f"nav_{page_id}")
		button.setProperty("navButton", True)
		button.setProperty("pageId", page_id)
		button.setProperty("active", False)
		button.setText(spec.title)
		button.setIcon(icon_for(page_id, light=True))
		button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
		button.setIconSize(icon_size())
		button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
		button.setCursor(Qt.CursorShape.PointingHandCursor)
		button.setCheckable(True)
		button.clicked.connect(lambda _checked=False, target=page_id: self._navigate(target))
		self._nav_buttons[page_id] = button
		layout.addWidget(button)
		return button

	def set_active_page(self, page_id: str) -> None:
		for key, button in self._nav_buttons.items():
			active = key == page_id
			button.setChecked(active)
			button.setIcon(icon_for(key, active=active, light=True))
			button.setProperty("active", active)
			button.style().unpolish(button)
			button.style().polish(button)

	def toggle_collapsed(self) -> None:
		self.is_collapsed = not self.is_collapsed
		self.setFixedWidth(78 if self.is_collapsed else 264)
		self.collapse_button.setIcon(icon_for("expand" if self.is_collapsed else "collapse"))
		self.collapse_button.setToolTip("Développer la navigation" if self.is_collapsed else "Réduire la navigation")
		self.brand_name.setVisible(not self.is_collapsed)
		self.brand_subtitle.setVisible(not self.is_collapsed)
		for section in self._section_labels:
			section.setVisible(not self.is_collapsed)
		for page_id, button in self._nav_buttons.items():
			button.setText("" if self.is_collapsed else PAGE_SPECS[page_id].title)
			button.setToolTip(PAGE_SPECS[page_id].title if self.is_collapsed else "")
			button.setToolButtonStyle(
				Qt.ToolButtonStyle.ToolButtonIconOnly if self.is_collapsed else Qt.ToolButtonStyle.ToolButtonTextBesideIcon
			)
		for widget in self._account_widgets:
			widget.setVisible(not self.is_collapsed)
		self.logout_button.setVisible(not self.is_collapsed)


class MainWindow(QMainWindow):
	def __init__(self, *, check_api: bool = True) -> None:
		super().__init__()
		self.setWindowTitle("SIGPCU — Gestion des carrières universitaires")
		self.setMinimumSize(980, 660)
		self.resize(1440, 920)
		self.current_page_id = "dashboard"
		self.pages: dict[str, QWidget] = {}
		self.page_indices: dict[str, int] = {}

		self.root_stack = QStackedWidget()
		self.root_stack.setObjectName("applicationStack")
		self.setCentralWidget(self.root_stack)
		self.login_page = LoginPage()
		self.root_stack.addWidget(self.login_page)
		self.workspace = QWidget()
		self.workspace.setObjectName("workspace")
		self.root_stack.addWidget(self.workspace)
		shell = QHBoxLayout(self.workspace)
		shell.setContentsMargins(0, 0, 0, 0)
		shell.setSpacing(0)

		self.sidebar = Sidebar(self.navigate)
		self.sidebar.logout_button.clicked.connect(self.sign_out)
		self.collapse_button = self.sidebar.collapse_button
		shell.addWidget(self.sidebar)

		right = QWidget()
		right_layout = QVBoxLayout(right)
		right_layout.setContentsMargins(0, 0, 0, 0)
		right_layout.setSpacing(0)
		shell.addWidget(right, 1)

		topbar = QFrame()
		topbar.setObjectName("topbar")
		topbar_layout = QHBoxLayout(topbar)
		topbar_layout.setContentsMargins(24, 13, 26, 13)
		topbar_layout.setSpacing(16)
		title_layout = QVBoxLayout()
		title_layout.setSpacing(2)
		self.breadcrumb = QLabel("SIGPCU  /  Espace de travail")
		self.breadcrumb.setObjectName("breadcrumb")
		self.top_title = QLabel("Tableau de bord")
		self.top_title.setStyleSheet("font-size: 12pt; font-weight: 600;")
		title_layout.addWidget(self.breadcrumb)
		title_layout.addWidget(self.top_title)
		topbar_layout.addLayout(title_layout)
		topbar_layout.addStretch(1)

		self.global_search = QLineEdit()
		self.global_search.setObjectName("globalSearch")
		self.global_search.setPlaceholderText("Rechercher dans les modules…")
		self.global_search.setClearButtonEnabled(True)
		self.global_search.setMaximumWidth(330)
		self.global_search.setMinimumWidth(210)
		self.global_search.textChanged.connect(self._search_current_module)
		topbar_layout.addWidget(self.global_search)

		self.api_status = QLabel("API : vérification…")
		self.api_status.setObjectName("apiStatus")
		self.api_status.setProperty("online", "pending")
		topbar_layout.addWidget(self.api_status)
		if os.getenv("SIGPCU_DEMO_MODE") == "1":
			demo_label = QLabel("Données de démonstration")
			demo_label.setObjectName("demoLabel")
			topbar_layout.addWidget(demo_label)
		notifications_button = QPushButton("Notifications")
		notifications_button.setObjectName("quietButton")
		notifications_button.setIcon(icon_for("notifications"))
		notifications_button.clicked.connect(lambda: self.navigate("notifications"))
		topbar_layout.addWidget(notifications_button)
		profile_button = QPushButton("Profil")
		profile_button.setObjectName("quietButton")
		profile_button.setIcon(icon_for("profile"))
		profile_button.setToolTip("Ouvrir les paramètres du profil")
		profile_button.clicked.connect(lambda: self.navigate("settings"))
		topbar_layout.addWidget(profile_button)
		right_layout.addWidget(topbar)

		self.page_stack = QStackedWidget()
		self.page_stack.setObjectName("pageStack")
		scroll = QScrollArea()
		scroll.setWidgetResizable(True)
		scroll.setObjectName("pageScroll")
		canvas = QWidget()
		canvas.setObjectName("pageCanvas")
		canvas_layout = QVBoxLayout(canvas)
		canvas_layout.setContentsMargins(28, 24, 28, 28)
		canvas_layout.addWidget(self.page_stack)
		scroll.setWidget(canvas)
		right_layout.addWidget(scroll, 1)

		self.pages["dashboard"] = DashboardPage()
		self.page_indices["dashboard"] = self.page_stack.addWidget(self.pages["dashboard"])
		for page_id, spec in PAGE_SPECS.items():
			if page_id == "dashboard":
				continue
			if page_id == "attribution":
				page = InstructionPage(spec.title, "Pour contrôler ou attribuer un titre, ouvrez la liste du personnel, sélectionnez une personne puis cliquez sur « Éligibilité et attribution ».", self.navigate)
			elif page_id == "carriere":
				page = InstructionPage(spec.title, "Pour consulter l’historique ou le rapport de carrière, ouvrez la liste du personnel, sélectionnez une personne puis choisissez l’action correspondante.", self.navigate)
			else:
				page = WorkspacePage(spec)
			self.pages[page_id] = page
			self.page_indices[page_id] = self.page_stack.addWidget(page)

		self.api_client = ApiClient(self, auto_check=check_api)
		self.statistics_button = QPushButton("Calcul manuel d’une fréquence")
		self.statistics_button.setObjectName("secondaryButton")
		self.statistics_button.setMaximumWidth(260)
		self.statistics_button.setToolTip("Calcul manuel sur des nombres saisis ; ce résultat ne prévoit pas une carrière.")
		self.statistics_button.clicked.connect(self._open_statistics)
		self.pages["dashboard"].layout().insertWidget(self.pages["dashboard"].layout().count() - 1, self.statistics_button, 0, Qt.AlignmentFlag.AlignRight)
		self.api_client.health_changed.connect(self._update_api_state)
		self.api_client.dashboard_loaded.connect(self._show_dashboard)
		self.api_client.users_loaded.connect(self._show_users)
		self.api_client.security_events_loaded.connect(self._show_security_events)
		self._user_records = {}
		self._user_offset = 0
		self._security_offset = 0
		self._current_username = ""
		users_page = self.pages["utilisateurs"]
		users_page.action_button.clicked.connect(self._create_user)
		self.edit_user_button = QPushButton("Modifier le compte")
		self.reset_user_button = QPushButton("Réinitialiser le mot de passe")
		self.previous_users_button = QPushButton("Précédent")
		self.next_users_button = QPushButton("Suivant")
		user_controls = QHBoxLayout()
		for button in (self.edit_user_button, self.reset_user_button, self.previous_users_button, self.next_users_button):
			button.setEnabled(False)
			user_controls.addWidget(button)
		users_page.layout().insertLayout(2, user_controls)
		self.edit_user_button.clicked.connect(self._edit_user)
		self.reset_user_button.clicked.connect(self._reset_user_password)
		self.previous_users_button.clicked.connect(lambda: self._change_users_page(-25))
		self.next_users_button.clicked.connect(lambda: self._change_users_page(25))
		users_page.records_table.itemSelectionChanged.connect(self._update_user_buttons)
		self._user_search_timer = QTimer(self)
		self._user_search_timer.setSingleShot(True)
		self._user_search_timer.setInterval(300)
		self._user_search_timer.timeout.connect(self._search_users)
		users_page.search_input.textChanged.connect(lambda _: self._user_search_timer.start())
		self.pages["audit"].search_input.setEnabled(False)
		if hasattr(self.pages["audit"], "filter"):
			self.pages["audit"].filter.setEnabled(False)
		self.previous_audit_button = QPushButton("Précédent")
		self.next_audit_button = QPushButton("Suivant")
		audit_controls = QHBoxLayout()
		audit_controls.addWidget(self.previous_audit_button)
		audit_controls.addWidget(self.next_audit_button)
		self.pages["audit"].layout().insertLayout(2, audit_controls)
		self.previous_audit_button.setEnabled(False)
		self.next_audit_button.setEnabled(False)
		self.previous_audit_button.clicked.connect(lambda: self._change_audit_page(-50))
		self.next_audit_button.clicked.connect(lambda: self._change_audit_page(50))
		self.permissions_button = QPushButton("Consulter les droits par rôle")
		self.permissions_button.clicked.connect(self._show_permissions)
		users_page.layout().insertWidget(3, self.permissions_button)
		self.change_password_button = QPushButton("Changer mon mot de passe")
		self.change_password_button.clicked.connect(self._change_my_password)
		self.pages["settings"].layout().insertWidget(1, self.change_password_button)
		self.api_client.login_finished.connect(self._login_finished)
		self.api_client.personnel_loaded.connect(self._show_personnel)
		self.api_client.personnel_saved.connect(self._personnel_saved)
		self.api_client.personnel_archived.connect(self._personnel_archived)
		self.api_client.history_loaded.connect(self._show_history)
		self._trash_records = {}
		trash_page = self.pages["corbeille"]
		trash_page.action_button.clicked.connect(self._restore_archived)
		trash_page.records_table.itemSelectionChanged.connect(self._update_trash_button)
		self.api_client.catalogue_loaded.connect(self._show_catalogue)
		self.api_client.catalogue_saved.connect(self._catalogue_saved)
		self._catalogue_records = {}
		self._catalogue_edit_buttons = {}
		for catalogue_name in ("titres", "postes", "diplomes"):
			catalogue_page = self.pages[catalogue_name]
			catalogue_page.action_button.clicked.connect(lambda checked=False, name=catalogue_name: self._catalogue_form(name))
			button = QPushButton("Modifier l’élément sélectionné")
			button.setEnabled(False)
			button.clicked.connect(lambda checked=False, name=catalogue_name: self._edit_catalogue(name))
			catalogue_page.layout().insertWidget(2, button)
			self._catalogue_edit_buttons[catalogue_name] = button
			catalogue_page.records_table.itemSelectionChanged.connect(lambda name=catalogue_name: self._update_catalogue_button(name))
			catalogue_page.search_input.textChanged.connect(lambda query, name=catalogue_name: self._filter_catalogue(name, query))
			catalogue_page.filter.setEnabled(False)
			catalogue_page.filter.setToolTip("Le filtre par statut n’est pas encore disponible.")
		self._personnel_records = {}
		self._personnel_offset = 0
		self._personnel_total = 0
		self._personnel_role = ""
		self._search_timer = QTimer(self)
		self._search_timer.setSingleShot(True)
		self._search_timer.setInterval(300)
		self._search_timer.timeout.connect(self._search_personnel)
		personnel_page = self.pages["personnel"]
		personnel_page.filter.setEnabled(False)
		personnel_page.filter.setToolTip("Le filtre par statut n’est pas encore disponible.")
		personnel_page.search_input.textChanged.connect(lambda _: self._search_timer.start())
		personnel_page.records_table.itemSelectionChanged.connect(self._update_personnel_buttons)
		controls = QHBoxLayout()
		self.info_personnel_button = QPushButton("Informations")
		self.edit_personnel_button = QPushButton("Modifier")
		self.archive_personnel_button = QPushButton("Archiver")
		self.history_personnel_button = QPushButton("Historique")
		self.report_personnel_button = QPushButton("Rapport de carrière")
		self.perspectives_personnel_button = QPushButton("Perspectives")
		self.assignment_personnel_button = QPushButton("Affectations aux postes")
		self.degrees_personnel_button = QPushButton("Diplômes obtenus")
		self.attribution_personnel_button = QPushButton("Éligibilité et attribution")
		self.previous_personnel_button = QPushButton("Précédent")
		self.next_personnel_button = QPushButton("Suivant")
		for button in (self.info_personnel_button, self.edit_personnel_button, self.archive_personnel_button, self.history_personnel_button, self.previous_personnel_button, self.next_personnel_button):
			controls.addWidget(button)
			button.setEnabled(False)
		personnel_page.layout().insertLayout(2, controls)
		career_controls = QHBoxLayout()
		for button in (self.assignment_personnel_button, self.degrees_personnel_button, self.attribution_personnel_button, self.report_personnel_button, self.perspectives_personnel_button):
			button.setEnabled(False)
			career_controls.addWidget(button)
		personnel_page.layout().insertLayout(3, career_controls)
		self.assignment_personnel_button.clicked.connect(self._open_assignment)
		self.report_personnel_button.clicked.connect(self._open_career_report)
		self.perspectives_personnel_button.clicked.connect(self._open_perspectives)
		self.degrees_personnel_button.clicked.connect(self._open_degrees)
		self.attribution_personnel_button.clicked.connect(self._open_attribution)
		self.requirements_button = QPushButton("Exigences du titre sélectionné")
		self.requirements_button.setEnabled(False)
		self.requirements_button.clicked.connect(self._open_requirements)
		self.pages["titres"].layout().insertWidget(3, self.requirements_button)
		self.position_requirements_button = QPushButton("Conditions du poste sélectionné")
		self.position_requirements_button.setEnabled(False)
		self.position_requirements_button.clicked.connect(self._open_position_requirements)
		self.pages["postes"].layout().insertWidget(3, self.position_requirements_button)
		self.edit_personnel_button.clicked.connect(self._edit_personnel)
		self.info_personnel_button.clicked.connect(self._show_personnel_details)
		self.archive_personnel_button.clicked.connect(self._archive_personnel)
		self.history_personnel_button.clicked.connect(self._load_history)
		self.previous_personnel_button.clicked.connect(lambda: self._change_personnel_page(-25))
		self.next_personnel_button.clicked.connect(lambda: self._change_personnel_page(25))
		self.pages["personnel"].action_button.clicked.connect(self._create_personnel)
		self.login_page.login_requested.connect(self.authenticate)

		search_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
		search_shortcut.activated.connect(self._focus_search)
		self.navigate("dashboard")
		self.root_stack.setCurrentWidget(self.login_page)
		if not check_api:
			self._update_api_state(False, "Vérification désactivée pour ce test")

		stylesheet = Path(__file__).with_name("theme.qss")
		if stylesheet.exists():
			QApplication.instance().setStyleSheet(stylesheet.read_text(encoding="utf-8"))

	def authenticate(self, username: str, password: str) -> None:
		self.login_page.login_button.setEnabled(False)
		self.api_client.login(username, password)

	def _login_finished(self, success: bool, payload: object) -> None:
		self.login_page.login_button.setEnabled(True)
		if not success:
			detail = payload.get("detail", "Connexion impossible.")
			self.login_page.show_error(detail if isinstance(detail, str) else "Vérifiez les informations saisies.")
			return
		self._current_username = payload["username"]
		self.sidebar.account_title.setText(payload["username"])
		self.sidebar.account_role.setText(payload["role"])
		self._personnel_role = payload["role"]
		is_admin = payload["role"] == "administrateur"
		self.sidebar._nav_buttons["utilisateurs"].setVisible(is_admin)
		self.sidebar._nav_buttons["audit"].setVisible(is_admin)
		self.pages["utilisateurs"].action_button.setEnabled(is_admin)
		self.pages["personnel"].action_button.setEnabled(payload["role"] in ("administrateur", "gestionnaire_rh"))
		for name in ("titres", "postes", "diplomes"):
			allowed = payload["role"] in ("administrateur", "gestionnaire_rh") or (name == "titres" and payload["role"] == "responsable_titres")
			self.pages[name].action_button.setEnabled(allowed)
		self.root_stack.setCurrentWidget(self.workspace)
		self.navigate("dashboard")

	def sign_out(self) -> None:
		for dialog in self.findChildren(QDialog):
			dialog.close()
		self.api_client.logout()
		self._personnel_role = ""
		self._current_username = ""
		self._user_records.clear()
		self.pages["utilisateurs"].records_table.setRowCount(0)
		self.pages["audit"].records_table.setRowCount(0)
		for value in self.pages["dashboard"].metric_values:
			value.setText("—")
		self._personnel_records.clear()
		self.pages["personnel"].records_table.setRowCount(0)
		for name in ("titres", "postes", "diplomes"):
			self.pages[name].records_table.setRowCount(0)
		self._catalogue_records.clear()
		self._trash_records.clear()
		self.pages["corbeille"].records_table.setRowCount(0)
		self.login_page.password_input.clear()
		self.login_page.error_label.hide()
		self.root_stack.setCurrentWidget(self.login_page)

	def _show_personnel(self, success: bool, payload: object) -> None:
		page = self.pages["personnel"]
		if not success:
			self._personnel_records.clear()
			page.records_table.setRowCount(0)
			page.content_stack.setCurrentIndex(1)
			page.result_summary.setText("Données indisponibles")
			page.empty_description.setText("Impossible de charger le personnel. Vérifiez la connexion au serveur.")
			return
		items = payload["items"]
		self._personnel_records = {item["id"]: item for item in items}
		self._personnel_total = payload["total"]
		self._personnel_offset = payload["offset"]
		self.previous_personnel_button.setEnabled(self._personnel_offset > 0)
		self.next_personnel_button.setEnabled(self._personnel_offset + len(items) < self._personnel_total)
		table = page.records_table
		table.setSortingEnabled(False)
		table.setRowCount(len(items))
		for row, item in enumerate(items):
			values = (item["matricule"], f"{item['nom']} {item['prenoms']}", item["sexe"], item["date_naissance"], item.get("poste_actuel") or "Aucun", ", ".join(item.get("titres_detenus", [])) or "Aucun", item["date_recrutement"], item["statut"])
			for column, value in enumerate(values):
				cell = QTableWidgetItem(value)
				cell.setData(Qt.ItemDataRole.UserRole, item["id"])
				table.setItem(row, column, cell)
		table.setSortingEnabled(True)
		page.content_stack.setCurrentWidget(table if items else page.content_stack.widget(1))
		page.empty_description.setText("Aucun dossier enregistré.")
		page.result_summary.setText(f"{len(items)} affiché(s) sur {payload['total']}")
		self._update_personnel_buttons()

	def _create_personnel(self) -> None:
		self._personnel_form()

	def _personnel_form(self, record=None) -> None:
		dialog = QDialog(self)
		dialog.setWindowTitle("Modifier le personnel" if record else "Ajouter un membre du personnel")
		layout = QFormLayout(dialog)
		fields = {}
		for key, label in (("matricule", "Matricule"), ("nom", "Nom"), ("prenoms", "Prénoms"), ("sexe", "Sexe"), ("date_naissance", "Date de naissance"), ("lieu_naissance", "Lieu de naissance"), ("contact", "Contact"), ("adresse", "Adresse"), ("date_recrutement", "Date de recrutement"), ("statut", "Statut")):
			value = str(record.get(key, "")) if record else ""
			if key in ("date_naissance", "date_recrutement"):
				field = QDateEdit()
				field.setCalendarPopup(True)
				field.setDisplayFormat("dd/MM/yyyy")
				field.setMinimumDate(QDate(1800, 1, 1))
				field.setSpecialValueText("Sélectionner une date")
				parsed = QDate.fromString(value, "yyyy-MM-dd")
				field.setDate(parsed if parsed.isValid() else field.minimumDate())
			elif key in ("sexe", "statut"):
				field = QComboBox()
				field.addItem("Sélectionner", "")
				options = (("Féminin", "F"), ("Masculin", "M")) if key == "sexe" else (("Actif", "Actif"), ("Inactif", "Inactif"), ("En congé", "En congé"))
				for option_label, option_value in options:
					field.addItem(option_label, option_value)
				index = field.findData(value)
				if value and index < 0:
					field.addItem(value, value)
					index = field.count() - 1
				field.setCurrentIndex(max(index, 0))
			else:
				field = QLineEdit(value)
				if key == "matricule":
					field.setReadOnly(True)
					field.setPlaceholderText("Généré automatiquement à l’enregistrement")
			field.setObjectName(f"personnel_{key}")
			fields[key] = field
			layout.addRow(label, field)
		buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
		def validate_form():
			if any(fields[key].date() == fields[key].minimumDate() for key in ("date_naissance", "date_recrutement")):
				QMessageBox.warning(dialog, "Dates obligatoires", "Sélectionnez les dates de naissance et de recrutement.")
				return
			if fields["date_recrutement"].date() <= fields["date_naissance"].date():
				QMessageBox.warning(dialog, "Dates incohérentes", "La date de recrutement doit être postérieure à la date de naissance.")
				return
			if not fields["sexe"].currentData() or not fields["statut"].currentData():
				QMessageBox.warning(dialog, "Champs obligatoires", "Sélectionnez le sexe et le statut.")
				return
			dialog.accept()
		buttons.accepted.connect(validate_form)
		buttons.rejected.connect(dialog.reject)
		layout.addRow(buttons)
		if dialog.exec() == QDialog.DialogCode.Accepted:
			data = {key: (field.date().toString("yyyy-MM-dd") if isinstance(field, QDateEdit) else field.currentData() if isinstance(field, QComboBox) else field.text().strip()) for key, field in fields.items()}
			if not data["matricule"]:
				data.pop("matricule")
			if record:
				self.api_client.update_personnel(record["id"], data)
			else:
				self.api_client.create_personnel(data)

	def _personnel_saved(self, success: bool, payload: object) -> None:
		if success:
			self._refresh_personnel()
		else:
			detail = payload.get("detail", "Impossible d’enregistrer le dossier.")
			QMessageBox.warning(self, "Enregistrement", detail if isinstance(detail, str) else "Vérifiez les champs et les dates.")

	def _personnel_archived(self, success: bool, payload: object) -> None:
		if success and self._personnel_offset and len(self._personnel_records) == 1:
			self._personnel_offset = max(0, self._personnel_offset - 25)
		self._personnel_saved(success, payload)

	def _show_permissions(self) -> None:
		dialog = PermissionsDialog(self.api_client, self)
		dialog.open()
		dialog.start()

	def _load_trash(self) -> None:
		self.api_client.request_with_status("GET", "/corbeille", None, self._show_trash)

	def _show_trash(self, success, payload, status) -> None:
		page = self.pages["corbeille"]
		table = page.records_table
		table.setSortingEnabled(False)
		table.setRowCount(0)
		self._trash_records.clear()
		if not success:
			page.content_stack.setCurrentIndex(1)
			page.empty_description.setText("Impossible de charger la corbeille. Vérifiez la connexion au serveur.")
			page.result_summary.setText("Données indisponibles")
			self._update_trash_button()
			return
		labels = {"personnel": "Personnel", "titre": "Titre", "poste": "Poste", "diplome": "Diplôme"}
		items = payload.get("items", [])
		table.setRowCount(len(items))
		for row, item in enumerate(items):
			key = (item["type"], item["id"])
			self._trash_records[key] = item
			values = (labels.get(item["type"], item["type"]), item["designation"], (item.get("date") or "—").replace("T", " ")[:19], item.get("auteur") or "—")
			for column, value in enumerate(values):
				cell = QTableWidgetItem(value)
				cell.setData(Qt.ItemDataRole.UserRole, key)
				table.setItem(row, column, cell)
		table.setSortingEnabled(True)
		page.content_stack.setCurrentWidget(table if items else page.content_stack.widget(1))
		page.empty_description.setText("Aucun élément archivé.")
		page.result_summary.setText(f"{len(items)} élément(s) archivé(s)")
		self._update_trash_button()

	def _selected_trash(self):
		selected = self.pages["corbeille"].records_table.selectedItems()
		return tuple(selected[0].data(Qt.ItemDataRole.UserRole)) if selected else None

	def _update_trash_button(self) -> None:
		key = self._selected_trash()
		allowed = bool(key and (self._personnel_role == "administrateur" or (key[0] == "personnel" and self._personnel_role == "gestionnaire_rh")))
		self.pages["corbeille"].action_button.setEnabled(allowed)

	def _restore_archived(self) -> None:
		key = self._selected_trash()
		if not key:
			return
		item = self._trash_records.get(key)
		if not item or QMessageBox.question(self, "Restaurer", f"Restaurer {item['designation']} ?") != QMessageBox.StandardButton.Yes:
			return
		self.pages["corbeille"].action_button.setEnabled(False)
		self.api_client.request_with_status("POST", f"/corbeille/{key[0]}/{key[1]}/restaurer", None, self._trash_restored)

	def _trash_restored(self, success, payload, status) -> None:
		if not success:
			detail = payload.get("detail", "Impossible de restaurer cet élément.") if isinstance(payload, dict) else "Impossible de restaurer cet élément."
			QMessageBox.warning(self, "Restauration", detail if isinstance(detail, str) else "Impossible de restaurer cet élément.")
		self._load_trash()

	def _refresh_users(self) -> None:
		self.api_client.load_users(self.pages["utilisateurs"].search_input.text().strip(), self._user_offset)

	def _search_users(self) -> None:
		self._user_offset = 0
		if self._personnel_role == "administrateur" and self.api_client._token:
			self._refresh_users()

	def _change_users_page(self, delta: int) -> None:
		self._user_offset = max(0, self._user_offset + delta)
		self._refresh_users()

	def _show_users(self, success: bool, payload: object) -> None:
		page = self.pages["utilisateurs"]
		if not success:
			self._user_records.clear()
			page.records_table.setRowCount(0)
			page.content_stack.setCurrentIndex(1)
			page.result_summary.setText("Données indisponibles")
			page.empty_description.setText("Impossible de charger les comptes.")
			return
		items = payload["items"]
		self._user_records = {item["id"]: item for item in items}
		self._user_offset = payload["offset"]
		table = page.records_table
		table.setSortingEnabled(False)
		table.setRowCount(len(items))
		for row, item in enumerate(items):
			for col, value in enumerate((item.get("identifiant", f"USER-{item['id']:03d}"), item["username"], item["role"], "Actif" if item["active"] else "Désactivé")):
				cell = QTableWidgetItem(value)
				cell.setData(Qt.ItemDataRole.UserRole, item["id"])
				table.setItem(row, col, cell)
		table.setSortingEnabled(True)
		page.content_stack.setCurrentWidget(table if items else page.content_stack.widget(1))
		page.empty_description.setText("Aucun compte ne correspond à la recherche.")
		page.result_summary.setText(f"{len(items)} affiché(s) sur {payload['total']}")
		self.previous_users_button.setEnabled(self._user_offset > 0)
		self.next_users_button.setEnabled(self._user_offset + len(items) < payload["total"])
		self._update_user_buttons()

	def _selected_user(self):
		items = self.pages["utilisateurs"].records_table.selectedItems()
		return self._user_records.get(items[0].data(Qt.ItemDataRole.UserRole)) if items else None

	def _update_user_buttons(self) -> None:
		user = self._selected_user()
		allowed = bool(user and self._personnel_role == "administrateur" and user["username"] != self._current_username)
		self.edit_user_button.setEnabled(allowed)
		self.reset_user_button.setEnabled(allowed)

	def _create_user(self) -> None:
		dialog = UserDialog(self.api_client, parent=self)
		dialog.updated.connect(self._refresh_users)
		dialog.open()

	def _edit_user(self) -> None:
		user = self._selected_user()
		if user:
			dialog = UserDialog(self.api_client, user, self)
			dialog.updated.connect(self._refresh_users)
			dialog.open()

	def _reset_user_password(self) -> None:
		user = self._selected_user()
		if user:
			dialog = PasswordDialog(self.api_client, user, self)
			dialog.open()

	def _change_my_password(self) -> None:
		dialog = PasswordDialog(self.api_client, parent=self)
		dialog.updated.connect(self.sign_out)
		dialog.open()

	def _change_audit_page(self, delta: int) -> None:
		self._security_offset = max(0, self._security_offset + delta)
		self.api_client.load_security_events(self._security_offset)

	def _show_security_events(self, success: bool, payload: object) -> None:
		page = self.pages["audit"]
		if not success:
			page.records_table.setRowCount(0)
			page.content_stack.setCurrentIndex(1)
			page.result_summary.setText("Données indisponibles")
			page.empty_description.setText("Impossible de charger le journal de sécurité.")
			return
		items = payload["items"]
		self._security_offset = payload["offset"]
		table = page.records_table
		table.setSortingEnabled(False)
		table.setRowCount(len(items))
		for row, item in enumerate(items):
			values = (item["occurred_at"], item["username"] or "—", item["action"], str(item["actor_id"] or "—"), item["details"] or "—")
			for col, value in enumerate(values):
				table.setItem(row, col, QTableWidgetItem(value))
		table.setSortingEnabled(True)
		page.content_stack.setCurrentWidget(table if items else page.content_stack.widget(1))
		page.empty_description.setText("Aucun événement enregistré.")
		page.result_summary.setText(f"{len(items)} affiché(s) sur {payload['total']}")
		self.previous_audit_button.setEnabled(self._security_offset > 0)
		self.next_audit_button.setEnabled(self._security_offset + len(items) < payload["total"])

	def _show_dashboard(self, success: bool, payload: object) -> None:
		keys = ("personnel_total", "personnel_affecte", "postes_occupes", "places_vacantes", "titres_attribues", "diplomes_a_verifier")
		page = self.pages["dashboard"]
		for label, key in zip(page.metric_values, keys):
			label.setText(str(payload[key]) if success and key in payload else "—")
			label.setToolTip("" if success else "Impossible de charger cet indicateur.")
		if success:
			page.set_charts(payload.get("graphiques", {}))
			page.set_activities(payload.get("activites_recentes", []))
		else:
			page.set_charts({}, "Impossible de charger les données.")
			page.set_activities([], "Impossible de charger les activités.")

	def _open_statistics(self) -> None:
		dialog = StatisticsDialog(self.api_client, self)
		dialog.open()

	def _open_perspectives(self) -> None:
		record = self._selected_personnel()
		if record:
			dialog = PerspectivesDialog(self.api_client, record, self)
			dialog.open()
			dialog.start()

	def _open_career_report(self) -> None:
		record = self._selected_personnel()
		if record:
			dialog = CareerReportDialog(self.api_client, record, self)
			dialog.open()
			dialog.start()

	def _open_assignment(self) -> None:
		record = self._selected_personnel()
		if record:
			dialog = AssignmentDialog(self.api_client, record, self._personnel_role in ("administrateur", "gestionnaire_rh"), self)
			dialog.finished.connect(lambda _result: self._refresh_personnel() if self.api_client._token else None)
			dialog.open()
			dialog.start()

	def _open_degrees(self) -> None:
		record = self._selected_personnel()
		if record:
			dialog = DegreeDialog(self.api_client, record, self._personnel_role in ("administrateur", "gestionnaire_rh"), self, is_admin=self._personnel_role == "administrateur")
			dialog.open()
			dialog.start()

	def _open_attribution(self) -> None:
		record = self._selected_personnel()
		if record:
			dialog = AttributionDialog(self.api_client, record, self._personnel_role in ("administrateur", "gestionnaire_rh", "responsable_titres"), self)
			dialog.open()
			dialog.start()

	def _open_position_requirements(self) -> None:
		selected = self.pages["postes"].records_table.selectedItems()
		if selected:
			record = self._catalogue_records.get("postes", {}).get(selected[0].data(Qt.ItemDataRole.UserRole))
			if record and self._personnel_role == "administrateur":
				dialog = PositionRequirementsDialog(self.api_client, record, self)
				dialog.open()
				dialog.start()

	def _open_requirements(self) -> None:
		selected = self.pages["titres"].records_table.selectedItems()
		if selected:
			record = self._catalogue_records.get("titres", {}).get(selected[0].data(Qt.ItemDataRole.UserRole))
			if record:
				dialog = RequirementsDialog(self.api_client, record, self._personnel_role, self)
				dialog.open()
				dialog.start()

	def _selected_personnel(self):
		table = self.pages["personnel"].records_table
		selected = table.selectedItems()
		return self._personnel_records.get(selected[0].data(Qt.ItemDataRole.UserRole)) if selected else None

	def _show_personnel_details(self) -> None:
		record = self._selected_personnel()
		if not record:
			return
		dialog = QDialog(self)
		dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
		dialog.setWindowTitle("Fiche du personnel")
		dialog.resize(650, 600)
		layout = QFormLayout(dialog)
		fields = (("matricule", "Matricule"), ("nom", "Nom"), ("prenoms", "Prénoms"), ("sexe", "Sexe"), ("date_naissance", "Date de naissance"), ("lieu_naissance", "Lieu de naissance"), ("contact", "Contact"), ("adresse", "Adresse"), ("date_recrutement", "Date de recrutement"), ("statut", "Statut"), ("poste_actuel", "Poste actuel"))
		for key, label in fields:
			value = record.get(key) or "—"
			if key.startswith("date_") and value != "—":
				parsed = QDate.fromString(str(value), "yyyy-MM-dd")
				value = parsed.toString("dd/MM/yyyy") if parsed.isValid() else value
			text = QLabel(str(value))
			text.setWordWrap(True)
			text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
			layout.addRow(label, text)
		titles = ", ".join(record.get("titres_detenus", [])) or "—"
		layout.addRow("Titres", QLabel(titles))
		degree_status = QLabel("Chargement des diplômes…")
		degree_status.setObjectName("personnelDegreesStatus")
		degree_status.setWordWrap(True)
		layout.addRow("Diplômes", degree_status)
		degree_table = QTableWidget(0, 3)
		degree_table.setObjectName("personnelDegreesTable")
		degree_table.setHorizontalHeaderLabels(["Diplôme", "Obtention", "Statut"])
		degree_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
		degree_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
		degree_table.setAlternatingRowColors(True)
		degree_table.verticalHeader().setVisible(False)
		degree_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
		degree_table.setMinimumHeight(130)
		degree_table.hide()
		layout.addRow(degree_table)
		buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
		buttons.rejected.connect(dialog.close)
		layout.addRow(buttons)
		dialog.open()
		def degrees_loaded(success, payload, status):
			if not isValid(dialog) or not dialog.isVisible():
				return
			if not success or not isinstance(payload, list):
				degree_status.setText("Impossible de charger les diplômes. Vérifiez la connexion au serveur.")
				return
			if not payload:
				degree_status.setText("Aucun diplôme enregistré.")
				return
			labels = {"declare": "En attente", "verifie": "Validé", "rejete": "Rejeté"}
			degree_table.setRowCount(len(payload))
			for row, degree in enumerate(payload):
				date_value = QDate.fromString(degree.get("date_obtention") or "", "yyyy-MM-dd")
				values = (degree.get("intitule") or "—", date_value.toString("dd/MM/yyyy") if date_value.isValid() else "—", labels.get(degree.get("statut"), degree.get("statut") or "—"))
				for column, value in enumerate(values):
					degree_table.setItem(row, column, QTableWidgetItem(str(value)))
			degree_status.setText(f"{len(payload)} diplôme(s) enregistré(s)")
			degree_table.show()
		self.api_client.request_with_status("GET", f"/personnel/{record['id']}/diplomes", None, degrees_loaded)

	def _update_personnel_buttons(self) -> None:
		selected = self._selected_personnel() is not None
		can_edit = self._personnel_role in ("administrateur", "gestionnaire_rh")
		self.info_personnel_button.setEnabled(selected)
		self.edit_personnel_button.setEnabled(selected and can_edit)
		self.archive_personnel_button.setEnabled(selected and can_edit)
		self.history_personnel_button.setEnabled(selected)
		self.report_personnel_button.setEnabled(selected)
		self.perspectives_personnel_button.setEnabled(selected)
		self.assignment_personnel_button.setEnabled(selected)
		self.degrees_personnel_button.setEnabled(selected)
		self.attribution_personnel_button.setEnabled(selected)

	def _edit_personnel(self) -> None:
		record = self._selected_personnel()
		if record:
			self._personnel_form(record)

	def _archive_personnel(self) -> None:
		record = self._selected_personnel()
		if record and QMessageBox.question(self, "Archiver", f"Archiver le dossier de {record['nom']} {record['prenoms']} ?") == QMessageBox.StandardButton.Yes:
			self.api_client.archive_personnel(record["id"])

	def _load_history(self) -> None:
		record = self._selected_personnel()
		if record:
			self.api_client.load_history(record["id"])

	def _show_history(self, success: bool, payload: object) -> None:
		if not success:
			QMessageBox.warning(self, "Historique", "Impossible de charger l’historique.")
			return
		dialog = QDialog(self)
		dialog.setWindowTitle("Historique de carrière")
		dialog.resize(1000, 500)
		layout = QVBoxLayout(dialog)
		layout.addWidget(QLabel("Événements enregistrés pour ce dossier" if payload else "Aucun événement enregistré."))
		table = QTableWidget(len(payload), 5)
		table.setHorizontalHeaderLabels(["Date", "Événement", "Auteur", "Avant", "Après"])
		table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
		table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
		table.setAlternatingRowColors(True)
		table.verticalHeader().setVisible(False)
		table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
		table.horizontalHeader().setStretchLastSection(True)
		def format_value(value):
			if not value:
				return "—"
			try:
				value = json.loads(value) if isinstance(value, str) else value
			except (ValueError, TypeError):
				return str(value)
			if isinstance(value, dict):
				return " · ".join(f"{key.replace('_', ' ').capitalize()} : {item}" for key, item in value.items() if item is not None and not key.endswith("_id")) or "—"
			return str(value)
		for row, event in enumerate(payload):
			values = (str(event.get("effective_date") or event.get("recorded_at", ""))[:10], event["event_type"].replace("_", " ").capitalize(), str(event.get("actor_id") or "—"), format_value(event.get("previous_value")), format_value(event.get("new_value")))
			for column, value in enumerate(values):
				table.setItem(row, column, QTableWidgetItem(value))
		layout.addWidget(table)
		dialog.exec()

	def _refresh_personnel(self) -> None:
		self.api_client.load_personnel(self.pages["personnel"].search_input.text().strip(), self._personnel_offset)

	def _search_personnel(self) -> None:
		self._personnel_offset = 0
		if self.api_client._token:
			self._refresh_personnel()

	def _change_personnel_page(self, delta: int) -> None:
		self._personnel_offset = max(0, self._personnel_offset + delta)
		self._refresh_personnel()

	def _show_catalogue(self, name: str, success: bool, payload: object) -> None:
		page = self.pages[name]
		if not success:
			self._catalogue_records.pop(name, None)
			page.records_table.setRowCount(0)
			page.content_stack.setCurrentIndex(1)
			page.result_summary.setText("Données indisponibles")
			page.empty_description.setText("Impossible de charger le catalogue. Vérifiez la connexion au serveur.")
			return
		self._catalogue_records[name] = {item["id"]: item for item in payload}
		table = page.records_table
		table.setSortingEnabled(False)
		table.setRowCount(len(payload))
		keys = {"titres": ("code", "libelle", "description", "rang"), "postes": ("code", "intitule", "departement", "niveau", "capacite"), "diplomes": ("code", "intitule", "niveau", "domaine")}[name]
		for row, item in enumerate(payload):
			for column, key in enumerate(keys):
				cell = QTableWidgetItem(str(item[key]))
				cell.setData(Qt.ItemDataRole.UserRole, item["id"])
				table.setItem(row, column, cell)
		table.setSortingEnabled(True)
		page.content_stack.setCurrentWidget(table if payload else page.content_stack.widget(1))
		page.empty_description.setText("Aucun élément enregistré.")
		page.result_summary.setText(f"{len(payload)} résultat(s)")
		self._update_catalogue_button(name)
		self._filter_catalogue(name, page.search_input.text())

	def _filter_catalogue(self, name: str, query: str) -> None:
		table = self.pages[name].records_table
		query = query.casefold().strip()
		for row in range(table.rowCount()):
			matches = any(query in table.item(row, column).text().casefold() for column in range(table.columnCount()) if table.item(row, column))
			table.setRowHidden(row, not matches)

	def _update_catalogue_button(self, name: str) -> None:
		selected = bool(self.pages[name].records_table.selectedItems())
		allowed = self._personnel_role in ("administrateur", "gestionnaire_rh") or (name == "titres" and self._personnel_role == "responsable_titres")
		self._catalogue_edit_buttons[name].setEnabled(selected and allowed)
		if name == "titres" and hasattr(self, "requirements_button"):
			self.requirements_button.setEnabled(selected and allowed)
		if name == "postes" and hasattr(self, "position_requirements_button"):
			self.position_requirements_button.setEnabled(selected and self._personnel_role == "administrateur")

	def _edit_catalogue(self, name: str) -> None:
		selected = self.pages[name].records_table.selectedItems()
		if selected:
			record = self._catalogue_records.get(name, {}).get(selected[0].data(Qt.ItemDataRole.UserRole))
			if record:
				self._catalogue_form(name, record)

	def _catalogue_form(self, name: str, record=None) -> None:
		definitions = {
			"titres": (("code", "Code"), ("libelle", "Libellé"), ("description", "Description"), ("rang", "Rang")),
			"postes": (("code", "Code"), ("intitule", "Fonction"), ("description", "Description"), ("departement", "Département"), ("niveau", "Niveau"), ("capacite", "Nombre de places")),
			"diplomes": (("code", "Code"), ("intitule", "Intitulé"), ("niveau", "Niveau"), ("domaine", "Domaine")),
		}
		dialog = QDialog(self)
		dialog.setWindowTitle(("Modifier — " if record else "Ajouter — ") + PAGE_SPECS[name].title)
		layout = QFormLayout(dialog)
		fields = {}
		for key, label in definitions[name]:
			value = record.get(key, "") if record else ""
			if key in ("rang", "capacite"):
				field = QSpinBox()
				field.setRange(1 if key == "capacite" else 0, 1000000)
				field.setValue(int(value) if str(value).isdigit() else (1 if key == "capacite" else 0))
				if key == "capacite":
					field.setToolTip("Nombre maximal de personnes pouvant occuper simultanément cette fonction dans ce département.")
			elif name == "diplomes" and key == "niveau":
				field = QComboBox()
				field.setEditable(True)
				field.addItems(("", "Baccalauréat", "Licence", "Master", "Doctorat"))
				field.setCurrentText(str(value))
				field.setToolTip("Choisissez un niveau ou saisissez un autre niveau.")
			else:
				field = QLineEdit(str(value))
				if key == "code" and name in ("diplomes", "postes"):
					field.setReadOnly(True)
					field.setPlaceholderText("Généré automatiquement à l’enregistrement")
			field.setObjectName(f"catalogue_{key}")
			fields[key] = field
			layout.addRow(label, field)
		buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
		buttons.accepted.connect(dialog.accept)
		buttons.rejected.connect(dialog.reject)
		layout.addRow(buttons)
		if dialog.exec() == QDialog.DialogCode.Accepted:
			data = {key: (field.value() if isinstance(field, QSpinBox) else field.currentText().strip() if isinstance(field, QComboBox) else field.text().strip()) for key, field in fields.items()}
			if name in ("diplomes", "postes") and not data["code"]:
				data.pop("code")
			self.api_client.save_catalogue(name, data, record["id"] if record else None)

	def _catalogue_saved(self, name: str, success: bool, payload: object) -> None:
		if success:
			self.api_client.load_catalogue(name)
		else:
			detail = payload.get("detail", "Impossible d’enregistrer l’élément.")
			QMessageBox.warning(self, "Enregistrement", detail if isinstance(detail, str) else "Vérifiez les champs saisis.")

	def navigate(self, page_id: str) -> None:
		if page_id not in self.page_indices:
			return
		if page_id in ("utilisateurs", "audit") and self._personnel_role != "administrateur":
			return
		self.current_page_id = page_id
		self.page_stack.setCurrentIndex(self.page_indices[page_id])
		spec = PAGE_SPECS[page_id]
		self.top_title.setText(spec.title)
		self.breadcrumb.setText(f"SIGPCU  /  {spec.group}  /  {spec.title}")
		self.sidebar.set_active_page(page_id)
		if page_id == "dashboard" and self.api_client._token:
			self.api_client.load_dashboard()
		elif page_id == "personnel" and self.api_client._token:
			self._refresh_personnel()
		elif page_id == "utilisateurs" and self.api_client._token:
			self._refresh_users()
		elif page_id == "audit" and self.api_client._token:
			self.api_client.load_security_events(self._security_offset)
		elif page_id == "corbeille" and self.api_client._token:
			self._load_trash()
		elif page_id in ("titres", "postes", "diplomes") and self.api_client._token:
			self.api_client.load_catalogue(page_id)

	def _search_current_module(self, query: str) -> None:
		if query and self.current_page_id != "personnel":
			self.navigate("personnel")
		page = self.pages.get(self.current_page_id)
		if isinstance(page, WorkspacePage):
			page.set_search_query(query)

	def _focus_search(self) -> None:
		self.global_search.setFocus()
		self.global_search.selectAll()

	def _update_api_state(self, online: bool, detail: str) -> None:
		self.api_status.setText("API disponible" if online else "API indisponible")
		self.api_status.setToolTip(detail)
		self.api_status.setProperty("online", "true" if online else "false")
		self.api_status.style().unpolish(self.api_status)
		self.api_status.style().polish(self.api_status)
		for page in self.pages.values():
			if hasattr(page, "set_backend_state"):
				page.set_backend_state(online)
