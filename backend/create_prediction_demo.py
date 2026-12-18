# create_prediction_demo.py
import json
import os
from datetime import date
from pathlib import Path
import secrets

from create_demo_data import create_demo_pdf


def main():
    root = Path(__file__).resolve().parent
    directory = root / "prediction-demo"
    if directory.exists():
        raise SystemExit(f"Le dossier {directory} existe déjà. Aucune donnée n’a été modifiée.")
    fixture = json.loads((root / "demo" / "prediction_parcours.json").read_text(encoding="utf-8"))
    directory.mkdir(mode=0o700)
    database_file = directory / "prediction.db"
    documents = directory / "justificatifs"
    documents.mkdir(mode=0o700)
    os.environ["DATABASE_URL"] = "sqlite:///" + database_file.as_posix()
    os.environ["JUSTIFICATIFS_DIR"] = str(directory / "justificatifs")

    from app.database import Base, SessionLocal, engine
    from app.models import AttributionTitre, Diplome, DiplomeObtenu, ExigenceDiplome, Personnel, PieceJustificative, Titre, User, VersionExigences
    from app.security import password_hasher

    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        admin = User(username="demo_admin", password_hash=password_hasher.hash("DemoProjet2026!"), role="administrateur", active=True)
        origin = Titre(code="TEST-DOCTORANT", libelle="Doctorant", description="Données fictives", rang=1)
        destination = Titre(code="TEST-CONFERENCES", libelle="Maître de conférences", description="Données fictives", rang=2)
        master = Diplome(code="TEST-MASTER", intitule="Master fictif", niveau="Master", domaine="Démonstration", archived=False)
        db.add_all([admin, origin, destination, master])
        db.flush()
        versions = {}
        for title in (origin, destination):
            version = VersionExigences(titre_id=title.id, version=1, date_effet=date(2010, 1, 1), auteur_id=admin.id)
            db.add(version)
            db.flush()
            versions[title.code] = version.id
            db.add(ExigenceDiplome(version_id=version.id, diplome_id=master.id))
        for example in fixture["parcours"]:
            person = Personnel(matricule=example["matricule"], nom=example["nom"], prenoms=example["prenoms"], sexe="F",
                               date_naissance=date(1985, 1, 1), lieu_naissance="Fictif", contact="", adresse="",
                               date_recrutement=date(2010, 1, 1), statut="Actif", archived=False)
            db.add(person)
            db.flush()
            degree = DiplomeObtenu(personnel_id=person.id, diplome_id=master.id, date_obtention=date(2012, 1, 1),
                                    etablissement="Université fictive", pays="Madagascar", mention="", statut="verifie", date_verification=date(2012, 2, 1))
            db.add(degree)
            db.flush()
            content, key = create_demo_pdf(example["matricule"]), secrets.token_hex(32)
            (documents / key).write_bytes(content)
            db.add(PieceJustificative(diplome_obtenu_id=degree.id, cle_stockage=key, nom_fichier=example["matricule"] + ".pdf",
                                     type_mime="application/pdf", taille=len(content), auteur_id=admin.id, active=True))
            awards = [(origin, example["debut"])]
            if example["suivant"]:
                awards.append((destination, example["suivant"]))
            for title, awarded_on in awards:
                db.add(AttributionTitre(personnel_id=person.id, titre_id=title.id, version_id=versions[title.code],
                                        date_attribution=date.fromisoformat(awarded_on), reference_decision="FICTIF", auteur_id=admin.id))
    engine.dispose()
    print(f"Base fictive créée : {database_file}")
    print("Compte de démonstration : demo_admin ; mot de passe : DemoProjet2026!")
    print("Dans Personnel, choisir TEST-009 puis Perspectives.")


if __name__ == "__main__":
    main()
