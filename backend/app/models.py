# models.py
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class CompteurIdentifiant(Base):
    __tablename__ = "compteurs_identifiants"
    prefixe: Mapped[str] = mapped_column(String(20), primary_key=True)
    valeur: Mapped[int] = mapped_column(Integer, default=0)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30), default="administrateur")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class UserSession(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Personnel(Base):
    __tablename__ = "personnel"
    id: Mapped[int] = mapped_column(primary_key=True)
    matricule: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    nom: Mapped[str] = mapped_column(String(100), index=True)
    prenoms: Mapped[str] = mapped_column(String(150))
    sexe: Mapped[str] = mapped_column(String(30))
    date_naissance: Mapped[date] = mapped_column(Date)
    lieu_naissance: Mapped[str] = mapped_column(String(150))
    contact: Mapped[str] = mapped_column(String(150), default="")
    adresse: Mapped[str] = mapped_column(String(255), default="")
    date_recrutement: Mapped[date] = mapped_column(Date)
    statut: Mapped[str] = mapped_column(String(50))
    archived: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class CareerEvent(Base):
    __tablename__ = "career_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    personnel_id: Mapped[int] = mapped_column(ForeignKey("personnel.id"), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    event_type: Mapped[str] = mapped_column(String(50))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    effective_date: Mapped[date] = mapped_column(Date, default=date.today)
    previous_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)


class Titre(Base):
    __tablename__ = "titres"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    libelle: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    rang: Mapped[int] = mapped_column(Integer, default=0)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class Poste(Base):
    __tablename__ = "postes"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    intitule: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    departement: Mapped[str] = mapped_column(String(150))
    niveau: Mapped[str] = mapped_column(String(100), default="")
    capacite: Mapped[int] = mapped_column(Integer, default=1)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class Diplome(Base):
    __tablename__ = "diplomes"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    intitule: Mapped[str] = mapped_column(String(150))
    niveau: Mapped[str] = mapped_column(String(100))
    domaine: Mapped[str] = mapped_column(String(150), default="")
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class DiplomeObtenu(Base):
    __tablename__ = "diplomes_obtenus"
    __table_args__ = (UniqueConstraint("personnel_id", "diplome_id", "date_obtention"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    personnel_id: Mapped[int] = mapped_column(ForeignKey("personnel.id"), index=True)
    diplome_id: Mapped[int] = mapped_column(ForeignKey("diplomes.id"))
    date_obtention: Mapped[date] = mapped_column(Date)
    etablissement: Mapped[str] = mapped_column(String(150))
    pays: Mapped[str] = mapped_column(String(100), default="")
    mention: Mapped[str] = mapped_column(String(100), default="")
    statut: Mapped[str] = mapped_column(String(20), default="declare")
    verification_motif: Mapped[str | None] = mapped_column(Text, nullable=True)
    date_verification: Mapped[date | None] = mapped_column(Date, nullable=True)


class VersionExigences(Base):
    __tablename__ = "versions_exigences"
    __table_args__ = (UniqueConstraint("titre_id", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    titre_id: Mapped[int] = mapped_column(ForeignKey("titres.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    date_effet: Mapped[date] = mapped_column(Date)
    auteur_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class ExigenceDiplome(Base):
    __tablename__ = "exigences_diplomes"
    __table_args__ = (UniqueConstraint("version_id", "diplome_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("versions_exigences.id"), index=True)
    diplome_id: Mapped[int] = mapped_column(ForeignKey("diplomes.id"))


class AttributionTitre(Base):
    __tablename__ = "attributions_titres"
    __table_args__ = (UniqueConstraint("personnel_id", "titre_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    personnel_id: Mapped[int] = mapped_column(ForeignKey("personnel.id"), index=True)
    titre_id: Mapped[int] = mapped_column(ForeignKey("titres.id"))
    version_id: Mapped[int] = mapped_column(ForeignKey("versions_exigences.id"))
    date_attribution: Mapped[date] = mapped_column(Date)
    reference_decision: Mapped[str] = mapped_column(String(150))
    auteur_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class Affectation(Base):
    __tablename__ = "affectations"
    __table_args__ = (
        Index("uq_affectation_active_personnel", "personnel_id", unique=True,
              postgresql_where=text("date_fin IS NULL"), sqlite_where=text("date_fin IS NULL")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    personnel_id: Mapped[int] = mapped_column(ForeignKey("personnel.id"), index=True)
    poste_id: Mapped[int] = mapped_column(ForeignKey("postes.id"), index=True)
    date_debut: Mapped[date] = mapped_column(Date)
    date_fin: Mapped[date | None] = mapped_column(Date, nullable=True)
    auteur_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class SecurityEvent(Base):
    __tablename__ = "security_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    username: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(50), index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)


class PieceJustificative(Base):
    __tablename__ = "pieces_justificatives"
    id: Mapped[int] = mapped_column(primary_key=True)
    diplome_obtenu_id: Mapped[int] = mapped_column(ForeignKey("diplomes_obtenus.id"), index=True)
    cle_stockage: Mapped[str] = mapped_column(String(64), unique=True)
    nom_fichier: Mapped[str] = mapped_column(String(200))
    type_mime: Mapped[str] = mapped_column(String(50))
    taille: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    auteur_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class PosteTitreRequis(Base):
    __tablename__ = "postes_titres_requis"
    __table_args__ = (UniqueConstraint("poste_id", "titre_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    poste_id: Mapped[int] = mapped_column(ForeignKey("postes.id"), index=True)
    titre_id: Mapped[int] = mapped_column(ForeignKey("titres.id"))


class PosteDiplomeRequis(Base):
    __tablename__ = "postes_diplomes_requis"
    __table_args__ = (UniqueConstraint("poste_id", "diplome_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    poste_id: Mapped[int] = mapped_column(ForeignKey("postes.id"), index=True)
    diplome_id: Mapped[int] = mapped_column(ForeignKey("diplomes.id"))
