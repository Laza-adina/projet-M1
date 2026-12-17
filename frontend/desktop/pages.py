# pages.py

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
	QProgressBar,
	QHeaderView,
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
	"personnel": PageSpec("personnel", "Personnel", "Dossiers, informations professionnelles et affectations du personnel.", "Espace de travail", ("Matricule", "Nom et prénom", "Sexe", "Date de naissance", "Poste actuel", "Titres détenus", "Recrutement", "Statut"), "Ajouter un membre", ("Dossiers du personnel", "Affectations", "Import CSV / Excel", "Export PDF / Excel")),
	"titres": PageSpec("titres", "Titres", "Catalogue, conditions de diplôme et personnes concernées par chaque titre.", "Espace de travail", ("Référence", "Intitulé", "Description", "Rang"), "Ajouter un titre", ("Exigences obligatoires", "Diplômes alternatifs", "Personnel titulaire", "Personnel éligible")),
	"postes": PageSpec("postes", "Postes", "Fonctions occupées et affectations par département.", "Espace de travail", ("Référence", "Fonction", "Département", "Niveau", "Nombre de places"), "Ajouter un poste", ("Postes vacants", "Postes occupés", "Historique des affectations", "Organigramme par département")),
	"diplomes": PageSpec("diplomes", "Diplômes", "Catalogue des diplômes et pièces justificatives déclarées par le personnel.", "Espace de travail", ("Référence", "Diplôme", "Niveau", "Domaine"), "Ajouter un diplôme", ("Catalogue des diplômes", "Diplômes déclarés", "Vérification documentaire", "Pièces justificatives")),
	"attribution": PageSpec("attribution", "Attribution des titres", "Contrôle et suivi des attributions selon les résultats fournis par le service métier.", "Espace de travail", ("Personnel", "Titre", "Résultat du contrôle", "Date", "Statut", "Actions"), "Lancer un contrôle", ("Sélection du personnel", "Sélection du titre", "Conditions satisfaites", "Motifs de refus")),
	"carriere": PageSpec("carriere", "Carrière", "Historique chronologique des étapes et des changements professionnels.", "Espace de travail", ("Date", "Événement", "Ancienne valeur", "Nouvelle valeur", "Auteur"), "Exporter le rapport", ("Frise chronologique", "Rapport de carrière", "Filtrer par période", "Filtrer par événement")),
	"utilisateurs": PageSpec("utilisateurs", "Utilisateurs et rôles", "Comptes, profils et matrice des permissions par ressource.", "Administration", ("Identifiant", "Utilisateur", "Rôle", "État"), "Créer un utilisateur", ("Gestion des comptes", "Activation et désactivation", "Matrice des permissions")),
	"audit": PageSpec("audit", "Journal d’audit", "Connexions et opérations d’administration des comptes.", "Administration", ("Date et heure", "Utilisateur concerné", "Action", "Auteur", "Détails"), "", ("Événements de sécurité",)),
	"corbeille": PageSpec("corbeille", "Corbeille", "Éléments archivés ou supprimés logiquement, si le service les expose.", "Administration", ("Ressource", "Désignation", "Date", "Auteur", "Actions"), "Restaurer un élément", ("Éléments archivés", "Opérations de restauration")),
	"notifications": PageSpec("notifications", "Notifications", "Notifications lues ou non lues générées par les services de l’application.", "Administration", ("Date", "Catégorie", "Description", "État", "Ressource"), "Tout marquer comme lu", ("Non lues", "Lues", "Accès à la ressource")),
	"settings": PageSpec("settings", "Paramètres", "Profil, préférences d’affichage et informations de l’application.", "Compte", sections=("Profil utilisateur", "Modification du mot de passe", "Préférences d’affichage", "Informations de l’application")),
}

DASHBOARD_METRICS = (
	("Personnel total", "Effectif enregistré"),
	("Personnel affecté", "Personnes avec un poste"),
	("Postes occupés", "Occupations enregistrées"),
	("Places vacantes", "Capacité restante des postes"),
	("Titres attribués", "Attributions enregistrées"),
	("Diplômes à vérifier", "Vérifications en attente"),
)

DASHBOARD_CHARTS = (
	"Répartition par poste",
	"Répartition par titre",
	"Diplômes vérifiés par niveau",
	"Évolution des recrutements",
	"Évolution des attributions",
	"Places occupées et vacantes",
)


