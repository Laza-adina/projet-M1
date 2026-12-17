# dashboard.py
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Affectation, AttributionTitre, CareerEvent, Diplome, DiplomeObtenu, Personnel, Poste, Titre, User
from app.security import current_user

router = APIRouter(prefix="/dashboard", tags=["Tableau de bord"])


def chart_data(rows):
    return [{"label": str(label), "value": count} for label, count in rows]


@router.get("")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    today = date.today()
    personnel_total = db.scalar(select(func.count()).select_from(Personnel).where(Personnel.archived.is_(False)))
    active_assignments = (Affectation.date_fin.is_(None), Affectation.date_debut <= today, Poste.archived.is_(False), Personnel.archived.is_(False))
    poste_count = db.scalar(select(func.count(func.distinct(Affectation.poste_id))).select_from(Affectation).join(Poste, Poste.id == Affectation.poste_id).join(Personnel, Personnel.id == Affectation.personnel_id).where(*active_assignments))
    personnel_actif = db.scalar(select(func.count(func.distinct(Affectation.personnel_id))).select_from(Affectation).join(Poste, Poste.id == Affectation.poste_id).join(Personnel, Personnel.id == Affectation.personnel_id).where(*active_assignments))
    capacity = db.scalar(select(func.coalesce(func.sum(Poste.capacite), 0)).where(Poste.archived.is_(False)))
    occupants = db.scalar(select(func.count()).select_from(Affectation).join(Poste, Poste.id == Affectation.poste_id).join(Personnel, Personnel.id == Affectation.personnel_id).where(*active_assignments))
    valid_titles = (AttributionTitre.date_attribution <= today, Personnel.archived.is_(False))
    titres = db.scalar(select(func.count()).select_from(AttributionTitre).join(Personnel, Personnel.id == AttributionTitre.personnel_id).where(*valid_titles))
    diplomes = db.scalar(select(func.count()).select_from(DiplomeObtenu).join(Personnel, Personnel.id == DiplomeObtenu.personnel_id).where(DiplomeObtenu.statut == "declare", Personnel.archived.is_(False)))

    by_position = db.execute(select(Poste.intitule, func.count()).select_from(Affectation).join(Poste, Poste.id == Affectation.poste_id).join(Personnel, Personnel.id == Affectation.personnel_id).where(*active_assignments).group_by(Poste.id, Poste.intitule).order_by(Poste.intitule, Poste.id)).all()
    by_title = db.execute(select(Titre.libelle, func.count()).select_from(AttributionTitre).join(Titre, Titre.id == AttributionTitre.titre_id).join(Personnel, Personnel.id == AttributionTitre.personnel_id).where(*valid_titles).group_by(Titre.id, Titre.libelle).order_by(Titre.libelle, Titre.id)).all()
    by_degree = db.execute(select(Diplome.niveau, func.count()).select_from(DiplomeObtenu).join(Diplome, Diplome.id == DiplomeObtenu.diplome_id).join(Personnel, Personnel.id == DiplomeObtenu.personnel_id).where(Personnel.archived.is_(False), DiplomeObtenu.statut == "verifie", DiplomeObtenu.date_verification <= today, DiplomeObtenu.date_obtention <= today).group_by(Diplome.niveau).order_by(Diplome.niveau)).all()
    recruitment_year = extract("year", Personnel.date_recrutement)
    recruitment = db.execute(select(recruitment_year, func.count()).where(Personnel.archived.is_(False), Personnel.date_recrutement <= today).group_by(recruitment_year).order_by(recruitment_year)).all()
    attribution_year = extract("year", AttributionTitre.date_attribution)
    attribution = db.execute(select(attribution_year, func.count()).select_from(AttributionTitre).join(Personnel, Personnel.id == AttributionTitre.personnel_id).where(*valid_titles).group_by(attribution_year).order_by(attribution_year)).all()
    recent = db.execute(select(CareerEvent, Personnel, User.username).join(Personnel, Personnel.id == CareerEvent.personnel_id).join(User, User.id == CareerEvent.actor_id).where(Personnel.archived.is_(False), CareerEvent.effective_date <= today).order_by(CareerEvent.recorded_at.desc(), CareerEvent.id.desc()).limit(8)).all()
    charts = {
        "postes": chart_data(by_position), "titres": chart_data(by_title), "diplomes": chart_data(by_degree),
        "recrutements": chart_data([(int(year), count) for year, count in recruitment]), "attributions": chart_data([(int(year), count) for year, count in attribution]),
        "occupation": [{"label": "Places occupées", "value": occupants}, {"label": "Places vacantes", "value": max(0, capacity - occupants)}],
    }
    activity = [{"date": event.recorded_at.isoformat(), "type": event.event_type,
                 "personnel": f"{person.nom} {person.prenoms}", "auteur": username} for event, person, username in recent]
    return {"personnel_total": personnel_total, "personnel_affecte": personnel_actif, "postes_occupes": poste_count,
            "places_vacantes": max(0, capacity - occupants), "titres_attribues": titres, "diplomes_a_verifier": diplomes,
            "graphiques": charts, "activites_recentes": activity}
