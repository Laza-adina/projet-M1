# test_personnel.py
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

workspace = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(workspace.name) / "test.db").as_posix()
os.environ["JUSTIFICATIFS_DIR"] = str(Path(workspace.name) / "justificatifs")

from app.database import SessionLocal, engine
from app.main import app
from app.models import User
from app.security import password_hasher


class PersonnelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with SessionLocal() as db:
            db.add_all([
                User(username="admin_test", password_hash=password_hasher.hash("mot-de-passe-solide"), role="administrateur"),
                User(username="gestion", password_hash=password_hasher.hash("mot-de-passe-solide"), role="gestionnaire_rh"),
                User(username="lecture", password_hash=password_hasher.hash("mot-de-passe-solide"), role="consultation"),
            ])
            db.commit()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        engine.dispose()
        workspace.cleanup()

    def login(self, username):
        response = self.client.post("/api/auth/login", json={"username": username, "password": "mot-de-passe-solide"})
        self.assertEqual(response.status_code, 200)
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    def test_automatic_identifiers(self):
        editor = self.login("gestion")
        admin = self.login("admin_test")
        person = {"nom": "Rabe", "prenoms": "Ana", "sexe": "F", "date_naissance": "1990-01-02", "lieu_naissance": "Tana", "date_recrutement": "2020-01-02", "statut": "Actif"}
        first = self.client.post("/api/personnel", json=person, headers=editor)
        second = self.client.post("/api/personnel", json=person, headers=editor)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 201, second.text)
        self.assertEqual(first.json()["matricule"], "PE-001")
        self.assertEqual(second.json()["matricule"], "PE-002")
        for path, body, prefix in (("diplomes", {"intitule": "Master", "niveau": "Master"}, "DI"), ("postes", {"intitule": "Enseignant", "departement": "Sciences"}, "PO")):
            response = self.client.post("/api/" + path, json=body, headers=editor)
            self.assertEqual(response.status_code, 201, response.text)
            self.assertEqual(response.json()["code"], prefix + "-001")
            updated = self.client.put(f"/api/{path}/{response.json()['id']}", json=body, headers=editor)
            self.assertEqual(updated.json()["code"], prefix + "-001")
        users = self.client.get("/api/users", headers=admin).json()["items"]
        self.assertTrue(all(item["identifiant"] == f"USER-{item['id']:03d}" for item in users))

    def test_personnel_dates_on_creation_and_update(self):
        editor = self.login("gestion")
        person = {"matricule": "M-DATES", "nom": "Rabe", "prenoms": "Ana", "sexe": "F", "date_naissance": "1990-01-02", "lieu_naissance": "Tana", "date_recrutement": "2020-01-02", "statut": "Actif"}
        for recruitment in ("1989-01-01", "1990-01-02"):
            response = self.client.post("/api/personnel", json={**person, "date_recrutement": recruitment}, headers=editor)
            self.assertEqual(response.status_code, 422)
        created = self.client.post("/api/personnel", json=person, headers=editor)
        self.assertEqual(created.status_code, 201, created.text)
        response = self.client.put(f"/api/personnel/{created.json()['id']}", json={**person, "date_naissance": "2030-01-01"}, headers=editor)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get(f"/api/personnel/{created.json()['id']}", headers=editor).json()["date_naissance"], "1990-01-02")

    def test_position_requires_validated_degree(self):
        from datetime import date
        admin = self.login("admin_test")
        editor = self.login("gestion")
        person = self.client.post("/api/personnel", json={"matricule": "M-DIP-POSTE", "nom": "Rabe", "prenoms": "Lina", "sexe": "F", "date_naissance": "1990-01-02", "lieu_naissance": "Tana", "date_recrutement": "2020-01-02", "statut": "actif"}, headers=editor).json()["id"]
        degree = self.client.post("/api/diplomes", json={"code": "D-POSTE", "intitule": "Master", "niveau": "Master"}, headers=editor).json()["id"]
        position = self.client.post("/api/postes", json={"code": "P-DIP", "intitule": "Enseignant", "departement": "Sciences", "capacite": 1}, headers=editor).json()["id"]
        url = f"/api/postes/{position}/exigences"
        self.assertEqual(self.client.put(url, json={"diplome_ids": [degree]}, headers=editor).status_code, 403)
        self.assertEqual(self.client.put(url, json={"diplome_ids": [degree]}, headers=admin).status_code, 200)
        assignment_url = f"/api/personnel/{person}/affectations"
        assignment = {"poste_id": position, "date_effet": date.today().isoformat()}
        response = self.client.post(assignment_url, json=assignment, headers=editor)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["diplomes_manquants"][0]["id"], degree)
        earned = self.client.post(f"/api/personnel/{person}/diplomes", json={"diplome_id": degree, "date_obtention": "2020-01-02"}, headers=editor).json()["id"]
        self.assertEqual(self.client.post(assignment_url, json=assignment, headers=editor).status_code, 422)
        self.assertEqual(self.client.post(f"/api/diplomes-obtenus/{earned}/justificatif", files={"fichier": ("master.pdf", b"%PDF-1.4\npreuve\n%%EOF", "application/pdf")}, headers=editor).status_code, 201)
        self.assertEqual(self.client.post(assignment_url, json=assignment, headers=editor).status_code, 422)
        self.assertEqual(self.client.post(f"/api/diplomes-obtenus/{earned}/verification", json={"statut": "verifie"}, headers=admin).status_code, 200)
        self.assertEqual(self.client.post(assignment_url, json=assignment, headers=editor).status_code, 201)

    def test_access_and_personnel_lifecycle(self):
        client = self.client
        self.assertEqual(client.get("/api/personnel").status_code, 401)
        editor = self.login("gestion")
        reader = self.login("lecture")
        data = {"matricule": "M001", "nom": "Rakoto", "prenoms": "Ana", "sexe": "F", "date_naissance": "1990-01-02", "lieu_naissance": "Antananarivo", "date_recrutement": "2020-01-02", "statut": "actif"}
        self.assertEqual(client.post("/api/personnel", json=data, headers=reader).status_code, 403)
        created = client.post("/api/personnel", json=data, headers=editor)
        self.assertEqual(created.status_code, 201, created.text)
        personnel_id = created.json()["id"]
        self.assertEqual(client.post("/api/personnel", json=data, headers=editor).status_code, 409)
        data["nom"] = "Rabe"
        self.assertEqual(client.put(f"/api/personnel/{personnel_id}", json=data, headers=editor).status_code, 200)
        self.assertEqual(client.get("/api/personnel?q=Rabe", headers=reader).json()["total"], 1)
        self.assertEqual(client.delete(f"/api/personnel/{personnel_id}", headers=editor).status_code, 204)
        self.assertEqual(client.get("/api/personnel", headers=editor).json()["total"], 0)
        history = client.get(f"/api/personnel/{personnel_id}/history", headers=reader).json()
        self.assertEqual([event["event_type"] for event in history], ["creation", "modification", "archivage"])
        trash = client.get("/api/corbeille", headers=reader)
        self.assertEqual(trash.status_code, 200)
        archived = next(item for item in trash.json()["items"] if item["type"] == "personnel" and item["id"] == personnel_id)
        self.assertEqual(archived["auteur"], "gestion")
        self.assertIsNotNone(archived["date"])
        self.assertEqual(client.post(f"/api/corbeille/personnel/{personnel_id}/restaurer", headers=reader).status_code, 403)
        self.assertEqual(client.post(f"/api/corbeille/personnel/{personnel_id}/restaurer", headers=editor).status_code, 200)
        self.assertEqual(client.get(f"/api/personnel/{personnel_id}", headers=reader).status_code, 200)
        self.assertFalse(any(item["type"] == "personnel" and item["id"] == personnel_id for item in client.get("/api/corbeille", headers=reader).json()["items"]))
        self.assertEqual(client.post(f"/api/corbeille/personnel/{personnel_id}/restaurer", headers=editor).status_code, 404)
        self.assertEqual(client.post("/api/auth/logout", headers=editor).status_code, 204)
        self.assertEqual(client.get("/api/personnel", headers=editor).status_code, 401)

    def test_catalogue_validation_and_permissions(self):
        editor = self.login("gestion")
        reader = self.login("lecture")
        for path, data in (
            ("titres", {"code": "T1", "libelle": "Maître de conférences", "rang": 1}),
            ("postes", {"code": "P1", "intitule": "Enseignant", "departement": "Sciences", "capacite": 1}),
            ("diplomes", {"code": "D1", "intitule": "Doctorat", "niveau": "Doctorat"}),
        ):
            self.assertEqual(self.client.post("/api/" + path, json=data, headers=reader).status_code, 403)
            result = self.client.post("/api/" + path, json=data, headers=editor)
            self.assertEqual(result.status_code, 201, result.text)
            self.assertEqual(self.client.post("/api/" + path, json=data, headers=editor).status_code, 409)
            record_id = result.json()["id"]
            self.assertEqual(self.client.get(f"/api/{path}/{record_id}", headers=reader).status_code, 200)
            self.assertEqual(self.client.put(f"/api/{path}/{record_id}", json=data, headers=editor).status_code, 200)
        self.assertEqual(self.client.post("/api/postes", json={"code": "X", "intitule": "X", "departement": "X", "capacite": 0}, headers=editor).status_code, 422)

    def test_strict_title_eligibility(self):
        from datetime import date
        editor = self.login("gestion")
        reader = self.login("lecture")
        admin = self.login("admin_test")
        today = date.today().isoformat()
        person = self.client.post("/api/personnel", json={"matricule":"M-ELIG", "nom":"Rabe", "prenoms":"Mina", "sexe":"F", "date_naissance":"1990-01-02", "lieu_naissance":"Tana", "date_recrutement":"2020-01-02", "statut":"actif"}, headers=editor).json()["id"]
        degree = self.client.post("/api/diplomes", json={"code":"D-ELIG", "intitule":"Doctorat", "niveau":"Doctorat"}, headers=editor).json()["id"]
        title = self.client.post("/api/titres", json={"code":"T-ELIG", "libelle":"Professeur"}, headers=editor).json()["id"]
        base = {"personnel_id": person, "titre_id": title, "date_attribution": today, "reference_decision":"DEC-1"}
        self.assertEqual(self.client.post("/api/attributions", json=base, headers=editor).status_code, 409)
        requirement = self.client.put(f"/api/titres/{title}/exigences", json={"diplome_ids":[degree], "date_effet":today}, headers=editor)
        self.assertEqual(requirement.status_code, 201, requirement.text)
        diploma = self.client.post(f"/api/personnel/{person}/diplomes", json={"diplome_id":degree, "date_obtention":"2020-01-02", "etablissement":"Université"}, headers=editor)
        self.assertEqual(diploma.status_code, 201, diploma.text)
        situation = self.client.get(f"/api/personnel/{person}/perspectives", headers=editor).json()
        self.assertEqual(situation["diplomes_verifies"], [])
        rejected = self.client.post("/api/attributions", json=base, headers=editor)
        self.assertEqual(rejected.status_code, 422, rejected.text)
        self.assertEqual(rejected.json()["detail"]["diplomes_manquants"][0]["id"], degree)
        degree_id = diploma.json()["id"]
        self.assertEqual(self.client.post(f"/api/diplomes-obtenus/{degree_id}/verification", json={"statut":"verifie"}, headers=reader).status_code, 403)
        self.assertEqual(self.client.post(f"/api/diplomes-obtenus/{degree_id}/verification", json={"statut":"verifie"}, headers=editor).status_code, 403)
        self.assertEqual(self.client.post(f"/api/diplomes-obtenus/{degree_id}/verification", json={"statut":"verifie"}, headers=admin).status_code, 422)
        uploaded = self.client.post(f"/api/diplomes-obtenus/{degree_id}/justificatif", files={"fichier": ("preuve.pdf", b"%PDF-1.4\npreuve\n%%EOF", "application/pdf")}, headers=editor)
        self.assertEqual(uploaded.status_code, 201, uploaded.text)
        self.assertEqual(self.client.post(f"/api/diplomes-obtenus/{degree_id}/verification", json={"statut":"verifie"}, headers=admin).status_code, 200)
        result = self.client.post("/api/attributions", json=base, headers=editor)
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(result.json()["version_exigences"], 1)
        situation = self.client.get(f"/api/personnel/{person}/perspectives", headers=editor).json()
        self.assertEqual(situation["titres_detenus"][0]["libelle"], "Professeur")
        people = self.client.get("/api/personnel?q=M-ELIG", headers=editor).json()["items"]
        self.assertIn("Professeur", people[0]["titres_detenus"])
        dashboard = self.client.get("/api/dashboard", headers=editor).json()
        self.assertTrue(any(item["label"] == "Professeur" for item in dashboard["graphiques"]["titres"]))
        self.assertTrue(any(item["label"] == "Doctorat" for item in dashboard["graphiques"]["diplomes"]))
        self.assertEqual(situation["diplomes_verifies"][0]["intitule"], "Doctorat")
        self.assertFalse(situation["estimation"]["disponible"])
        self.assertEqual(self.client.post("/api/attributions", json=base, headers=editor).status_code, 409)
        history = self.client.get(f"/api/personnel/{person}/history", headers=editor).json()
        self.assertIn("attribution_refusee", [item["event_type"] for item in history])
        self.assertIn("titre_attribue", [item["event_type"] for item in history])
        report_response = self.client.get(f"/api/personnel/{person}/rapport", headers=editor)
        self.assertEqual(report_response.status_code, 200, report_response.text)
        report = report_response.json()
        self.assertEqual(report["identite"]["matricule"], "M-ELIG")
        self.assertEqual(report["diplomes"][0]["intitule"], "Doctorat")
        self.assertEqual(report["diplomes"][0]["statut"], "verifie")
        self.assertEqual(report["titres"][0]["libelle"], "Professeur")
        self.assertFalse(report["historique_incomplet"])
        self.assertEqual(self.client.get(f"/api/personnel/{person}/rapport").status_code, 401)
        self.client.put(f"/api/diplomes/{degree}", json={"code":"D-ELIG", "intitule":"Nouveau libellé", "niveau":"Doctorat"}, headers=editor)
        self.assertEqual(self.client.get(f"/api/personnel/{person}/rapport", headers=editor).json()["diplomes"][0]["intitule"], "Doctorat")
        new_version = self.client.put(f"/api/titres/{title}/exigences", json={"diplome_ids":[degree], "date_effet":today}, headers=editor)
        self.assertEqual(new_version.json()["version"], 2)

    def test_assignment_capacity_and_history(self):
        from datetime import date
        editor = self.login("gestion")
        reader = self.login("lecture")
        today = date.today().isoformat()
        base = {"nom":"Rabe", "prenoms":"Mina", "sexe":"F", "date_naissance":"1990-01-02", "lieu_naissance":"Tana", "date_recrutement":"2020-01-02", "statut":"actif"}
        people = []
        for number in (1, 2):
            response = self.client.post("/api/personnel", json={**base, "matricule": f"M-ASSIGN-{number}"}, headers=editor)
            self.assertEqual(response.status_code, 201, response.text)
            people.append(response.json()["id"])
        position_data = {"code":"POST-ASSIGN", "intitule":"Enseignant", "departement":"Sciences", "capacite":1}
        position = self.client.post("/api/postes", json=position_data, headers=editor).json()["id"]
        payload = {"poste_id":position,"date_effet":today}
        self.assertEqual(self.client.post(f"/api/personnel/{people[0]}/affectations", json=payload, headers=reader).status_code, 403)
        self.assertEqual(self.client.post(f"/api/personnel/{people[0]}/affectations", json=payload, headers=editor).status_code, 201)
        self.assertEqual(self.client.post(f"/api/personnel/{people[1]}/affectations", json=payload, headers=editor).status_code, 409)
        self.assertEqual(self.client.delete(f"/api/personnel/{people[0]}", headers=editor).status_code, 409)
        self.assertEqual(self.client.post(f"/api/personnel/{people[0]}/affectations/fin", json={"date_effet":today}, headers=editor).status_code, 200)
        self.assertEqual(self.client.post(f"/api/personnel/{people[1]}/affectations", json=payload, headers=editor).status_code, 201)
        dashboard = self.client.get("/api/dashboard", headers=reader)
        self.assertEqual(dashboard.status_code, 200)
        self.assertGreaterEqual(dashboard.json()["personnel_affecte"], 1)
        self.assertGreaterEqual(dashboard.json()["postes_occupes"], 1)
        self.assertTrue(any(item["label"] == "Enseignant" and item["value"] >= 1 for item in dashboard.json()["graphiques"]["postes"]))
        self.assertTrue(dashboard.json()["activites_recentes"])
        history = self.client.get(f"/api/personnel/{people[0]}/affectations", headers=reader).json()
        self.assertEqual(history[0]["date_fin"], today)
        events = self.client.get(f"/api/personnel/{people[0]}/history", headers=reader).json()
        self.assertEqual([event["event_type"] for event in events][-2:], ["affectation_poste", "fin_affectation"])
        perspectives = self.client.get(f"/api/personnel/{people[1]}/perspectives", headers=reader)
        self.assertEqual(perspectives.status_code, 200, perspectives.text)
        self.assertEqual(perspectives.json()["poste_actuel"]["intitule"], "Enseignant")
        self.assertFalse(perspectives.json()["estimation"]["disponible"])
        self.assertIsNone(perspectives.json()["estimation"]["probabilite"])
        self.assertEqual(self.client.get(f"/api/personnel/{people[1]}/perspectives").status_code, 401)
        report = self.client.get(f"/api/personnel/{people[0]}/rapport", headers=reader).json()
        self.assertEqual(report["postes"][0]["intitule"], "Enseignant")
        self.assertEqual(report["postes"][0]["date_fin"], today)
        self.assertEqual(report["postes"][0]["duree_jours"], 0)

    def test_user_administration_and_session_revocation(self):
        admin = self.login("admin_test")
        reader = self.login("lecture")
        self.assertEqual(self.client.get("/api/users", headers=reader).status_code, 403)
        payload = {"username": "second-user", "password": "strong-password-123", "role": "consultation"}
        created = self.client.post("/api/users", json=payload, headers=admin)
        self.assertEqual(created.status_code, 201, created.text)
        target_id = created.json()["id"]
        self.assertNotIn("password_hash", created.json())
        self.assertEqual(self.client.post("/api/users", json=payload, headers=admin).status_code, 409)
        login = self.client.post("/api/auth/login", json={"username": "second-user", "password": "strong-password-123"})
        token = {"Authorization": "Bearer " + login.json()["access_token"]}
        updated = self.client.put(f"/api/users/{target_id}", json={"role":"gestionnaire_rh", "active":True}, headers=admin)
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(self.client.get("/api/users/me", headers=token).status_code, 401)
        relogin = self.client.post("/api/auth/login", json={"username":"second-user", "password":"strong-password-123"})
        token = {"Authorization": "Bearer " + relogin.json()["access_token"]}
        reset = self.client.post(f"/api/users/{target_id}/reset-password", json={"password":"new-strong-password-123"}, headers=admin)
        self.assertEqual(reset.status_code, 200, reset.text)
        self.assertEqual(self.client.get("/api/users/me", headers=token).status_code, 401)
        login = self.client.post("/api/auth/login", json={"username":"second-user", "password":"new-strong-password-123"})
        token = {"Authorization": "Bearer " + login.json()["access_token"]}
        self.assertEqual(self.client.put(f"/api/users/{target_id}", json={"role":"consultation", "active":False}, headers=admin).status_code, 200)
        self.assertEqual(self.client.get("/api/users/me", headers=token).status_code, 401)
        events = self.client.get("/api/security-events", headers=admin)
        self.assertEqual(events.status_code, 200)
        self.assertTrue(any(event["action"] == "reinitialisation_mot_de_passe" for event in events.json()["items"]))
        self.assertNotIn("strong-password", events.text)
        me = self.client.get("/api/users/me", headers=admin).json()
        self.assertEqual(self.client.put(f"/api/users/{me['id']}", json={"role":"consultation", "active":True}, headers=admin).status_code, 409)

    def test_password_change_and_lockout(self):
        admin = self.login("admin_test")
        payload = {"username":"password-test", "password":"old-password-123", "role":"consultation"}
        self.assertEqual(self.client.post("/api/users", json=payload, headers=admin).status_code, 201)
        login = self.client.post("/api/auth/login", json=payload)
        token = {"Authorization":"Bearer " + login.json()["access_token"]}
        self.assertEqual(self.client.post("/api/users/me/password", json={"current_password":"incorrect", "new_password":"new-password-123"}, headers=token).status_code, 400)
        self.assertEqual(self.client.post("/api/users/me/password", json={"current_password":"old-password-123", "new_password":"new-password-123"}, headers=token).status_code, 200)
        self.assertEqual(self.client.get("/api/users/me", headers=token).status_code, 401)
        for _ in range(5):
            self.assertEqual(self.client.post("/api/auth/login", json={"username":"password-test", "password":"bad"}).status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login", json={"username":"password-test", "password":"new-password-123"}).status_code, 401)

    def test_title_manager_permissions(self):
        admin = self.login("admin_test")
        created = self.client.post("/api/users", json={"username":"titres-test", "password":"strong-password-123", "role":"responsable_titres"}, headers=admin)
        self.assertEqual(created.status_code, 201, created.text)
        login = self.client.post("/api/auth/login", json={"username":"titres-test", "password":"strong-password-123"})
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        title = self.client.post("/api/titres", json={"code":"T-RESP", "libelle":"Professeur"}, headers=headers)
        self.assertEqual(title.status_code, 201, title.text)
        self.assertEqual(self.client.post("/api/postes", json={"code":"P-RESP", "intitule":"Poste", "departement":"Sciences"}, headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/users", headers=headers).status_code, 403)
        matrix = self.client.get("/api/permissions", headers=headers)
        self.assertEqual(matrix.status_code, 200)
        title_permissions = next(item for item in matrix.json()["resources"] if item["resource"] == "Titres, exigences et attributions")
        self.assertIn("responsable_titres", title_permissions["modifier"])

    def test_report_flags_old_events_without_historical_details(self):
        from datetime import date
        import json
        from app.models import CareerEvent, User
        from sqlalchemy import select
        admin = self.login("admin_test")
        record = self.client.post("/api/personnel", json={"matricule":"M-OLD", "nom":"Rabe", "prenoms":"Mina", "sexe":"F", "date_naissance":"1990-01-02", "lieu_naissance":"Tana", "date_recrutement":"2020-01-02", "statut":"actif"}, headers=admin).json()
        with SessionLocal() as db:
            actor = db.scalar(select(User).where(User.username == "admin_test"))
            db.add(CareerEvent(personnel_id=record["id"], actor_id=actor.id, event_type="diplome_declare", effective_date=date.today(), new_value=json.dumps({"diplome_obtenu_id": 100, "diplome_id": 7})))
            db.commit()
        report = self.client.get(f"/api/personnel/{record['id']}/rapport", headers=admin).json()
        self.assertTrue(report["historique_incomplet"])
        self.assertIsNone(report["diplomes"][0]["intitule"])

    def test_degree_attachment_validation_and_reverification(self):
        from app.api.justificatifs import MAX_BYTES
        editor = self.login("gestion")
        admin = self.login("admin_test")
        reader = self.login("lecture")
        person = self.client.post("/api/personnel", json={"matricule":"M-DOC", "nom":"Rabe", "prenoms":"Ana", "sexe":"F", "date_naissance":"1990-01-02", "lieu_naissance":"Tana", "date_recrutement":"2020-01-02", "statut":"actif"}, headers=editor).json()["id"]
        degree = self.client.post("/api/diplomes", json={"code":"D-DOC", "intitule":"Doctorat", "niveau":"Doctorat"}, headers=editor).json()["id"]
        earned = self.client.post(f"/api/personnel/{person}/diplomes", json={"diplome_id":degree, "date_obtention":"2020-01-02", "etablissement":"Université"}, headers=editor).json()["id"]
        url = f"/api/diplomes-obtenus/{earned}/justificatif"
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.client.get(url, headers=reader).status_code, 403)
        self.assertEqual(self.client.get(url, headers=editor).status_code, 404)
        self.assertEqual(self.client.post(url, files={"fichier":("preuve.pdf", b"incorrect", "application/pdf")}, headers=editor).status_code, 415)
        self.assertEqual(self.client.post(url, files={"fichier":("preuve.png", b"%PDF-1.4 test", "image/png")}, headers=editor).status_code, 415)
        self.assertEqual(self.client.post(url, files={"fichier":("preuve.pdf", b"%PDF-" + b"x" * MAX_BYTES, "application/pdf")}, headers=editor).status_code, 413)
        self.assertEqual(len(list((Path(workspace.name) / "justificatifs").iterdir())), 0)
        data = b"%PDF-1.4\npreuve\n%%EOF"
        created = self.client.post(url, files={"fichier":("../../preuve.pdf", data, "text/plain")}, headers=editor)
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["type_mime"], "application/pdf")
        self.assertEqual(created.json()["nom_fichier"], "preuve.pdf")
        from unittest.mock import patch
        public_path = str(Path(__file__).resolve().parents[2] / "frontend")
        with patch.dict(os.environ, {"JUSTIFICATIFS_DIR": public_path}):
            self.assertEqual(self.client.post(url, files={"fichier":("preuve.pdf", data, "application/pdf")}, headers=editor).status_code, 500)
        self.assertEqual(self.client.get(url + "/telechargement", headers=editor).content, data)
        self.assertEqual(self.client.get(url + "/telechargement", headers=reader).status_code, 403)
        self.assertEqual(self.client.post(f"/api/diplomes-obtenus/{earned}/verification", json={"statut":"verifie"}, headers=admin).status_code, 200)
        from datetime import date
        today = date.today().isoformat()
        title = self.client.post("/api/titres", json={"code":"T-DOC", "libelle":"Professeur"}, headers=editor).json()["id"]
        self.assertEqual(self.client.put(f"/api/titres/{title}/exigences", json={"diplome_ids":[degree], "date_effet":today}, headers=editor).status_code, 201)
        self.assertEqual(self.client.post("/api/attributions", json={"personnel_id":person, "titre_id":title, "date_attribution":today, "reference_decision":"DEC-DOC"}, headers=editor).status_code, 201)
        updated = self.client.post(url, files={"fichier":("nouveau.pdf", b"%PDF-1.4\nreplacement\n%%EOF", "application/pdf")}, headers=editor)
        self.assertEqual(updated.status_code, 201, updated.text)
        self.assertTrue(updated.json()["reverification_requise"])
        self.assertEqual(updated.json()["titres_concernes"], ["Professeur"])
        self.assertEqual(self.client.get(f"/api/personnel/{person}/diplomes", headers=editor).json()[0]["statut"], "declare")
        self.assertEqual(self.client.get(url, headers=editor).json()["nom_fichier"], "nouveau.pdf")
        report = self.client.get(f"/api/personnel/{person}/rapport", headers=editor).json()
        self.assertEqual(report["diplomes"][0]["statut"], "declare")
        self.assertIn("diplome_revalidation_requise", [event["type"] for event in report["evenements"]])

    def test_position_requires_administrator_defined_titles(self):
        from datetime import date
        admin = self.login("admin_test")
        editor = self.login("gestion")
        reader = self.login("lecture")
        today = date.today().isoformat()
        person_data = {"matricule":"M-DIRECTEUR", "nom":"Rabe", "prenoms":"Ana", "sexe":"F", "date_naissance":"1990-01-02", "lieu_naissance":"Tana", "date_recrutement":"2020-01-02", "statut":"actif"}
        person = self.client.post("/api/personnel", json=person_data, headers=editor).json()["id"]
        post = self.client.post("/api/postes", json={"code":"DIRECTEUR", "intitule":"Directeur", "departement":"Sciences"}, headers=editor).json()["id"]
        title = self.client.post("/api/titres", json={"code":"PROF-DIR", "libelle":"Professeur"}, headers=admin).json()["id"]
        other = self.client.post("/api/titres", json={"code":"OTHER-DIR", "libelle":"Autre titre"}, headers=admin).json()["id"]
        path = f"/api/postes/{post}/exigences"
        self.assertEqual(self.client.put(path, json={"titre_ids":[title]}, headers=editor).status_code, 403)
        self.assertEqual(self.client.put(path, json={"titre_ids":[title, title]}, headers=admin).status_code, 422)
        self.assertEqual(self.client.put(path, json={"titre_ids":[999999]}, headers=admin).status_code, 422)
        self.assertEqual(self.client.put(path, json={"titre_ids":[title]}, headers=admin).status_code, 200)
        self.assertEqual(self.client.get(path, headers=reader).json()["titres"][0]["libelle"], "Professeur")
        assign_path = f"/api/personnel/{person}/affectations"
        assign = {"poste_id":post, "date_effet":today}
        refused = self.client.post(assign_path, json=assign, headers=editor)
        self.assertEqual(refused.status_code, 422)
        self.assertEqual(refused.json()["detail"]["titres_manquants"][0]["libelle"], "Professeur")
        self.assertEqual(self.client.get(assign_path, headers=reader).json(), [])
        self.assertEqual(self.client.put(f"/api/titres/{title}/exigences", json={"diplome_ids":[], "date_effet":today, "confirmer_sans_diplome":True}, headers=admin).status_code, 201)
        self.assertEqual(self.client.post("/api/attributions", json={"personnel_id":person, "titre_id":title, "date_attribution":today, "reference_decision":"DEC-DIR"}, headers=editor).status_code, 201)
        from datetime import timedelta
        future_person = self.client.post("/api/personnel", json={**person_data, "matricule":"M-FUTUR"}, headers=editor).json()["id"]
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        self.assertEqual(self.client.post("/api/attributions", json={"personnel_id":future_person, "titre_id":title, "date_attribution":tomorrow, "reference_decision":"DEC-FUTURE"}, headers=editor).status_code, 201)
        future_attempt = self.client.post(f"/api/personnel/{future_person}/affectations", json=assign, headers=editor)
        self.assertEqual(future_attempt.status_code, 422)
        self.assertEqual(future_attempt.json()["detail"]["titres_manquants"][0]["id"], title)
        self.assertEqual(self.client.post(assign_path, json=assign, headers=editor).status_code, 201)
        self.assertEqual(self.client.put(path, json={"titre_ids":[title, other]}, headers=admin).status_code, 200)
        self.assertIsNone(self.client.get(assign_path, headers=reader).json()[0]["date_fin"])
        self.assertEqual(self.client.post(f"/api/personnel/{person}/affectations/fin", json={"date_effet":today}, headers=editor).status_code, 200)
        refused = self.client.post(assign_path, json=assign, headers=editor)
        self.assertEqual(refused.status_code, 422)
        self.assertEqual(refused.json()["detail"]["titres_manquants"][0]["id"], other)
        self.assertEqual(self.client.put(path, json={"titre_ids":[]}, headers=admin).status_code, 200)
        self.assertEqual(self.client.post(assign_path, json=assign, headers=editor).status_code, 201)
        events = self.client.get("/api/security-events", headers=admin).json()["items"]
        self.assertTrue(any(event["action"] == "modification_exigences_poste" for event in events))


if __name__ == "__main__":
    unittest.main()