class DashboardPage(QWidget):
	def __init__(self) -> None:
		super().__init__()
		self.setObjectName("dashboardPage")
		root = QVBoxLayout(self)
		root.setContentsMargins(0, 0, 0, 0)
		root.setSpacing(18)
		guide = QLabel("Pour consulter une carrière, ouvrez Personnel puis sélectionnez une personne. Les indicateurs ci-dessous proviennent des dossiers enregistrés.")
		guide.setObjectName("pageDescription")
		guide.setWordWrap(True)
		root.addWidget(guide)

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
		self.chart_layouts = {}
		keys = ("postes", "titres", "diplomes", "recrutements", "attributions", "occupation")
		for index, (key, title) in enumerate(zip(keys, DASHBOARD_CHARTS)):
			panel = QFrame()
			panel.setObjectName("surface")
			panel.setMinimumHeight(155)
			panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
			panel_layout = QVBoxLayout(panel)
			panel_layout.setContentsMargins(16, 15, 16, 14)
			heading = QLabel(title)
			heading.setStyleSheet("font-weight: 600;")
			panel_layout.addWidget(heading)
			content = QVBoxLayout()
			panel_layout.addLayout(content)
			self.chart_layouts[key] = content
			charts_grid.addWidget(panel, index // 2, index % 2)
		root.addLayout(charts_grid)

		activity = QFrame()
		activity.setObjectName("surface")
		activity_layout = QVBoxLayout(activity)
		activity_layout.setContentsMargins(17, 15, 17, 15)
		activity_heading = QLabel("Activités récentes")
		activity_heading.setStyleSheet("font-weight: 600;")
		self.activity_text = QLabel("Chargement…")
		self.activity_text.setObjectName("mutedText")
		self.activity_text.setTextFormat(Qt.TextFormat.PlainText)
		self.activity_text.setWordWrap(True)
		activity_layout.addWidget(activity_heading)
		activity_layout.addWidget(self.activity_text)
		root.addWidget(activity)
		root.addStretch(1)
		self.set_charts({}, "Chargement…")

	def set_charts(self, charts, empty_message="Aucune donnée enregistrée.") -> None:
		for key, layout in self.chart_layouts.items():
			while layout.count():
				item = layout.takeAt(0)
				if item.widget():
					item.widget().deleteLater()
			rows = charts.get(key, [])
			if not rows:
				label = QLabel(empty_message)
				label.setObjectName("mutedText")
				label.setWordWrap(True)
				layout.addWidget(label)
				continue
			maximum = max((row["value"] for row in rows), default=0)
			for row in rows:
				label = QLabel(f"{row['label']} : {row['value']}")
				label.setTextFormat(Qt.TextFormat.PlainText)
				label.setWordWrap(True)
				layout.addWidget(label)
				bar = QProgressBar()
				bar.setObjectName("dashboardBar")
				bar.setRange(0, max(1, maximum))
				bar.setValue(row["value"])
				bar.setTextVisible(False)
				bar.setMaximumHeight(6)
				layout.addWidget(bar)

	def set_activities(self, activities, empty_message="Aucune activité enregistrée.") -> None:
		labels = {"creation": "Création du dossier", "modification": "Modification du dossier", "archivage": "Archivage du dossier", "affectation_poste": "Affectation à un poste", "changement_poste": "Changement de poste", "fin_affectation": "Fin d’affectation", "diplome_declare": "Diplôme déclaré", "diplome_verifie": "Diplôme vérifié", "diplome_rejete": "Diplôme rejeté", "titre_attribue": "Titre attribué", "attribution_refusee": "Attribution refusée", "piece_deposee": "Pièce déposée", "piece_remplacee": "Pièce remplacée", "diplome_revalidation_requise": "Nouvelle vérification requise"}
		lines = [f"{item['date'][:10]}  ·  {item['personnel']}  ·  {labels.get(item['type'], item['type'].replace('_', ' '))}  ·  {item['auteur']}" for item in activities]
		self.activity_text.setText("\n".join(lines) if lines else empty_message)

	def set_backend_state(self, online: bool) -> None:
		message = "" if online else "Serveur indisponible : les données ne sont pas chargées."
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
		guides = {
			"personnel": "Cliquez sur une personne pour consulter sa fiche, puis utilisez les actions pour gérer son dossier.",
			"titres": "Sélectionnez un titre pour consulter ou modifier ses exigences. Pour l’attribuer, passez par le dossier du personnel.",
			"postes": "Sélectionnez un poste pour le modifier ou définir les titres requis. Les affectations se gèrent depuis le dossier du personnel.",
			"diplomes": "Cette liste présente le catalogue. Pour gérer les diplômes obtenus et leurs pièces, ouvrez un dossier du personnel.",
		}
		if spec.page_id in guides:
			guide = QLabel(guides[spec.page_id])
			guide.setObjectName("mutedText")
			guide.setWordWrap(True)
			title_stack.addWidget(guide)
		heading.addLayout(title_stack, 1)

		if spec.action:
			action = QPushButton(spec.action)
			self.action_button = action
			action.setObjectName("primaryButton")
			action.setEnabled(False)
			action.setToolTip("Cette fonction n’est pas encore disponible.")
			heading.addWidget(action, 0, Qt.AlignmentFlag.AlignVCenter)
		root.addLayout(heading)

		if spec.page_id == "settings":
			message = QLabel("Vous pouvez modifier votre mot de passe depuis cet écran.")
			message.setObjectName("mutedText")
			root.addWidget(message)
			root.addStretch(1)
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
			self.filter.hide()
		if spec.page_id in {"corbeille", "notifications"}:
			self.search_input.setEnabled(False)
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
			table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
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

		root.addStretch(1)

	def set_backend_state(self, online: bool) -> None:
		if not hasattr(self, "empty_description"):
			return
		if online:
			if self.spec.page_id in {"personnel", "titres", "postes", "diplomes", "utilisateurs", "audit"}:
				self.empty_description.setText("Aucun élément enregistré ou correspondant à la recherche.")
			else:
				self.empty_description.setText("Cette fonctionnalité n’est pas encore disponible.")
		else:
			self.empty_description.setText("API indisponible. Vérifiez la connexion au serveur.")

	def set_search_query(self, query: str) -> None:
		if hasattr(self, "search_input") and self.search_input.text() != query:
			self.search_input.setText(query)


class InstructionPage(QWidget):
	def __init__(self, title: str, message: str, navigate) -> None:
		super().__init__()
		layout = QVBoxLayout(self)
		layout.setContentsMargins(0, 0, 0, 0)
		heading = QLabel(title)
		heading.setObjectName("pageTitle")
		layout.addWidget(heading)
		description = QLabel(message)
		description.setWordWrap(True)
		description.setObjectName("pageDescription")
		layout.addWidget(description)
		button = QPushButton("Ouvrir la liste du personnel")
		button.setObjectName("primaryButton")
		button.setMaximumWidth(240)
		button.clicked.connect(lambda: navigate("personnel"))
		layout.addWidget(button)
		layout.addStretch(1)
