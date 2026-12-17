# test_perspectives.py
import unittest

from perspectives_dialog import perspectives_html


class PerspectivesTests(unittest.TestCase):
    def test_situation_shows_unavailable_estimate_without_inventing_percentage(self):
        data = {"date_situation": "2026-01-01", "personnel": {"nom": "<Nom>", "prenoms": "Ana", "matricule": "M1"}, "poste_actuel": None, "titres_detenus": [], "diplomes_verifies": [], "estimation": {"disponible": False, "motif": "Données non validées.", "probabilite": None}}
        result = perspectives_html(data)
        self.assertIn("Estimation indisponible", result)
        self.assertIn("&lt;Nom&gt;", result)
        self.assertNotIn("0 %", result)


if __name__ == "__main__":
    unittest.main()
