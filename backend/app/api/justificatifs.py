# justificatifs.py
import json
import os
import re
import secrets
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AttributionTitre, CareerEvent, DiplomeObtenu, ExigenceDiplome, Personnel, PieceJustificative, Titre, User
from app.security import personnel_editor

router = APIRouter(tags=["Pièces justificatives"])
MAX_BYTES = 10 * 1024 * 1024
CHUNK_BYTES = 128 * 1024


def storage_directory():
    configured = os.getenv("JUSTIFICATIFS_DIR")
    directory = Path(configured).expanduser().resolve() if configured else (Path(__file__).resolve().parents[2] / "storage" / "justificatifs").resolve()
    public_frontend = (Path(__file__).resolve().parents[3] / "frontend").resolve()
    if directory == public_frontend or public_frontend in directory.parents:
        raise HTTPException(status_code=500, detail="Le stockage des pièces ne peut pas se trouver dans les fichiers publics.")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return directory


def degree_record(db, record_id, lock=False):
    statement = select(DiplomeObtenu).join(Personnel, Personnel.id == DiplomeObtenu.personnel_id).where(DiplomeObtenu.id == record_id, Personnel.archived.is_(False))
    if lock:
        statement = statement.with_for_update(of=DiplomeObtenu)
    record = db.scalar(statement)
    if not record:
        raise HTTPException(status_code=404, detail="Diplôme obtenu introuvable.")
    return record


def current_document(db, record_id):
    return db.scalar(select(PieceJustificative).where(PieceJustificative.diplome_obtenu_id == record_id, PieceJustificative.active.is_(True)).order_by(PieceJustificative.id.desc()).limit(1))


def safe_filename(filename):
    name = str(filename or "document").replace("\\", "/").split("/")[-1]
    name = "".join(character for character in name if character.isprintable() and character not in '\r\n')
    return name[:200] or "document"


def detect_content(head):
    if head.startswith(b"%PDF-"):
        return "application/pdf", {".pdf"}
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", {".png"}
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", {".jpg", ".jpeg"}
    return None, set()


def metadata(document):
    return {"id": document.id, "nom_fichier": document.nom_fichier, "type_mime": document.type_mime,
            "taille": document.taille, "date_depot": document.created_at, "auteur_id": document.auteur_id}


@router.get("/diplomes-obtenus/{record_id}/justificatif")
def info(record_id: int, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    degree_record(db, record_id)
    document = current_document(db, record_id)
    if not document:
        raise HTTPException(status_code=404, detail="Aucune pièce justificative enregistrée.")
    return metadata(document)


@router.post("/diplomes-obtenus/{record_id}/justificatif", status_code=201)
async def upload(record_id: int, fichier: UploadFile = File(...), user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    record = degree_record(db, record_id, lock=True)
    name = safe_filename(fichier.filename)
    storage = storage_directory()
    key = secrets.token_hex(32)
    destination = storage / key
    total = 0
    head = b""
    created = False
    try:
        with destination.open("xb") as output:
            created = True
            while chunk := await fichier.read(CHUNK_BYTES):
                total += len(chunk)
                if total > MAX_BYTES:
                    raise HTTPException(status_code=413, detail="La pièce dépasse la taille maximale de 10 Mo.")
                if len(head) < 16:
                    head = (head + chunk)[:16]
                output.write(chunk)
        content_type, suffixes = detect_content(head)
        if not content_type or Path(name).suffix.lower() not in suffixes:
            raise HTTPException(status_code=415, detail="Seuls les fichiers PDF, PNG et JPEG correspondant à leur extension sont acceptés.")
        previous = current_document(db, record_id)
        if previous:
            previous.active = False
        document = PieceJustificative(diplome_obtenu_id=record.id, cle_stockage=key, nom_fichier=name, type_mime=content_type, taille=total, auteur_id=user.id)
        db.add(document)
        reverify = record.statut in {"verifie", "rejete"}
        affected_titles = []
        if reverify:
            affected_titles = list(db.scalars(select(Titre.libelle).join(AttributionTitre, AttributionTitre.titre_id == Titre.id)
                                   .join(ExigenceDiplome, ExigenceDiplome.version_id == AttributionTitre.version_id)
                                   .where(AttributionTitre.personnel_id == record.personnel_id, ExigenceDiplome.diplome_id == record.diplome_id)).all())
            record.statut = "declare"
            record.date_verification = None
            record.verification_motif = None
        db.flush()
        details = {"diplome_obtenu_id": record.id, "piece_id": document.id, "nom_fichier": name, "reverification_requise": reverify, "titres_concernes": affected_titles}
        db.add(CareerEvent(personnel_id=record.personnel_id, actor_id=user.id, event_type="piece_remplacee" if previous else "piece_deposee", effective_date=date.today(), new_value=json.dumps(details, ensure_ascii=False)))
        if reverify:
            db.add(CareerEvent(personnel_id=record.personnel_id, actor_id=user.id, event_type="diplome_revalidation_requise", effective_date=date.today(), new_value=json.dumps({"diplome_obtenu_id": record.id, "statut": "declare"})))
        db.commit()
    except BaseException:
        db.rollback()
        if created:
            destination.unlink(missing_ok=True)
        raise
    finally:
        await fichier.close()
    return {**metadata(document), "reverification_requise": reverify, "titres_concernes": affected_titles}


@router.get("/diplomes-obtenus/{record_id}/justificatif/telechargement")
def download(record_id: int, user: User = Depends(personnel_editor), db: Session = Depends(get_db)):
    degree_record(db, record_id)
    document = current_document(db, record_id)
    if not document:
        raise HTTPException(status_code=404, detail="Aucune pièce justificative enregistrée.")
    if not re.fullmatch(r"[0-9a-f]{64}", document.cle_stockage):
        raise HTTPException(status_code=500, detail="Référence de stockage invalide.")
    path = storage_directory() / document.cle_stockage
    if path.is_symlink() or not path.is_file():
        raise HTTPException(status_code=404, detail="Le fichier n’est pas disponible sur le serveur.")
    return FileResponse(path, media_type=document.type_mime, filename=document.nom_fichier,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
