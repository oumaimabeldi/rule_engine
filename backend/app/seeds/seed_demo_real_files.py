"""
Seed de 3 dossiers RÉELS sans label pour la démo PFE.

Construit 3 personnalités distinctes avec les 105 champs nécessaires,
calibrés sur la structure réelle des dossiers SYNTHETIC en BDD.

  - REAL-001 : Marie Dubois — Cadre stable → ACCEPTED attendu
  - REAL-002 : Karim Benali — Charges lourdes → REJECTED attendu  
  - REAL-003 : Sophie Lemoine — Congé maternité → PENDING attendu

Usage :
    docker exec pfe-oumaima_beldi-backend-1 python -m app.seeds.seed_demo_real_files
"""
from app.core.database import SessionLocal
from app.models.client_file import ClientFile, ClientFileSource


# ============================================================
# DOSSIER 1 — Marie Dubois : Cadre stable → ACCEPTED
# ============================================================
REAL_001_DATA = {
    # ── Identité ────────────────────────────────────────
    "age": 38,
    "country": "France",
    "id_valid": True,
    "address_complete": True,
    "marital_status": "MARIE",

    # ── Emploi ──────────────────────────────────────────
    "employment_contract": "CDI",
    "professional_category": "CADRE",
    "tenure_months": 84,
    "monthly_salary": 4200.0,
    "salary_payslip_consistent": True,
    "salary_rdc_consistent": True,
    "nb_months_consistent": True,

    # ── Foyer ───────────────────────────────────────────
    "household_size": 2,
    "household_expenses": 600.0,
    "housing_status": "OWNER",
    "housing_status_since_months": 60,
    "has_property": True,
    "property_value": 320000.0,
    "property_purchase_year": 2019,
    "property_income_net": 0.0,
    "property_tax_monthly": 120.0,
    "housing_tax_monthly": 85.0,
    "income_tax_monthly": 280.0,
    "monthly_rent": 0.0,

    # ── Charges ─────────────────────────────────────────
    "alimony_paid": 0.0,
    "alimony_received": 0.0,
    "other_expenses": 150.0,
    "loa_lld_monthly": 0.0,

    # ── Crédits actuels ─────────────────────────────────
    "total_outstanding_capital": 14500.0,
    "sum_current_payments_with_insurance": 380.0,
    "current_credits_count": 2,
    "eligible_credits_count": 2,
    "nb_overdue_credits": 0,
    "has_mortgage_credit": False,
    "mortgage_ratio": 0.0,
    "credits_list": [
        {
            "credit_id": "demo-001-cred-1", "reference": "FR-2022-11001",
            "type": "Pret personnel", "creditor": "BNP Paribas",
            "action": "A racheter", "start_date": "2022-03",
            "initial_amount": 12000.0, "outstanding_capital": 8500.0,
            "duration_months": 60, "monthly_payment": 220.0,
            "taeg": 0.045, "insurance_cost": 5.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-001-cred-2", "reference": "FR-2023-22550",
            "type": "Credit conso", "creditor": "Cetelem",
            "action": "A racheter", "start_date": "2023-06",
            "initial_amount": 8000.0, "outstanding_capital": 6000.0,
            "duration_months": 48, "monthly_payment": 160.0,
            "taeg": 0.052, "insurance_cost": 0.0,
            "is_coborrower_credit": False
        }
    ],
    "all_credits_have_amortization": True,
    "crd_consistent_with_amortization": True,
    "total_crd_matches_transmitted": True,

    # ── Rachat demandé ──────────────────────────────────
    "cash_request": 0.0,
    "down_payment": 0.0,
    "warranty_fees": 290.0,
    "ira_fees": 145.0,
    "annual_rate": 0.045,
    "loan_duration_months": 72,
    "insurance_annual_rate": 0.0030,
    "credit_insurance_cost": 0.0,
    "consolidation_date": None,

    # ── Comportement bancaire ───────────────────────────
    "main_bank": "BNP",
    "nb_bank_accounts": 1,
    "bank_accounts": [
        {"bank": "BNP", "account_id": "demo-001-acc-1",
         "is_main": True, "is_coborrower": False,
         "monthly_balance_avg": 3500.0}
    ],
    "banking_records": 0,
    "banking_suspension": False,
    "excessive_debt_file": False,
    "nb_incidents_3m": 0,
    "overdue_bailiff": False,
    "overdue_bailiff_amount": 0.0,
    "disputed_loans": False,
    "overdue_tax_returns": False,

    # ── RDC (Relevés) ───────────────────────────────────
    "rdc_count": 3,
    "rdc_total_income_3m": 12600.0,
    "rdc_total_expenses_3m": 8400.0,
    "rdc_negative_balance_days_max": 0,
    "rdc_payment_rejections_3m": 0,
    "rdc_monthly_bank_fees_avg": 8.0,
    "rdc_monthly_cash_deposits_avg": 50.0,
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
    "total_household_salary": 4200.0,

    # ── Champs calculés (laissés à 0 — recalculés par le pipeline) ──
    "teav": 0.0, "taeap": 0.0, "rav": 0.0, "rav_per_person": 0.0,
    "monthly_net_gain": 0.0, "annual_net_gain": 0.0,
    "age_at_end_of_loan": 0,
    "total_amount_to_buyback": 0.0, "total_loan_cost": 0.0,
    "monthly_insurance_premium": 0.0,
    "consolidation_payment_excl_insurance": 0.0,
    "consolidation_payment_with_insurance": 0.0,

    # ── Segment (info) ──────────────────────────────────
    "segment": "stable_owner",
}


