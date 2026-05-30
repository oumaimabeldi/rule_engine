"""
Génère 50 feedbacks conseillers synthétiques pour tester
le Rule Learning Engine.

3 patterns créés :
  - Pattern 1 : Fonctionnaires senior (20 POSITIVE)
  - Pattern 2 : Récidiviste avec co-emprunteur (15 POSITIVE)
  - Pattern 3 : Crédit caché RDC (15 NEGATIVE)

Usage :
    PYTHONPATH=/app python app/seeds/seed_advisor_feedbacks.py
"""
import random

from app.core.database import SessionLocal
from app.models.user import User
from app.models.client_file import ClientFile, ClientFileSource, ClientFileLabel
from app.models.advisor_feedback import (
    AdvisorFeedback, OverrideType, AdvisorDecision,
)


# ============================================================
# CONFIGURATION
# ============================================================
PATTERN_1_COUNT = 20
PATTERN_2_COUNT = 15
PATTERN_3_COUNT = 15

REASONS_PATTERN_1 = [
    "Fonctionnaire titulaire, anciennete 8 ans, profil tres stable.",
    "Statut fonctionnaire garantit la stabilite revenus jusqu a la retraite.",
    "Client fonctionnaire avec 12 ans de carriere, risque faible.",
    "Profil fonctionnaire avec patrimoine, exception justifiee.",
]
REASONS_PATTERN_2 = [
    "Co-emprunteur fonctionnaire CDI, double securite revenus.",
    "Recidive expliquee mais conjoint apporte stabilite.",
    "RAV/personne tres confortable avec le couple, profil sain.",
    "Precedent rachat solde, situation actuelle amelioree.",
]
REASONS_PATTERN_3 = [
    "Credit non declare detecte dans RDC, dossier non viable.",
    "Plusieurs paiements de credit non mentionnes, suspect.",
    "Charges reelles superieures aux declarations, dossier risque.",
    "Credit cache + TAEAP reel > 40% si correction, rejet ferme.",
]


# ============================================================
# HELPERS
# ============================================================
def get_or_create_advisor(db) -> User:
    user = db.query(User).first()
    if not user:
        raise RuntimeError("Aucun user en BDD")
    return user


def get_sample_files(db, label: ClientFileLabel, n: int) -> list:
    files = (
        db.query(ClientFile)
        .filter(ClientFile.source == ClientFileSource.SYNTHETIC)
        .filter(ClientFile.label == label)
        .limit(n * 3)
        .all()
    )
    return random.sample(files, min(n, len(files)))


def build_override_context(client_data: dict, overrides: dict) -> dict:
    context = dict(client_data)
    context.update(overrides)
    return context


# ============================================================
# GÉNÉRATEURS PAR PATTERN
# ============================================================
def make_pattern_1_feedback(advisor_id, client_file):
    """Pattern 1 : Fonctionnaire senior -> POSITIVE override."""
    client = dict(client_file.data)
    pattern_overrides = {
        "employment_contract":   "FONCTIONNAIRE",
        "professional_category": "CADRE",
        "tenure_months":         random.randint(60, 240),
        "age":                   random.randint(45, 60),
        "taeap":                 round(random.uniform(33, 38), 2),
        "rav_per_person":        random.randint(900, 1500),
        "has_special_case":      False,
        "recidivous":            False,
        "rdc_undeclared_credit_payments": False,
    }
    context = build_override_context(client, pattern_overrides)

    return AdvisorFeedback(
        client_file_id     = client_file.id,
        advisor_id         = advisor_id,
        model_score        = round(random.uniform(30, 45), 2),
        model_decision     = AdvisorDecision.REJECTED,
        model_top_features = [
            {"feature": "taeap", "shap_value": 2.4},
            {"feature": "rav_per_person", "shap_value": 1.8},
        ],
        triggered_rules    = ["ELIG-03", "ELIG-04"],
        advisor_decision   = AdvisorDecision.ACCEPTED,
        advisor_reason     = random.choice(REASONS_PATTERN_1),
        override_type      = OverrideType.POSITIVE,
        override_context   = context,
        model_version      = "xgboost-v1.0",
        used_for_training  = False,
    )


