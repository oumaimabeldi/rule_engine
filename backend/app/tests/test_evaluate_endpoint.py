from fastapi import status
import pytest


BASE_URL = "/api/v1/evaluate"
RULES_URL = "/api/v1/rules"


# Ces tests se concentrent sur le comportement métier de /evaluate
# (résultat, règles actives/inactives, priorité, validation du payload).
@pytest.fixture(autouse=True)
def patch_execution_dependencies(monkeypatch):
    # On mock l'évaluateur pour rendre les tests stables et indépendants
    # de la librairie json-logic.
    def fake_execute_rule(logic: dict, data: dict):
        if ">=" in logic:
            left, right = logic[">="]
            if isinstance(left, dict) and "var" in left:
                return data.get(left["var"]) >= right
            return left >= right

        if "==" in logic:
            left, right = logic["=="]
            if isinstance(left, dict) and "var" in left:
                return data.get(left["var"]) == right
            return left == right

        raise ValueError("Unsupported test operator")

    monkeypatch.setattr("app.services.execution_service.execute_rule", fake_execute_rule)
    # On désactive l'appel externe pour ne tester que l'évaluation.
    monkeypatch.setattr("app.services.execution_service.settings.OTHER_PLATFORM_URL", "")


def create_rule(client, *, name: str, category: str, priority: int, condition: dict, status_value: str = "Active"):
    # Helper utilitaire pour créer des règles dans les scénarios de test.
    payload = {
        "name": name,
        "description": f"{name} description",
        "condition": condition,
        "action": {"tag": name},
        "category": category,
        "priority": priority,
        "status": status_value,
    }
    response = client.post(RULES_URL, json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


class TestEvaluateEndpoint:
    # Cas nominal: les 2 catégories sont évaluées correctement.
    def test_evaluate_returns_decision_and_details(self, client):
        create_rule(
            client,
            name="Validation age >= 18",
            category="Validation",
            priority=1,
            condition={">=": [{"var": "age"}, 18]},
        )
        create_rule(
            client,
            name="Eligibility income >= 3000",
            category="Eligibility",
            priority=1,
            condition={">=": [{"var": "income"}, 3000]},
        )

        response = client.post(BASE_URL, json={"data": {"age": 30, "income": 4500}})

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["valid"] is True
        assert body["eligible"] is True
        assert len(body["details"]["validation"]) == 1
        assert len(body["details"]["eligibility"]) == 1

    # Vérifie qu'une règle Inactive est ignorée par le moteur.
    def test_evaluate_ignores_inactive_rules(self, client):
        create_rule(
            client,
            name="Inactive validation should be ignored",
            category="Validation",
            priority=1,
            condition={"==": [{"var": "age"}, 999]},
            status_value="Inactive",
        )
        create_rule(
            client,
            name="Active validation age >= 18",
            category="Validation",
            priority=2,
            condition={">=": [{"var": "age"}, 18]},
        )

        response = client.post(BASE_URL, json={"data": {"age": 25}})

        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["valid"] is True
        assert len(body["details"]["validation"]) == 1
        assert body["details"]["validation"][0]["name"] == "Active validation age >= 18"

    # Vérifie l'ordre d'exécution selon la priorité.
    def test_evaluate_executes_rules_by_priority(self, client):
        create_rule(
            client,
            name="Validation priority 10",
            category="Validation",
            priority=10,
            condition={">=": [{"var": "score"}, 0]},
        )
        create_rule(
            client,
            name="Validation priority 1",
            category="Validation",
            priority=1,
            condition={">=": [{"var": "score"}, 0]},
        )

        response = client.post(BASE_URL, json={"data": {"score": 100}})

        assert response.status_code == status.HTTP_200_OK
        validation_details = response.json()["details"]["validation"]
        assert [item["name"] for item in validation_details] == [
            "Validation priority 1",
            "Validation priority 10",
        ]

    # Vérifie la validation FastAPI/Pydantic quand le body est invalide.
    def test_evaluate_returns_422_for_invalid_payload(self, client):
        response = client.post(BASE_URL, json={"invalid": {"age": 30}})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
