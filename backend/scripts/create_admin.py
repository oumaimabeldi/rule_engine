import sys
import os


script_dir = os.path.dirname(os.path.abspath(__file__))
import sys
import os
import getpass
import re
import secrets
import string



script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.insert(0, project_root)


from sqlalchemy.exc import OperationalError
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.repositories.user_repository import UserRepository
from app.models.user import UserRole


def ensure_tables_exist():
    print("Skipping metadata.create_all – use alembic migrations instead.")


def prompt_env_or_input(name: str, env_key: str, hidden: bool = False) -> str:

    val = os.environ.get(env_key)
    if val:
        return val

    prompt = f"{name}: "
    if hidden:
        return getpass.getpass(prompt)
    return input(prompt)


def validate_password(pw: str) -> bool:
    if len(pw) < 8:
        return False
    
    if not re.search(r"\d", pw):
        return False
    if not re.search(r"[A-Za-z]", pw):
        return False
    return True


def create_admin():
    db = SessionLocal()
    try:
        repo = UserRepository(db)

        email = prompt_env_or_input("Email (ADMIN_EMAIL)", "ADMIN_EMAIL").strip()
        name = prompt_env_or_input("Nom (ADMIN_NAME)", "ADMIN_NAME").strip() or "Administrateur Système"

        if not email:
            print("✗ Email requis pour créer l'admin.")
            return

        existing = repo.get_by_email(email)
        if existing:
            print(f"✓ Admin existe déjà : {email} (ID = {existing.id})")
            return

        # Password: prefer ADMIN_PASSWORD env var; otherwise generate a temporary strong password
        pwd = os.environ.get("ADMIN_PASSWORD")
        must_change = False
        if not pwd:
            # generate a password with letters, digits and punctuation
            alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
            while True:
                pwd = "".join(secrets.choice(alphabet) for _ in range(16))
                # ensure it meets basic policy
                if validate_password(pwd) and re.search(r"[!@#\$%\^&\*()\-_=+]", pwd):
                    break
            must_change = True
            print("\n⚠ Mot de passe temporaire généré (AFFICHÉ UNE SEULE FOIS) :")
            print(pwd)
            print("Conservez-le en lieu sûr et forcez le changement de mot de passe au premier login.\n")

        hashed_pwd = get_password_hash(pwd)

        admin = repo.create_admin(
            email=email,
            hashed_password=hashed_pwd,
            name=name,
            role=UserRole.ADMIN,
            must_change_password=must_change
        )

        print("\n" + "="*70)
        print("   ✓ ADMIN CRÉÉ AVEC SUCCÈS !")
        print("="*70)
        print(f"  Email     : {admin.email}")
        print(f"  Rôle      : {admin.role}")
        print(f"  ID        : {admin.id}")
        print(f"  Créé le   : {admin.created_at}")
        print("="*70)
        print("✓ Pensez à supprimer ou restreindre ce script après usage.\n")

    except Exception as e:
        print("✗ Erreur création admin :", str(e))
        raise
    finally:
        db.close()


if __name__ == "__main__":
    print("Démarrage création admin...")
    ensure_tables_exist()
    create_admin()