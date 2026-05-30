"""
Tests CRUD pour les règles métier (Rules).

Couverture :
  - CREATE  : création réussie, validation des champs requis, contraintes
  - READ    : lecture par ID, lecture liste, pagination, 404
  - UPDATE  : mise à jour partielle, plusieurs champs, statut, 404, validation
  - DELETE  : suppression réussie, idempotence, 404, isolation

Pré-requis : les fixtures `client` et `admin_user` sont définies dans conftest.py.
"""

import pytest
from fastapi import status


BASE_URL = "/api/v1/rules"

# ─── Payload de référence ─────────────────────────────────────────────────────

VALID_RULE_PAYLOAD = {
    "name": "Credit Score Validation",
    "description": "Valide le score de crédit du demandeur",
    "condition": {">=": [{"var": "credit_score"}, 600]},
    "action": {"approve": True},
    "category": "Validation",
    "priority": 1,
    "status": "Draft",
}


def make_payload(**overrides) -> dict:
    """Retourne une copie du payload de base avec les overrides appliqués."""
    data = VALID_RULE_PAYLOAD.copy()
    data.update(overrides)
    return data


# ─── CREATE ──────────────────────────────────────────────────────────────────

class TestCreateRule:
    """POST /api/v1/rules"""

    def test_create_rule_success(self, client):
        """Création d'une règle valide → 201 avec les données attendues."""
        response = client.post(BASE_URL, json=VALID_RULE_PAYLOAD)

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == VALID_RULE_PAYLOAD["name"]
        assert data["description"] == VALID_RULE_PAYLOAD["description"]
        assert data["category"] == "Validation"
        assert data["status"] == "Draft"
        assert data["priority"] == 1
        assert "id" in data
        assert "created_at" in data
        assert "created_by_id" in data

    def test_create_rule_default_status_is_draft(self, client):
        """Sans champ status, la règle est créée avec le statut Draft."""
        payload = make_payload()
        payload.pop("status")
        response = client.post(BASE_URL, json=payload)

        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["status"] == "Draft"

    def test_create_rule_default_priority_is_zero(self, client):
        """Sans champ priority, la priorité par défaut est 0."""
        payload = make_payload()
        payload.pop("priority")
        response = client.post(BASE_URL, json=payload)

        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["priority"] == 0

    def test_create_rule_missing_name(self, client):
        """name est obligatoire → 422."""
        payload = make_payload()
        del payload["name"]
        response = client.post(BASE_URL, json=payload)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_rule_missing_condition(self, client):
        """condition est obligatoire → 422."""
        payload = make_payload()
        del payload["condition"]
        response = client.post(BASE_URL, json=payload)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_rule_missing_action(self, client):
        """action est obligatoire → 422."""
        payload = make_payload()
        del payload["action"]
        response = client.post(BASE_URL, json=payload)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_rule_missing_category(self, client):
        """category est obligatoire → 422."""
        payload = make_payload()
        del payload["category"]
        response = client.post(BASE_URL, json=payload)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_rule_name_too_short(self, client):
        """name doit faire au moins 3 caractères → 422."""
        response = client.post(BASE_URL, json=make_payload(name="ab"))

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_rule_invalid_category(self, client):
        """Une category non supportée → 422."""
        response = client.post(BASE_URL, json=make_payload(category="Unknown"))

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_rule_negative_priority(self, client):
        """priority doit être >= 0 → 422."""
        response = client.post(BASE_URL, json=make_payload(priority=-1))

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_create_rule_all_categories(self, client):
        """Chaque valeur d'enum RuleCategory doit être acceptée."""
        for category in ("Validation", "Eligibility", "Calculation", "Scoring"):
            payload = make_payload(name=f"Rule {category}", category=category)
            response = client.post(BASE_URL, json=payload)
            assert response.status_code == status.HTTP_201_CREATED, f"category={category} a échoué"

    def test_create_rule_sets_created_by_id(self, client, admin_user):
        """created_by_id doit correspondre à l'utilisateur connecté."""
        response = client.post(BASE_URL, json=VALID_RULE_PAYLOAD)

        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["created_by_id"] == admin_user.id


# ─── READ ─────────────────────────────────────────────────────────────────────

class TestGetRule:
    """GET /api/v1/rules  et  GET /api/v1/rules/{id}"""

    def test_get_rule_by_id(self, client):
        """Lecture d'une règle par son ID → 200 avec les données correctes."""
        created = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()
        rule_id = created["id"]

        response = client.get(f"{BASE_URL}/{rule_id}")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["id"] == rule_id
        assert data["name"] == VALID_RULE_PAYLOAD["name"]

    def test_get_rule_not_found(self, client):
        """Règle inexistante → 404 avec le bon message."""
        response = client.get(f"{BASE_URL}/99999")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert response.json()["detail"] == "Rule not found"

    def test_get_all_rules_empty_db(self, client):
        """Aucune règle en base → liste vide."""
        response = client.get(BASE_URL)

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == []

    def test_get_all_rules_returns_all(self, client):
        """Deux règles créées → les deux sont retournées."""
        client.post(BASE_URL, json=make_payload(name="Rule Alpha"))
        client.post(BASE_URL, json=make_payload(name="Rule Beta"))

        response = client.get(BASE_URL)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 2

    def test_get_all_rules_pagination_limit(self, client):
        """Le paramètre limit est respecté."""
        for i in range(5):
            client.post(BASE_URL, json=make_payload(name=f"Rule Pagination {i}"))

        response = client.get(f"{BASE_URL}?limit=3&offset=0")

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 3

    def test_get_all_rules_pagination_offset(self, client):
        """Le paramètre offset est respecté (5 règles, offset=3 → 2 résultats)."""
        for i in range(5):
            client.post(BASE_URL, json=make_payload(name=f"Rule Offset {i}"))

        response = client.get(f"{BASE_URL}?limit=10&offset=3")

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 2

    def test_get_rule_response_fields(self, client):
        """La réponse contient tous les champs attendus par RuleOut."""
        created = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()
        rule_id = created["id"]

        data = client.get(f"{BASE_URL}/{rule_id}").json()

        expected_keys = {
            "id", "name", "description", "condition", "action",
            "category", "priority", "status", "version",
            "created_by_id", "created_at", "updated_at",
        }
        assert expected_keys.issubset(data.keys())


