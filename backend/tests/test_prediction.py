# test_prediction.py
import unittest
from datetime import date

from app.services.prediction import estimate_transition, estimer_parcours


class PredictionTests(unittest.TestCase):
    def test_career_estimate_excludes_person_and_incomplete_followup(self):
        paths = {1: [(date(2024, 1, 1), 10)],
                 2: [(date(2016, 1, 1), 10), (date(2019, 1, 1), 20)],
                 3: [(date(2016, 1, 1), 10)],
                 4: [(date(2024, 1, 1), 10), (date(2025, 1, 1), 20)]}
        result = estimer_parcours(paths, 1, 10, date(2026, 1, 1), minimum=2)
        self.assertEqual(result["observations"], 2)
        self.assertEqual(result["trajectoires"], [{"titre_id": 20, "effectif": 1, "frequence": 0.5}])
        self.assertEqual(result["sans_transition"], 1)
        self.assertFalse(estimer_parcours(paths, 1, 10, date(2026, 1, 1), minimum=3)["disponible"])

    def test_ambiguous_same_day_transitions_are_excluded(self):
        paths = {2: [(date(2015, 1, 1), 10), (date(2016, 1, 1), 20), (date(2016, 1, 1), 30)]}
        result = estimer_parcours(paths, 1, 10, date(2026, 1, 1), minimum=1)
        self.assertEqual(result["observations"], 0)

    def test_followup_must_cover_the_full_horizon(self):
        paths = {2: [(date(2015, 1, 1), 10)], 3: [(date(2015, 1, 1), 10)], 4: [(date(2015, 1, 1), 10)]}
        result = estimer_parcours(paths, 1, 10, date(2026, 1, 1), minimum=1, fins_suivi={2: date(2018, 1, 1), 3: None, 4: date(2021, 1, 1)})
        self.assertEqual(result["observations"], 1)

    def test_comparison_requires_same_title_at_landmark_and_verified_degrees(self):
        paths = {1: [(date(2020, 1, 1), 10)],
                 2: [(date(2014, 1, 1), 10), (date(2018, 1, 1), 20)],
                 3: [(date(2014, 1, 1), 10), (date(2015, 1, 1), 20)],
                 4: [(date(2014, 1, 1), 10)],
                 5: [(date(2014, 1, 1), 10)]}
        diplomas = {2: [(7, date(2013, 1, 1))], 3: [(7, date(2013, 1, 1))],
                    4: [(7, date(2017, 1, 1))], 5: [(7, date(2016, 1, 1))]}
        result = estimer_parcours(paths, 1, 10, date(2026, 1, 1), minimum=2,
                                  anciennete_comparaison=2, diplomes=diplomas, diplomes_requis={7})
        self.assertEqual(result["observations"], 2)
        self.assertEqual(result["trajectoires"][0]["effectif"], 1)
        self.assertEqual(result["sans_transition"], 1)

    def test_frequency_uses_observed_followed_paths(self):
        estimate = estimate_transition(observations=20, transitions=5, minimum_observations=10)
        self.assertEqual(estimate.probability, 0.25)
        self.assertEqual(estimate.observations, 20)
        self.assertEqual(estimate.transitions, 5)

    def test_insufficient_data_is_not_zero_probability(self):
        estimate = estimate_transition(observations=3, transitions=0, minimum_observations=10)
        self.assertIsNone(estimate.probability)
        self.assertIsNotNone(estimate.reason)

    def test_zero_transitions_are_valid_with_sufficient_observations(self):
        estimate = estimate_transition(observations=10, transitions=0, minimum_observations=10)
        self.assertEqual(estimate.probability, 0.0)

    def test_invalid_counts_are_rejected(self):
        for args in ((-1, 0, 1), (2, 3, 1), (2, -1, 1), (2, 1, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                estimate_transition(*args)


if __name__ == "__main__":
    unittest.main()
