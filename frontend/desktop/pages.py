"""Reusable, data-free Qt page surfaces for the SIGPCU desktop client."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QComboBox,
	QFrame,
	QGridLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QSizePolicy,
	QStackedWidget,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)


@dataclass(frozen=True)
class PageSpec:
	page_id: str
	title: str
	description: str
	group: str
	columns: tuple[str, ...] = ()
	action: str = ""
	sections: tuple[str, ...] = ()


PAGE_SPECS: dict[str, PageSpec] = {
	"dashboard": PageSpec("dashboard", "Tableau de bord", "Vue d’ensemble des carrières et des opérations administratives.", "Espace de travail"),
	"personnel": PageSpec("personnel", "Personnel", "Dossiers, informations professionnelles et affectations du personnel.", "Espace de travail", ("Matricule", "Nom et prénom", "Sexe", "Date de naissance", "Poste actuel", "Titre principal", "Recrutement", "Statut", "Actions"), "Ajouter un membre", ("Dossiers du personnel", "Affectations", "Import CSV / Excel", "Export PDF / Excel")),
	"titres": PageSpec("titres", "Titres", "Catalogue, conditions de diplôme et personnes concernées par chaque titre.", "Espace de travail", ("Référence", "Intitulé", "Diplômes requis", "Statut", "Actions"), "Ajouter un titre", ("Exigences obligatoires", "Diplômes alternatifs", "Personnel titulaire", "Personnel éligible")),
	"postes": PageSpec("postes", "Postes", "Capacité, occupations et historique des affectations par département.", "Espace de travail", ("Référence", "Intitulé", "Département", "Capacité", "Occupants", "Vacants", "Statut", "Actions"), "Ajouter un poste", ("Postes vacants", "Postes occupés", "Historique des affectations", "Organigramme par département")),
	"diplomes": PageSpec("diplomes", "Diplômes", "Catalogue des diplômes et pièces justificatives déclarées par le personnel.", "Espace de travail", ("Personnel", "Diplôme", "Date d’obtention", "Établissement", "Vérification", "Actions"), "Ajouter un diplôme", ("Catalogue des diplômes", "Diplômes déclarés", "Vérification documentaire", "Pièces justificatives")),
	"attribution": PageSpec("attribution", "Attribution des titres", "Contrôle et suivi des attributions selon les résultats fournis par le service métier.", "Espace de travail", ("Personnel", "Titre", "Résultat du contrôle", "Date", "Statut", "Actions"), "Lancer un contrôle", ("Sélection du personnel", "Sélection du titre", "Conditions satisfaites", "Motifs de refus")),
	"carriere": PageSpec("carriere", "Carrière", "Historique chronologique des étapes et des changements professionnels.", "Espace de travail", ("Date", "Événement", "Ancienne valeur", "Nouvelle valeur", "Auteur"), "Exporter le rapport", ("Frise chronologique", "Rapport de carrière", "Filtrer par période", "Filtrer par événement")),
	"utilisateurs": PageSpec("utilisateurs", "Utilisateurs et rôles", "Comptes, profils et matrice des permissions par ressource.", "Administration", ("Utilisateur", "Profil", "Rôle", "État", "Actions"), "Créer un utilisateur", ("Gestion des comptes", "Activation et désactivation", "Matrice des permissions")),
	"audit": PageSpec("audit", "Journal d’audit", "Consultation en lecture seule des opérations enregistrées par le backend.", "Administration", ("Date et heure", "Utilisateur", "Action", "Ressource", "Anciennes valeurs", "Nouvelles valeurs"), "", ("Recherche", "Filtres", "Consultation détaillée")),
	"corbeille": PageSpec("corbeille", "Corbeille", "Éléments archivés ou supprimés logiquement, si le service les expose.", "Administration", ("Ressource", "Désignation", "Date", "Auteur", "Actions"), "Restaurer un élément", ("Éléments archivés", "Opérations de restauration")),
	"notifications": PageSpec("notifications", "Notifications", "Notifications lues ou non lues générées par les services de l’application.", "Administration", ("Date", "Catégorie", "Description", "État", "Ressource"), "Tout marquer comme lu", ("Non lues", "Lues", "Accès à la ressource")),
	"settings": PageSpec("settings", "Paramètres", "Profil, préférences d’affichage et informations de l’application.", "Compte", sections=("Profil utilisateur", "Modification du mot de passe", "Préférences d’affichage", "Informations de l’application")),
}

DASHBOARD_METRICS = (
	("Personnel total", "Effectif enregistré"),
	("Personnel actif", "Statut communiqué par le service"),
	("Postes occupés", "Occupations enregistrées"),
	("Postes vacants", "Places à pourvoir"),
	("Titres attribués", "Attributions enregistrées"),
	("Diplômes à vérifier", "Vérifications en attente"),
)

DASHBOARD_CHARTS = (
	"Répartition par poste",
	"Répartition par titre",
	"Niveaux de diplôme",
	"Évolution des recrutements",
	"Évolution des attributions",
	"Postes occupés et vacants",
)


class DashboardPage(QWidget):
	def __init__(self) -> None:
		super().__init__()
		self.setObjectName("dashboardPage")
		root = QVBoxLayout(self)
		root.setContentsMargins(0, 0, 0, 0)
		root.setSpacing(18)

		metrics_grid = QGridLayout()
		metrics_grid.setHorizontalSpacing(12)
		metrics_grid.setVerticalSpacing(12)
		self.metric_values: list[QLabel] = []
		for index, (title, caption) in enumerate(DASHBOARD_METRICS):
			card = QFrame()
			card.setObjectName("statCard")
			card_layout = QVBoxLayout(card)
			card_layout.setContentsMargins(17, 15, 17, 15)
			card_layout.setSpacing(8)
			label = QLabel(title)
			label.setObjectName("mutedText")
			value = QLabel("—")
			value.setObjectName("statValue")
			note = QLabel(caption)
			note.setObjectName("mutedText")
			note.setWordWrap(True)
			card_layout.addWidget(label)
			card_layout.addWidget(value)
			card_layout.addWidget(note)
			metrics_grid.addWidget(card, index // 3, index % 3)
			self.metric_values.append(value)
		root.addLayout(metrics_grid)

		charts_grid = QGridLayout()
		charts_grid.setHorizontalSpacing(12)
		charts_grid.setVerticalSpacing(12)
		for index, title in enumerate(DASHBOARD_CHARTS):
			panel = QFrame()
			panel.setObjectName("surface")
			panel.setMinimumHeight(155)
			panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
			panel_layout = QVBoxLayout(panel)
			panel_layout.setContentsMargins(16, 15, 16, 14)
			heading = QLabel(title)
			heading.setStyleSheet("font-weight: 600;")
			empty = QLabel("Aucune donnée fournie par l’API.")
			empty.setObjectName("mutedText")
			empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
			empty.setWordWrap(True)
			panel_layout.addWidget(heading)
			panel_layout.addStretch()
			panel_layout.addWidget(empty)
			panel_layout.addStretch()
			charts_grid.addWidget(panel, index // 2, index % 2)
		root.addLayout(charts_grid)

		activity = QFrame()
		activity.setObjectName("surface")
		activity_layout = QVBoxLayout(activity)
		activity_layout.setContentsMargins(17, 15, 17, 15)
		activity_heading = QLabel("Activités récentes")
		activity_heading.setStyleSheet("font-weight: 600;")
		activity_note = QLabel("Aucune activité n’est exposée par le backend actuel.")
		activity_note.setObjectName("mutedText")
		activity_layout.addWidget(activity_heading)
		activity_layout.addWidget(activity_note)
		root.addWidget(activity)
		root.addStretch(1)

	def set_backend_state(self, online: bool) -> None:
		message = "Les statistiques seront affichées lorsque l’API les fournira." if online else "API indisponible : les statistiques ne sont pas chargées."
		for value in self.metric_values:
			value.setToolTip(message)


class WorkspacePage(QWidget):
	def __init__(self, spec: PageSpec) -> None:
		super().__init__()
		self.spec = spec
		self.setObjectName(f"page_{spec.page_id}")
		root = QVBoxLayout(self)
		root.setContentsMargins(0, 0, 0, 0)
		root.setSpacing(16)

		heading = QHBoxLayout()
		title_stack = QVBoxLayout()
		title_stack.setSpacing(4)
		eyebrow = QLabel(spec.group.upper())
		eyebrow.setObjectName("eyebrow")
		title = QLabel(spec.title)
		title.setObjectName("pageTitle")
		description = QLabel(spec.description)
		description.setObjectName("pageDescription")
		description.setWordWrap(True)
		title_stack.addWidget(eyebrow)
		title_stack.addWidget(title)
		title_stack.addWidget(description)
		heading.addLayout(title_stack, 1)

		if spec.action:
			action = QPushButton(spec.action)
			action.setObjectName("primaryButton")
			action.setEnabled(False)
			action.setToolTip("Cette opération nécessite une API métier qui n’est pas encore présente.")
			heading.addWidget(action, 0, Qt.AlignmentFlag.AlignVCenter)
		root.addLayout(heading)

		if spec.page_id == "settings":
			self._add_settings_sections(root, spec)
			return

		surface = QFrame()
		surface.setObjectName("surface")
		surface_layout = QVBoxLayout(surface)
		surface_layout.setContentsMargins(13, 13, 13, 13)
		surface_layout.setSpacing(12)

		toolbar = QHBoxLayout()
		self.search_input = QLineEdit()
		self.search_input.setObjectName(f"search_{spec.page_id}")
		self.search_input.setPlaceholderText(f"Rechercher dans {spec.title.lower()}…")
		self.search_input.setClearButtonEnabled(True)
		toolbar.addWidget(self.search_input, 1)
		if spec.page_id in {"personnel", "titres", "postes", "diplomes", "attribution", "audit", "notifications"}:
			self.filter = QComboBox()
			self.filter.addItems(("Tous les statuts", "Actif", "En attente", "Archivé"))
			self.filter.setMinimumWidth(150)
			self.filter.setToolTip("Les filtres s’appliqueront aux résultats fournis par le backend.")
			toolbar.addWidget(self.filter)
		surface_layout.addLayout(toolbar)

		self.content_stack = QStackedWidget()
		self.records_table: QTableWidget | None = None
		if spec.columns:
			table = QTableWidget(0, len(spec.columns))
			table.setObjectName("recordsTable")
			table.setHorizontalHeaderLabels(list(spec.columns))
			table.setSortingEnabled(True)
			table.setAlternatingRowColors(True)
			table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
			table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
			table.verticalHeader().setVisible(False)
			table.horizontalHeader().setStretchLastSection(True)
			self.records_table = table
			self.content_stack.addWidget(table)

		self.empty_description = QLabel()
		self.empty_description.setObjectName("mutedText")
		self.empty_description.setWordWrap(True)
		self.empty_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
		empty_title = QLabel("Aucun enregistrement à afficher")
		empty_title.setObjectName("emptyTitle")
		empty_panel = QFrame()
		empty_panel.setObjectName("emptyState")
		empty_panel.setMinimumHeight(205)
		empty_layout = QVBoxLayout(empty_panel)
		empty_layout.setContentsMargins(24, 24, 24, 24)
		empty_layout.addStretch()
		empty_layout.addWidget(empty_title, 0, Qt.AlignmentFlag.AlignCenter)
		empty_layout.addWidget(self.empty_description, 0, Qt.AlignmentFlag.AlignCenter)
		empty_layout.addStretch()
		self.content_stack.addWidget(empty_panel)
		self.content_stack.setCurrentWidget(empty_panel)
		surface_layout.addWidget(self.content_stack)

		self.result_summary = QLabel("0 résultat")
		self.result_summary.setObjectName("mutedText")
		surface_layout.addWidget(self.result_summary)
		root.addWidget(surface)

		if spec.sections:
			section_heading = QLabel("Vues et opérations associées")
			section_heading.setObjectName("eyebrow")
			root.addWidget(section_heading)
			sections_grid = QGridLayout()
			sections_grid.setHorizontalSpacing(10)
			sections_grid.setVerticalSpacing(10)
			for index, section in enumerate(spec.sections):
				section_card = QFrame()
				section_card.setObjectName("surface")
				section_card.setMinimumHeight(76)
				section_layout = QVBoxLayout(section_card)
				section_layout.setContentsMargins(14, 12, 14, 12)
				section_title = QLabel(section)
				section_title.setStyleSheet("font-weight: 600;")
				section_state = QLabel("Disponible lorsque l’API métier sera raccordée.")
				section_state.setObjectName("mutedText")
				section_state.setWordWrap(True)
				section_layout.addWidget(section_title)
				section_layout.addWidget(section_state)
				sections_grid.addWidget(section_card, index // 2, index % 2)
			root.addLayout(sections_grid)
		root.addStretch(1)

	def set_backend_state(self, online: bool) -> None:
		if not hasattr(self, "empty_description"):
			return
		if online:
			self.empty_description.setText("L’API répond, mais ne fournit pas encore les données de ce module.")
		else:
			self.empty_description.setText("API indisponible. Aucune donnée fictive n’est chargée.")

	def set_search_query(self, query: str) -> None:
		if hasattr(self, "search_input") and self.search_input.text() != query:
			self.search_input.setText(query)

	def _add_settings_sections(self, root: QVBoxLayout, spec: PageSpec) -> None:
		grid = QGridLayout()
		grid.setHorizontalSpacing(12)
		grid.setVerticalSpacing(12)
		for index, section in enumerate(spec.sections):
			card = QFrame()
			card.setObjectName("surface")
			layout = QVBoxLayout(card)
			layout.setContentsMargins(17, 16, 17, 16)
			title = QLabel(section)
			title.setStyleSheet("font-weight: 600;")
			unavailable = QLabel("Ces informations ne sont pas exposées par l’API actuelle.")
			unavailable.setObjectName("mutedText")
			unavailable.setWordWrap(True)
			layout.addWidget(title)
			layout.addStretch()
			layout.addWidget(unavailable)
			grid.addWidget(card, index // 2, index % 2)
		root.addLayout(grid)
		root.addStretch(1)