def make_pattern_2_feedback(advisor_id, client_file):
    """Pattern 2 : Recidiviste + coemprunteur -> POSITIVE."""
    client = dict(client_file.data)
    pattern_overrides = {
        "recidivous":                       True,
        "has_coborrower":                   True,
        "coborrower_employment_contract":   "CDI",
        "coborrower_monthly_salary":        random.randint(2200, 3500),
        "rav_per_person":                   random.randint(1100, 2000),
        "taeap":                            round(random.uniform(20, 30), 2),
        "rdc_undeclared_credit_payments":   False,
    }
    context = build_override_context(client, pattern_overrides)

    return AdvisorFeedback(
        client_file_id     = client_file.id,
        advisor_id         = advisor_id,
        model_score        = round(random.uniform(40, 55), 2),
        model_decision     = AdvisorDecision.PENDING,
        model_top_features = [
            {"feature": "recidivous", "shap_value": 4.3},
        ],
        triggered_rules    = ["ELIG-09"],
        advisor_decision   = AdvisorDecision.ACCEPTED,
        advisor_reason     = random.choice(REASONS_PATTERN_2),
        override_type      = OverrideType.POSITIVE,
        override_context   = context,
        model_version      = "xgboost-v1.0",
        used_for_training  = False,
    )


def make_pattern_3_feedback(advisor_id, client_file):
    """Pattern 3 : Credit cache RDC -> NEGATIVE."""
    client = dict(client_file.data)
    pattern_overrides = {
        "rdc_undeclared_credit_payments":   True,
        "rdc_payment_rejections_3m":        random.randint(1, 4),
        "taeap":                            round(random.uniform(28, 34), 2),
        "rav_per_person":                   random.randint(700, 900),
        "fragility_score":                  random.randint(2, 5),
    }
    context = build_override_context(client, pattern_overrides)

    return AdvisorFeedback(
        client_file_id     = client_file.id,
        advisor_id         = advisor_id,
        model_score        = round(random.uniform(65, 80), 2),
        model_decision     = AdvisorDecision.ACCEPTED,
        model_top_features = [
            {"feature": "rdc_undeclared_credit_payments", "shap_value": 3.2},
        ],
        triggered_rules    = [],
        advisor_decision   = AdvisorDecision.REJECTED,
        advisor_reason     = random.choice(REASONS_PATTERN_3),
        override_type      = OverrideType.NEGATIVE,
        override_context   = context,
        model_version      = "xgboost-v1.0",
        used_for_training  = False,
    )


# ============================================================
# MAIN
# ============================================================
def main():
    print("=" * 60)
    print("  GENERATION DE FEEDBACKS CONSEILLERS SYNTHETIQUES")
    print("=" * 60)

    db      = SessionLocal()
    advisor = get_or_create_advisor(db)
    print(f"  Conseiller : {advisor.email} (id={advisor.id})")

    print(f"\n  Selection de dossiers depuis client_files...")
    rejected_files = get_sample_files(db, ClientFileLabel.REJECTED, PATTERN_1_COUNT)
    pending_files  = get_sample_files(db, ClientFileLabel.PENDING,  PATTERN_2_COUNT)
    accepted_files = get_sample_files(db, ClientFileLabel.ACCEPTED, PATTERN_3_COUNT)
    print(f"    REJECTED : {len(rejected_files)}")
    print(f"    PENDING  : {len(pending_files)}")
    print(f"    ACCEPTED : {len(accepted_files)}")

    print(f"\n  Nettoyage des feedbacks existants...")
    db.query(AdvisorFeedback).delete()
    db.commit()

    feedbacks = []

    print(f"\n  Generation Pattern 1 (Fonctionnaires senior)...")
    for f in rejected_files:
        feedbacks.append(make_pattern_1_feedback(advisor.id, f))

    print(f"  Generation Pattern 2 (Recidiviste + conjoint)...")
    for f in pending_files:
        feedbacks.append(make_pattern_2_feedback(advisor.id, f))

    print(f"  Generation Pattern 3 (Credit cache RDC)...")
    for f in accepted_files:
        feedbacks.append(make_pattern_3_feedback(advisor.id, f))

    print(f"\n  Insertion de {len(feedbacks)} feedbacks en BDD...")
    db.add_all(feedbacks)
    db.commit()

    print("\n" + "=" * 60)
    print(f"  OK {len(feedbacks)} feedbacks inseres")
    print(f"     POSITIVE : {PATTERN_1_COUNT + PATTERN_2_COUNT}")
    print(f"     NEGATIVE : {PATTERN_3_COUNT}")
    print("=" * 60)

    db.close()


if __name__ == "__main__":
    main()