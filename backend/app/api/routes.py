# routes.py
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.statistics import calculate_rate

router = APIRouter()


class RateRequest(BaseModel):
    successes: int = Field(ge=0)
    observations: int = Field(gt=0)


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/statistics/rate")
def rate(request: RateRequest):
    if request.successes > request.observations:
        from fastapi import HTTPException

        raise HTTPException(status_code=422, detail="Le nombre de succès dépasse le nombre d’observations.")
    return {"rate": calculate_rate(request.successes, request.observations)}
