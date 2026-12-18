# main.py
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.api.catalogues import router as catalogues_router
from app.api.attributions import router as attributions_router
from app.api.affectations import router as affectations_router
from app.api.poste_exigences import router as poste_exigences_router
from app.api.dashboard import router as dashboard_router
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.justificatifs import router as justificatifs_router
from app.api.personnel import router as personnel_router
from app.api.perspectives import router as perspectives_router
from app.api.corbeille import router as corbeille_router
from app.database import Base, engine
from app import models

app = FastAPI(title="Gestion des carrières universitaires", version="0.1.0")
Base.metadata.create_all(engine)
app.include_router(router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(justificatifs_router, prefix="/api")
app.include_router(personnel_router, prefix="/api")
app.include_router(perspectives_router, prefix="/api")
app.include_router(corbeille_router, prefix="/api")
app.include_router(catalogues_router, prefix="/api")
app.include_router(attributions_router, prefix="/api")
app.include_router(affectations_router, prefix="/api")
app.include_router(poste_exigences_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
frontend_path = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
