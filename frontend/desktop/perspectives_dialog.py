# perspectives_dialog.py
from html import escape

from PySide6.QtWidgets import QLabel, QTextBrowser, QVBoxLayout

from career_dialogs import ApiDialog


def value(text):
    return escape(str(text)) if text else "Non renseigné"


def perspectives_html(data):
    person = data["personnel"]
    position = data.get("poste_actuel")
    result = [f"<h2>Situation au {value(data.get('date_situation'))}</h2>",
              f"<p><b>{value(person.get('nom'))} {value(person.get('prenoms'))}</b> — {value(person.get('matricule'))}</p>"]
    if position:
        result.append(f"<p><b>Poste actuel :</b> {value(position.get('intitule'))} — {value(position.get('departement'))} (depuis le {value(position.get('date_debut'))})</p>")
    else:
        result.append("<p><b>Poste actuel :</b> aucun poste enregistré.</p>")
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
    estimate = data.get("estimation", {})
    result.append("<h3>Perspectives futures</h3>")
    if not estimate.get("disponible"):
        result.append(f"<p><b>Estimation indisponible.</b> {value(estimate.get('motif'))}</p>")
    else:
        result.append(f"<p>À partir du titre {value(estimate.get('titre_actuel'))}, sur {estimate['observations']} parcours comparables suivis pendant {estimate['horizon_ans']} ans :</p>")
        for trajectory in estimate.get("trajectoires", []):
            result.append(f"<p><b>{value(trajectory['titre'])}</b> : {trajectory['effectif']} sur {estimate['observations']} ({trajectory['frequence'] * 100:.1f} %)</p>")
        result.append(f"<p>Aucun changement de titre observé pendant cette période : {estimate['sans_transition']} sur {estimate['observations']}.</p>")
        result.append("<p>Ces fréquences décrivent les parcours enregistrés. Elles ne garantissent pas une évolution individuelle et ne vérifient pas l’éligibilité.</p>")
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
