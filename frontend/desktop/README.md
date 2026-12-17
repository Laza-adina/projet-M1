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

L'URL de l'API peut être changée avec la variable `SIGPCU_API_URL` (par exemple `http://127.0.0.1:8000/api`). Les identifiants de connexion configurés dans le client sont `admin` / `admin`.

La connexion est locale au client et ne constitue pas un mécanisme d’authentification sécurisé. Le backend ne fournit actuellement aucun service de comptes ou de rôles.

## Générer l'exécutable Windows

Depuis PowerShell à la racine du dépôt :

```powershell
.\frontend\desktop\build_exe.ps1
```

Le script installe les dépendances de compilation définies dans `requirements-build.txt`, puis génère un exécutable autonome avec PyInstaller dans `frontend\desktop\dist\SIGPCU.exe`. Il peut être exécuté sur Windows sans installer Python ni PySide6. Pour reconstruire après une modification, relancez le même script. La compilation doit être faite sous Windows pour produire cet exécutable Windows.

## Générer l'exécutable Linux

Depuis un terminal Linux à la racine du dépôt :

```bash
bash ./frontend/desktop/build_linux.sh
```

Le script installe les dépendances puis crée `frontend/desktop/dist/SIGPCU` (sans extension). Il faut construire sur Linux pour obtenir un binaire Linux ; PyInstaller ne réalise pas de compilation croisée depuis Windows. L'application cible la distribution Linux et l'architecture de la machine ayant effectué le build. Si la commande Python s'appelle autrement, définir `PYTHON_BIN`, par exemple `PYTHON_BIN=python bash ./frontend/desktop/build_linux.sh`.

## Périmètre raccordé

Le backend présent expose uniquement `GET /api/health` et `POST /api/statistics/rate`. Le client vérifie l'état de santé de façon asynchrone et utilise des icônes monochromes dessinées avec Qt. Les pages affichent des états vides explicites et les actions métier restent indisponibles tant que leurs API ne sont pas fournies. Aucune personne, statistique ou activité fictive n'est affichée et aucune règle métier n'est réimplémentée côté interface.

Le dépôt ne contient pas de fichier Excel de fonctionnalités ni de cahier des charges distinct : les seules références disponibles sont la demande SIGPCU de l'utilisateur et `docs/conception.md`.

## Vérification

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -v
```
