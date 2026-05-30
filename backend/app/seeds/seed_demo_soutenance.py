"""
Seed de 3 dossiers RÉELS pour la DÉMO FINALE (soutenance).

Ces dossiers ont des client_external_id distincts de seed_demo_real_files.py
pour ne pas écraser les anciens dossiers de test.

  - DEMO-001 : Léa Martin       — Cadre stable → ACCEPTED attendu
  - DEMO-002 : Mehdi Brahim     — Charges lourdes → REJECTED attendu
  - DEMO-003 : Camille Rousseau — Congé maternité → PENDING attendu

Usage :
    docker exec pfe-oumaima_beldi-backend-1 python -m app.seeds.seed_demo_soutenance
"""
from app.core.database import SessionLocal
from app.models.client_file import ClientFile, ClientFileSource


# ============================================================
# DOSSIER 1 — Léa Martin : Cadre stable → ACCEPTED
# ============================================================
DEMO_001_DATA = {
    # ── Identité ────────────────────────────────────────
    "age": 36,
    "country": "France",
    "id_valid": True,
    "address_complete": True,
    "marital_status": "MARIE",

    # ── Emploi ──────────────────────────────────────────
    "employment_contract": "CDI",
    "professional_category": "CADRE",
    "tenure_months": 96,
    "monthly_salary": 4500.0,
    "salary_payslip_consistent": True,
    "salary_rdc_consistent": True,
    "nb_months_consistent": True,

    # ── Foyer ───────────────────────────────────────────
    "household_size": 2,
    "household_expenses": 580.0,
    "housing_status": "OWNER",
    "housing_status_since_months": 72,
    "has_property": True,
    "property_value": 340000.0,
    "property_purchase_year": 2018,
    "property_income_net": 0.0,
    "property_tax_monthly": 130.0,
    "housing_tax_monthly": 90.0,
    "income_tax_monthly": 310.0,
    "monthly_rent": 0.0,

    # ── Charges ─────────────────────────────────────────
    "alimony_paid": 0.0,
    "alimony_received": 0.0,
    "other_expenses": 140.0,
    "loa_lld_monthly": 0.0,

    # ── Crédits actuels ─────────────────────────────────
    "total_outstanding_capital": 13500.0,
    "sum_current_payments_with_insurance": 360.0,
    "current_credits_count": 2,
    "eligible_credits_count": 2,
    "nb_overdue_credits": 0,
    "has_mortgage_credit": False,
    "mortgage_ratio": 0.0,
    "credits_list": [
        {
            "credit_id": "demo-soutenance-001-cred-1",
            "reference": "FR-2022-12001",
            "type": "Pret personnel",
            "creditor": "Crédit Agricole",
            "action": "A racheter",
            "start_date": "2022-04",
            "initial_amount": 11000.0,
            "outstanding_capital": 8000.0,
            "duration_months": 60,
            "monthly_payment": 210.0,
            "taeg": 0.043,
            "insurance_cost": 5.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-soutenance-001-cred-2",
            "reference": "FR-2023-23550",
            "type": "Credit conso",
            "creditor": "Sofinco",
            "action": "A racheter",
            "start_date": "2023-07",
            "initial_amount": 7500.0,
            "outstanding_capital": 5500.0,
            "duration_months": 48,
            "monthly_payment": 150.0,
            "taeg": 0.050,
            "insurance_cost": 0.0,
            "is_coborrower_credit": False
        }
    ],
    "all_credits_have_amortization": True,
    "crd_consistent_with_amortization": True,
    "total_crd_matches_transmitted": True,

    # ── Rachat demandé ──────────────────────────────────
    "cash_request": 0.0,
    "down_payment": 0.0,
    "warranty_fees": 270.0,
    "ira_fees": 135.0,
    "annual_rate": 0.045,
    "loan_duration_months": 72,
    "insurance_annual_rate": 0.0030,
    "credit_insurance_cost": 0.0,
    "consolidation_date": None,

    # ── Comportement bancaire ───────────────────────────
    "main_bank": "Crédit Agricole",
    "nb_bank_accounts": 1,
    "bank_accounts": [
        {"bank": "Crédit Agricole", "account_id": "demo-soutenance-001-acc-1",
         "is_main": True, "is_coborrower": False,
         "monthly_balance_avg": 3800.0}
    ],
    "banking_records": 0,
    "banking_suspension": False,
    "excessive_debt_file": False,
    "nb_incidents_3m": 0,
    "overdue_bailiff": False,
    "overdue_bailiff_amount": 0.0,
    "disputed_loans": False,
    "overdue_tax_returns": False,

    # ── RDC ───────────────────────────────────────────
    "rdc_count": 3,
    "rdc_total_income_3m": 13500.0,
    "rdc_total_expenses_3m": 8800.0,
    "rdc_negative_balance_days_max": 0,
    "rdc_payment_rejections_3m": 0,
    "rdc_monthly_bank_fees_avg": 7.0,
    "rdc_monthly_cash_deposits_avg": 45.0,
    "rdc_intervention_fees_per_month": 0.0,
    "rdc_undeclared_credit_payments": False,
    "rdc_salary_advance_detected": False,
    "rdc_gambling_detected": False,
    "rdc_rent_discrepancy_pct": 0.0,
    "recidivous": False,

    # ── Cas particulier ─────────────────────────────────
    "divorce_in_progress": False,
    "divorcing": False,
    "on_maternity_leave": False,
    "parental_leave": False,

    # ── Co-emprunteur (pas de co-emp) ──────────────────
    "has_coborrower": False,
    "coborrower_age": None,
    "coborrower_employment_contract": None,
    "coborrower_professional_category": None,
    "coborrower_tenure_months": None,
    "coborrower_monthly_salary": 0.0,
    "coborrower_credits_included": False,
    "coborrower_nb_overdue_credits": 0,
    "coborrower_rdc_count": None,
    "coborrower_rdc_total_income_3m": None,
    "coborrower_rdc_total_expenses_3m": None,
    "coborrower_rdc_negative_balance_days_max": None,
    "coborrower_rdc_payment_rejections_3m": None,
    "coborrower_rdc_salary_advance_detected": None,
    "coborrower_rdc_undeclared_credit_payments": None,
    "total_household_salary": 4500.0,

    # ── Champs calculés (recalculés par le pipeline) ──
    "teav": 0.0, "taeap": 0.0, "rav": 0.0, "rav_per_person": 0.0,
    "monthly_net_gain": 0.0, "annual_net_gain": 0.0,
    "age_at_end_of_loan": 0,
    "total_amount_to_buyback": 0.0, "total_loan_cost": 0.0,
    "monthly_insurance_premium": 0.0,
    "consolidation_payment_excl_insurance": 0.0,
    "consolidation_payment_with_insurance": 0.0,

    "segment": "stable_owner",
}


