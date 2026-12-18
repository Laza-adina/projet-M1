# test_perspectives.py
import unittest

from perspectives_dialog import perspectives_html


class PerspectivesTests(unittest.TestCase):
    def test_shows_counts_and_observed_frequency(self):
        data = {"personnel": {"nom": "Rabe", "prenoms": "Ana", "matricule": "M1"}, "estimation": {"disponible": True, "titre_actuel": "Doctorant", "observations": 8, "horizon_ans": 5, "sans_transition": 3, "trajectoires": [{"titre": "Maître de conférences", "effectif": 5, "frequence": 0.625}]}}
        result = perspectives_html(data)
        self.assertIn("5 sur 8 (62.5 %)", result)
        self.assertIn("3 sur 8", result)
        self.assertLess(result.index("Perspectives de carrière"), result.index("Diplômes vérifiés"))

    def test_explicit_message_when_no_next_title_is_observed(self):
        data = {"personnel": {"nom": "Rabe", "prenoms": "Ana", "matricule": "M1"}, "estimation": {"disponible": True, "titre_actuel": "Professeur", "observations": 8, "horizon_ans": 5, "sans_transition": 8, "trajectoires": []}}
        result = perspectives_html(data)
        self.assertIn("Aucune évolution vers un autre titre", result)

    def test_situation_shows_unavailable_estimate_without_inventing_percentage(self):
        data = {"date_situation": "2026-01-01", "personnel": {"nom": "<Nom>", "prenoms": "Ana", "matricule": "M1"}, "poste_actuel": None, "titres_detenus": [], "diplomes_verifies": [], "estimation": {"disponible": False, "motif": "Données non validées.", "probabilite": None}}
        result = perspectives_html(data)
        self.assertIn("Estimation indisponible", result)
        self.assertIn("&lt;Nom&gt;", result)
        self.assertNotIn("0 %", result)

    def test_shows_comparison_criteria_and_capped_seniority(self):
        data = {"personnel": {"nom": "Rabe", "prenoms": "Ana", "matricule": "M1"},
                "estimation": {"disponible": False, "titre_actuel": "Doctorant", "observations": 2,
                               "anciennete_actuelle": 8, "anciennete_comparaison": 3,
                               "diplomes_comparaison": ["Master"], "motif": "Parcours insuffisants"}}
        result = perspectives_html(data)
        self.assertIn("Master", result)
        self.assertIn("plafonnée à trois ans", result)
        self.assertIn("Parcours comparables retenus : 2", result)


if __name__ == "__main__":
    unittest.main()
