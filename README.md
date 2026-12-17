# Gestion des carrières universitaires

Base de travail pour une application de suivi des carrières universitaires, installable en tant qu’application web progressive.

## Structure

- `frontend/` : interface, manifeste et service worker.
- `backend/app/` : API FastAPI et modules métier.
- `docs/` : premières orientations de conception.

## Démarrage

Avec Python 3.10 ou supérieur :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --reload
```

Ouvrir http://127.0.0.1:8000. La documentation de l’API est disponible à `/docs`.

L’interface utilise des données de démonstration. Les fonctions de gestion, l’authentification, les autorisations et le stockage restent à développer. Le module statistique est une base de calcul et ne constitue pas un outil de décision validé.

Pour installer la PWA, utiliser un navigateur compatible sur localhost ou en HTTPS. Les données de démonstration restent disponibles hors connexion après une première visite ; l’API nécessite une connexion.

## Application desktop native

Le client Qt 6/C++20 SIGPCU est développé séparément dans [`SIGPCU/`](SIGPCU/README.md). Il comprend actuellement la fenêtre principale navigable et un tableau de bord alimenté par des données fictives en mémoire. Les instructions CMake et les limites de cette première phase sont détaillées dans son README.
