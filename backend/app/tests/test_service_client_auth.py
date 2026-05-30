from fastapi import status
import pytest

from app.core.security import get_password_hash
from app.models.service_client import ServiceClient


TOKEN_URL = "/api/v1/auth/token"
EVALUATE_URL = "/api/v1/evaluate"


# Ces tests valident l'authentification machine-to-machine (OAuth2 client credentials).
@pytest.fixture(autouse=True)
def disable_external_send(monkeypatch):
    # Évite les appels HTTP externes pendant les tests.
    monkeypatch.setattr("app.services.execution_service.settings.OTHER_PLATFORM_URL", "")


def create_service_client(db_session, *, client_id: str, raw_secret: str, scopes: str, is_active: bool = True):
    # Helper pour créer un client applicatif en base avec secret hashé.
    client = ServiceClient(
        client_id=client_id,
        client_secret_hash=get_password_hash(raw_secret),
        scopes=scopes,
        is_active=is_active,
    )
    db_session.add(client)
    db_session.commit()
    db_session.refresh(client)
    return client


class TestServiceClientAuth:
    # Vérifie qu'un client valide obtient un access token.
    def test_token_success(self, client, db_session):
        create_service_client(
            db_session,
            client_id="project-2",
            raw_secret="VeryStrongSecret123",
            scopes="evaluate:run",
        )

        response = client.post(
            TOKEN_URL,
            json={"client_id": "project-2", "client_secret": "VeryStrongSecret123"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0
        assert data["scope"] == "evaluate:run"

    # Vérifie qu'un mauvais secret est rejeté (401).
    def test_token_rejects_invalid_secret(self, client, db_session):
        create_service_client(
            db_session,
            client_id="project-2",
            raw_secret="VeryStrongSecret123",
            scopes="evaluate:run",
        )

        response = client.post(
            TOKEN_URL,
            json={"client_id": "project-2", "client_secret": "wrong-secret"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # Vérifie l'accès à /evaluate avec un token service et le bon scope.
    def test_evaluate_with_service_token_and_scope(self, client, db_session):
        create_service_client(
            db_session,
            client_id="project-2",
            raw_secret="VeryStrongSecret123",
            scopes="evaluate:run",
        )

        token_response = client.post(
            TOKEN_URL,
            json={"client_id": "project-2", "client_secret": "VeryStrongSecret123"},
        )
        assert token_response.status_code == status.HTTP_200_OK
        access_token = token_response.json()["access_token"]

        from app.main import app
        from app.core.dependencies import get_current_evaluate_principal

        app.dependency_overrides.pop(get_current_evaluate_principal, None)

        response = client.post(
            EVALUATE_URL,
            json={"data": {"age": 30, "income": 4000}},
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert "valid" in body
        assert "eligible" in body

    # Vérifie le refus de /evaluate quand le scope requis est absent.
    def test_evaluate_rejects_without_scope(self, client, db_session):
        create_service_client(
            db_session,
            client_id="project-2",
            raw_secret="VeryStrongSecret123",
            scopes="other:scope",
        )

        token_response = client.post(
            TOKEN_URL,
            json={"client_id": "project-2", "client_secret": "VeryStrongSecret123"},
        )
        assert token_response.status_code == status.HTTP_200_OK
        access_token = token_response.json()["access_token"]

        # Remove default dependency override to test real scope check for this call
        from app.main import app
        from app.core.dependencies import get_current_evaluate_principal

        app.dependency_overrides.pop(get_current_evaluate_principal, None)

        response = client.post(
            EVALUATE_URL,
            json={"data": {"age": 30}},
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "evaluate:run" in response.json()["detail"]
