# create_demo_50.py
import json
import os
import secrets
from datetime import date
from pathlib import Path

from create_demo_data import create_demo_pdf


def main():
    root = Path(__file__).resolve().parent
    directory = root / "demo50-data"
    if directory.exists():
        raise SystemExit(f"Le dossier {directory} existe déjà. Aucune donnée n’a été modifiée.")
    directory.mkdir(mode=0o700)
    documents = directory / "justificatifs"
    documents.mkdir(mode=0o700)
    database = directory / "demo50.db"
    os.environ["DATABASE_URL"] = "sqlite:///" + database.as_posix()
    os.environ["JUSTIFICATIFS_DIR"] = str(documents)

    from app.database import Base, SessionLocal, engine
    from app.models import AttributionTitre, CareerEvent, Diplome, DiplomeObtenu, ExigenceDiplome, Personnel, PieceJustificative, Titre, User, VersionExigences
    from app.schemas import PersonnelView
    from app.security import password_hasher

    Base.metadata.create_all(engine)
    names = ("Rakoto", "Rabe", "Rasoa", "Andry", "Ranaivo", "Rajaona", "Ravel", "Rivo", "Naina", "Miora")
    first_names = ("Aina", "Fara", "Mamy", "Soa", "Tiana", "Lala", "Hery", "Fanja", "Tahina", "Miora")
    with SessionLocal.begin() as db:
        admin = User(username="demo_admin", password_hash=password_hasher.hash("DemoProjet2026!"), role="administrateur", active=True)
        master = Diplome(code="DI-DEMO-MASTER", intitule="Master", niveau="Master", domaine="Démonstration", archived=False)
        db.add_all([admin, master])
        db.flush()
        titles = []
        for code, label, rank in (("DEMO50-DOC", "Doctorant (démo)", 1), ("DEMO50-MCF", "Maître de conférences (démo)", 2)):
            title = Titre(code=code, libelle=label, description="Données fictives de démonstration", rang=rank, archived=False)
            db.add(title)
            db.flush()
            version = VersionExigences(titre_id=title.id, version=1, date_effet=date(2010, 1, 1), auteur_id=admin.id)
            db.add(version)
            db.flush()
            db.add(ExigenceDiplome(version_id=version.id, diplome_id=master.id))
            titles.append((title, version))
        for number in range(1, 51):
            matricule = f"DEMO50-{number:03d}"
            person = Personnel(matricule=matricule, nom=names[((number - 1) // 5) % 10],
                               prenoms=f"{first_names[(number - 1) % 10]} Démo {number:02d}",
                               sexe="F" if number % 2 else "M", date_naissance=date(1984 + number % 8, 1 + number % 12, 1 + number % 27),
                               lieu_naissance="Ville fictive", contact=f"demo50-{number:03d}@example.invalid", adresse="Adresse fictive",
                               date_recrutement=date(2010, 1, 1), statut="Actif", archived=False)
            db.add(person)
            db.flush()

            def event(kind, effective, payload):
                db.add(CareerEvent(personnel_id=person.id, actor_id=admin.id, event_type=kind, effective_date=effective,
                                   new_value=json.dumps(payload, ensure_ascii=False, default=str)))

            event("creation", person.date_recrutement, PersonnelView.model_validate(person).model_dump(mode="json"))
            obtained, verified = date(2011, 6, 1), date(2011, 7, 1)
            degree = DiplomeObtenu(personnel_id=person.id, diplome_id=master.id, date_obtention=obtained,
                                   etablissement="Université fictive", pays="Madagascar", mention="", statut="verifie", date_verification=verified)
            db.add(degree)
            db.flush()
            event("diplome_declare", obtained, {"diplome_obtenu_id": degree.id, "diplome_id": master.id, "intitule": master.intitule,
                                                "date_obtention": obtained, "etablissement": degree.etablissement, "statut": "declare"})
            content, key = create_demo_pdf(matricule), secrets.token_hex(32)
            (documents / key).write_bytes(content)
            piece = PieceJustificative(diplome_obtenu_id=degree.id, cle_stockage=key, nom_fichier=matricule + ".pdf",
                                       type_mime="application/pdf", taille=len(content), auteur_id=admin.id, active=True)
            db.add(piece)
            db.flush()
            event("piece_deposee", verified, {"diplome_obtenu_id": degree.id, "piece_id": piece.id, "nom_fichier": piece.nom_fichier})
            event("diplome_verifie", verified, {"diplome_obtenu_id": degree.id, "statut": "verifie"})
            year = 2013 + number % 4
            awards = [(titles[0], date(year, 3, 1))]
            if number <= 30:
                awards.append((titles[1], date(year + 3, 6, 1)))
            for (title, version), awarded_on in awards:
                db.add(AttributionTitre(personnel_id=person.id, titre_id=title.id, version_id=version.id,
                                        date_attribution=awarded_on, reference_decision="DEMONSTRATION-FICTIVE", auteur_id=admin.id))
                event("titre_attribue", awarded_on, {"titre_id": title.id, "libelle": title.libelle,
                                                     "version_exigences": 1, "reference_decision": "DEMONSTRATION-FICTIVE"})
    engine.dispose()
    print(f"Base de démonstration créée : {database}")
    print("50 dossiers fictifs créés. Ouvrir DEMO50-031 puis Perspectives.")
    print("Compte : demo_admin ; mot de passe de démonstration : DemoProjet2026!")


if __name__ == "__main__":
    main()
