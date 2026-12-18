# create_demo_realiste.py
import json
import os
import random
import secrets
from datetime import date
from pathlib import Path

from create_demo_data import create_demo_pdf


def main():
    root = Path(__file__).resolve().parent
    directory = root / "demo-realiste"
    if directory.exists():
        raise SystemExit(f"Le dossier {directory} existe déjà ; aucune donnée n’a été modifiée.")
    directory.mkdir(mode=0o700)
    documents = directory / "justificatifs"
    documents.mkdir(mode=0o700)
    database = directory / "demo.db"
    os.environ["DATABASE_URL"] = "sqlite:///" + database.as_posix()
    os.environ["JUSTIFICATIFS_DIR"] = str(documents)

    from app.database import Base, SessionLocal, engine
    from app.models import Affectation, AttributionTitre, CareerEvent, Diplome, DiplomeObtenu, ExigenceDiplome, Personnel, PieceJustificative, Poste, Titre, User, VersionExigences
    from app.schemas import PersonnelView
    from app.security import password_hasher

    rng = random.Random(18721)
    today = date.today()
    names = ("Rakoto", "Rabe", "Rasoanaivo", "Randria", "Ranaivo", "Andriamanga", "Ravelomanana", "Razafindraibe", "Razanaka", "Rakotondrabe", "Ramaroson", "Ravelo", "Andrianina", "Rabearisoa", "Raharinaivo", "Rasamimanana", "Ramarolahy", "Rafalimanana", "Randrianasolo", "Razafindrabe")
    first_names = ("Aina", "Fara", "Mamy", "Soa", "Tiana", "Lala", "Hery", "Fanja", "Tahina", "Miora", "Toky", "Voahirana", "Nirina", "Tsiry", "Sitraka", "Hanitra", "Nantenaina", "Faly", "Zo", "Lova")
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        admin = User(username="demo_admin", password_hash=password_hasher.hash("DemoProjet2026!"), role="administrateur", active=True)
        db.add(admin)
        db.flush()
        degrees = {}
        for code, name, level in (("DI-001", "Baccalauréat", "Baccalauréat"), ("DI-002", "Licence", "Licence"), ("DI-003", "Master", "Master"), ("DI-004", "Doctorat", "Doctorat"), ("DI-005", "Habilitation à diriger des recherches", "HDR")):
            degree = Diplome(code=code, intitule=name, niveau=level, domaine="Informatique", archived=False)
            db.add(degree)
            db.flush()
            degrees[code] = degree
        titles = {}
        rules = (("DOCT", "Doctorant", 1, ("DI-001", "DI-002", "DI-003")),
                 ("MCF", "Maître de conférences", 2, ("DI-001", "DI-002", "DI-003", "DI-004")),
                 ("CHERCHEUR", "Chercheur", 2, ("DI-001", "DI-002", "DI-003", "DI-004")),
                 ("PROF", "Professeur", 3, ("DI-001", "DI-002", "DI-003", "DI-004", "DI-005")))
        for code, label, rank, required in rules:
            title = Titre(code=code, libelle=label, description="Catalogue fictif pour démonstration", rang=rank, archived=False)
            db.add(title)
            db.flush()
            version = VersionExigences(titre_id=title.id, version=1, date_effet=date(1990, 1, 1), auteur_id=admin.id)
            db.add(version)
            db.flush()
            db.add_all([ExigenceDiplome(version_id=version.id, diplome_id=degrees[item].id) for item in required])
            titles[code] = (title, version)
        positions = []
        for index, name in enumerate(("Responsable de cours", "Enseignant", "Chercheur"), 1):
            position = Poste(code=f"PO-{index:03d}", intitule=name, description="Poste fictif de démonstration", departement="ENI", niveau="", capacite=100, archived=False)
            db.add(position)
            positions.append(position)
        db.flush()
        for number in range(1, 201):
            status = "Actif" if number <= 140 else "Retraité" if number <= 170 else "Inactif"
            start_year = rng.randint(2004, 2018)
            birth_year = rng.randint(1954, 1959) if status == "Retraité" else start_year - rng.randint(28, 40)
            end_year = rng.randint(2022, min(today.year, 2025)) if status == "Retraité" else rng.randint(max(start_year + 1, 2016), min(today.year, 2025)) if status == "Inactif" else None
            ended = date(end_year, 12, 1) if end_year else None
            if ended and ended > today:
                ended = today
            start = date(start_year, rng.randint(1, 9), rng.randint(1, 25))
            matricule = f"SIM-{number:03d}"
            person = Personnel(matricule=matricule, nom=names[(number - 1) // 10 % len(names)],
                               prenoms=f"{first_names[(number - 1) % len(first_names)]} {number:03d}", sexe="F" if number % 2 else "M",
                               date_naissance=date(birth_year, rng.randint(1, 12), rng.randint(1, 25)), lieu_naissance="Ville fictive",
                               contact=f"demo-{number:03d}@example.invalid", adresse="Adresse fictive",
                               date_recrutement=date(start_year - 1, 1, 1), statut="Actif", archived=False)
            db.add(person)
            db.flush()

            def event(kind, effective, payload):
                db.add(CareerEvent(personnel_id=person.id, actor_id=admin.id, event_type=kind, effective_date=effective,
                                   new_value=json.dumps(payload, ensure_ascii=False, default=str)))

            event("creation", person.date_recrutement, PersonnelView.model_validate(person).model_dump(mode="json"))
            trajectory = [("DOCT", start)]
            if rng.random() < 0.78:
                next_date = date(start_year + rng.randint(2, 8), start.month, start.day)
                if next_date <= today and (not ended or next_date <= ended):
                    destination = "MCF" if rng.random() < 0.76 else "CHERCHEUR"
                    trajectory.append((destination, next_date))
                    if destination == "MCF" and rng.random() < 0.52:
                        prof_date = date(next_date.year + rng.randint(3, 8), next_date.month, next_date.day)
                        if prof_date <= today and (not ended or prof_date <= ended):
                            trajectory.append(("PROF", prof_date))
            degree_dates = [("DI-001", date(start_year - 6, 6, 1)), ("DI-002", date(start_year - 3, 6, 1)), ("DI-003", date(start_year - 1, 6, 1))]
            if len(trajectory) > 1:
                degree_dates.append(("DI-004", date(trajectory[1][1].year - 1, 6, 1)))
            if trajectory[-1][0] == "PROF":
                degree_dates.append(("DI-005", date(trajectory[-1][1].year - 1, 6, 1)))
            for code, obtained in degree_dates:
                verified = date(obtained.year, 7, 1)
                degree = DiplomeObtenu(personnel_id=person.id, diplome_id=degrees[code].id, date_obtention=obtained,
                                       etablissement="Université fictive", pays="Madagascar", mention="", statut="verifie", date_verification=verified)
                db.add(degree)
                db.flush()
                event("diplome_declare", obtained, {"diplome_obtenu_id": degree.id, "diplome_id": degree.diplome_id, "intitule": degrees[code].intitule,
                                                    "date_obtention": obtained, "etablissement": degree.etablissement, "statut": "declare"})
                content, key = create_demo_pdf(f"DEMO-{number:03d}-{code}"), secrets.token_hex(32)
                (documents / key).write_bytes(content)
                piece = PieceJustificative(diplome_obtenu_id=degree.id, cle_stockage=key, nom_fichier=f"DEMO-{number:03d}-{code}.pdf",
                                           type_mime="application/pdf", taille=len(content), auteur_id=admin.id, active=True)
                db.add(piece)
                db.flush()
                event("piece_deposee", verified, {"diplome_obtenu_id": degree.id, "piece_id": piece.id, "nom_fichier": piece.nom_fichier})
                event("diplome_verifie", verified, {"diplome_obtenu_id": degree.id, "statut": "verifie"})
            for code, awarded_on in trajectory:
                title, version = titles[code]
                db.add(AttributionTitre(personnel_id=person.id, titre_id=title.id, version_id=version.id, date_attribution=awarded_on,
                                        reference_decision=f"FICTIF-{number:03d}-{code}", auteur_id=admin.id))
                event("titre_attribue", awarded_on, {"titre_id": title.id, "libelle": title.libelle, "version_exigences": 1, "reference_decision": "FICTIF"})
            position = positions[rng.randrange(len(positions))]
            assignment_start = date(start_year, 10, 1)
            db.add(Affectation(personnel_id=person.id, poste_id=position.id, date_debut=assignment_start, date_fin=ended, auteur_id=admin.id))
            info = {"poste_id": position.id, "intitule": position.intitule, "departement": position.departement}
            event("affectation_poste", assignment_start, info)
            if ended:
                db.add(CareerEvent(personnel_id=person.id, actor_id=admin.id, event_type="fin_affectation", effective_date=ended,
                                   previous_value=json.dumps(info, ensure_ascii=False)))
                person.statut = status
                event("modification", ended, PersonnelView.model_validate(person).model_dump(mode="json"))
    engine.dispose()
    print(f"Base de démonstration fictive créée : {database}")
    print("200 dossiers : 140 actifs, 30 retraités et 30 inactifs.")
    print("Compte de démonstration : demo_admin / DemoProjet2026!")


if __name__ == "__main__":
    main()
