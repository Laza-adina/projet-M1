# corbeille.py
import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CareerEvent, Diplome, Personnel, Poste, SecurityEvent, Titre, User
from app.schemas import PersonnelView
from app.security import current_user


router = APIRouter(prefix="/corbeille", tags=["Corbeille"])
RESSOURCES = {"personnel": Personnel, "titre": Titre, "poste": Poste, "diplome": Diplome}


@router.get("")
def elements_archives(user: User = Depends(current_user), db: Session = Depends(get_db)):
    elements = []
    for type_ressource, model in RESSOURCES.items():
        for record in db.scalars(select(model).where(model.archived.is_(True)).order_by(model.id)).all():
            designation = f"{record.matricule} — {record.nom} {record.prenoms}" if type_ressource == "personnel" else f"{record.code} — {record.libelle if type_ressource == 'titre' else record.intitule}"
            date_archivage, auteur = None, None
            if type_ressource == "personnel":
                event = db.execute(select(CareerEvent, User.username).join(User, User.id == CareerEvent.actor_id)
                                   .where(CareerEvent.personnel_id == record.id, CareerEvent.event_type == "archivage")
                                   .order_by(CareerEvent.recorded_at.desc(), CareerEvent.id.desc()).limit(1)).first()
                if event:
                    date_archivage, auteur = event.CareerEvent.recorded_at.isoformat(), event.username
            elements.append({"type": type_ressource, "id": record.id, "designation": designation, "date": date_archivage, "auteur": auteur})
    return {"items": elements}


@router.post("/{type_ressource}/{record_id}/restaurer")
def restaurer(type_ressource: str, record_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    model = RESSOURCES.get(type_ressource)
    if model is None:
        raise HTTPException(status_code=404, detail="Type de ressource inconnu.")
    roles = {"administrateur", "gestionnaire_rh"} if type_ressource == "personnel" else {"administrateur"}
    if user.role not in roles:
        raise HTTPException(status_code=403, detail="Droits insuffisants pour restaurer cet élément.")
    record = db.scalar(select(model).where(model.id == record_id).with_for_update())
    if not record or not record.archived:
        raise HTTPException(status_code=404, detail="Élément archivé introuvable.")
    record.archived = False
    if type_ressource == "personnel":
        db.add(CareerEvent(personnel_id=record.id, actor_id=user.id, event_type="restauration", effective_date=date.today(),
                           new_value=json.dumps(PersonnelView.model_validate(record).model_dump(mode="json"), ensure_ascii=False)))
    db.add(SecurityEvent(actor_id=user.id, username=user.username, action="restauration", details=json.dumps({"type": type_ressource, "id": record_id})))
    db.commit()
    return {"type": type_ressource, "id": record_id}
