"""
Seed des règles métier du moteur de rachat de crédit.

Charge les règles de toutes les catégories (VALIDATION, ELIGIBILITY,
CALCULATION, ANOMALY, SCORING) et les insère ou met à jour en BDD.

Idempotent : peut être relancé sans dupliquer les données
(matching par 'code' qui est unique).

Usage :
    docker exec pfe-oumaima_beldi-backend-1 python -m app.seeds.seed_business_rules
"""
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.rule import Rule, RuleCategory, RuleStatus
from app.models.user import User, UserRole

# Imports des règles par catégorie
from app.seeds.rules.validation_rules import VALIDATION_RULES
from app.seeds.rules.eligibility_rules import ELIGIBILITY_RULES
from app.seeds.rules.calculation_rules import CALCULATION_RULES
from app.seeds.rules.anomaly_rules import ANOMALY_RULES
from app.seeds.rules.scoring_rules import SCORING_RULES


def get_admin_user(db: Session) -> User:
    """Récupère le premier utilisateur ADMIN pour servir de créateur des règles."""
    admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
    if not admin:
        raise RuntimeError(
            "Aucun utilisateur ADMIN trouvé. Lancez d'abord :\n"
            "  docker exec -it pfe-oumaima_beldi-backend-1 python /app/scripts/create_admin.py"
        )
    return admin


def seed_rules_category(
    db: Session,
    rules_data: list,
    admin_id: int,
    category_label: str,
) -> tuple[int, int]:
    """
    Insère ou met à jour les règles d'une catégorie.
    
    Retourne (created_count, updated_count).
    Idempotent : on cherche chaque règle par son `code` unique.
    """
    print(f"\n--- Catégorie {category_label} ({len(rules_data)} règles) ---")

    created = 0
    updated = 0

    for rule_data in rules_data:
        existing = db.query(Rule).filter(Rule.code == rule_data["code"]).first()

        if existing:
            existing.name = rule_data["name"]
            existing.description = rule_data["description"]
            existing.category = RuleCategory(rule_data["category"])
            existing.condition = rule_data["condition"]
            existing.action = rule_data["action"]
            existing.priority = rule_data["priority"]
            updated += 1
            action = "MAJ"
        else:
            new_rule = Rule(
                code=rule_data["code"],
                name=rule_data["name"],
                description=rule_data["description"],
                category=RuleCategory(rule_data["category"]),
                condition=rule_data["condition"],
                action=rule_data["action"],
                priority=rule_data["priority"],
                status=RuleStatus.ACTIVE,
                version=1,
                created_by_id=admin_id,
            )
            db.add(new_rule)
            created += 1
            action = "CRÉÉE"

        print(f"  [{action:6}] {rule_data['code']:18} — {rule_data['name']}")

    return created, updated


def seed_business_rules(db: Session) -> None:
    """Orchestre le seed de toutes les catégories de règles métier."""
    print("=" * 70)
    print("SEED BUSINESS RULES — Démarrage")
    print("=" * 70)

    admin = get_admin_user(db)
    print(f"  Admin créateur : {admin.email} (ID = {admin.id})")

    total_created = 0
    total_updated = 0

    # Mapping (label, données) — l'ordre détermine l'ordre d'insertion
    categories = [
        ("VALIDATION", VALIDATION_RULES),
        ("ELIGIBILITY", ELIGIBILITY_RULES),
        ("CALCULATION", CALCULATION_RULES),
        ("ANOMALY", ANOMALY_RULES),
        ("SCORING", SCORING_RULES),
    ]

    for label, rules_data in categories:
        c, u = seed_rules_category(db, rules_data, admin.id, label)
        total_created += c
        total_updated += u

    db.commit()

    print()
    print("=" * 70)
    print(f"  → {total_created} règle(s) créée(s)")
    print(f"  → {total_updated} règle(s) mise(s) à jour")
    print(f"  → Total : {total_created + total_updated} règles traitées")
    print("=" * 70)
    print("SEED BUSINESS RULES — Terminé ✅")
    print("=" * 70)


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_business_rules(db)
    finally:
        db.close()