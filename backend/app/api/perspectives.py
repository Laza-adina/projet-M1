# perspectives.py
from datetime import date
import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.personnel import active_personnel
from app.database import get_db
from app.models import Affectation, AttributionTitre, CareerEvent, Diplome, DiplomeObtenu, Personnel, Poste, Titre, User
from app.security import current_user
from app.services.prediction import date_limite, estimer_parcours

router = APIRouter(prefix="/personnel", tags=["Perspectives de carrière"])


@router.get("/{personnel_id}/perspectives")
def career_perspectives(personnel_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    person = active_personnel(db, personnel_id)
    today = date.today()
    position = db.execute(select(Affectation, Poste).join(Poste, Poste.id == Affectation.poste_id)
                          .where(Affectation.personnel_id == person.id, Affectation.date_fin.is_(None), Affectation.date_debut <= today)).first()
    titles = db.execute(select(AttributionTitre, Titre).join(Titre, Titre.id == AttributionTitre.titre_id)
                        .where(AttributionTitre.personnel_id == person.id, AttributionTitre.date_attribution <= today)
                        .order_by(AttributionTitre.date_attribution, AttributionTitre.id)).all()
    degrees = db.execute(select(DiplomeObtenu, Diplome).join(Diplome, Diplome.id == DiplomeObtenu.diplome_id)
                         .where(DiplomeObtenu.personnel_id == person.id, DiplomeObtenu.statut == "verifie",
                                DiplomeObtenu.date_obtention <= today, DiplomeObtenu.date_verification <= today)
                         .order_by(DiplomeObtenu.date_obtention, DiplomeObtenu.id)).all()
    estimation = {"disponible": False, "probabilite": None, "trajectoires": [], "motif": "Aucun titre actuel enregistré."}
    inactive_statuses = {"inactif", "inactive", "retraité", "retraitée", "retraite"}
    if person.statut.strip().casefold() in inactive_statuses:
        estimation["motif"] = "Les perspectives futures sont réservées aux personnels actifs ; les parcours terminés restent utilisables pour les comparaisons."
    elif titles:
        derniere_date = titles[-1].AttributionTitre.date_attribution
        if sum(1 for award, _ in titles if award.date_attribution == derniere_date) > 1:
            estimation["motif"] = "Plusieurs titres ont été attribués à la même date : le titre actuel ne peut pas être déterminé."
        elif not degrees:
            estimation["motif"] = "Un diplôme vérifié est nécessaire pour constituer un groupe comparable."
        else:
            rows = db.execute(select(AttributionTitre.personnel_id, AttributionTitre.date_attribution, Titre.id, Titre.libelle)
                              .join(Titre, Titre.id == AttributionTitre.titre_id)
                              .join(Personnel, Personnel.id == AttributionTitre.personnel_id)
                              .where(Personnel.archived.is_(False), AttributionTitre.date_attribution <= today)).all()
            parcours, libelles = {}, {}
            for personnel_id, date_attribution, titre_id, libelle in rows:
                parcours.setdefault(personnel_id, []).append((date_attribution, titre_id))
                libelles[titre_id] = libelle
            inactive = db.execute(select(Personnel.id, Personnel.statut).where(Personnel.archived.is_(False))).all()
            fins_suivi = {person_id: None for person_id, statut in inactive if statut.strip().casefold() in inactive_statuses}
            if fins_suivi:
                events = db.scalars(select(CareerEvent).where(CareerEvent.personnel_id.in_(fins_suivi), CareerEvent.event_type == "modification", CareerEvent.effective_date <= today)
                                    .order_by(CareerEvent.effective_date.desc(), CareerEvent.id.desc())).all()
                for event in events:
                    if fins_suivi[event.personnel_id] is not None:
                        continue
                    try:
                        value = json.loads(event.new_value or "{}")
                    except (TypeError, ValueError):
                        continue
                    if isinstance(value, dict) and str(value.get("statut", "")).strip().casefold() in inactive_statuses:
                        fins_suivi[event.personnel_id] = event.effective_date
            seniority = today.year - derniere_date.year
            if date_limite(derniere_date, seniority) > today:
                seniority -= 1
            comparison_seniority = min(seniority, 3)
            required_ids = {degree.id for _, degree in degrees}
            degree_rows = db.execute(select(DiplomeObtenu.personnel_id, DiplomeObtenu.diplome_id, DiplomeObtenu.date_obtention, DiplomeObtenu.date_verification)
                                     .where(DiplomeObtenu.statut == "verifie", DiplomeObtenu.diplome_id.in_(required_ids),
                                            DiplomeObtenu.date_verification.is_not(None))).all()
            comparable_degrees = {}
            for personnel_id, diplome_id, obtained_on, verified_on in degree_rows:
                comparable_degrees.setdefault(personnel_id, []).append((diplome_id, max(obtained_on, verified_on)))
            estimation = estimer_parcours(parcours, person.id, titles[-1].Titre.id, today, fins_suivi=fins_suivi,
                                          anciennete_comparaison=comparison_seniority, diplomes=comparable_degrees, diplomes_requis=required_ids)
            for trajectoire in estimation["trajectoires"]:
                trajectoire["titre"] = libelles[trajectoire["titre_id"]]
            estimation["titre_actuel"] = titles[-1].Titre.libelle
            estimation["anciennete_actuelle"] = seniority
            estimation["diplomes_comparaison"] = sorted({degree.intitule for _, degree in degrees})
    return {
        "date_situation": today.isoformat(),
        "personnel": {"id": person.id, "matricule": person.matricule, "nom": person.nom, "prenoms": person.prenoms},
        "poste_actuel": {"intitule": position.Poste.intitule, "departement": position.Poste.departement,
                          "date_debut": position.Affectation.date_debut.isoformat()} if position else None,
        "titres_detenus": [{"libelle": title.libelle, "date_attribution": award.date_attribution.isoformat()} for award, title in titles],
        "diplomes_verifies": [{"intitule": degree.intitule, "date_obtention": record.date_obtention.isoformat()} for record, degree in degrees],
        "estimation": estimation,
    }
