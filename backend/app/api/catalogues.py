# catalogues.py
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Affectation, Diplome, Poste, Titre, User
from app.security import current_user, personnel_editor, title_editor
from app.services.identifiants import prochain_identifiant

router = APIRouter(tags=["Catalogues"])


class CatalogueInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    code: str | None = Field(default=None, min_length=1, max_length=60)


class TitreInput(CatalogueInput):
    libelle: str = Field(min_length=1, max_length=150)
    description: str = ""
    rang: int = Field(default=0, ge=0)


class PosteInput(CatalogueInput):
    intitule: str = Field(min_length=1, max_length=150)
    description: str = ""
    departement: str = Field(min_length=1, max_length=150)
    niveau: str = Field(default="", max_length=100)
    capacite: int = Field(default=1, ge=1)


class DiplomeInput(CatalogueInput):
    intitule: str = Field(min_length=1, max_length=150)
    niveau: str = Field(min_length=1, max_length=100)
    domaine: str = Field(default="", max_length=150)


def register_catalogue(path, model, schema):
    editor = title_editor if model is Titre else personnel_editor

    def serialize(record):
        return {column.name: getattr(record, column.name) for column in model.__table__.columns}

    def get_active(db, record_id):
        record = db.get(model, record_id)
        if not record or record.archived:
            raise HTTPException(status_code=404, detail="Élément introuvable.")
        return record

    def save(db):
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=409, detail="Ce code existe déjà.")

    def list_items(user: User = Depends(current_user), db: Session = Depends(get_db)):
        return [serialize(item) for item in db.scalars(select(model).where(model.archived.is_(False)).order_by(model.code)).all()]

    def create_item(payload: schema, user: User = Depends(editor), db: Session = Depends(get_db)):
        data = payload.model_dump()
        if not data["code"]:
            if model not in (Diplome, Poste):
                raise HTTPException(status_code=422, detail="Le code du titre est obligatoire.")
            data["code"] = prochain_identifiant(db, "DI" if model is Diplome else "PO", model.code)
        record = model(**data)
        db.add(record)
        save(db)
        db.refresh(record)
        return serialize(record)

    def get_item(record_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
        return serialize(get_active(db, record_id))

    def update_item(record_id: int, payload: schema, user: User = Depends(editor), db: Session = Depends(get_db)):
        record = db.scalar(select(model).where(model.id == record_id).with_for_update())
        if not record or record.archived:
            raise HTTPException(status_code=404, detail="Élément introuvable.")
        if model is Poste:
            occupants = db.scalar(select(func.count()).select_from(Affectation).where(Affectation.poste_id == record_id, Affectation.date_fin.is_(None)))
            if payload.capacite < occupants:
                raise HTTPException(status_code=409, detail="La capacité ne peut pas être inférieure au nombre d’occupants.")
        for key, value in payload.model_dump().items():
            if key == "code" and value is None:
                continue
            setattr(record, key, value)
        save(db)
        return serialize(record)

    router.add_api_route(path, list_items, methods=["GET"], name=f"list_{path}")
    router.add_api_route(path, create_item, methods=["POST"], status_code=201, name=f"create_{path}")
    router.add_api_route(path + "/{record_id}", get_item, methods=["GET"], name=f"get_{path}")
    router.add_api_route(path + "/{record_id}", update_item, methods=["PUT"], name=f"update_{path}")


register_catalogue("/titres", Titre, TitreInput)
register_catalogue("/postes", Poste, PosteInput)
register_catalogue("/diplomes", Diplome, DiplomeInput)
