# test_ui.py
from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QComboBox, QDateEdit, QDialog, QLabel, QSpinBox, QStackedWidget, QTableWidget, QToolButton

from main_window import MainWindow, PAGE_SPECS


class MainWindowTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls) -> None:
		cls.application = QApplication.instance() or QApplication([])

	def setUp(self) -> None:
		self.window = MainWindow(check_api=False)

	def sign_in(self) -> None:
		self.window._login_finished(True, {"username": "test", "role": "administrateur"})
		self.assertIs(self.window.root_stack.currentWidget(), self.window.workspace)

	def tearDown(self) -> None:
		self.window.close()
		self.window.deleteLater()

	def test_login_requires_backend_account(self) -> None:
		self.assertIs(self.window.root_stack.currentWidget(), self.window.login_page)
		self.assertEqual(self.window.login_page.username_input.text(), "")
		self.assertEqual(self.window.login_page.password_input.text(), "")
		self.window._login_finished(False, {"detail": "Identifiant ou mot de passe incorrect."})
		self.assertIs(self.window.root_stack.currentWidget(), self.window.login_page)
		self.assertEqual(self.window.login_page.error_label.text(), "Identifiant ou mot de passe incorrect.")

	def test_personnel_form_uses_selection_fields(self) -> None:
		def inspect_dialog():
			dialog = QApplication.activeModalWidget()
			self.assertIsInstance(dialog, QDialog)
			birth = dialog.findChild(QDateEdit, "personnel_date_naissance")
			self.assertTrue(birth.calendarPopup())
			self.assertEqual(birth.date(), birth.minimumDate())
			self.assertIsInstance(dialog.findChild(QComboBox, "personnel_statut"), QComboBox)
			self.assertIsInstance(dialog.findChild(QComboBox, "personnel_sexe"), QComboBox)
			dialog.reject()
		QTimer.singleShot(0, inspect_dialog)
		self.window._personnel_form()

	def test_information_button_shows_diplomas(self) -> None:
		item = {"id": 1, "matricule": "M1", "nom": "Rabe", "prenoms": "Ana", "sexe": "F", "date_naissance": "1990-01-01", "lieu_naissance": "Tana", "contact": "", "adresse": "", "poste_actuel": None, "titres_detenus": [], "date_recrutement": "2020-01-01", "statut": "Actif"}
		self.sign_in()
		def request(method, path, data, callback):
			self.assertEqual(path, "/personnel/1/diplomes")
			callback(True, [{"intitule": "Master", "date_obtention": "2020-06-01", "statut": "verifie"}], 200)
		self.window.api_client.request_with_status = request
		self.window._show_personnel(True, {"items": [item], "total": 1, "offset": 0})
		table = self.window.pages["personnel"].records_table
		table.selectRow(0)
		table.cellClicked.emit(0, 0)
		self.assertIsNone(QApplication.activeModalWidget())
		self.assertTrue(self.window.info_personnel_button.isEnabled())
		self.window.info_personnel_button.click()
		dialog = QApplication.activeModalWidget()
		self.assertIsInstance(dialog, QDialog)
		self.assertEqual(dialog.windowTitle(), "Fiche du personnel")
		self.assertTrue(any(label.text() == "Rabe" for label in dialog.findChildren(QLabel)))
		degrees = dialog.findChild(QTableWidget, "personnelDegreesTable")
		self.assertEqual(degrees.item(0, 0).text(), "Master")
		self.assertEqual(degrees.item(0, 2).text(), "Validé")
		dialog.close()

	def test_catalogue_uses_selection_and_numeric_fields(self) -> None:
		def inspect_degree():
			dialog = QApplication.activeModalWidget()
			self.assertIsInstance(dialog.findChild(QComboBox, "catalogue_niveau"), QComboBox)
			dialog.reject()
		QTimer.singleShot(0, inspect_degree)
		self.window._catalogue_form("diplomes")
		def inspect_position():
			dialog = QApplication.activeModalWidget()
			self.assertIsInstance(dialog.findChild(QSpinBox, "catalogue_capacite"), QSpinBox)
			dialog.reject()
		QTimer.singleShot(0, inspect_position)
		self.window._catalogue_form("postes")

	def test_login_and_sign_out_work(self) -> None:
		self.sign_in()
		self.assertEqual(self.window.sidebar.account_title.text(), "test")
		self.window.sidebar.logout_button.click()
		self.assertIs(self.window.root_stack.currentWidget(), self.window.login_page)

	def test_all_requested_modules_are_navigable(self) -> None:
		self.sign_in()
		stack = self.window.findChild(QStackedWidget, "pageStack")
		self.assertIsNotNone(stack)
		self.assertEqual(stack.count(), len(PAGE_SPECS))

		for page_id, _spec in PAGE_SPECS.items():
			button = self.window.findChild(QToolButton, f"nav_{page_id}")
			self.assertIsNotNone(button, page_id)
			button.click()
			self.assertEqual(self.window.current_page_id, page_id)
			self.assertEqual(stack.currentIndex(), self.window.page_indices[page_id])

	def test_domain_pages_do_not_invent_records(self) -> None:
		for page_id in ("personnel", "titres", "postes", "diplomes", "audit"):
			page = self.window.pages[page_id]
			table = page.findChild(QTableWidget, "recordsTable")
			self.assertIsNotNone(table, page_id)
			self.assertEqual(table.rowCount(), 0, page_id)
			self.assertIn("API", page.empty_description.text())

	def test_position_requirements_button_is_admin_only(self) -> None:
		self.sign_in()
		self.window._show_catalogue("postes", True, [{"id": 1, "code": "DIR", "intitule": "Directeur", "departement": "Sciences", "niveau": "", "capacite": 1}])
		self.window.pages["postes"].records_table.selectRow(0)
		self.assertTrue(self.window.position_requirements_button.isEnabled())
		self.window._personnel_role = "gestionnaire_rh"
		self.window._update_catalogue_button("postes")
		self.assertFalse(self.window.position_requirements_button.isEnabled())

	def test_trash_displays_archives_and_respects_restore_roles(self) -> None:
		self.sign_in()
		self.window._show_trash(True, {"items": [{"type": "personnel", "id": 5, "designation": "PE-005 — Rabe Ana", "date": "2026-01-02T10:00:00", "auteur": "admin"}]}, 200)
		page = self.window.pages["corbeille"]
		self.assertEqual(page.records_table.item(0, 1).text(), "PE-005 — Rabe Ana")
		page.records_table.selectRow(0)
		self.assertTrue(page.action_button.isEnabled())
		self.window._personnel_role = "consultation"
		self.window._update_trash_button()
		self.assertFalse(page.action_button.isEnabled())
		self.window._show_trash(False, {}, 500)
		self.assertEqual(page.records_table.rowCount(), 0)

	def test_dashboard_displays_server_values(self) -> None:
		data = {"personnel_total": 2, "personnel_affecte": 1, "postes_occupes": 1, "places_vacantes": 0, "titres_attribues": 0, "diplomes_a_verifier": 1,
			"graphiques": {"postes": [{"label": "Directeur", "value": 1}]},
			"activites_recentes": [{"date": "2026-01-01", "personnel": "Rabe Ana", "type": "creation", "auteur": "admin"}]}
		self.window._show_dashboard(True, data)
		page = self.window.pages["dashboard"]
		self.assertEqual([item.text() for item in page.metric_values], ["2", "1", "1", "0", "0", "1"])
		self.assertEqual(page.chart_layouts["postes"].itemAt(0).widget().text(), "Directeur : 1")
		self.assertIn("Rabe Ana", page.activity_text.text())
		self.window._show_dashboard(False, {})
		self.assertEqual(self.window.pages["dashboard"].metric_values[0].text(), "—")

	def test_personnel_displays_titles_from_api(self) -> None:
		self.sign_in()
		item = {"id": 1, "matricule": "M1", "nom": "Rabe", "prenoms": "Ana", "sexe": "F", "date_naissance": "1990-01-01", "poste_actuel": "Directeur", "titres_detenus": ["Professeur"], "date_recrutement": "2020-01-01", "statut": "Actif"}
		self.window._show_personnel(True, {"items": [item], "total": 1, "offset": 0})
		table = self.window.pages["personnel"].records_table
		self.assertEqual(table.item(0, 5).text(), "Professeur")
		self.assertEqual(table.columnCount(), 8)

	def test_sidebar_icons_are_present(self) -> None:
		for page_id in PAGE_SPECS:
			button = self.window.findChild(QToolButton, f"nav_{page_id}")
			self.assertIsNotNone(button, page_id)
			self.assertFalse(button.icon().isNull(), page_id)

	def test_sidebar_can_collapse_and_expand(self) -> None:
		self.sign_in()
		original_width = self.window.sidebar.width()
		self.window.collapse_button.click()
		QApplication.processEvents()
		self.assertTrue(self.window.sidebar.is_collapsed)
		self.assertLess(self.window.sidebar.width(), original_width)
		self.window.collapse_button.click()
		QApplication.processEvents()
		self.assertFalse(self.window.sidebar.is_collapsed)


if __name__ == "__main__":
	unittest.main()
