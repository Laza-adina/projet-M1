# career_report_dialog.py
from html import escape

from PySide6.QtCore import QDate, QIODevice, QSaveFile
from PySide6.QtGui import QPdfWriter, QTextDocument
from PySide6.QtWidgets import QCheckBox, QComboBox, QDateEdit, QFileDialog, QHBoxLayout, QLabel, QPushButton, QTextBrowser, QVBoxLayout

from career_dialogs import ApiDialog


EVENT_LABELS = {
    "creation": "Création du dossier", "modification": "Modification du dossier", "archivage": "Archivage", "restauration": "Restauration",
    "affectation_poste": "Affectation à un poste", "changement_poste": "Changement de poste", "fin_affectation": "Fin d’affectation",
    "diplome_declare": "Déclaration d’un diplôme", "diplome_verifie": "Diplôme vérifié", "diplome_rejete": "Diplôme rejeté",
    "titre_attribue": "Titre attribué", "attribution_refusee": "Attribution refusée",
    "piece_deposee": "Pièce justificative déposée", "piece_remplacee": "Pièce justificative remplacée", "diplome_revalidation_requise": "Diplôme à vérifier de nouveau",
}


def display(value):
    return escape(str(value)) if value is not None and value != "" else "Non enregistré"


def report_html(report, event_type="", date_from=None, date_to=None):
    identity = report.get("identite") or {}
    result = ["<h1>Rapport de carrière</h1>", f"<p>Date du rapport : {display(report.get('date_rapport'))}</p>"]
    if report.get("historique_incomplet"):
        result.append("<p><b>Historique incomplet :</b> certaines informations anciennes ne sont pas enregistrées dans les événements.</p>")
    result.append("<h2>Identité</h2>")
    for key, label in (("matricule", "Matricule"), ("nom", "Nom"), ("prenoms", "Prénoms"), ("date_naissance", "Date de naissance"), ("lieu_naissance", "Lieu de naissance"), ("date_recrutement", "Date de recrutement"), ("statut", "Statut")):
        result.append(f"<p><b>{label} :</b> {display(identity.get(key))}</p>")
    seniority = report.get("anciennete_jours")
    result.append(f"<p><b>Ancienneté :</b> {display(seniority)}{' jours' if seniority is not None else ''}</p>")
    result.append("<h2>Postes occupés</h2>")
    for position in report.get("postes", []):
        label = position.get("intitule") or f"Poste n° {position.get('poste_id', '?')} (libellé historique indisponible)"
        result.append(f"<p><b>{display(label)}</b> — {display(position.get('departement'))}<br>Du {display(position.get('date_debut'))} au {display(position.get('date_fin') or 'en cours')} — {display(position.get('duree_jours'))} jours</p>")
    if not report.get("postes"):
        result.append("<p>Aucun poste enregistré dans l’historique.</p>")
    result.append("<h2>Diplômes</h2>")
    for degree in report.get("diplomes", []):
        label = degree.get("intitule") or f"Diplôme n° {degree.get('diplome_id', '?')} (libellé historique indisponible)"
        result.append(f"<p><b>{display(label)}</b> — obtenu le {display(degree.get('date_obtention'))}<br>Établissement : {display(degree.get('etablissement'))} — statut : {display(degree.get('statut'))}</p>")
    if not report.get("diplomes"):
        result.append("<p>Aucun diplôme enregistré dans l’historique.</p>")
    result.append("<h2>Titres attribués</h2>")
    for title in report.get("titres", []):
        label = title.get("libelle") or f"Titre n° {title.get('titre_id', '?')} (libellé historique indisponible)"
        result.append(f"<p><b>{display(label)}</b> — {display(title.get('date_attribution'))}<br>Décision : {display(title.get('reference_decision'))}</p>")
    if not report.get("titres"):
        result.append("<p>Aucun titre enregistré dans l’historique.</p>")
    result.append("<h2>Événements de carrière</h2>")
    events = [event for event in report.get("evenements", []) if (not event_type or event["type"] == event_type)
              and (not date_from or event["date_effet"] >= date_from) and (not date_to or event["date_effet"] <= date_to)]
    for event in events:
        label = EVENT_LABELS.get(event["type"], event["type"])
        result.append(f"<p><b>{display(event.get('date_effet'))}</b> — {display(label)}<br>Auteur : {display(event.get('auteur'))} ; saisi le {display(event.get('date_saisie'))}</p>")
    if not events:
        result.append("<p>Aucun événement pour ce filtre.</p>")
    return "".join(result)


