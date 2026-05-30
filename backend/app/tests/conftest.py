"""
Fixtures partagées pour les tests pytest.

Stratégie :
- On utilise SQLite en mode fichier temporaire à la place de PostgreSQL.
- Les variables d'environnement sont définies AVANT tout import de l'app
  pour que database.py utilise SQLite dès son premier import.
- Chaque test reçoit une session propre (rollback automatique en fin de test).
- Les dépendances FastAPI (get_db, auth) sont surchargées via dependency_overrides.
"""

import os

# ── Doit être défini AVANT tout import de l'app ──────────────────────────────
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_rules.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only-not-for-production")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user, get_current_admin_user
from app.main import app
from app.models.user import User, UserRole
from app.models.rule import Rule  # noqa: F401 – nécessaire pour que la table soit connue de Base
from app.models.execution_log import ExecutionLog  # noqa: F401 – nécessaire pour que la table soit connue de Base
from app.models.service_client import ServiceClient  # noqa: F401 – nécessaire pour que la table soit connue de Base
from app.core.dependencies import get_current_evaluate_principal

# ── Moteur SQLite dédié aux tests ────────────────────────────────────────────
TEST_DATABASE_URL = "sqlite:///./test_rules.db"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


# ── Création / suppression des tables (une seule fois par session pytest) ────
@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Crée toutes les tables SQLite avant les tests, les supprime après."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


# ── Nettoyage des données entre chaque test ───────────────────────────────────
@pytest.fixture(autouse=True)
def clean_tables(setup_database):
    """Vide les tables Rules et Users à la fin de chaque test pour isolation totale."""
    yield
    session = TestingSessionLocal()
    try:
        session.query(ExecutionLog).delete()
        session.query(ServiceClient).delete()
        session.query(Rule).delete()
        session.query(User).delete()
        session.commit()
    finally:
        session.close()


# ── Session DB par test ───────────────────────────────────────────────────────
@pytest.fixture
def db_session(clean_tables):
    """Fournit une session SQLAlchemy pour un test."""
    session = TestingSessionLocal()
    yield session
    session.close()


# ── Utilisateur admin de test ─────────────────────────────────────────────────
@pytest.fixture
def admin_user(db_session):
    """Crée un utilisateur admin dans la base de test."""
    from app.core.security import get_password_hash

    user = User(
        email="admin@test.com",
        hashed_password=get_password_hash("TestPassword123"),
        name="Admin Test",
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


# ── Client HTTP de test avec dépendances surchargées ─────────────────────────
@pytest.fixture
def client(db_session, admin_user):
    """
    Retourne un TestClient FastAPI avec :
      - la DB surchargée vers SQLite de test
      - l'authentification surchargée vers l'admin de test
    """

    def override_get_db():
        yield db_session

    def override_get_current_user():
        return admin_user

    def override_get_current_admin_user():
        return admin_user

    def override_get_current_evaluate_principal():
        return {
            "principal_type": "user",
            "user_id": admin_user.id,
            "user": admin_user,
        }

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[get_current_admin_user] = override_get_current_admin_user
    app.dependency_overrides[get_current_evaluate_principal] = override_get_current_evaluate_principal

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
