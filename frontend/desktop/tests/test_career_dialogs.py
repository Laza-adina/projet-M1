# test_career_dialogs.py
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication

from career_dialogs import AssignmentDialog, AttributionDialog, PositionRequirementsDialog, RequirementsDialog, StatisticsDialog, error_text


class FakeClient:
    def __init__(self):
        self.calls = []

    def request_with_status(self, method, path, data, callback):
        self.calls.append((method, path, data))
        if path == "/titres":
            result = (True, [{"id": 9, "code": "PROF", "libelle": "Professeur"}], 200)
        elif path == "/postes/1/exigences" and method == "GET":
            result = (True, {"titres": [{"id": 9, "code": "PROF", "libelle": "Professeur"}]}, 200)
        elif path == "/postes/1/exigences" and method == "PUT":
            result = (True, {"titres": [{"id": 9, "code": "PROF", "libelle": "Professeur"}]}, 200)
        elif path == "/postes":
            result = (True, [{"id": 8, "code": "P1", "intitule": "Enseignant", "departement": "Sciences"}], 200)
        elif path == "/personnel/1/affectations" and method == "GET":
            result = (True, [], 200)
        elif path == "/personnel/1/affectations" and method == "POST":
            result = (True, {"id": 1}, 201)
        elif path == "/diplomes":
            result = (True, [{"id": 4, "code": "D1", "intitule": "Doctorat"}], 200)
        elif path.endswith("/exigences") and method == "GET":
            result = (True, {"version": 2, "diplome_ids": [4]}, 200)
        elif path.startswith("/eligibilite"):
            result = (True, {"eligible": False, "deja_attribue": False, "diplomes_manquants": [{"intitule": "Doctorat"}], "version_exigences": 2}, 200)
        elif path == "/statistics/rate":
            result = (True, {"rate": 0.5}, 200)
        else:
            result = (True, {"version": 3}, 201)
        QTimer.singleShot(0, lambda: callback(*result))


class CareerDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_requirements_load_before_save(self):
        client = FakeClient()
        dialog = RequirementsDialog(client, {"id": 1, "libelle": "Professeur"}, "administrateur")
        dialog.open()
        dialog.start()
        self.assertFalse(dialog.save_button.isEnabled())
        self.app.processEvents()
        self.app.processEvents()
        self.assertTrue(dialog.save_button.isEnabled())
        self.assertEqual(dialog.list.item(0).checkState(), Qt.CheckState.Checked)
        dialog.save()
        self.assertEqual(client.calls[-1][2]["diplome_ids"], [4])
        dialog.close()

    def test_missing_degree_prevents_award(self):
        client = FakeClient()
        dialog = AttributionDialog(client, {"id": 1, "nom": "Rabe", "prenoms": "Ana"}, True)
        dialog.open()
        dialog.title.addItem("Professeur", 2)
        dialog.check_button.setEnabled(True)
        dialog.check()
        self.app.processEvents()
        self.assertFalse(dialog.award_button.isEnabled())
        self.assertIn("Doctorat", dialog.status.text())
        dialog.close()

    def test_position_requirements_and_missing_titles(self):
        client = FakeClient()
        dialog = PositionRequirementsDialog(client, {"id": 1, "intitule": "Directeur"})
        dialog.open()
        dialog.start()
        self.assertFalse(dialog.save_button.isEnabled())
        self.app.processEvents()
        self.app.processEvents()
        self.app.processEvents()
        self.assertTrue(dialog.save_button.isEnabled())
        self.assertEqual(dialog.list.item(0).checkState(), Qt.CheckState.Checked)
        dialog.degree_list.item(0).setCheckState(Qt.CheckState.Checked)
        dialog.save()
        self.assertEqual(client.calls[-1], ("PUT", "/postes/1/exigences", {"titre_ids": [9], "diplome_ids": [4]}))
        message = error_text({"detail": {"message": "Titres requis non détenus.", "titres_manquants": [{"libelle": "Professeur"}]}})
        self.assertIn("Professeur", message)
        dialog.close()

    def test_assignment_uses_selected_position(self):
        client = FakeClient()
        dialog = AssignmentDialog(client, {"id": 1, "nom": "Rabe", "prenoms": "Ana"}, True)
        dialog.open()
        dialog.start()
        self.app.processEvents()
        self.assertTrue(dialog.assign_button.isEnabled())
        dialog.assign()
        self.assertFalse(dialog.assign_button.isEnabled())
        self.assertEqual(client.calls[-1][0:2], ("POST", "/personnel/1/affectations"))
        self.assertEqual(client.calls[-1][2]["poste_id"], 8)
        self.app.processEvents()
        self.assertIn("enregistrée", dialog.status.text())
        dialog.close()

    def test_frequency_uses_api(self):
        client = FakeClient()
        dialog = StatisticsDialog(client)
        dialog.open()
        dialog.observations.setValue(10)
        dialog.successes.setValue(5)
        dialog.submit()
        self.app.processEvents()
        self.assertEqual(client.calls[-1], ("POST", "/statistics/rate", {"successes": 5, "observations": 10}))
        self.assertIn("50.00", dialog.status.text())
        dialog.close()


if __name__ == "__main__":
    unittest.main()
