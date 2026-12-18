# attributions.py
import json
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.personnel import active_personnel
from app.database import get_db
from app.models import AttributionTitre, CareerEvent, Diplome, DiplomeObtenu, ExigenceDiplome, PieceJustificative, Titre, User, VersionExigences
from app.security import administrator, current_user, personnel_editor, title_editor

router = APIRouter(tags=["Diplômes et attributions"])


class DiplomeObtenuInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    diplome_id: int = Field(gt=0)
    date_obtention: date
    etablissement: str = Field(default="", max_length=150)
    pays: str = Field(default="", max_length=100)
    mention: str = Field(default="", max_length=100)


class VerificationInput(BaseModel):
    statut: Literal["verifie", "rejete"]
    motif: str = Field(default="", max_length=1000)


class ExigencesInput(BaseModel):
    diplome_ids: list[int] = Field(max_length=100)
    date_effet: date
    confirmer_sans_diplome: bool = False


class AttributionInput(BaseModel):
    personnel_id: int = Field(gt=0)
    titre_id: int = Field(gt=0)
    date_attribution: date
    reference_decision: str = Field(min_length=1, max_length=150)


def event(db, personnel_id, user, event_type, effective_date, payload):
    db.add(CareerEvent(personnel_id=personnel_id, actor_id=user.id, event_type=event_type, effective_date=effective_date, new_value=json.dumps(payload, ensure_ascii=False, default=str)))


def get_titre(db, titre_id):
    titre = db.scalar(select(Titre).where(Titre.id == titre_id, Titre.archived.is_(False)).with_for_update())
    if not titre:
        raise HTTPException(status_code=404, detail="Titre introuvable.")
    return titre


def current_version(db, titre_id, effective_date):
    return db.scalar(select(VersionExigences).where(VersionExigences.titre_id == titre_id, VersionExigences.date_effet <= effective_date).order_by(VersionExigences.date_effet.desc(), VersionExigences.version.desc()).limit(1))


def check_eligibility(db, personnel_id, titre_id, effective_date):
    active_personnel(db, personnel_id)
    get_titre(db, titre_id)
    version = current_version(db, titre_id, effective_date)
    if not version:
        raise HTTPException(status_code=409, detail="Aucune règle d’éligibilité n’est définie pour cette date.")
    requirements = db.scalars(select(Diplome).join(ExigenceDiplome, ExigenceDiplome.diplome_id == Diplome.id).where(ExigenceDiplome.version_id == version.id)).all()
    obtained = set(db.scalars(select(DiplomeObtenu.diplome_id).where(DiplomeObtenu.personnel_id == personnel_id, DiplomeObtenu.statut == "verifie", DiplomeObtenu.date_obtention <= effective_date, DiplomeObtenu.date_verification <= effective_date).with_for_update()).all())
    missing = [{"id": item.id, "code": item.code, "intitule": item.intitule} for item in requirements if item.id not in obtained]
    already = db.scalar(select(AttributionTitre.id).where(AttributionTitre.personnel_id == personnel_id, AttributionTitre.titre_id == titre_id)) is not None
    return version, missing, already


