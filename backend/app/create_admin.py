# create_admin.py
import getpass
import re

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import User
from app.security import password_hasher


def main():
    username = input("Identifiant administrateur : ").strip()
    password = getpass.getpass("Mot de passe (12 caractères minimum) : ")
    confirmation = getpass.getpass("Confirmer le mot de passe : ")
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", username) or len(password) < 12 or len(password) > 128 or not password.strip() or password != confirmation:
        raise SystemExit("Identifiant ou mot de passe invalide.")
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == username)):
            raise SystemExit("Cet identifiant existe déjà.")
        db.add(User(username=username, password_hash=password_hasher.hash(password), role="administrateur"))
        db.commit()
    print("Administrateur créé.")


if __name__ == "__main__":
    main()
