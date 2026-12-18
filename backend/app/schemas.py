# schemas.py
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=1024)


class PersonnelInput(BaseModel):
    matricule: str | None = Field(default=None, min_length=1, max_length=60)
    nom: str = Field(min_length=1, max_length=100)
    prenoms: str = Field(min_length=1, max_length=150)
    sexe: str = Field(min_length=1, max_length=30)
    date_naissance: date
    lieu_naissance: str = Field(min_length=1, max_length=150)
    contact: str = Field(default="", max_length=150)
    adresse: str = Field(default="", max_length=255)
    date_recrutement: date
    statut: str = Field(min_length=1, max_length=50)

    @field_validator("date_recrutement")
    @classmethod
    def validate_dates(cls, value: date, info: ValidationInfo) -> date:
        naissance = info.data.get("date_naissance")
        if naissance and value <= naissance:
            raise ValueError("La date de recrutement doit être postérieure à la date de naissance.")
        return value

    @field_validator("matricule", "nom", "prenoms", "sexe", "lieu_naissance", "statut")
    @classmethod
    def clean_required(cls, value: str) -> str:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Ce champ est obligatoire.")
        return value


class PersonnelView(PersonnelInput):
    model_config = ConfigDict(from_attributes=True)
    # Existing records must remain readable so their dates can be corrected.
    @classmethod
    def validate_dates(cls, value: date, info: ValidationInfo) -> date:
        return value

    matricule: str
    id: int
    archived: bool


class CareerEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    personnel_id: int
    actor_id: int
    event_type: str
    recorded_at: datetime
    effective_date: date
    previous_value: str | None
    new_value: str | None
