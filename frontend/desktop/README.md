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

L’URL de l’API peut être changée avec la variable `SIGPCU_API_URL` (par exemple `http://127.0.0.1:8000/api`). La connexion utilise les comptes du backend ; créer le premier administrateur avec la commande décrite dans le README principal.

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

La connexion, la recherche, la création, la modification et l’archivage des dossiers du personnel, leur historique et la consultation, création et modification des catalogues de titres, postes et diplômes utilisent l’API. Les diplômes obtenus, leur vérification, les exigences des titres, l’éligibilité, l’attribution et le calcul d’une fréquence sont également reliés à l’API. Les autres écrans restent à raccorder. Le serveur doit être déployé sur HTTPS pour les clients distants.

## Vérification

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -v
```


### Affectations aux postes

Depuis un dossier du personnel dans Qt, le bouton « Affectations aux postes » permet de consulter les affectations et, selon les droits, d’affecter la personne, de changer son poste ou de retirer l’affectation en cours. L’API vérifie la capacité et conserve l’historique ; une affectation active doit être retirée avant l’archivage du dossier.

La date d’effet est limitée à la date du jour dans cette première version. Les affectations rétroactives ou futures ne sont pas encore prises en charge. La création automatique des tables n’est pas un mécanisme de migration ; avant tout usage avec des données existantes, prévoir et tester une migration et une sauvegarde.
