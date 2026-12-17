# personnel.py
import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Affectation, AttributionTitre, CareerEvent, Personnel, Poste, Titre, User
from app.schemas import CareerEventView, PersonnelInput, PersonnelView
from app.services.identifiants import prochain_identifiant
from app.security import current_user, personnel_editor
from app.services.career_report import build_report

router = APIRouter(prefix="/personnel", tags=["Personnel"])


def active_personnel(db: Session, personnel_id: int) -> Personnel:
    record = db.get(Personnel, personnel_id)
    if not record or record.archived:
        raise HTTPException(status_code=404, detail="Personnel introuvable.")
    return record


def snapshot(record: Personnel) -> str:
    return json.dumps(PersonnelView.model_validate(record).model_dump(mode="json"), ensure_ascii=False)


def commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ce matricule existe déjà.")


@router.get("")
def list_personnel(q: str = "", offset: int = Query(default=0, ge=0), limit: int = Query(default=25, ge=1, le=100), user: User = Depends(current_user), db: Session = Depends(get_db)):
    conditions = [Personnel.archived.is_(False)]
    if q.strip():
        pattern = f"%{q.strip()}%"
        conditions.append(or_(Personnel.nom.ilike(pattern), Personnel.prenoms.ilike(pattern), Personnel.matricule.ilike(pattern)))
    count = db.scalar(select(func.count()).select_from(Personnel).where(*conditions))
    records = db.scalars(select(Personnel).where(*conditions).order_by(Personnel.nom, Personnel.prenoms, Personnel.id).offset(offset).limit(limit)).all()
    record_ids = [record.id for record in records]
    postes = dict(db.execute(select(Affectation.personnel_id, Poste.intitule).join(Poste, Poste.id == Affectation.poste_id)
                             .where(Affectation.personnel_id.in_(record_ids), Affectation.date_fin.is_(None))).all())
    title_rows = db.execute(select(AttributionTitre.personnel_id, Titre.libelle).join(Titre, Titre.id == AttributionTitre.titre_id)
                            .where(AttributionTitre.personnel_id.in_(record_ids), AttributionTitre.date_attribution <= date.today())
                            .order_by(Titre.libelle, Titre.id)).all()
    titles_by_person = {}
    for personnel_id, libelle in title_rows:
        titles_by_person.setdefault(personnel_id, []).append(libelle)
    items = []
    for record in records:
        item = PersonnelView.model_validate(record).model_dump(mode="json")
        item["poste_actuel"] = postes.get(record.id)
        item["titres_detenus"] = titles_by_person.get(record.id, [])
        items.append(item)
    return {"items": items, "total": count, "offset": offset, "limit": limit}


@router.post("", response_model=PersonnelView, status_code=201)
def create_personnel(payload: PersonnelInput, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    data = payload.model_dump()
    if not data["matricule"]:
        data["matricule"] = prochain_identifiant(db, "PE", Personnel.matricule)
    record = Personnel(**data)
    db.add(record)
    try:
        db.flush()
        db.add(CareerEvent(personnel_id=record.id, actor_id=user.id, event_type="creation", effective_date=date.today(), new_value=snapshot(record)))
        commit(db)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ce matricule existe déjà.")
    return record


@router.get("/{personnel_id}", response_model=PersonnelView)
def get_personnel(personnel_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return active_personnel(db, personnel_id)


@router.put("/{personnel_id}", response_model=PersonnelView)
def update_personnel(personnel_id: int, payload: PersonnelInput, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    record = active_personnel(db, personnel_id)
    before = snapshot(record)
    for key, value in payload.model_dump().items():
        if key == "matricule" and value is None:
            continue
        setattr(record, key, value)
    db.add(CareerEvent(personnel_id=record.id, actor_id=user.id, event_type="modification", previous_value=before, new_value=snapshot(record)))
    commit(db)
    return record


@router.delete("/{personnel_id}", status_code=204)
def archive_personnel(personnel_id: int, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    record = db.scalar(select(Personnel).where(Personnel.id == personnel_id).with_for_update())
    if not record or record.archived:
        raise HTTPException(status_code=404, detail="Personnel introuvable.")
    if db.scalar(select(Affectation.id).where(Affectation.personnel_id == personnel_id, Affectation.date_fin.is_(None))):
        raise HTTPException(status_code=409, detail="Retirez l’affectation active avant d’archiver ce dossier.")
    before = snapshot(record)
    record.archived = True
    db.add(CareerEvent(personnel_id=record.id, actor_id=user.id, event_type="archivage", previous_value=before, new_value=snapshot(record)))
    commit(db)
    return Response(status_code=204)


@router.get("/{personnel_id}/history", response_model=list[CareerEventView])
def personnel_history(personnel_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Personnel, personnel_id):
        raise HTTPException(status_code=404, detail="Personnel introuvable.")
    return db.scalars(select(CareerEvent).where(CareerEvent.personnel_id == personnel_id).order_by(CareerEvent.recorded_at, CareerEvent.id)).all()


@router.get("/{personnel_id}/rapport")
def career_report(personnel_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Personnel, personnel_id):
        raise HTTPException(status_code=404, detail="Personnel introuvable.")
    rows = db.execute(select(CareerEvent, User.username).join(User, User.id == CareerEvent.actor_id)
                      .where(CareerEvent.personnel_id == personnel_id)
                      .order_by(CareerEvent.effective_date, CareerEvent.recorded_at, CareerEvent.id)).all()
    return build_report(rows, date.today())
