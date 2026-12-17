# prediction.py
from dataclasses import dataclass


@dataclass(frozen=True)
class TransitionEstimate:
    observations: int
    transitions: int
    probability: float | None
    reason: str | None


# Fonction de calcul de la fréquence d’évolution observée
def estimate_transition(observations: int, transitions: int, minimum_observations: int) -> TransitionEstimate:
    if minimum_observations < 1:
        raise ValueError("Le nombre minimal d’observations doit être positif.")
    if observations < 0 or transitions < 0 or transitions > observations:
        raise ValueError("Les nombres d’observations et de transitions sont incohérents.")
    if observations < minimum_observations:
        return TransitionEstimate(observations, transitions, None, "Nombre de parcours comparables insuffisant.")
    return TransitionEstimate(observations, transitions, transitions / observations, None)
