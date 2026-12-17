# identifiants.py
import re

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models import CompteurIdentifiant


def prochain_identifiant(db, prefixe, colonne):
    expression = re.compile(rf"^{re.escape(prefixe)}-(\d+)$")
    ancien_maximum = 0
    for valeur in db.scalars(select(colonne)).all():
        correspondance = expression.fullmatch(valeur or "")
        if correspondance:
            ancien_maximum = max(ancien_maximum, int(correspondance.group(1)))
    dialecte = db.get_bind().dialect.name
    if dialecte not in ("sqlite", "postgresql"):
        raise RuntimeError("La génération des identifiants nécessite SQLite ou PostgreSQL.")
    insertion = (sqlite_insert if dialecte == "sqlite" else postgresql_insert)(CompteurIdentifiant)
    insertion = insertion.values(prefixe=prefixe, valeur=ancien_maximum + 1)
    from sqlalchemy import case
    valeur = case((CompteurIdentifiant.valeur < ancien_maximum, ancien_maximum), else_=CompteurIdentifiant.valeur) + 1
    commande = insertion.on_conflict_do_update(index_elements=[CompteurIdentifiant.prefixe], set_={"valeur": valeur}).returning(CompteurIdentifiant.valeur)
    numero = db.execute(commande).scalar_one()
    return f"{prefixe}-{numero:03d}"
