# users.py
import json
from typing import Literal

from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SecurityEvent, User, UserSession
from app.security import administrator, current_user, password_hasher, validate_password

router = APIRouter(tags=["Utilisateurs"])
Role = Literal["administrateur", "gestionnaire_rh", "responsable_titres", "consultation"]


class UserCreate(BaseModel):
    username: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=12, max_length=128)
    role: Role

    @field_validator("username", mode="before")
    @classmethod
    def trim_username(cls, value):
        return value.strip() if isinstance(value, str) else value


class UserUpdate(BaseModel):
    role: Role
    active: bool


class PasswordInput(BaseModel):
    password: str = Field(min_length=12, max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=12, max_length=128)


def audit(db, action, actor, target, details=None):
    db.add(SecurityEvent(actor_id=actor.id if actor else None, subject_id=target.id if target else None,
                         username=target.username if target else None, action=action,
                         details=json.dumps(details, ensure_ascii=False) if details else None))


def view(user):
    return {"id": user.id, "identifiant": f"USER-{user.id:03d}", "username": user.username, "role": user.role, "active": user.active}


def target_user(db, user_id):
    target = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if not target:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    return target


@router.get("/users")
def list_users(q: str = "", offset: int = Query(default=0, ge=0), limit: int = Query(default=25, ge=1, le=100), actor: User = Depends(administrator), db: Session = Depends(get_db)):
    conditions = [User.username.ilike(f"%{q.strip()}%")] if q.strip() else []
    total = db.scalar(select(func.count()).select_from(User).where(*conditions))
    users = db.scalars(select(User).where(*conditions).order_by(User.username, User.id).offset(offset).limit(limit)).all()
    return {"items": [view(user) for user in users], "total": total, "offset": offset, "limit": limit}


@router.post("/users", status_code=201)
def create_user(payload: UserCreate, actor: User = Depends(administrator), db: Session = Depends(get_db)):
    validate_password(payload.password)
    user = User(username=payload.username, password_hash=password_hasher.hash(payload.password), role=payload.role, active=True)
    db.add(user)
    try:
        db.flush()
        audit(db, "creation_utilisateur", actor, user, {"role": user.role})
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Cet identifiant existe déjà.")
    return view(user)


@router.put("/users/{user_id}")
def update_user(user_id: int, payload: UserUpdate, actor: User = Depends(administrator), db: Session = Depends(get_db)):
    administrators = db.scalars(select(User).where(User.role == "administrateur", User.active.is_(True)).order_by(User.id).with_for_update()).all()
    db.refresh(actor)
    if not actor.active or actor.role != "administrateur":
        raise HTTPException(status_code=403, detail="Accès réservé à l’administration.")
    target = target_user(db, user_id)
    if target.id == actor.id and (not payload.active or payload.role != "administrateur"):
        raise HTTPException(status_code=409, detail="Vous ne pouvez pas désactiver ou retirer votre propre rôle administrateur.")
    if target.active and target.role == "administrateur" and (not payload.active or payload.role != "administrateur") and len(administrators) <= 1:
        raise HTTPException(status_code=409, detail="Au moins un administrateur actif est nécessaire.")
    before = {"role": target.role, "active": target.active}
    target.role, target.active = payload.role, payload.active
    if before != {"role": target.role, "active": target.active}:
        db.execute(delete(UserSession).where(UserSession.user_id == target.id))
        audit(db, "modification_utilisateur", actor, target, {"avant": before, "apres": {"role": target.role, "active": target.active}})
    db.commit()
    return view(target)


@router.post("/users/{user_id}/reset-password")
def reset_password(user_id: int, payload: PasswordInput, actor: User = Depends(administrator), db: Session = Depends(get_db)):
    if user_id == actor.id:
        raise HTTPException(status_code=409, detail="Utilisez le changement de mot de passe de votre profil.")
    validate_password(payload.password)
    target = target_user(db, user_id)
    target.password_hash = password_hasher.hash(payload.password)
    db.execute(delete(UserSession).where(UserSession.user_id == target.id))
    audit(db, "reinitialisation_mot_de_passe", actor, target)
    db.commit()
    return {"message": "Mot de passe réinitialisé ; les sessions ont été révoquées."}


@router.get("/users/me")
def profile(actor: User = Depends(current_user)):
    return view(actor)


@router.post("/users/me/password")
def change_password(payload: PasswordChange, actor: User = Depends(current_user), db: Session = Depends(get_db)):
    target = target_user(db, actor.id)
    try:
        valid = password_hasher.verify(target.password_hash, payload.current_password)
    except (VerifyMismatchError, InvalidHashError):
        valid = False
    if not valid:
        audit(db, "changement_mot_de_passe_refuse", actor, target)
        db.commit()
        raise HTTPException(status_code=400, detail="Mot de passe actuel incorrect.")
    validate_password(payload.new_password)
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=422, detail="Le nouveau mot de passe doit être différent.")
    target.password_hash = password_hasher.hash(payload.new_password)
    db.execute(delete(UserSession).where(UserSession.user_id == target.id))
    audit(db, "changement_mot_de_passe", actor, target)
    db.commit()
    return {"message": "Mot de passe modifié ; reconnectez-vous."}


@router.get("/security-events")
def security_events(offset: int = Query(default=0, ge=0), limit: int = Query(default=50, ge=1, le=100), actor: User = Depends(administrator), db: Session = Depends(get_db)):
    total = db.scalar(select(func.count()).select_from(SecurityEvent))
    events = db.scalars(select(SecurityEvent).order_by(SecurityEvent.occurred_at.desc(), SecurityEvent.id.desc()).offset(offset).limit(limit)).all()
    return {"items": [{"id": event.id, "actor_id": event.actor_id, "subject_id": event.subject_id, "username": event.username,
                       "action": event.action, "occurred_at": event.occurred_at, "details": event.details} for event in events], "total": total, "offset": offset, "limit": limit}


@router.get("/permissions")
def permissions(actor: User = Depends(current_user)):
    roles = ["administrateur", "gestionnaire_rh", "responsable_titres", "consultation"]
    all_roles = roles
    editors = ["administrateur", "gestionnaire_rh"]
    title_editors = ["administrateur", "gestionnaire_rh", "responsable_titres"]
    return {"roles": roles, "resources": [
        {"resource": "Personnel et affectations", "consulter": all_roles, "modifier": editors},
        {"resource": "Postes et catalogue des diplômes", "consulter": all_roles, "modifier": editors},
        {"resource": "Conditions des postes", "consulter": all_roles, "modifier": ["administrateur"]},
        {"resource": "Diplômes obtenus", "consulter": all_roles, "modifier": editors},
        {"resource": "Validation des diplômes", "consulter": all_roles, "modifier": ["administrateur"]},
        {"resource": "Pièces justificatives", "consulter": editors, "modifier": editors},
        {"resource": "Titres, exigences et attributions", "consulter": all_roles, "modifier": title_editors},
        {"resource": "Comptes utilisateurs", "consulter": ["administrateur"], "modifier": ["administrateur"]},
        {"resource": "Journal de sécurité", "consulter": ["administrateur"], "modifier": []},
    ]}
