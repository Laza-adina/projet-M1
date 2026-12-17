# security.py
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserSession

password_hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(UserSession(user_id=user.id, token_hash=token_hash(token), expires_at=datetime.now(timezone.utc) + timedelta(hours=8)))
    db.commit()
    return token


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise.")
    session = db.scalar(select(UserSession).where(UserSession.token_hash == token_hash(credentials.credentials)))
    expires_at = session.expires_at if session else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    user = db.get(User, session.user_id) if session and expires_at > datetime.now(timezone.utc) else None
    if not user or not user.active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalide ou expirée.")
    return user


def personnel_editor(user: User = Depends(current_user)) -> User:
    if user.role not in {"administrateur", "gestionnaire_rh"}:
        raise HTTPException(status_code=403, detail="Droits insuffisants.")
    return user


def administrator(user: User = Depends(current_user)) -> User:
    if user.role != "administrateur":
        raise HTTPException(status_code=403, detail="Accès réservé à l’administration.")
    return user


def title_editor(user: User = Depends(current_user)) -> User:
    if user.role not in {"administrateur", "gestionnaire_rh", "responsable_titres"}:
        raise HTTPException(status_code=403, detail="Droits insuffisants.")
    return user


def validate_password(password: str) -> None:
    if len(password) < 12 or len(password) > 128 or not password.strip():
        raise HTTPException(status_code=422, detail="Le mot de passe doit contenir de 12 à 128 caractères et ne pas être vide.")
