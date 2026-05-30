"""
Seed des 6 banques partenaires pour le rachat de crédit.

Banques incluses : BNP, CGI, Crédit Lift, Creatis, My Money Bank, CFCAL.
Chaque banque a ses critères d'éligibilité en JSON Logic.

Idempotent : peut être relancé sans dupliquer les données.

Usage :
    docker exec pfe-oumaima_beldi-backend-1 python -m app.seeds.seed_partner_banks
"""
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.partner_bank import PartnerBank


# ============================================================
# Données des 6 banques partenaires
# ============================================================
PARTNER_BANKS_DATA = [
    {
        "code": "BNP",
        "name": "BNP Paribas Personal Finance",
        "description": (
            "Profil EXIGEANT — clients premium, jeunes urbains aisés, "
            "fonctionnaires privilégiés. Pas de fichage toléré."
        ),
        "eligibility_rules": {
            "and": [
                {"<=": [{"var": "taeap"}, 33]},
                {">=": [{"var": "cdi_years"}, 2]},
                {"==": [{"var": "banking_records"}, 0]},
                {"==": [{"var": "nb_overdue_credits"}, 0]},
            ]
        },
        "accepted_credit_types": ["consumer", "mortgage", "consolidation"],
        "min_amount": 30000,
        "max_amount": 500000,
        "min_duration_months": 60,
        "max_duration_months": 240,
        "priority_score": 80,
        "is_active": True,
    },
    {
        "code": "CGI",
        "name": "CGI (Compagnie Générale d'Investissement)",
        "description": (
            "Profil EXIGEANT — bons profils, gestion bancaire saine. "
            "Spécialité conso (Crédit Compact) + hypothécaire (Universo)."
        ),
        "eligibility_rules": {
            "and": [
                {"<=": [{"var": "taeap"}, 33]},
                {">=": [{"var": "cdi_years"}, 2]},
                {"==": [{"var": "banking_records"}, 0]},
                {"<=": [{"var": "nb_overdue_credits"}, 0]},
            ]
        },
        "accepted_credit_types": ["consumer", "mortgage"],
        "min_amount": 25000,
        "max_amount": 400000,
        "min_duration_months": 60,
        "max_duration_months": 240,
        "priority_score": 75,
        "is_active": True,
    },
    {
        "code": "CREDIT_LIFT",
        "name": "Crédit Lift (Crédit Agricole Consumer Finance)",
        "description": (
            "Profil STANDARD — large gamme, profils variés acceptés. "
            "CDI / fonctionnaires / retraités. Bon volume, tarifs moyens."
        ),
        "eligibility_rules": {
            "and": [
                {"<=": [{"var": "taeap"}, 35]},
                {">=": [{"var": "cdi_years"}, 1]},
                {"==": [{"var": "banking_records"}, 0]},
                {"<=": [{"var": "nb_overdue_credits"}, 1]},
            ]
        },
        "accepted_credit_types": ["consumer", "mortgage", "consolidation"],
        "min_amount": 10000,
        "max_amount": 350000,
        "min_duration_months": 36,
        "max_duration_months": 240,
        "priority_score": 65,
        "is_active": True,
    },
    {
        "code": "CREATIS",
        "name": "Creatis (Cofidis Participations / Crédit Mutuel)",
        "description": (
            "Profil STANDARD-SOUPLE — conso uniquement (7 à 12 ans, "
            "jusqu'à 15 sous conditions). Locataires acceptés. "
            "FICP léger toléré exceptionnellement."
        ),
        "eligibility_rules": {
            "and": [
                {"<=": [{"var": "taeap"}, 35]},
                {">=": [{"var": "cdi_years"}, 1]},
                {"<=": [{"var": "banking_records"}, 1]},
                {"<=": [{"var": "nb_overdue_credits"}, 2]},
            ]
        },
        "accepted_credit_types": ["consumer", "consolidation"],
        "min_amount": 7500,
        "max_amount": 200000,
        "min_duration_months": 24,
        "max_duration_months": 144,
        "priority_score": 60,
        "is_active": True,
    },
    {
        "code": "MY_MONEY_BANK",
        "name": "My Money Bank (ex-GE Money Bank)",
        "description": (
            "Profil INTERMÉDIAIRE — études cas par cas. "
            "Hypothécaire jusqu'à 25 ans. Min 20k€ à regrouper. "
            "FICP toléré au cas par cas."
        ),
        "eligibility_rules": {
            "and": [
                {"<=": [{"var": "taeap"}, 35]},
                {">=": [{"var": "cdi_years"}, 1.5]},
                {"<=": [{"var": "banking_records"}, 1]},
                {"<=": [{"var": "nb_overdue_credits"}, 2]},
            ]
        },
        "accepted_credit_types": ["consumer", "mortgage", "consolidation"],
        "min_amount": 20000,
        "max_amount": 600000,
        "min_duration_months": 60,
        "max_duration_months": 300,
        "priority_score": 55,
        "is_active": True,
    },
    {
        "code": "CFCAL",
        "name": "CFCAL (Crédit Mutuel Arkéa)",
        "description": (
            "Profil SOUPLE / ATYPIQUE — accepte FICP propriétaires, divorce, "
            "maladie, surendettement. Hypothécaire 10k à 2.5M€, jusqu'à 35 ans. "
            "Profils refusés ailleurs trouvent solution ici. Garantie hypothécaire requise."
        ),
        "eligibility_rules": {
            "and": [
                {"<=": [{"var": "taeap"}, 35]},
                {">=": [{"var": "cdi_years"}, 0.5]},
                {"<=": [{"var": "banking_records"}, 2]},
                {"<=": [{"var": "nb_overdue_credits"}, 3]},
            ]
        },
        "accepted_credit_types": ["mortgage"],
        "min_amount": 10000,
        "max_amount": 2500000,
        "min_duration_months": 60,
        "max_duration_months": 420,
        "priority_score": 40,
        "is_active": True,
    },
]


def seed_partner_banks(db: Session) -> None:
    """
    Insère ou met à jour les 6 banques partenaires en BDD.
    
    Idempotent : si une banque avec le même `code` existe déjà,
    elle est mise à jour. Sinon elle est créée.
    """
    print("=" * 70)
    print("SEED PARTNER BANKS — Démarrage")
    print("=" * 70)

    created_count = 0
    updated_count = 0

    for bank_data in PARTNER_BANKS_DATA:
        # Cherche si la banque existe déjà (idempotence)
        existing = db.query(PartnerBank).filter(
            PartnerBank.code == bank_data["code"]
        ).first()

        if existing:
            # Mise à jour des champs
            for key, value in bank_data.items():
                setattr(existing, key, value)
            updated_count += 1
            action = "MAJ"
        else:
            # Création
            new_bank = PartnerBank(**bank_data)
            db.add(new_bank)
            created_count += 1
            action = "CRÉÉE"

        print(f"  [{action:6}] {bank_data['code']:15} — {bank_data['name']}")

    db.commit()

    print()
    print(f"  → {created_count} banque(s) créée(s)")
    print(f"  → {updated_count} banque(s) mise(s) à jour")
    print(f"  → Total : {created_count + updated_count} banques traitées")
    print("=" * 70)
    print("SEED PARTNER BANKS — Terminé ✅")
    print("=" * 70)


if __name__ == "__main__":
    """Point d'entrée du script."""
    db = SessionLocal()
    try:
        seed_partner_banks(db)
    finally:
        db.close()