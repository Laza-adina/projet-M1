# perspectives_dialog.py
from html import escape

from PySide6.QtWidgets import QLabel, QTextBrowser, QVBoxLayout

from career_dialogs import ApiDialog


def value(text):
    return escape(str(text)) if text else "Non renseigné"


def estimation_html(estimate):
    result = ["<h2>Perspectives de carrière</h2>"]
    if estimate.get("titre_actuel"):
        result.append(f"<p><b>Titre actuel :</b> {value(estimate['titre_actuel'])}</p>")
    if not estimate.get("disponible"):
        result.append(f"<p><b>Estimation indisponible.</b> {value(estimate.get('motif'))}</p>")
        if "observations" in estimate:
            result.append(f"<p>Parcours comparables retenus : {estimate['observations']}.</p>")
    else:
        observations = estimate["observations"]
        horizon = estimate["horizon_ans"]
        result.append(f"<p><b>{observations} parcours comparables</b> ont été observés pendant {horizon} ans après le point de comparaison.</p>")
        trajectories = estimate.get("trajectoires", [])
        if trajectories:
            result.append("<p><b>Évolutions observées :</b></p>")
            for trajectory in trajectories:
                result.append(f"<p><b>{value(trajectory['titre'])}</b> : {trajectory['effectif']} sur {observations} ({trajectory['frequence'] * 100:.1f} %)</p>")
        else:
            result.append("<p><b>Aucune évolution vers un autre titre n’a été observée dans les parcours comparables.</b></p>")
        result.append(f"<p>Sans changement de titre : {estimate['sans_transition']} sur {observations}.</p>")
    if estimate.get("diplomes_comparaison"):
        result.append(f"<p><b>Diplômes pris en compte :</b> {', '.join(value(item) for item in estimate['diplomes_comparaison'])}</p>")
    if "anciennete_actuelle" in estimate:
        result.append(f"<p><b>Ancienneté actuelle :</b> {estimate['anciennete_actuelle']} an(s). "
                      f"<b>Point de comparaison :</b> après {estimate['anciennete_comparaison']} an(s) dans le titre.</p>")
        if estimate["anciennete_actuelle"] > estimate["anciennete_comparaison"]:
            result.append("<p>La comparaison est plafonnée à trois ans d’ancienneté : elle est moins précise pour un parcours plus ancien et ne décrit pas directement ses cinq prochaines années.</p>")
    if estimate.get("disponible"):
        result.append("<p>Ces fréquences décrivent les parcours enregistrés ; elles ne garantissent pas une évolution individuelle. Les conditions d’attribution restent à vérifier.</p>")
    return "".join(result)


def perspectives_html(data):
    person = data["personnel"]
    position = data.get("poste_actuel")
    result = [f"<h2>Situation au {value(data.get('date_situation'))}</h2>",
              f"<p><b>{value(person.get('nom'))} {value(person.get('prenoms'))}</b> — {value(person.get('matricule'))}</p>"]
    if position:
        result.append(f"<p><b>Poste actuel :</b> {value(position.get('intitule'))} — {value(position.get('departement'))} (depuis le {value(position.get('date_debut'))})</p>")
    else:
        result.append("<p><b>Poste actuel :</b> aucun poste enregistré.</p>")
    result.append(estimation_html(data.get("estimation", {})))
    result.append("<h3>Titres détenus</h3>")
    titles = data.get("titres_detenus", [])
    result.extend(f"<p>{value(item.get('libelle'))} — {value(item.get('date_attribution'))}</p>" for item in titles)
    if not titles:
        result.append("<p>Aucun titre enregistré.</p>")
    result.append("<h3>Diplômes vérifiés</h3>")
    degrees = data.get("diplomes_verifies", [])
    result.extend(f"<p>{value(item.get('intitule'))} — {value(item.get('date_obtention'))}</p>" for item in degrees)
    if not degrees:
        result.append("<p>Aucun diplôme vérifié enregistré.</p>")
    return "".join(result)


class PerspectivesDialog(ApiDialog):
    def __init__(self, client, person, parent=None):
        super().__init__(client, parent)
        self.person = person
        self.setWindowTitle(f"Perspectives de carrière — {person['nom']} {person['prenoms']}")
        self.resize(650, 540)
        layout = QVBoxLayout(self)
        self.preview = QTextBrowser()
        self.preview.setOpenExternalLinks(False)
        layout.addWidget(self.preview)
        layout.addWidget(self.status)

    def start(self):
        self.request("GET", f"/personnel/{self.person['id']}/perspectives", None, self.loaded)

    def loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.preview.setHtml(perspectives_html(payload))
