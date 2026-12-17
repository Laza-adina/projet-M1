# SIGPCU Desktop — PySide6

Client desktop Qt Widgets autonome, situé dans `frontend/desktop/`. Il ne modifie ni ne remplace la PWA de `frontend/` et ne dépend pas du client C++ situé dans `SIGPCU/`.

## Prérequis et démarrage

- Python 3.10+
- Backend existant lancé sur `http://127.0.0.1:8000` (facultatif pour ouvrir l'interface)

```powershell
cd frontend/desktop
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

L'URL de l'API peut être changée avec la variable `SIGPCU_API_URL` (par exemple `http://127.0.0.1:8000/api`). À l’écran de connexion, les identifiants locaux de démonstration sont `admin` / `admin`.

Cette connexion est une simple porte d’entrée de démonstration dans le client, pas un mécanisme d’authentification sécurisé. Le backend ne fournit actuellement aucun service de comptes ou de rôles.

## Périmètre raccordé

Le backend présent expose uniquement `GET /api/health` et `POST /api/statistics/rate`. Le client vérifie l'état de santé de façon asynchrone et utilise des icônes monochromes dessinées avec Qt. Les pages affichent des états vides explicites et les actions métier restent indisponibles tant que leurs API ne sont pas fournies. Aucune personne, statistique ou activité fictive n'est affichée et aucune règle métier n'est réimplémentée côté interface.

Le dépôt ne contient pas de fichier Excel de fonctionnalités ni de cahier des charges distinct : les seules références disponibles sont la demande SIGPCU de l'utilisateur et `docs/conception.md`.

## Vérification

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -v
```