@router.post("/personnel/{personnel_id}/diplomes", status_code=201)
def add_degree(personnel_id: int, payload: DiplomeObtenuInput, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    active_personnel(db, personnel_id)
    degree = db.get(Diplome, payload.diplome_id)
    if not degree or degree.archived:
        raise HTTPException(status_code=404, detail="Diplôme introuvable.")
    if payload.date_obtention > date.today():
        raise HTTPException(status_code=422, detail="La date d’obtention ne peut pas être future.")
    record = DiplomeObtenu(personnel_id=personnel_id, **payload.model_dump())
    db.add(record)
    try:
        db.flush()
        event(db, personnel_id, user, "diplome_declare", payload.date_obtention, {"diplome_id": record.diplome_id, "diplome_obtenu_id": record.id, "intitule": degree.intitule, "date_obtention": record.date_obtention, "etablissement": record.etablissement, "pays": record.pays, "mention": record.mention, "statut": record.statut})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ce diplôme est déjà enregistré pour cette date.")
    return {"id": record.id, "statut": record.statut}


@router.get("/personnel/{personnel_id}/diplomes")
def list_degrees(personnel_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    active_personnel(db, personnel_id)
    rows = db.execute(select(DiplomeObtenu, Diplome).join(Diplome, Diplome.id == DiplomeObtenu.diplome_id).where(DiplomeObtenu.personnel_id == personnel_id)).all()
    return [{"id": record.id, "diplome_id": degree.id, "intitule": degree.intitule, "date_obtention": record.date_obtention, "etablissement": record.etablissement, "pays": record.pays, "mention": record.mention, "statut": record.statut, "motif": record.verification_motif} for record, degree in rows]


@router.post("/diplomes-obtenus/{record_id}/verification")
def verify_degree(record_id: int, payload: VerificationInput, user: User = Depends(administrator), db: Session = Depends(get_db)):
    record = db.scalar(select(DiplomeObtenu).where(DiplomeObtenu.id == record_id).with_for_update())
    if not record:
        raise HTTPException(status_code=404, detail="Diplôme obtenu introuvable.")
    if record.statut != "declare":
        raise HTTPException(status_code=409, detail="Ce diplôme a déjà été traité.")
    if payload.statut == "verifie" and not db.scalar(select(PieceJustificative.id).where(PieceJustificative.diplome_obtenu_id == record.id, PieceJustificative.active.is_(True))):
        raise HTTPException(status_code=422, detail="Une pièce justificative est nécessaire pour valider le diplôme.")
    if payload.statut == "rejete" and not payload.motif.strip():
        raise HTTPException(status_code=422, detail="Le motif de rejet est obligatoire.")
    record.statut = payload.statut
    record.date_verification = date.today()
    record.verification_motif = payload.motif.strip() or None
    event(db, record.personnel_id, user, "diplome_" + payload.statut, date.today(), {"diplome_obtenu_id": record.id, "statut": record.statut, "motif": record.verification_motif})
    db.commit()
    return {"id": record.id, "statut": record.statut}


@router.put("/titres/{titre_id}/exigences", status_code=201)
def set_requirements(titre_id: int, payload: ExigencesInput, user: User = Depends(title_editor), db: Session = Depends(get_db)):
    get_titre(db, titre_id)
    degree_ids = set(payload.diplome_ids)
    if len(degree_ids) != len(payload.diplome_ids):
        raise HTTPException(status_code=422, detail="Un diplôme ne peut être exigé deux fois.")
    if not degree_ids and (not payload.confirmer_sans_diplome or user.role != "administrateur"):
        raise HTTPException(status_code=403, detail="Seul un administrateur peut confirmer un titre sans diplôme exigé.")
    degrees = db.scalars(select(Diplome).where(Diplome.id.in_(degree_ids), Diplome.archived.is_(False))).all()
    if len(degrees) != len(degree_ids):
        raise HTTPException(status_code=422, detail="Un diplôme exigé est introuvable ou archivé.")
    previous = db.scalar(select(func.max(VersionExigences.version)).where(VersionExigences.titre_id == titre_id)) or 0
    version = VersionExigences(titre_id=titre_id, version=previous + 1, date_effet=payload.date_effet, auteur_id=user.id)
    db.add(version)
    db.flush()
    db.add_all([ExigenceDiplome(version_id=version.id, diplome_id=degree_id) for degree_id in degree_ids])
    db.commit()
    return {"id": version.id, "version": version.version, "date_effet": version.date_effet, "diplome_ids": sorted(degree_ids)}


@router.get("/titres/{titre_id}/exigences")
def get_requirements(titre_id: int, date_effet: date = Query(default_factory=date.today), user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_titre(db, titre_id)
    version = current_version(db, titre_id, date_effet)
    if not version:
        raise HTTPException(status_code=404, detail="Aucune exigence définie pour cette date.")
    ids = db.scalars(select(ExigenceDiplome.diplome_id).where(ExigenceDiplome.version_id == version.id)).all()
    return {"id": version.id, "version": version.version, "date_effet": version.date_effet, "diplome_ids": ids}


@router.get("/eligibilite")
def eligibility(personnel_id: int, titre_id: int, date_effet: date = Query(default_factory=date.today), user: User = Depends(current_user), db: Session = Depends(get_db)):
    version, missing, already = check_eligibility(db, personnel_id, titre_id, date_effet)
    return {"eligible": not missing and not already, "deja_attribue": already, "diplomes_manquants": missing, "version_exigences": version.version}


@router.post("/attributions", status_code=201)
def award(payload: AttributionInput, user: User = Depends(title_editor), db: Session = Depends(get_db)):
    if not payload.reference_decision.strip():
        raise HTTPException(status_code=422, detail="La référence de décision est obligatoire.")
    version, missing, already = check_eligibility(db, payload.personnel_id, payload.titre_id, payload.date_attribution)
    if already:
        raise HTTPException(status_code=409, detail="Ce titre est déjà attribué à cette personne.")
    if missing:
        event(db, payload.personnel_id, user, "attribution_refusee", payload.date_attribution, {"titre_id": payload.titre_id, "diplomes_manquants": missing})
        db.commit()
        raise HTTPException(status_code=422, detail={"message": "Conditions d’éligibilité non satisfaites.", "diplomes_manquants": missing})
    record = AttributionTitre(personnel_id=payload.personnel_id, titre_id=payload.titre_id, version_id=version.id, date_attribution=payload.date_attribution, reference_decision=payload.reference_decision.strip(), auteur_id=user.id)
    db.add(record)
    try:
        db.flush()
        event(db, payload.personnel_id, user, "titre_attribue", payload.date_attribution, {"titre_id": payload.titre_id, "libelle": db.get(Titre, payload.titre_id).libelle, "version_exigences": version.version, "reference_decision": record.reference_decision})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ce titre est déjà attribué à cette personne.")
    return {"id": record.id, "version_exigences": version.version}
