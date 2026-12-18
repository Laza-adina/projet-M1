# career_report.py
import json
from datetime import date


def parse_value(value):
    if not value:
        return {}
    try:
        result = json.loads(value)
        return result if isinstance(result, dict) else {}
    except (ValueError, TypeError):
        return {}


def build_report(rows, report_date):
    identity = None
    positions = []
    degrees = {}
    titles = []
    events = []
    incomplete = False
    current_position = None
    for event, username in rows:
        if event.effective_date > report_date:
            continue
        old = parse_value(event.previous_value)
        new = parse_value(event.new_value)
        event_date = event.effective_date.isoformat()
        if event.event_type in {"creation", "modification", "archivage", "restauration"} and new:
            identity = new
        elif event.event_type in {"affectation_poste", "changement_poste"}:
            if current_position:
                current_position["date_fin"] = event_date
            if not new.get("intitule"):
                incomplete = True
            current_position = {"poste_id": new.get("poste_id"), "intitule": new.get("intitule"), "departement": new.get("departement"), "date_debut": event_date, "date_fin": None}
            positions.append(current_position)
        elif event.event_type == "fin_affectation":
            if current_position:
                current_position["date_fin"] = event_date
                current_position = None
            else:
                incomplete = True
        elif event.event_type == "diplome_declare":
            degree_id = new.get("diplome_obtenu_id")
            if degree_id is None:
                incomplete = True
            else:
                if not new.get("intitule") or not new.get("etablissement"):
                    incomplete = True
                degrees[degree_id] = {"id": degree_id, "intitule": new.get("intitule"), "diplome_id": new.get("diplome_id"), "date_obtention": new.get("date_obtention", event_date), "etablissement": new.get("etablissement"), "statut": "declare"}
        elif event.event_type in {"diplome_verifie", "diplome_rejete", "diplome_revalidation_requise"}:
            degree = degrees.get(new.get("diplome_obtenu_id"))
            if degree:
                degree["statut"] = new.get("statut", degree["statut"])
            else:
                incomplete = True
        elif event.event_type == "titre_attribue":
            if not new.get("libelle"):
                incomplete = True
            titles.append({"titre_id": new.get("titre_id"), "libelle": new.get("libelle"), "date_attribution": event_date, "reference_decision": new.get("reference_decision"), "version_exigences": new.get("version_exigences")})
        events.append({"id": event.id, "date_effet": event_date, "date_saisie": event.recorded_at.isoformat(), "type": event.event_type, "auteur": username, "ancienne_valeur": old or None, "nouvelle_valeur": new or None})
    for position in positions:
        end = date.fromisoformat(position["date_fin"]) if position["date_fin"] else report_date
        position["duree_jours"] = max(0, (end - date.fromisoformat(position["date_debut"])).days)
    seniority = None
    if identity and identity.get("date_recrutement"):
        try:
            seniority = max(0, (report_date - date.fromisoformat(identity["date_recrutement"])).days)
        except ValueError:
            incomplete = True
    return {"date_rapport": report_date.isoformat(), "identite": identity, "postes": positions, "diplomes": list(degrees.values()), "titres": titles, "evenements": events, "anciennete_jours": seniority, "historique_incomplet": incomplete or identity is None}
