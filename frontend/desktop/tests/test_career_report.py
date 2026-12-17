# test_career_report.py
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from career_report_dialog import CareerReportDialog, report_html


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def test_report_escapes_text_and_filters_events(self):
        report = {"date_rapport": "2026-01-01", "identite": {"nom": "<Nom>"}, "evenements": [{"type": "creation", "date_effet": "2026-01-01", "auteur": "admin", "date_saisie": "2026-01-01"}, {"type": "archivage", "date_effet": "2026-01-02", "auteur": "admin", "date_saisie": "2026-01-02"}]}
        html = report_html(report, "creation")
        self.assertIn("&lt;Nom&gt;", html)
        self.assertNotIn("<Nom>", html)
        self.assertIn("Création du dossier", html)
        self.assertNotIn("Archivage", html)
        period = report_html(report, date_from="2026-01-02", date_to="2026-01-02")
        self.assertNotIn("Création du dossier", period)
        self.assertIn("Archivage", period)

    def test_export_pdf_creates_valid_file(self):
        report = {"date_rapport": "2026-01-01", "identite": {"nom": "Rabe", "matricule": "M1"}, "postes": [], "diplomes": [], "titres": [], "evenements": []}
        dialog = CareerReportDialog(None, {"id": 1, "nom": "Rabe", "prenoms": "Ana"})
        dialog.report = report
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rapport.pdf"
            with patch("career_report_dialog.QFileDialog.getSaveFileName", return_value=(str(path), "PDF")):
                dialog.export_pdf()
            self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
            self.assertEqual(dialog.status.text(), "Rapport PDF enregistré.")
        dialog.close()


if __name__ == "__main__":
    unittest.main()
