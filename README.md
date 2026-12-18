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


## Backend et application Qt

Le backend prend en charge les sessions, les dossiers du personnel, les affectations aux postes, les catalogues des titres, postes et diplômes, ainsi que des indicateurs de tableau de bord. Les règles avancées, les pièces justificatives et plusieurs autres modules restent à implémenter. Pour un serveur partagé, installer PostgreSQL et définir sa connexion avant de démarrer l’API :

```powershell
python -m pip install -r backend/requirements.txt
$env:DATABASE_URL = "postgresql+psycopg://UTILISATEUR:MOT_DE_PASSE@HOTE:5432/CARRIERES"
python -m app.create_admin
```

La dernière commande est à lancer depuis `backend/` après avoir défini `DATABASE_URL` ; elle demande l’identifiant et le mot de passe sans afficher ce dernier. Puis, depuis la racine :

```powershell
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Pour le développement local uniquement, l’absence de `DATABASE_URL` utilise un fichier SQLite `carrieres.db`. Pour plusieurs ordinateurs, utiliser PostgreSQL et exposer l’API derrière un serveur HTTPS correctement configuré ; définir `SIGPCU_API_URL` dans le client Qt avec l’adresse HTTPS de l’API suivie de `/api`.

```powershell
python -m pip install -r frontend/desktop/requirements.txt
python frontend/desktop/main.py
```

Le client Qt utilise désormais l’authentification de l’API. Il permet de rechercher, créer, modifier et archiver des dossiers du personnel, de consulter leur historique et de consulter, créer et modifier les éléments des catalogues de titres, postes et diplômes. Les comptes de démonstration prédéfinis ne sont plus utilisables. Des migrations de base de données, la gestion complète des rôles et les autres modules doivent encore être développés avant toute utilisation réelle.


### Éligibilité aux titres

L’API permet de déclarer et vérifier un diplôme obtenu, de versionner les diplômes exigés pour un titre, de vérifier l’éligibilité et d’attribuer un titre. Seuls les diplômes vérifiés à la date d’attribution comptent ; aucune dérogation ne permet d’attribuer un titre si un diplôme exigé manque. Ces opérations sont accessibles dans Qt depuis le dossier du personnel et le catalogue des titres. Les pièces justificatives, les exigences alternatives et les conditions d’ancienneté restent à développer.


### Comptes et droits

Créer le premier administrateur avec `python -m app.create_admin` depuis `backend/` après avoir défini `DATABASE_URL`. Les identifiants acceptent lettres non accentuées, chiffres, point, tiret et souligné. Les mots de passe comportent de 12 à 128 caractères et sont hachés avec Argon2.

Dans Qt, un administrateur peut créer, rechercher, activer et désactiver des comptes, leur affecter un rôle, réinitialiser leurs mots de passe et consulter les droits et le journal de sécurité. Les rôles prédéfinis sont administrateur, gestionnaire RH, responsable des titres et consultation. Chaque utilisateur peut changer son propre mot de passe depuis les paramètres. Les sessions sont révoquées après un changement de droits, une désactivation ou un changement de mot de passe. Après cinq échecs de connexion, les tentatives sont temporairement bloquées pendant 15 minutes ; des tentatives supplémentaires prolongent cette période.

La matrice des permissions est prédéfinie, pas encore personnalisable. La double authentification, les restrictions par département et la réinitialisation autonome ne sont pas encore disponibles. Le déploiement partagé nécessite HTTPS et une configuration PostgreSQL ; ces éléments et les migrations doivent être vérifiés avant une utilisation réelle.


### Rapport de carrière

Dans Qt, sélectionner une personne dans « Personnel », puis ouvrir « Rapport de carrière ». Le rapport est reconstitué à partir des événements enregistrés et comprend l’identité, les postes, les diplômes, les titres et la chronologie. Il peut être exporté en PDF. Le filtre par type ou par période s’applique uniquement à la liste des événements, pas aux autres sections.

La durée des postes est exprimée en jours écoulés entre la date de début et la date de fin, ou la date du rapport pour un poste en cours. Les libellés historiques sont conservés dans les nouveaux événements. Certains événements antérieurs ne contiennent pas tous les détails : le rapport signale alors un historique incomplet. Les rapports à une date passée et la mise en page officielle restent à définir.


### Pièces justificatives des diplômes

Dans Qt, sélectionner une personne, ouvrir « Diplômes obtenus » et sélectionner un diplôme. Les administrateurs et gestionnaires RH peuvent déposer, remplacer et télécharger sa pièce. Formats acceptés : PDF, PNG et JPEG, jusqu’à 10 Mo. Le serveur vérifie l’extension et la signature du fichier ; cette vérification ne remplace ni une analyse antivirus ni une validation complète du contenu.

Les fichiers sont enregistrés hors de la base dans `backend/storage/justificatifs/` par défaut. La variable `JUSTIFICATIFS_DIR` permet de choisir un répertoire privé sur le serveur ; elle ne doit pas viser le dossier public `frontend/`. Protéger ce répertoire avec les permissions du système, le sauvegarder avec la base et limiter la taille des requêtes sur le serveur frontal. Les anciennes versions sont conservées sur le serveur lors d’un remplacement ; leur durée de conservation et leur purge restent à définir.

Le dépôt d’une nouvelle pièce pour un diplôme vérifié ou rejeté le remet en attente de vérification. Les titres déjà attribués ne sont pas retirés ; les titres concernés sont signalés lors du remplacement et l’événement est enregistré. La prévisualisation intégrée et l’analyse antivirus restent à développer.


### Titres requis pour un poste

Un administrateur peut sélectionner un poste dans Qt, puis choisir « Titres requis pour le poste sélectionné ». Chaque titre coché est obligatoire pour toute nouvelle affectation : le serveur vérifie que la personne l’a déjà obtenu à la date d’effet et refuse l’affectation en indiquant les titres manquants. Il n’existe pas encore d’équivalence automatique fondée sur le rang ni de groupe de titres alternatifs. Un poste sans titre sélectionné n’impose aucune condition de titre.

La modification des exigences est enregistrée dans le journal de sécurité. Elle s’applique aux nouvelles affectations et ne met pas automatiquement fin aux affectations existantes. Comme pour les autres affectations, seule la date du jour est actuellement acceptée.


### Perspectives de carrière

Dans Qt, sélectionner une personne active dans « Personnel » puis ouvrir « Perspectives ». Le système prend son dernier titre, son ancienneté dans ce titre et ses diplômes vérifiés. Il compare les personnes ayant conservé le même titre après une ancienneté commune et possédant déjà tous ces diplômes vérifiés à ce moment. Le point de comparaison est plafonné à trois ans d’ancienneté. Les cinq années suivantes doivent être écoulées ; pour un personnel inactif ou retraité, sa date de départ connue doit couvrir toute la période, sinon son parcours est exclu. Le système compte le premier titre différent obtenu pendant la période et divise chaque effectif par le nombre de parcours comparables. La personne étudiée et les attributions simultanées ambiguës sont exclues. Au moins cinq parcours sont nécessaires.

Ces fréquences historiques ne sont ni une garantie individuelle ni une vérification des conditions d’un poste. Lorsque l’ancienneté actuelle dépasse trois ans, la comparaison correspond à une situation après trois ans, pas directement aux cinq prochaines années de la personne. Le modèle ne vérifie pas l’exhaustivité historique des dossiers actifs et ne compare pas le département ou l’expérience autrement que par le titre, le point d’ancienneté et les diplômes exacts. L’horizon, le plafonnement et le seuil sont des paramètres de démonstration à valider avec l’établissement.

Le script `python backend/create_demo_realiste.py` crée une base séparée dans `backend/demo-realiste/`, avec 200 parcours fictifs plus variés, des diplômes, des justificatifs et des dates de départ. Il refuse d’écraser un dossier existant. Les parcours restent simulés et ne remplacent pas des données historiques réelles. Pour l’utiliser, définir `DATABASE_URL` vers `backend/demo-realiste/demo.db` et `JUSTIFICATIFS_DIR` vers `backend/demo-realiste/justificatifs` avant de démarrer le serveur. Le compte de test est `demo_admin` / `DemoProjet2026!`.

Pour essayer la méthode avec neuf parcours entièrement fictifs, sans toucher aux bases existantes :

```powershell
python backend/create_prediction_demo.py
$env:DATABASE_URL = "sqlite:///D:/PROJETS/projet M1/backend/prediction-demo/prediction.db"
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 18090
```

Dans un autre terminal, définir `$env:SIGPCU_API_URL = "http://127.0.0.1:18090/api"` puis lancer `python frontend/desktop/main.py`. Connecter `demo_admin` avec le mot de passe de démonstration `DemoProjet2026!`, sélectionner `TEST-009` et ouvrir « Perspectives ». Les neuf parcours sont publiés en données textuelles fictives dans `backend/demo/prediction_parcours.json` ; la base SQLite générée reste locale. Le script refuse d’écraser une base de démonstration existante. Les résultats fictifs ne constituent pas des statistiques universitaires réelles.

### Diplômes et conditions des postes

Dans le dossier d’une personne, ouvrir « Diplômes obtenus », sélectionner le diplôme du catalogue, saisir sa date d’obtention et choisir sa pièce justificative. Après l’ajout, un administrateur consulte la pièce, coche la validation et l’enregistre. Le serveur refuse la validation sans pièce active et réserve cette opération à l’administrateur. Si le dépôt échoue après la création du diplôme, sélectionner la ligne créée et déposer sa pièce à nouveau.

Dans le catalogue des postes, un administrateur peut ouvrir « Conditions du poste sélectionné » et cocher les diplômes et titres obligatoires. Pour une nouvelle affectation, le serveur vérifie tous les diplômes cochés, leur validation et les éventuels titres requis. Les conditions sont cumulatives et les affectations déjà enregistrées sont conservées. La nouvelle table des diplômes requis est créée au démarrage du serveur ; redémarrer le backend et le client Qt après la mise à jour.

Les nouveaux dossiers du personnel, diplômes et postes reçoivent automatiquement un identifiant `PE-001`, `DI-001` ou `PO-001` lorsque leur code n’est pas fourni. Les anciennes intégrations peuvent toujours fournir un code explicite. Les utilisateurs disposent d’un identifiant `USER-001` distinct de leur nom de connexion, qui reste inchangé. Le serveur crée la table des compteurs au démarrage ; cette génération utilise SQLite ou PostgreSQL.

### Classement du catalogue

Pour le catalogue de travail, les catégories de parcours suivantes sont enregistrées dans les titres : assistant d’enseignement, doctorant, enseignant vacataire, chercheur, enseignant-chercheur, maître de conférences et professeur. Les responsabilités de responsable de formation, chef de département et directeur d’école ou d’institut sont enregistrées dans les postes. Ce classement est un choix de projet à valider avec l’établissement.

Le nombre de places d’un poste indique combien de personnes peuvent occuper simultanément cette fonction dans le département concerné. Cette valeur est configurable. Les données enregistrées dans la base locale ne sont pas publiées avec le code du dépôt.


### Données de démonstration

Pour créer une base isolée contenant 50 dossiers fictifs, leurs diplômes, leurs pièces et leurs parcours de titres :

```powershell
python backend/create_demo_50.py
$env:DATABASE_URL = "sqlite:///D:/PROJETS/projet M1/backend/demo50-data/demo50.db"
$env:JUSTIFICATIFS_DIR = "D:\PROJETS\projet M1\backend\demo50-data\justificatifs"
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 18091
```

Adapter les chemins au dossier du projet. Dans un autre terminal, définir `SIGPCU_API_URL` à `http://127.0.0.1:18091/api` et lancer l’application Qt. Le compte est `demo_admin`, avec le mot de passe de démonstration `DemoProjet2026!`. Choisir `DEMO50-031` puis « Perspectives » pour observer 30 évolutions sur 49 parcours comparables. Ces chiffres sont entièrement fictifs. Le script ne modifie aucune base existante et refuse d’écraser son dossier de destination.