# ============================================================
# DOSSIER 2 — Mehdi Brahim : Charges lourdes → REJECTED
# ============================================================
DEMO_002_DATA = {
    "age": 48,
    "country": "France",
    "id_valid": True,
    "address_complete": True,
    "marital_status": "MARIE",

    "employment_contract": "CDI",
    "professional_category": "EMPLOYE",
    "tenure_months": 42,
    "monthly_salary": 2050.0,     # ← revenus faibles
    "salary_payslip_consistent": True,
    "salary_rdc_consistent": True,
    "nb_months_consistent": True,

    "household_size": 5,           # ← 5 personnes (couple + 3 enfants)
    "household_expenses": 1080.0,  # ← lourd
    "housing_status": "RENT",
    "housing_status_since_months": 96,
    "has_property": False,
    "property_value": 0.0,
    "property_purchase_year": 0,
    "property_income_net": 0.0,
    "property_tax_monthly": 0.0,
    "housing_tax_monthly": 0.0,
    "income_tax_monthly": 75.0,
    "monthly_rent": 870.0,         # ← gros loyer Île-de-France

    "alimony_paid": 0.0,
    "alimony_received": 0.0,
    "other_expenses": 290.0,
    "loa_lld_monthly": 0.0,

    "total_outstanding_capital": 62000.0,    # ← très lourd
    "sum_current_payments_with_insurance": 1180.0,
    "current_credits_count": 4,
    "eligible_credits_count": 4,
    "nb_overdue_credits": 0,
    "has_mortgage_credit": False,
    "mortgage_ratio": 0.0,
    "credits_list": [
        {
            "credit_id": "demo-soutenance-002-cred-1",
            "reference": "FR-2020-34001",
            "type": "Credit conso",
            "creditor": "Cofidis",
            "action": "A racheter",
            "start_date": "2020-02",
            "initial_amount": 22000.0,
            "outstanding_capital": 19000.0,
            "duration_months": 84,
            "monthly_payment": 350.0,
            "taeg": 0.068,
            "insurance_cost": 9.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-soutenance-002-cred-2",
            "reference": "FR-2021-45009",
            "type": "Credit auto",
            "creditor": "BNP Personal Finance",
            "action": "A racheter",
            "start_date": "2021-06",
            "initial_amount": 19000.0,
            "outstanding_capital": 16500.0,
            "duration_months": 60,
            "monthly_payment": 370.0,
            "taeg": 0.060,
            "insurance_cost": 6.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-soutenance-002-cred-3",
            "reference": "FR-2022-56440",
            "type": "Credit revolving",
            "creditor": "Cetelem",
            "action": "A racheter",
            "start_date": "2022-10",
            "initial_amount": 13000.0,
            "outstanding_capital": 12500.0,
            "duration_months": 60,
            "monthly_payment": 250.0,
            "taeg": 0.102,
            "insurance_cost": 0.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-soutenance-002-cred-4",
            "reference": "FR-2023-67775",
            "type": "Pret travaux",
            "creditor": "Banque Postale",
            "action": "A racheter",
            "start_date": "2023-03",
            "initial_amount": 16000.0,
            "outstanding_capital": 14000.0,
            "duration_months": 60,
            "monthly_payment": 310.0,
            "taeg": 0.055,
            "insurance_cost": 7.0,
            "is_coborrower_credit": False
        }
    ],
    "all_credits_have_amortization": True,
    "crd_consistent_with_amortization": True,
    "total_crd_matches_transmitted": True,

    "cash_request": 3500.0,
    "down_payment": 0.0,
    "warranty_fees": 1240.0,
    "ira_fees": 620.0,
    "annual_rate": 0.060,
    "loan_duration_months": 84,
    "insurance_annual_rate": 0.0035,
    "credit_insurance_cost": 0.0,
    "consolidation_date": None,

    "main_bank": "Banque Populaire",
    "nb_bank_accounts": 1,
    "bank_accounts": [
        {"bank": "Banque Populaire", "account_id": "demo-soutenance-002-acc-1",
         "is_main": True, "is_coborrower": False,
         "monthly_balance_avg": 280.0}
    ],
    "banking_records": 0,
    "banking_suspension": False,
    "excessive_debt_file": False,
    "nb_incidents_3m": 1,
    "overdue_bailiff": False,
    "overdue_bailiff_amount": 0.0,
    "disputed_loans": False,
    "overdue_tax_returns": False,

    "rdc_count": 3,
    "rdc_total_income_3m": 6150.0,
    "rdc_total_expenses_3m": 6020.0,
    "rdc_negative_balance_days_max": 4,
    "rdc_payment_rejections_3m": 1,
    "rdc_monthly_bank_fees_avg": 24.0,
    "rdc_monthly_cash_deposits_avg": 90.0,
    "rdc_intervention_fees_per_month": 17.0,
    "rdc_undeclared_credit_payments": False,
    "rdc_salary_advance_detected": False,
    "rdc_gambling_detected": False,
    "rdc_rent_discrepancy_pct": 0.0,
    "recidivous": False,

    "divorce_in_progress": False,
    "divorcing": False,
    "on_maternity_leave": False,
    "parental_leave": False,

    "has_coborrower": False,
    "coborrower_age": None,
    "coborrower_employment_contract": None,
    "coborrower_professional_category": None,
    "coborrower_tenure_months": None,
    "coborrower_monthly_salary": 0.0,
    "coborrower_credits_included": False,
    "coborrower_nb_overdue_credits": 0,
    "coborrower_rdc_count": None,
    "coborrower_rdc_total_income_3m": None,
    "coborrower_rdc_total_expenses_3m": None,
    "coborrower_rdc_negative_balance_days_max": None,
    "coborrower_rdc_payment_rejections_3m": None,
    "coborrower_rdc_salary_advance_detected": None,
    "coborrower_rdc_undeclared_credit_payments": None,
    "total_household_salary": 2050.0,

    "teav": 0.0, "taeap": 0.0, "rav": 0.0, "rav_per_person": 0.0,
    "monthly_net_gain": 0.0, "annual_net_gain": 0.0,
    "age_at_end_of_loan": 0,
    "total_amount_to_buyback": 0.0, "total_loan_cost": 0.0,
    "monthly_insurance_premium": 0.0,
    "consolidation_payment_excl_insurance": 0.0,
    "consolidation_payment_with_insurance": 0.0,

    "segment": "fragile_customer",
}


