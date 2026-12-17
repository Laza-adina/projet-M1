# poste_exigences.py
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Poste, PosteTitreRequis, SecurityEvent, Titre, User
from app.security import administrator, current_user

router = APIRouter(prefix="/postes", tags=["Exigences des postes"])


class ExigencesPosteInput(BaseModel):
    titre_ids: list[int] = Field(max_length=100)


def poste_actif(db, poste_id, lock=False):
    statement = select(Poste).where(Poste.id == poste_id, Poste.archived.is_(False))
    if lock:
        statement = statement.with_for_update()
    poste = db.scalar(statement)
    if not poste:
        raise HTTPException(status_code=404, detail="Poste introuvable.")
    return poste


def exigences(db, poste_id):
    return db.scalars(select(Titre).join(PosteTitreRequis, PosteTitreRequis.titre_id == Titre.id)
                      .where(PosteTitreRequis.poste_id == poste_id).order_by(Titre.libelle, Titre.id)).all()


def response(titres):
    return {"titres": [{"id": titre.id, "code": titre.code, "libelle": titre.libelle} for titre in titres]}


@router.get("/{poste_id}/exigences")
def list_requirements(poste_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    poste_actif(db, poste_id)
    return response(exigences(db, poste_id))


@router.put("/{poste_id}/exigences")
def set_requirements(poste_id: int, payload: ExigencesPosteInput, actor: User = Depends(administrator), db: Session = Depends(get_db)):
    poste_actif(db, poste_id, lock=True)
    ids = set(payload.titre_ids)
    if len(ids) != len(payload.titre_ids) or any(titre_id <= 0 for titre_id in ids):
        raise HTTPException(status_code=422, detail="Les titres doivent être valides et ne pas être répétés.")
    titres = db.scalars(select(Titre).where(Titre.id.in_(ids), Titre.archived.is_(False)).order_by(Titre.libelle, Titre.id)).all()
    if len(titres) != len(ids):
        raise HTTPException(status_code=422, detail="Un titre sélectionné est introuvable ou archivé.")
    avant = [titre.id for titre in exigences(db, poste_id)]
    db.execute(delete(PosteTitreRequis).where(PosteTitreRequis.poste_id == poste_id))
    db.add_all([PosteTitreRequis(poste_id=poste_id, titre_id=titre_id) for titre_id in ids])
    db.add(SecurityEvent(actor_id=actor.id, username=actor.username, action="modification_exigences_poste",
                         details=json.dumps({"poste_id": poste_id, "avant": avant, "apres": sorted(ids)}, ensure_ascii=False)))
    db.commit()
    return response(titres)
