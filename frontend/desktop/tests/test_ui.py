from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QStackedWidget, QTableWidget, QToolButton

from main_window import MainWindow, PAGE_SPECS


class MainWindowTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls) -> None:
		cls.application = QApplication.instance() or QApplication([])

	def setUp(self) -> None:
		self.window = MainWindow(check_api=False)

	def sign_in(self) -> None:
		self.window.login_page.login_button.click()
		self.assertIs(self.window.root_stack.currentWidget(), self.window.workspace)

	def tearDown(self) -> None:
		self.window.close()
		self.window.deleteLater()

	def test_login_uses_default_credentials_without_demo_labels(self) -> None:
		self.assertIs(self.window.root_stack.currentWidget(), self.window.login_page)
		self.assertEqual(self.window.login_page.username_input.text(), "admin")
		self.assertEqual(self.window.login_page.password_input.text(), "admin")
		visible_texts = [label.text() for label in self.window.login_page.findChildren(QLabel)]
		self.assertNotIn("SIGPCU", visible_texts)
		self.assertFalse(any("démonstration" in text.lower() for text in visible_texts))

	def test_login_and_sign_out_work(self) -> None:
		self.window.authenticate("admin", "wrong")
		self.assertEqual(self.window.login_page.error_label.text(), "Identifiant ou mot de passe incorrect.")
		self.assertIs(self.window.root_stack.currentWidget(), self.window.login_page)

		self.window.login_page.login_button.click()
		self.assertIs(self.window.root_stack.currentWidget(), self.window.workspace)
		self.assertEqual(self.window.sidebar.account_title.text(), "admin")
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