# ============================================================
# DOSSIER 3 — Camille Rousseau : Maternité → PENDING
# ============================================================
DEMO_003_DATA = {
    "age": 31,
    "country": "France",
    "id_valid": True,
    "address_complete": True,
    "marital_status": "MARIE",

    "employment_contract": "CDI",
    "professional_category": "CADRE",
    "tenure_months": 54,
    "monthly_salary": 3600.0,
    "salary_payslip_consistent": True,
    "salary_rdc_consistent": True,
    "nb_months_consistent": True,

    "household_size": 3,
    "household_expenses": 680.0,
    "housing_status": "OWNER",
    "housing_status_since_months": 36,
    "has_property": True,
    "property_value": 295000.0,
    "property_purchase_year": 2022,
    "property_income_net": 0.0,
    "property_tax_monthly": 100.0,
    "housing_tax_monthly": 75.0,
    "income_tax_monthly": 215.0,
    "monthly_rent": 0.0,

    "alimony_paid": 0.0,
    "alimony_received": 0.0,
    "other_expenses": 195.0,
    "loa_lld_monthly": 0.0,

    "total_outstanding_capital": 20500.0,
    "sum_current_payments_with_insurance": 490.0,
    "current_credits_count": 2,
    "eligible_credits_count": 2,
    "nb_overdue_credits": 0,
    "has_mortgage_credit": False,
    "mortgage_ratio": 0.0,
    "credits_list": [
        {
            "credit_id": "demo-soutenance-003-cred-1",
            "reference": "FR-2022-78100",
            "type": "Pret personnel",
            "creditor": "LCL",
            "action": "A racheter",
            "start_date": "2022-05",
            "initial_amount": 15000.0,
            "outstanding_capital": 12000.0,
            "duration_months": 60,
            "monthly_payment": 280.0,
            "taeg": 0.050,
            "insurance_cost": 7.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-soutenance-003-cred-2",
            "reference": "FR-2023-89220",
            "type": "Credit conso",
            "creditor": "Cofidis",
            "action": "A racheter",
            "start_date": "2023-10",
            "initial_amount": 11000.0,
            "outstanding_capital": 8500.0,
            "duration_months": 48,
            "monthly_payment": 210.0,
            "taeg": 0.056,
            "insurance_cost": 0.0,
            "is_coborrower_credit": False
        }
    ],
    "all_credits_have_amortization": True,
    "crd_consistent_with_amortization": True,
    "total_crd_matches_transmitted": True,

    "cash_request": 0.0,
    "down_payment": 0.0,
    "warranty_fees": 410.0,
    "ira_fees": 205.0,
    "annual_rate": 0.050,
    "loan_duration_months": 60,
    "insurance_annual_rate": 0.0030,
    "credit_insurance_cost": 0.0,
    "consolidation_date": None,

    "main_bank": "LCL",
    "nb_bank_accounts": 1,
    "bank_accounts": [
        {"bank": "LCL", "account_id": "demo-soutenance-003-acc-1",
         "is_main": True, "is_coborrower": False,
         "monthly_balance_avg": 2400.0}
    ],
    "banking_records": 0,
    "banking_suspension": False,
    "excessive_debt_file": False,
    "nb_incidents_3m": 0,
    "overdue_bailiff": False,
    "overdue_bailiff_amount": 0.0,
    "disputed_loans": False,
    "overdue_tax_returns": False,

    "rdc_count": 3,
    "rdc_total_income_3m": 10800.0,
    "rdc_total_expenses_3m": 8100.0,
    "rdc_negative_balance_days_max": 0,
    "rdc_payment_rejections_3m": 0,
    "rdc_monthly_bank_fees_avg": 5.0,
    "rdc_monthly_cash_deposits_avg": 25.0,
    "rdc_intervention_fees_per_month": 0.0,
    "rdc_undeclared_credit_payments": False,
    "rdc_salary_advance_detected": False,
    "rdc_gambling_detected": False,
    "rdc_rent_discrepancy_pct": 0.0,
    "recidivous": False,

    # ── CAS PARTICULIER : maternité ──
    "divorce_in_progress": False,
    "divorcing": False,
    "on_maternity_leave": True,    # ← DÉCLENCHE ELIG-09
    "parental_leave": False,

    "has_coborrower": False,
    "coborrower_age": None,
    "coborrower_employment_contract": None,
    "coborrower_professional_category": None,
    "coborrower_tenure_months": None,
    "coborrower_monthly_salary": 0.0,
    "coborrower_credits_included": False,
    "coborrower_nb_overdue_credits": 0,
    "coborrower_rdc_count": None,
    "coborrower_rdc_total_income_3m": None,
    "coborrower_rdc_total_expenses_3m": None,
    "coborrower_rdc_negative_balance_days_max": None,
    "coborrower_rdc_payment_rejections_3m": None,
    "coborrower_rdc_salary_advance_detected": None,
    "coborrower_rdc_undeclared_credit_payments": None,
    "total_household_salary": 3600.0,

    "teav": 0.0, "taeap": 0.0, "rav": 0.0, "rav_per_person": 0.0,
    "monthly_net_gain": 0.0, "annual_net_gain": 0.0,
    "age_at_end_of_loan": 0,
    "total_amount_to_buyback": 0.0, "total_loan_cost": 0.0,
    "monthly_insurance_premium": 0.0,
    "consolidation_payment_excl_insurance": 0.0,
    "consolidation_payment_with_insurance": 0.0,

    "segment": "tenant_family",
}


