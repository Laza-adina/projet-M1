# Conception du backend

Ce document est une première proposition fondée sur le classeur des fonctionnalités. Les règles non tranchées restent à valider avant leur implémentation.

## Architecture

L’application Qt communique par HTTPS avec l’API FastAPI. L’API vérifie l’identité et les autorisations, applique les règles métier, puis accède à la base de données et au stockage protégé des pièces justificatives. Les calculs statistiques sont isolés dans un module dédié.

```mermaid
flowchart LR
    Qt[Application Qt] --> API[API FastAPI]
    API --> Auth[Authentification et autorisations]
    API --> Services[Services métier]
    Services --> DB[(Base de données)]
    Services --> Files[Stockage protégé des pièces]
    Services --> Stats[Statistiques et probabilités]
```

## Modules métier

- Personnel : dossiers, recherche, archivage et affectations.
- Postes : catalogue, capacité et historique des occupants.
- Diplômes : catalogue, diplômes obtenus, vérification et pièces jointes.
- Titres : catalogue, exigences versionnées et attributions.
- Carrière : événements, historique et rapports.
- Comptes et sécurité : authentification, rôles, permissions et journal de sécurité.
- Statistiques : indicateurs et estimations à définir selon les données disponibles.

## Principes de conception

- Chaque opération sensible est autorisée côté serveur ; les contrôles de l’interface améliorent l’usage mais ne remplacent pas ceux de l’API.
- Les événements de carrière sont créés dans la même transaction que les modifications métier concernées. Les dates de saisie et d’effet sont distinctes.
- Les exigences de titre sont versionnées pour conserver les règles applicables lors d’une attribution passée.
- Les pièces jointes sont stockées hors de la base et accessibles uniquement après contrôle des droits.
- Les suppressions logiques et les règles de conservation seront précisées avant leur mise en œuvre.
- Les calculs de fréquence actuels ne constituent pas une prédiction individuelle ; la méthode, les données et les limites restent à définir.

## Raccordement à l’interface

Le client Qt appelle l’API de manière asynchrone et affiche les données, les erreurs et les permissions reçues. Les opérations sont activées progressivement lorsque leurs services existent. Une connexion de démonstration locale ne doit pas être considérée comme une authentification réelle.

## Décisions à valider

- Base de données et environnement de déploiement : application sur un seul ordinateur ou serveur partagé par plusieurs utilisateurs.
- Diplômes retenus pour l’éligibilité : uniquement les diplômes vérifiés.
- Dérogation à l’éligibilité : interdite ; les conditions doivent être respectées.
- Suppression ou archivage d’un diplôme déjà utilisé dans une attribution.
- Objet de la prédiction, période visée, données historiques disponibles et critères d’évaluation.
- Rôles exacts, accès par département et procédure de création du premier administrateur.
