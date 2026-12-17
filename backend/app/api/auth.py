# auth.py
from datetime import datetime, timedelta, timezone

from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SecurityEvent, User, UserSession
from app.schemas import LoginRequest
from app.security import bearer, create_session, current_user, password_hasher, token_hash

router = APIRouter(prefix="/auth", tags=["Authentification"])
DUMMY_HASH = password_hasher.hash("mot-de-passe-inutilisable")


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username).with_for_update())
    now = datetime.now(timezone.utc)
    latest_success = db.scalar(select(func.max(SecurityEvent.occurred_at)).where(SecurityEvent.username == payload.username, SecurityEvent.action.in_(["connexion_reussie", "reinitialisation_mot_de_passe", "changement_mot_de_passe"])))
    start = now - timedelta(minutes=15)
    if latest_success:
        if latest_success.tzinfo is None:
            latest_success = latest_success.replace(tzinfo=timezone.utc)
        start = max(start, latest_success)
    failures = db.scalar(select(func.count()).select_from(SecurityEvent).where(SecurityEvent.username == payload.username,
                         SecurityEvent.action == "connexion_echouee", SecurityEvent.occurred_at >= start))
    try:
        valid = password_hasher.verify(user.password_hash if user else DUMMY_HASH, payload.password)
    except (VerifyMismatchError, InvalidHashError):
        valid = False
    if not valid or not user or not user.active or failures >= 5:
        db.add(SecurityEvent(subject_id=user.id if user else None, username=payload.username, action="connexion_echouee"))
        db.commit()
        raise HTTPException(status_code=401, detail="Connexion impossible. Vérifiez vos identifiants ou réessayez plus tard.")
    db.add(SecurityEvent(actor_id=user.id, subject_id=user.id, username=user.username, action="connexion_reussie"))
    return {"access_token": create_session(db, user), "token_type": "bearer", "username": user.username, "role": user.role}


@router.post("/logout", status_code=204)
def logout(credentials: HTTPAuthorizationCredentials = Depends(bearer), user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(delete(UserSession).where(UserSession.token_hash == token_hash(credentials.credentials)))
    db.commit()
    return Response(status_code=204)
