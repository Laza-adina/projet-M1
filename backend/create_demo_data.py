# create_demo_data.py
import os
from datetime import date
from pathlib import Path


# Fonction de création d’un document fictif
def create_demo_pdf(label):
    text = f"PIECE JUSTIFICATIVE FICTIVE - DEMONSTRATION - {label}"
    text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 14 Tf 50 760 Td ({text}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    result = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, content in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f"{number} 0 obj\n".encode("ascii") + content + b"\nendobj\n")
    cross_reference = len(result)
    result.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets[1:]:
        result.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    result.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{cross_reference}\n%%EOF\n".encode("ascii"))
    return bytes(result)


# Fonction de préparation des données de démonstration
def main():
    root = Path(__file__).resolve().parent
    demo_directory = root / "demo-data"
    if demo_directory.exists():
        raise SystemExit(f"Le dossier de démonstration existe déjà : {demo_directory}. Aucune donnée n’a été modifiée.")
    demo_directory.mkdir(mode=0o700)
    database_file = demo_directory / "demo.db"
    os.environ["DATABASE_URL"] = "sqlite:///" + database_file.as_posix()
    os.environ["JUSTIFICATIFS_DIR"] = str(demo_directory / "justificatifs")

    from fastapi.testclient import TestClient
    from app.database import SessionLocal, engine
    from app.main import app
    from app.models import User
    from app.security import password_hasher

    demo_password = "DemoProjet2026!"
    with SessionLocal() as db:
        db.add(User(username="demo_admin", password_hash=password_hasher.hash(demo_password), role="administrateur", active=True))
        db.commit()

    def perform(client, method, path, headers, body=None, files=None, expected=200):
        response = client.request(method, "/api" + path, headers=headers, json=body, files=files)
        if response.status_code != expected:
            raise RuntimeError(f"Échec {method} {path} : {response.status_code} {response.text}")
        return response.json() if response.content else None

    today = date.today().isoformat()
    with TestClient(app) as client:
        login = client.post("/api/auth/login", json={"username": "demo_admin", "password": demo_password})
        if login.status_code != 200:
            raise RuntimeError("Connexion du compte de démonstration impossible.")
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        for username, role in (("demo_rh", "gestionnaire_rh"), ("demo_titres", "responsable_titres"), ("demo_lecture", "consultation")):
            perform(client, "POST", "/users", headers, {"username": username, "password": demo_password, "role": role}, expected=201)

        degrees = {}
        for code, name, level, domain in (("BAC", "Baccalauréat", "Baccalauréat", "Général"), ("LIC", "Licence informatique", "Licence", "Informatique"), ("MAS", "Master informatique", "Master", "Informatique"), ("DOC", "Doctorat informatique", "Doctorat", "Informatique")):
            degrees[code] = perform(client, "POST", "/diplomes", headers, {"code": code, "intitule": name, "niveau": level, "domaine": domain}, expected=201)["id"]

        titles = {}
        for code, name, rank, required in (
            ("ASSISTANT", "Assistant d’enseignement", 0, None),
            ("DOCTORANT", "Doctorant", 1, ("BAC", "LIC", "MAS")),
            ("VACATAIRE", "Enseignant vacataire", 0, None),
            ("CHERCHEUR", "Chercheur", 0, None),
            ("ENSEIGNANT_CHERCHEUR", "Enseignant-chercheur", 0, None),
            ("MAITRE_CONFERENCES", "Maître de conférences", 0, None),
            ("PROFESSEUR", "Professeur des universités", 2, ("BAC", "LIC", "MAS", "DOC")),
        ):
            title_id = perform(client, "POST", "/titres", headers, {"code": code, "libelle": name, "rang": rank, "description": "Exemple pour les essais"}, expected=201)["id"]
            if required is not None:
                perform(client, "PUT", f"/titres/{title_id}/exigences", headers, {"diplome_ids": [degrees[item] for item in required], "date_effet": today}, expected=201)
            titles[code] = title_id

        positions = {}
        for code, name, capacity, required in (("DIRECTION", "Directeur d’école ou d’institut", 1, ("PROFESSEUR",)), ("FORMATION", "Responsable de formation", 1, ()), ("DEPARTEMENT", "Chef de département", 1, ())):
            position_id = perform(client, "POST", "/postes", headers, {"code": code, "intitule": name, "description": "Poste de démonstration", "departement": "Informatique", "niveau": "Universitaire", "capacite": capacity}, expected=201)["id"]
            perform(client, "PUT", f"/postes/{position_id}/exigences", headers, {"titre_ids": [titles[item] for item in required]})
            positions[code] = position_id

        people = (
            {"matricule": "DEMO-001", "nom": "Rakoto", "prenoms": "Lala", "sexe": "F", "date_naissance": "1980-04-15", "lieu_naissance": "Antananarivo", "contact": "lala.rakoto@example.invalid", "adresse": "Adresse fictive 1", "date_recrutement": "2012-01-15", "statut": "Actif", "degrees": (("BAC", "1998-06-15", "verifie"), ("LIC", "2002-06-15", "verifie"), ("MAS", "2004-06-15", "verifie"), ("DOC", "2010-06-15", "verifie")), "title": "PROFESSEUR", "position": "DIRECTION"},
            {"matricule": "DEMO-002", "nom": "Rabe", "prenoms": "Tiana", "sexe": "M", "date_naissance": "1992-08-20", "lieu_naissance": "Toamasina", "contact": "tiana.rabe@example.invalid", "adresse": "Adresse fictive 2", "date_recrutement": "2020-03-01", "statut": "Actif", "degrees": (("BAC", "2010-06-15", "verifie"), ("LIC", "2014-06-15", "verifie"), ("MAS", "2016-06-15", "verifie")), "title": "DOCTORANT", "position": None},
            {"matricule": "DEMO-003", "nom": "Andry", "prenoms": "Soa", "sexe": "F", "date_naissance": "1995-02-11", "lieu_naissance": "Fianarantsoa", "contact": "soa.andry@example.invalid", "adresse": "Adresse fictive 3", "date_recrutement": "2022-09-01", "statut": "Actif", "degrees": (("BAC", "2013-06-15", "verifie"), ("LIC", "2017-06-15", "verifie"), ("MAS", "2019-06-15", "declare")), "title": None, "position": None},
            {"matricule": "DEMO-004", "nom": "Ranaivo", "prenoms": "Mamy", "sexe": "M", "date_naissance": "1993-11-03", "lieu_naissance": "Mahajanga", "contact": "mamy.ranaivo@example.invalid", "adresse": "Adresse fictive 4", "date_recrutement": "2021-01-10", "statut": "Actif", "degrees": (("BAC", "2011-06-15", "verifie"), ("LIC", "2015-06-15", "verifie"), ("MAS", "2017-06-15", "rejete")), "title": None, "position": None},
        )
        for person in people:
            details = {key: value for key, value in person.items() if key not in {"degrees", "title", "position"}}
            personnel_id = perform(client, "POST", "/personnel", headers, details, expected=201)["id"]
            for code, obtained_date, status in person["degrees"]:
                earned_id = perform(client, "POST", f"/personnel/{personnel_id}/diplomes", headers,
                                    {"diplome_id": degrees[code], "date_obtention": obtained_date, "etablissement": "Université fictive", "pays": "Madagascar", "mention": "Bien"}, expected=201)["id"]
                document = create_demo_pdf(f"{person['matricule']} {code}")
                perform(client, "POST", f"/diplomes-obtenus/{earned_id}/justificatif", headers,
                        files={"fichier": (f"{person['matricule']}_{code}.pdf", document, "application/pdf")}, expected=201)
                if status != "declare":
                    perform(client, "POST", f"/diplomes-obtenus/{earned_id}/verification", headers,
                            {"statut": status, "motif": "Document fictif non conforme" if status == "rejete" else ""})
            if person["title"]:
                perform(client, "POST", "/attributions", headers, {"personnel_id": personnel_id, "titre_id": titles[person["title"]], "date_attribution": today, "reference_decision": "DEMO-DECISION"}, expected=201)
            elif person["matricule"] == "DEMO-003":
                perform(client, "POST", "/attributions", headers, {"personnel_id": personnel_id, "titre_id": titles["DOCTORANT"], "date_attribution": today, "reference_decision": "DEMO-REFUS"}, expected=422)
            if person["position"]:
                perform(client, "POST", f"/personnel/{personnel_id}/affectations", headers, {"poste_id": positions[person["position"]], "date_effet": today}, expected=201)
            perform(client, "GET", f"/personnel/{personnel_id}/rapport", headers)
            perform(client, "GET", f"/personnel/{personnel_id}/perspectives", headers)
        total = perform(client, "GET", "/personnel", headers)["total"]
        if total != 4:
            raise RuntimeError("Le nombre de dossiers ne correspond pas aux quatre scénarios attendus.")
    engine.dispose()
    print(f"Base de démonstration créée : {database_file}")
    print(f"Stockage des justificatifs : {demo_directory / 'justificatifs'}")
    print("Comptes : demo_admin, demo_rh, demo_titres, demo_lecture")
    print(f"Mot de passe de démonstration : {demo_password}")


if __name__ == "__main__":
    main()