Quatre dossiers et leurs pièces fictives peuvent être générés dans une base SQLite isolée. Depuis la racine du projet :

```powershell
python -m pip install -r backend/requirements-dev.txt
python backend/create_demo_data.py
```

Le script crée `backend/demo-data/` une seule fois et refuse de modifier ce dossier s'il existe déjà. Il ne modifie pas la base utilisée par un autre serveur. Les données et les pièces de démonstration sont exclues de Git.

| Matricule | Situation à essayer |
| --- | --- |
| DEMO-001 | Professeure avec quatre diplômes vérifiés, affectée au poste de directrice. |
| DEMO-002 | Doctorant avec les diplômes requis vérifiés, sans affectation à un poste. |
| DEMO-003 | Master en attente de vérification ; attribution du titre de doctorant refusée ; sans poste. |
| DEMO-004 | Master rejeté avec motif ; aucun poste actif. |

La démo crée sept titres de carrière : assistant d’enseignement, doctorant, enseignant vacataire, chercheur, enseignant-chercheur, maître de conférences et professeur des universités. Elle crée trois postes : responsable de formation, chef de département et directeur d’école ou d’institut. Les exigences de diplôme pour les nouveaux titres restent à configurer avant leur attribution. Les postes de responsable et chef de département n'ont pas d'exigence configurée. La règle fictive existante exige le titre de professeur pour le poste de directeur. Les rangs et capacités sont des valeurs de démonstration à adapter à l’établissement.

Ces changements concernent les nouvelles bases de démonstration générées. Une base déjà créée n'est pas modifiée automatiquement.

Le script crée quatre comptes : `demo_admin`, `demo_rh`, `demo_titres` et `demo_lecture`, avec le mot de passe de démonstration `DemoProjet2026!`. Ces comptes et données sont destinés exclusivement aux essais locaux. Ils ne constituent pas une source de données historiques pour la prévision.

Pour lancer le serveur de démonstration depuis la racine :

```powershell
$env:DATABASE_URL = "sqlite:///D:/PROJETS/projet M1/backend/demo-data/demo.db"
$env:JUSTIFICATIFS_DIR = "D:\PROJETS\projet M1\backend\demo-data\justificatifs"
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 18086
```

Dans un second terminal, avec PySide6 installé :

```powershell
$env:SIGPCU_API_URL = "http://127.0.0.1:18086/api"
.\.venv\Scripts\python.exe frontend/desktop/main.py
```

Les fonctions qui ne sont pas encore développées ne deviennent pas opérationnelles par l'ajout de ces données fictives. Pour essayer les perspectives statistiques, utiliser le jeu de parcours distinct décrit ci-dessus.
