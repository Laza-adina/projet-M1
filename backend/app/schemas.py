# schemas.py
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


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