# ─── UPDATE ───────────────────────────────────────────────────────────────────

class TestUpdateRule:
    """PUT /api/v1/rules/{id}"""

    def test_update_rule_name(self, client):
        """Mise à jour du nom uniquement → 200."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        response = client.put(f"{BASE_URL}/{rule_id}", json={"name": "Nouveau Nom"})

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["name"] == "Nouveau Nom"

    def test_update_rule_status(self, client):
        """Passage du statut Draft → Active → 200."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        response = client.put(f"{BASE_URL}/{rule_id}", json={"status": "Active"})

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == "Active"

    def test_update_rule_multiple_fields(self, client):
        """Mise à jour simultanée de plusieurs champs → tous modifiés."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        updates = {"name": "Règle Modifiée", "priority": 10, "status": "Inactive"}
        response = client.put(f"{BASE_URL}/{rule_id}", json=updates)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["name"] == "Règle Modifiée"
        assert data["priority"] == 10
        assert data["status"] == "Inactive"

    def test_update_rule_condition_and_action(self, client):
        """Mise à jour de la condition et de l'action JSON."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        new_condition = {"<": [{"var": "age"}, 25]}
        new_action = {"reject": True, "reason": "too young"}
        response = client.put(f"{BASE_URL}/{rule_id}", json={
            "condition": new_condition,
            "action": new_action,
        })

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["condition"] == new_condition
        assert data["action"] == new_action

    def test_update_rule_preserves_other_fields(self, client):
        """Une mise à jour partielle ne modifie pas les champs non envoyés."""
        created = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()
        rule_id = created["id"]
        original_category = created["category"]

        client.put(f"{BASE_URL}/{rule_id}", json={"name": "Nom changé"})
        data = client.get(f"{BASE_URL}/{rule_id}").json()

        assert data["category"] == original_category

    def test_update_rule_not_found(self, client):
        """Mise à jour d'une règle inexistante → 404."""
        response = client.put(f"{BASE_URL}/99999", json={"name": "Fantôme"})

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_rule_invalid_status(self, client):
        """Statut invalide lors d'une mise à jour → 422."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        response = client.put(f"{BASE_URL}/{rule_id}", json={"status": "Inexistant"})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_update_rule_invalid_category(self, client):
        """Catégorie invalide lors d'une mise à jour → 422."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        response = client.put(f"{BASE_URL}/{rule_id}", json={"category": "Inventée"})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_update_rule_all_statuses(self, client):
        """Chaque valeur d'enum RuleStatus doit être acceptée."""
        for status_val in ("Active", "Inactive", "Draft", "Archived"):
            rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]
            response = client.put(f"{BASE_URL}/{rule_id}", json={"status": status_val})
            assert response.status_code == status.HTTP_200_OK, f"status={status_val} a échoué"
            assert response.json()["status"] == status_val


# ─── DELETE ───────────────────────────────────────────────────────────────────

class TestDeleteRule:
    """DELETE /api/v1/rules/{id}"""

    def test_delete_rule_success(self, client):
        """Suppression d'une règle existante → 204."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        response = client.delete(f"{BASE_URL}/{rule_id}")

        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_delete_rule_is_no_longer_retrievable(self, client):
        """Après suppression, la règle est introuvable → 404."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]
        client.delete(f"{BASE_URL}/{rule_id}")

        response = client.get(f"{BASE_URL}/{rule_id}")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_rule_not_found(self, client):
        """Suppression d'une règle inexistante → 404."""
        response = client.delete(f"{BASE_URL}/99999")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_rule_removes_only_target(self, client):
        """La suppression d'une règle ne touche pas les autres."""
        r1_id = client.post(BASE_URL, json=make_payload(name="Règle à garder")).json()["id"]
        r2_id = client.post(BASE_URL, json=make_payload(name="Règle à supprimer")).json()["id"]

        client.delete(f"{BASE_URL}/{r2_id}")

        assert client.get(f"{BASE_URL}/{r1_id}").status_code == status.HTTP_200_OK
        assert client.get(f"{BASE_URL}/{r2_id}").status_code == status.HTTP_404_NOT_FOUND

    def test_delete_rule_reduces_list_count(self, client):
        """Le nombre de règles diminue de 1 après suppression."""
        client.post(BASE_URL, json=make_payload(name="Rule A"))
        r2_id = client.post(BASE_URL, json=make_payload(name="Rule B")).json()["id"]

        client.delete(f"{BASE_URL}/{r2_id}")
        response = client.get(BASE_URL)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 1

    def test_delete_returns_no_body(self, client):
        """204 No Content → corps de réponse vide."""
        rule_id = client.post(BASE_URL, json=VALID_RULE_PAYLOAD).json()["id"]

        response = client.delete(f"{BASE_URL}/{rule_id}")

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert response.content == b""