# ============================================================
# Insertion
# ============================================================
def seed_demo_soutenance():
    """Insère les 3 dossiers REAL pour la démo de soutenance."""
    print("=" * 70)
    print("  SEED DEMO SOUTENANCE — Démarrage")
    print("=" * 70)

    dossiers = [
        ("DEMO-001", "Léa Martin — Cadre stable",         DEMO_001_DATA),
        ("DEMO-002", "Mehdi Brahim — Charges lourdes",    DEMO_002_DATA),
        ("DEMO-003", "Camille Rousseau — Congé maternité", DEMO_003_DATA),
    ]

    db = SessionLocal()
    try:
        # Supprime les anciens DEMO-SOUTENANCE pour ne pas dupliquer
        # (NE TOUCHE PAS aux REAL-001/002/003 qui existent déjà)
        ext_ids = [d[0] for d in dossiers]
        existing = db.query(ClientFile).filter(
            ClientFile.client_external_id.in_(ext_ids)
        ).all()
        for ex in existing:
            print(f"  [DEL] Suppression ancien dossier ID {ex.id} ({ex.client_external_id})")
            db.delete(ex)
        db.commit()

        # Insère les 3 nouveaux dossiers
        created = []
        for ext_id, name, data in dossiers:
            print(f"  [INS] {ext_id} — {name} ({len(data)} champs)")
            cf = ClientFile(
                client_external_id = ext_id,
                source             = ClientFileSource.REAL,
                label              = "PENDING",
                label_motif        = "Dossier reçu de l'API — en attente de décision finale",
                processed          = False,
                data               = data,
            )
            db.add(cf)
            db.flush()
            created.append((cf.id, ext_id, name))

        db.commit()

        print()
        print("=" * 70)
        print("  ✅ RÉCAPITULATIF — 3 dossiers prêts pour la SOUTENANCE")
        print("=" * 70)
        for db_id, ext_id, name in created:
            print(f"  → ID {db_id:5} | {ext_id} | {name}")
        print()
        print("  Décisions attendues :")
        print(f"  → ID {created[0][0]:5} : ACCEPTED  (cadre CDI, TAEAP bas, RAV bon)")
        print(f"  → ID {created[1][0]:5} : REJECTED  (TAEAP élevé, charges lourdes)")
        print(f"  → ID {created[2][0]:5} : PENDING   (maternité → revue manuelle)")
        print("=" * 70)
        print()
        print("  💡 Les anciens dossiers REAL-001/002/003 sont PRÉSERVÉS")
        print("     avec leur historique de feedbacks intact.")
        print("=" * 70)

    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_soutenance()