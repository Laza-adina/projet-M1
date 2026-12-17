# affectations.py
import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Affectation, AttributionTitre, CareerEvent, Diplome, DiplomeObtenu, Personnel, Poste, PosteDiplomeRequis, PosteTitreRequis, Titre, User
from app.security import current_user, personnel_editor

router = APIRouter(tags=["Affectations"])


class AffectationInput(BaseModel):
    poste_id: int = Field(gt=0)
    date_effet: date


class FinAffectationInput(BaseModel):
    date_effet: date


def verrouiller_personnel(db, personnel_id):
    personnel = db.scalar(select(Personnel).where(Personnel.id == personnel_id).with_for_update())
    if not personnel or personnel.archived:
        raise HTTPException(status_code=404, detail="Personnel introuvable.")
    return personnel


def verifier_date(date_effet):
    if date_effet != date.today():
        raise HTTPException(status_code=422, detail="Pour le moment, seules les affectations à la date du jour sont prises en charge.")


def evenement(db, personnel_id, user, event_type, date_effet, ancien, nouveau):
    db.add(CareerEvent(personnel_id=personnel_id, actor_id=user.id, event_type=event_type, effective_date=date_effet,
                       previous_value=json.dumps(ancien, ensure_ascii=False) if ancien else None,
                       new_value=json.dumps(nouveau, ensure_ascii=False) if nouveau else None))


def afficher(row, poste):
    return {"id": row.id, "personnel_id": row.personnel_id, "poste_id": row.poste_id,
            "code": poste.code, "intitule": poste.intitule, "departement": poste.departement,
            "date_debut": row.date_debut, "date_fin": row.date_fin}


@router.get("/personnel/{personnel_id}/affectations")
def list_affectations(personnel_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Personnel, personnel_id):
        raise HTTPException(status_code=404, detail="Personnel introuvable.")
    rows = db.execute(select(Affectation, Poste).join(Poste, Poste.id == Affectation.poste_id)
                      .where(Affectation.personnel_id == personnel_id).order_by(Affectation.date_debut.desc(), Affectation.id.desc())).all()
    return [afficher(affectation, poste) for affectation, poste in rows]


@router.post("/personnel/{personnel_id}/affectations", status_code=201)
def assigner(personnel_id: int, payload: AffectationInput, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    verifier_date(payload.date_effet)
    personnel = verrouiller_personnel(db, personnel_id)
    if payload.date_effet < personnel.date_recrutement:
        raise HTTPException(status_code=422, detail="La date d’effet précède le recrutement.")
    poste = db.scalar(select(Poste).where(Poste.id == payload.poste_id).with_for_update())
    if not poste or poste.archived:
        raise HTTPException(status_code=404, detail="Poste introuvable ou archivé.")
    requis = db.scalars(select(Titre).join(PosteTitreRequis, PosteTitreRequis.titre_id == Titre.id)
                        .where(PosteTitreRequis.poste_id == poste.id).order_by(Titre.libelle, Titre.id)).all()
    titres_detenus = set(db.scalars(select(AttributionTitre.titre_id).where(
        AttributionTitre.personnel_id == personnel_id, AttributionTitre.date_attribution <= payload.date_effet)).all())
    manquants = [{"id": titre.id, "code": titre.code, "libelle": titre.libelle} for titre in requis if titre.id not in titres_detenus]
    if manquants:
        raise HTTPException(status_code=422, detail={"message": "Titres requis non détenus.", "titres_manquants": manquants})
    diplomes_requis = db.scalars(select(Diplome).join(PosteDiplomeRequis, PosteDiplomeRequis.diplome_id == Diplome.id)
                                .where(PosteDiplomeRequis.poste_id == poste.id).order_by(Diplome.intitule)).all()
    diplomes_valides = set(db.scalars(select(DiplomeObtenu.diplome_id).where(
        DiplomeObtenu.personnel_id == personnel_id, DiplomeObtenu.statut == "verifie",
        DiplomeObtenu.date_obtention <= payload.date_effet, DiplomeObtenu.date_verification <= payload.date_effet).with_for_update()).all())
    diplomes_manquants = [{"id": diplome.id, "code": diplome.code, "intitule": diplome.intitule} for diplome in diplomes_requis if diplome.id not in diplomes_valides]
    if diplomes_manquants:
        raise HTTPException(status_code=422, detail={"message": "Diplômes requis non validés.", "diplomes_manquants": diplomes_manquants})
    active = db.scalar(select(Affectation).where(Affectation.personnel_id == personnel_id, Affectation.date_fin.is_(None)).with_for_update())
    if active and active.poste_id == poste.id:
        raise HTTPException(status_code=409, detail="Cette personne occupe déjà ce poste.")
    occupants = db.scalar(select(func.count()).select_from(Affectation).where(Affectation.poste_id == poste.id, Affectation.date_fin.is_(None)))
    if occupants >= poste.capacite:
        raise HTTPException(status_code=409, detail="La capacité du poste est atteinte.")
    ancien_poste = db.get(Poste, active.poste_id) if active else None
    ancien = {"poste_id": active.poste_id, "intitule": ancien_poste.intitule, "departement": ancien_poste.departement} if active else None
    if active:
        if payload.date_effet < active.date_debut:
            raise HTTPException(status_code=422, detail="La date précède l’affectation actuelle.")
        active.date_fin = payload.date_effet
        db.flush()
    record = Affectation(personnel_id=personnel_id, poste_id=poste.id, date_debut=payload.date_effet, auteur_id=user.id)
    db.add(record)
    evenement(db, personnel_id, user, "changement_poste" if active else "affectation_poste", payload.date_effet, ancien, {"poste_id": poste.id, "intitule": poste.intitule, "departement": poste.departement})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Une affectation active existe déjà.")
    return afficher(record, poste)


@router.post("/personnel/{personnel_id}/affectations/fin")
def retirer(personnel_id: int, payload: FinAffectationInput, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    verifier_date(payload.date_effet)
    verrouiller_personnel(db, personnel_id)
    active = db.scalar(select(Affectation).where(Affectation.personnel_id == personnel_id, Affectation.date_fin.is_(None)).with_for_update())
    if not active:
        raise HTTPException(status_code=404, detail="Aucune affectation active.")
    if payload.date_effet < active.date_debut:
        raise HTTPException(status_code=422, detail="La date précède l’affectation actuelle.")
    active.date_fin = payload.date_effet
    poste = db.get(Poste, active.poste_id)
    evenement(db, personnel_id, user, "fin_affectation", payload.date_effet, {"poste_id": active.poste_id, "intitule": poste.intitule, "departement": poste.departement}, None)
    db.commit()
    return {"id": active.id, "date_fin": active.date_fin}
