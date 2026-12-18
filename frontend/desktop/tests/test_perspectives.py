# test_perspectives.py
import unittest

from perspectives_dialog import perspectives_html


class PerspectivesTests(unittest.TestCase):
    def test_shows_counts_and_observed_frequency(self):
        data = {"personnel": {"nom": "Rabe", "prenoms": "Ana", "matricule": "M1"}, "estimation": {"disponible": True, "titre_actuel": "Doctorant", "observations": 8, "horizon_ans": 5, "sans_transition": 3, "trajectoires": [{"titre": "Maître de conférences", "effectif": 5, "frequence": 0.625}]}}
        result = perspectives_html(data)
        self.assertIn("5 sur 8 (62.5 %)", result)
        self.assertIn("3 sur 8", result)

    def test_situation_shows_unavailable_estimate_without_inventing_percentage(self):
        data = {"date_situation": "2026-01-01", "personnel": {"nom": "<Nom>", "prenoms": "Ana", "matricule": "M1"}, "poste_actuel": None, "titres_detenus": [], "diplomes_verifies": [], "estimation": {"disponible": False, "motif": "Données non validées.", "probabilite": None}}
        result = perspectives_html(data)
        self.assertIn("Estimation indisponible", result)
        self.assertIn("&lt;Nom&gt;", result)
        self.assertNotIn("0 %", result)


if __name__ == "__main__":
    unittest.main()
