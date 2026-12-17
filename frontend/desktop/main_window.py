"""Main SIGPCU desktop shell: shared navigation, toolbar and page stack."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
	QApplication,
	QFrame,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QMainWindow,
	QPushButton,
	QScrollArea,
	QSizePolicy,
	QStackedWidget,
	QToolButton,
	QVBoxLayout,
	QWidget,
)

from api_client import ApiClient
from icons import icon_for, icon_size
from login_page import LoginPage
from pages import DashboardPage, PAGE_SPECS, WorkspacePage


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
		button.setIcon(icon_for(page_id))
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
			button.setIcon(icon_for(key, active=active))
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
			page = WorkspacePage(spec)
			self.pages[page_id] = page
			self.page_indices[page_id] = self.page_stack.addWidget(page)

		self.api_client = ApiClient(self, auto_check=check_api)
		self.api_client.health_changed.connect(self._update_api_state)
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
		if username != "admin" or password != "admin":
			self.login_page.show_error("Identifiant ou mot de passe incorrect.")
			return
		self.sidebar.account_title.setText("admin")
		self.sidebar.account_role.setText("Administrateur")
		self.root_stack.setCurrentWidget(self.workspace)
		self.navigate("dashboard")

	def sign_out(self) -> None:
		self.login_page.username_input.setText("admin")
		self.login_page.password_input.setText("admin")
		self.login_page.error_label.hide()
		self.root_stack.setCurrentWidget(self.login_page)

	def navigate(self, page_id: str) -> None:
		if page_id not in self.page_indices:
			return
		self.current_page_id = page_id
		self.page_stack.setCurrentIndex(self.page_indices[page_id])
		spec = PAGE_SPECS[page_id]
		self.top_title.setText(spec.title)
		self.breadcrumb.setText(f"SIGPCU  /  {spec.group}  /  {spec.title}")
		self.sidebar.set_active_page(page_id)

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
