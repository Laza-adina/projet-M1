# test_prediction.py
import unittest

from app.services.prediction import estimate_transition


class PredictionTests(unittest.TestCase):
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