# ============================================================
# DOSSIER 2 — Karim Benali : Charges lourdes → REJECTED
# ============================================================
REAL_002_DATA = {
    "age": 47,
    "country": "France",
    "id_valid": True,
    "address_complete": True,
    "marital_status": "MARIE",

    "employment_contract": "CDI",
    "professional_category": "EMPLOYE",
    "tenure_months": 36,
    "monthly_salary": 2100.0,     # ← revenus faibles
    "salary_payslip_consistent": True,
    "salary_rdc_consistent": True,
    "nb_months_consistent": True,

    "household_size": 4,           # ← 4 personnes
    "household_expenses": 950.0,   # ← lourd
    "housing_status": "RENT",
    "housing_status_since_months": 84,
    "has_property": False,
    "property_value": 0.0,
    "property_purchase_year": 0,
    "property_income_net": 0.0,
    "property_tax_monthly": 0.0,
    "housing_tax_monthly": 0.0,
    "income_tax_monthly": 80.0,
    "monthly_rent": 820.0,         # ← gros loyer

    "alimony_paid": 0.0,
    "alimony_received": 0.0,
    "other_expenses": 280.0,
    "loa_lld_monthly": 0.0,

    "total_outstanding_capital": 58000.0,    # ← lourd
    "sum_current_payments_with_insurance": 1050.0,
    "current_credits_count": 4,
    "eligible_credits_count": 4,
    "nb_overdue_credits": 0,
    "has_mortgage_credit": False,
    "mortgage_ratio": 0.0,
    "credits_list": [
        {
            "credit_id": "demo-002-cred-1", "reference": "FR-2020-33001",
            "type": "Credit conso", "creditor": "Cofidis",
            "action": "A racheter", "start_date": "2020-01",
            "initial_amount": 20000.0, "outstanding_capital": 18500.0,
            "duration_months": 84, "monthly_payment": 320.0,
            "taeg": 0.065, "insurance_cost": 8.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-002-cred-2", "reference": "FR-2021-44009",
            "type": "Credit auto", "creditor": "BNP Personal Finance",
            "action": "A racheter", "start_date": "2021-05",
            "initial_amount": 18000.0, "outstanding_capital": 15000.0,
            "duration_months": 60, "monthly_payment": 340.0,
            "taeg": 0.058, "insurance_cost": 5.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-002-cred-3", "reference": "FR-2022-55440",
            "type": "Credit revolving", "creditor": "Sofinco",
            "action": "A racheter", "start_date": "2022-09",
            "initial_amount": 12000.0, "outstanding_capital": 11500.0,
            "duration_months": 60, "monthly_payment": 230.0,
            "taeg": 0.098, "insurance_cost": 0.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-002-cred-4", "reference": "FR-2023-66775",
            "type": "Pret travaux", "creditor": "Banque Postale",
            "action": "A racheter", "start_date": "2023-02",
            "initial_amount": 15000.0, "outstanding_capital": 13000.0,
            "duration_months": 60, "monthly_payment": 280.0,
            "taeg": 0.052, "insurance_cost": 6.0,
            "is_coborrower_credit": False
        }
    ],
    "all_credits_have_amortization": True,
    "crd_consistent_with_amortization": True,
    "total_crd_matches_transmitted": True,

    "cash_request": 3000.0,
    "down_payment": 0.0,
    "warranty_fees": 1160.0,
    "ira_fees": 580.0,
    "annual_rate": 0.058,
    "loan_duration_months": 84,
    "insurance_annual_rate": 0.0035,
    "credit_insurance_cost": 0.0,
    "consolidation_date": None,

    "main_bank": "BNP",
    "nb_bank_accounts": 1,
    "bank_accounts": [
        {"bank": "BNP", "account_id": "demo-002-acc-1",
         "is_main": True, "is_coborrower": False,
         "monthly_balance_avg": 350.0}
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
    "rdc_total_income_3m": 6300.0,
    "rdc_total_expenses_3m": 6100.0,
    "rdc_negative_balance_days_max": 3,
    "rdc_payment_rejections_3m": 1,
    "rdc_monthly_bank_fees_avg": 22.0,
    "rdc_monthly_cash_deposits_avg": 80.0,
    "rdc_intervention_fees_per_month": 15.0,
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
    "total_household_salary": 2100.0,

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
# DOSSIER 3 — Sophie Lemoine : Maternité → PENDING
# ============================================================
REAL_003_DATA = {
    "age": 32,
    "country": "France",
    "id_valid": True,
    "address_complete": True,
    "marital_status": "MARIE",

    "employment_contract": "CDI",
    "professional_category": "CADRE",
    "tenure_months": 60,
    "monthly_salary": 3400.0,
    "salary_payslip_consistent": True,
    "salary_rdc_consistent": True,
    "nb_months_consistent": True,

    "household_size": 3,
    "household_expenses": 650.0,
    "housing_status": "OWNER",
    "housing_status_since_months": 48,
    "has_property": True,
    "property_value": 280000.0,
    "property_purchase_year": 2021,
    "property_income_net": 0.0,
    "property_tax_monthly": 95.0,
    "housing_tax_monthly": 70.0,
    "income_tax_monthly": 200.0,
    "monthly_rent": 0.0,

    "alimony_paid": 0.0,
    "alimony_received": 0.0,
    "other_expenses": 180.0,
    "loa_lld_monthly": 0.0,

    "total_outstanding_capital": 19000.0,
    "sum_current_payments_with_insurance": 460.0,
    "current_credits_count": 2,
    "eligible_credits_count": 2,
    "nb_overdue_credits": 0,
    "has_mortgage_credit": False,
    "mortgage_ratio": 0.0,
    "credits_list": [
        {
            "credit_id": "demo-003-cred-1", "reference": "FR-2022-77100",
            "type": "Pret personnel", "creditor": "Société Générale",
            "action": "A racheter", "start_date": "2022-04",
            "initial_amount": 14000.0, "outstanding_capital": 11000.0,
            "duration_months": 60, "monthly_payment": 260.0,
            "taeg": 0.048, "insurance_cost": 6.0,
            "is_coborrower_credit": False
        },
        {
            "credit_id": "demo-003-cred-2", "reference": "FR-2023-88220",
            "type": "Credit conso", "creditor": "Cetelem",
            "action": "A racheter", "start_date": "2023-09",
            "initial_amount": 10000.0, "outstanding_capital": 8000.0,
            "duration_months": 48, "monthly_payment": 200.0,
            "taeg": 0.054, "insurance_cost": 0.0,
            "is_coborrower_credit": False
        }
    ],
    "all_credits_have_amortization": True,
    "crd_consistent_with_amortization": True,
    "total_crd_matches_transmitted": True,

    "cash_request": 0.0,
    "down_payment": 0.0,
    "warranty_fees": 380.0,
    "ira_fees": 190.0,
    "annual_rate": 0.048,
    "loan_duration_months": 60,
    "insurance_annual_rate": 0.0030,
    "credit_insurance_cost": 0.0,
    "consolidation_date": None,

    "main_bank": "CFCAL",
    "nb_bank_accounts": 1,
    "bank_accounts": [
        {"bank": "CFCAL", "account_id": "demo-003-acc-1",
         "is_main": True, "is_coborrower": False,
         "monthly_balance_avg": 2200.0}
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
    "rdc_total_income_3m": 10200.0,
    "rdc_total_expenses_3m": 7800.0,
    "rdc_negative_balance_days_max": 0,
    "rdc_payment_rejections_3m": 0,
    "rdc_monthly_bank_fees_avg": 6.0,
    "rdc_monthly_cash_deposits_avg": 30.0,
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
    "total_household_salary": 3400.0,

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
def seed_demo_real_files():
    """Insère les 3 dossiers REAL pour la démo."""
    print("=" * 70)
    print("  SEED DEMO REAL FILES — Démarrage")
    print("=" * 70)

    dossiers = [
        ("REAL-001", "Marie Dubois — Cadre stable",         REAL_001_DATA),
        ("REAL-002", "Karim Benali — Charges lourdes",      REAL_002_DATA),
        ("REAL-003", "Sophie Lemoine — Congé maternité",    REAL_003_DATA),
    ]

    db = SessionLocal()
    try:
        # Supprime les anciens REAL-DEMO pour ne pas dupliquer
        ext_ids = [d[0] for d in dossiers]
        existing = db.query(ClientFile).filter(
            ClientFile.client_external_id.in_(ext_ids)
        ).all()
        for ex in existing:
            print(f"  [DEL] Suppression ancien dossier ID {ex.id} ({ex.client_external_id})")
            db.delete(ex)
        db.commit()

        # Insère les 3 nouveaux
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
        print("  ✅ RÉCAPITULATIF — 3 dossiers REAL prêts pour la démo")
        print("=" * 70)
        for db_id, ext_id, name in created:
            print(f"  → ID {db_id:5} | {ext_id} | {name}")
        print()
        print("  Décisions attendues :")
        print(f"  → ID {created[0][0]:5} : ACCEPTED  (cadre CDI, TAEAP bas, RAV bon)")
        print(f"  → ID {created[1][0]:5} : REJECTED  (TAEAP élevé, charges lourdes)")
        print(f"  → ID {created[2][0]:5} : PENDING   (maternité → revue manuelle)")
        print("=" * 70)

    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_real_files()