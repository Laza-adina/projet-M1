# prediction.py
from dataclasses import dataclass
from datetime import date
from collections import Counter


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


def date_limite(debut: date, annees: int) -> date:
    try:
        return debut.replace(year=debut.year + annees)
    except ValueError:
        return debut.replace(year=debut.year + annees, day=28)


def estimer_parcours(parcours, personnel_id, titre_actuel, aujourd_hui, horizon=5, minimum=5):
    observations = 0
    suivants = Counter()
    for personne, attributions in parcours.items():
        if personne == personnel_id:
            continue
        ordonnees = sorted(attributions, key=lambda item: item[0])
        origines = [index for index, (_, titre) in enumerate(ordonnees) if titre == titre_actuel]
        if not origines:
            continue
        index = origines[0]
        debut = ordonnees[index][0]
        fin = date_limite(debut, horizon)
        if fin > aujourd_hui or sum(1 for jour, _ in ordonnees if jour == debut) > 1:
            continue
        futures = [(jour, titre) for jour, titre in ordonnees[index + 1:] if jour > debut and jour <= fin and titre != titre_actuel]
        if futures and sum(1 for jour, _ in futures if jour == futures[0][0]) > 1:
            continue
        observations += 1
        if futures:
            suivants[futures[0][1]] += 1
    if observations < minimum:
        return {"disponible": False, "probabilite": None, "trajectoires": [], "observations": observations,
                "motif": f"Au moins {minimum} parcours comparables suivis pendant {horizon} ans sont nécessaires."}
    return {"disponible": True, "observations": observations, "horizon_ans": horizon,
            "trajectoires": [{"titre_id": titre, "effectif": nombre, "frequence": nombre / observations}
                             for titre, nombre in suivants.most_common()],
            "sans_transition": observations - sum(suivants.values())}