class CareerReportDialog(ApiDialog):
    def __init__(self, client, person, parent=None):
        super().__init__(client, parent)
        self.person = person
        self.report = None
        self.setWindowTitle(f"Rapport de carrière — {person['nom']} {person['prenoms']}")
        self.resize(820, 650)
        layout = QVBoxLayout(self)
        filters = QHBoxLayout()
        filters.addWidget(QLabel("Événements"))
        self.event_filter = QComboBox()
        self.event_filter.addItem("Tous", "")
        self.event_filter.currentIndexChanged.connect(self.render)
        filters.addWidget(self.event_filter)
        self.period_enabled = QCheckBox("Filtrer les événements par période")
        self.period_enabled.toggled.connect(self.period_changed)
        filters.addWidget(self.period_enabled)
        self.date_from = QDateEdit(QDate.currentDate().addYears(-1))
        self.date_to = QDateEdit(QDate.currentDate())
        for field in (self.date_from, self.date_to):
            field.setCalendarPopup(True)
            field.setDisplayFormat("dd/MM/yyyy")
            field.setEnabled(False)
            field.dateChanged.connect(self.render)
            filters.addWidget(field)
        layout.addLayout(filters)
        self.preview = QTextBrowser()
        self.preview.setOpenExternalLinks(False)
        layout.addWidget(self.preview)
        self.export_button = QPushButton("Exporter en PDF")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_pdf)
        layout.addWidget(self.export_button)
        layout.addWidget(self.status)

    def start(self):
        self.request("GET", f"/personnel/{self.person['id']}/rapport", None, self.loaded)

    def loaded(self, success, payload, status):
        if not success:
            self.show_failure(payload)
            return
        self.report = payload
        types = sorted({event["type"] for event in payload.get("evenements", [])})
        for event_type in types:
            self.event_filter.addItem(EVENT_LABELS.get(event_type, event_type), event_type)
        self.render()
        self.export_button.setEnabled(True)

    def period_changed(self, enabled):
        self.date_from.setEnabled(enabled)
        self.date_to.setEnabled(enabled)
        self.render()

    def content(self):
        date_from = self.date_from.date().toString("yyyy-MM-dd") if self.period_enabled.isChecked() else None
        date_to = self.date_to.date().toString("yyyy-MM-dd") if self.period_enabled.isChecked() else None
        return report_html(self.report, self.event_filter.currentData() or "", date_from, date_to)

    def render(self, *args):
        if self.report:
            valid = not self.period_enabled.isChecked() or self.date_from.date() <= self.date_to.date()
            self.export_button.setEnabled(valid)
            if not valid:
                self.status.setText("La date de début doit précéder ou égaler la date de fin.")
                return
            self.status.clear()
            self.preview.setHtml(self.content())

    def export_pdf(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Enregistrer le rapport", "rapport-carriere.pdf", "Document PDF (*.pdf)")
        if not filename:
            return
        if not filename.lower().endswith(".pdf"):
            filename += ".pdf"
        output = QSaveFile(filename)
        if not output.open(QIODevice.OpenModeFlag.WriteOnly):
            self.status.setText("Impossible de créer le fichier PDF.")
            return
        writer = QPdfWriter(output)
        writer.setTitle("Rapport de carrière")
        document = QTextDocument()
        document.setHtml(self.content())
        document.print_(writer)
        del writer
        if output.commit():
            self.status.setText("Rapport PDF enregistré.")
        else:
            self.status.setText("Impossible d’enregistrer le fichier PDF.")
