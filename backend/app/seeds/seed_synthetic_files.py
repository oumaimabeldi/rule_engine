"""
Générateur de 8 000 dossiers clients synthétiques.
Distribution cible : ~65% ACCEPTED / ~10% PENDING / ~25% REJECTED
"""
import math
import random
import uuid
from datetime import date, timedelta

import numpy as np
from faker import Faker
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.client_file import ClientFile, ClientFileLabel, ClientFileSource

fake = Faker("fr_FR")
rng  = np.random.default_rng(seed=42)

N_FILES   = 8000
SMIC      = 1426.0
MIN_RAV   = 700.0
MAX_TAEAP = 35.0

CLIENT_SEGMENTS = {
    "stable_owner":       0.30,
    "tenant_family":      0.25,
    "civil_servant":      0.15,
    "retired_owner":      0.10,
    "independent_risky":  0.10,
    "fragile_customer":   0.10,
}
SEGMENTS = list(CLIENT_SEGMENTS.keys())
WEIGHTS  = list(CLIENT_SEGMENTS.values())

CREDITORS = [
    "BNP PARIBAS", "CREDIT AGRICOLE", "SOCIETE GENERALE", "LCL",
    "CAISSE D'EPARGNE", "BANQUE POPULAIRE", "CIC", "LA BANQUE POSTALE",
    "CETELEM", "COFIDIS", "SOFINCO", "FRANFINANCE", "FLOA BANK",
    "CREATIS", "MY MONEY BANK", "CFCAL", "CREDIT LIFT",
    "CREDIT MUTUEL", "HSBC", "ING", "BOURSORAMA",
]

CREDIT_TYPES_WEIGHTS = [
    ("Credit conso",                              20),
    ("Credit auto",                               15),
    ("Pret immobilier - Residence principale",    18),
    ("Pret immobilier - Residence secondaire",     4),
    ("Pret hypothecaire",                          5),
    ("Credit renouvelable",                        8),
    ("Pret travaux",                               7),
    ("Pret personnel",                             8),
    ("LOA",                                        5),
    ("LLD",                                        4),
    ("Decouverte bancaire",                        3),
    ("Credit moto",                                3),
]
CREDIT_TYPES   = [t[0] for t in CREDIT_TYPES_WEIGHTS]
CREDIT_WEIGHTS = [t[1] for t in CREDIT_TYPES_WEIGHTS]


def _choice(values, weights):
    return random.choices(values, weights=weights, k=1)[0]

def _normal(mean, std, lo=None, hi=None):
    v = float(rng.normal(mean, std))
    if lo is not None: v = max(lo, v)
    if hi is not None: v = min(hi, v)
    return round(v, 2)

def _lognormal(mean, sigma, lo=None, hi=None):
    v = float(rng.lognormal(mean, sigma))
    if lo is not None: v = max(lo, v)
    if hi is not None: v = min(hi, v)
    return round(v, 2)

def _uniform(lo, hi):
    return round(float(rng.uniform(lo, hi)), 2)

def _bool(prob_true: float) -> bool:
    return float(rng.random()) < prob_true

def _int(lo, hi):
    return int(rng.integers(lo, hi + 1))


def gen_identity(segment: str) -> dict:
    age_ranges = {
        "stable_owner":      (35, 54),
        "tenant_family":     (30, 47),
        "civil_servant":     (28, 54),
        "retired_owner":     (60, 64),
        "independent_risky": (28, 51),
        "fragile_customer":  (25, 54),
    }
    lo, hi = age_ranges[segment]
    return {
        "segment":            segment,
        "age":                _int(lo, hi),
        "household_size":     _choice([1, 2, 3, 4, 5], [22, 40, 25, 11, 2]),
        "country":            _choice(["France", "autre"], [99.8, 0.2]),
        "marital_status":     _choice(
            ["CELIBATAIRE", "MARIE", "DIVORCE", "VEUF"], [30, 45, 15, 10]
        ),
        "address_complete":   _bool(0.999),
        "id_valid":           _bool(0.999),
        "divorcing":          _bool(0.008),
        "on_maternity_leave": _bool(0.005),
        "parental_leave":     _bool(0.008),
    }


def gen_coborrower(marital_status: str, segment: str) -> dict:
    prob = 0.75 if marital_status == "MARIE" else 0.08
    if not _bool(prob):
        return {
            "has_coborrower": False,
            "coborrower_age": None,
            "coborrower_employment_contract": None,
            "coborrower_monthly_salary": 0.0,
            "coborrower_tenure_months": None,
            "coborrower_professional_category": None,
            "coborrower_credits_included": False,
            "coborrower_nb_overdue_credits": 0,
            "coborrower_rdc_count": None,
            "coborrower_rdc_payment_rejections_3m": None,
            "coborrower_rdc_total_income_3m": None,
            "coborrower_rdc_total_expenses_3m": None,
            "coborrower_rdc_negative_balance_days_max": None,
            "coborrower_rdc_salary_advance_detected": None,
            "coborrower_rdc_undeclared_credit_payments": None,
        }

    cob_contract = _choice(
        ["CDI", "CDD", "FONCTIONNAIRE", "RETRAITE", "INDEPENDANT"],
        [62, 7, 18, 7, 6]
    )
    if cob_contract == "RETRAITE":
        cob_salary = _normal(2100, 400, lo=1500, hi=4000)
    elif cob_contract == "FONCTIONNAIRE":
        cob_salary = _normal(3000, 500, lo=1900, hi=5500)
    else:
        cob_salary = _lognormal(7.85, 0.28, lo=SMIC, hi=6000)

    cob_income_3m   = round(cob_salary * 3 * _uniform(0.94, 1.06), 2)
    cob_expenses_3m = round(cob_income_3m * _uniform(0.52, 0.82), 2)

    credits_included = _bool(0.65)

    return {
        "has_coborrower": True,
        "coborrower_age": _int(25, 70),
        "coborrower_employment_contract": cob_contract,
        "coborrower_monthly_salary": cob_salary,
        "coborrower_tenure_months": _int(12, 240),
        "coborrower_professional_category": _choice(
            ["EMPLOYE", "CADRE", "FONCTIONNAIRE", "RETRAITE", "LIBERAL"],
            [35, 25, 18, 12, 10]
        ),
        "coborrower_credits_included": credits_included,
        "coborrower_nb_overdue_credits": _choice([0, 1], [93, 7])
            if credits_included else 0,
        "coborrower_rdc_count": 3 if _bool(0.999) else _int(1, 2),
        "coborrower_rdc_payment_rejections_3m": _choice([0, 1, 2], [88, 10, 2]),
        "coborrower_rdc_total_income_3m": cob_income_3m,
        "coborrower_rdc_total_expenses_3m": cob_expenses_3m,
        "coborrower_rdc_negative_balance_days_max": _int(0, 4),
        "coborrower_rdc_salary_advance_detected": _bool(0.03),
        "coborrower_rdc_undeclared_credit_payments": _bool(0.03),
    }


def gen_housing(segment: str, salary: float) -> dict:
    if segment in ("stable_owner", "retired_owner"):
        status = "OWNER"
    elif segment == "tenant_family":
        status = "TENANT"
    else:
        status = _choice(["TENANT", "OWNER", "HOSTED"], [50, 40, 10])

    rent = housing_tax = property_tax = 0.0
    has_property = False
    prop_value   = 0.0

    if status == "TENANT":
        rent = round(salary * _uniform(0.12, 0.20), 2)  # ← réduit encore
    elif status == "OWNER":
        housing_tax  = _uniform(30, 110)
        property_tax = _uniform(30, 90)
        has_property = _bool(0.88)
        prop_value   = _normal(230000, 70000, lo=60000) if has_property else 0.0

    return {
        "housing_status": status,
        "housing_status_since_months": _int(6, 240),
        "monthly_rent": rent,
        "housing_tax_monthly": housing_tax,
        "property_tax_monthly": property_tax,
        "has_property": has_property,
        "property_value": prop_value,
        "property_purchase_year": _int(1990, 2022) if has_property else None,
        "down_payment": _uniform(10000, 50000) if has_property else 0.0,
        "property_income_net": _uniform(400, 2000) if _bool(0.25) else 0.0,
    }


def gen_employment(segment: str) -> dict:
    if segment == "retired_owner":
        contract = "RETRAITE"; category = "RETRAITE"
        salary = _normal(2800, 450, lo=2000, hi=5000); tenure = _int(120, 420)
    elif segment == "civil_servant":
        contract = "FONCTIONNAIRE"; category = "FONCTIONNAIRE"
        salary = _normal(3600, 550, lo=2200, hi=6500); tenure = _int(36, 240)
    elif segment == "stable_owner":
        contract = "CDI"; category = _choice(["CADRE", "EMPLOYE"], [55, 45])
        salary = _lognormal(8.2, 0.25, lo=3200, hi=10000); tenure = _int(36, 180)
    elif segment == "tenant_family":
        contract = _choice(["CDI", "CDD"], [84, 16])
        category = _choice(["EMPLOYE", "OUVRIER"], [65, 35])
        salary = _normal(3100, 400, lo=2300, hi=4800); tenure = _int(24, 96)
    elif segment == "independent_risky":
        contract = "INDEPENDANT"; category = "LIBERAL"
        salary = _lognormal(8.0, 0.30, lo=2500, hi=12000); tenure = _int(30, 120)
    else:  # fragile_customer
        contract = _choice(["CDD", "CDI"], [22, 78])
        category = _choice(["EMPLOYE", "OUVRIER"], [60, 40])
        salary = _normal(2700, 380, lo=SMIC + 200, hi=4200); tenure = _int(12, 60)

    return {
        "employment_contract":       contract,
        "professional_category":     category,
        "monthly_salary":            salary,
        "tenure_months":             tenure,
        "nb_months_consistent":      _bool(0.997),
        "salary_payslip_consistent": _bool(0.997),
        "salary_rdc_consistent":     _bool(0.999),
    }


def gen_charges(household_size: int, salary: float) -> dict:
    return {
        "alimony_paid":       _uniform(80, 220) if _bool(0.05) else 0.0,
        "alimony_received":   _uniform(80, 220) if _bool(0.08) else 0.0,
        "loa_lld_monthly":    _uniform(60, 180) if _bool(0.08) else 0.0,
        "income_tax_monthly": round(salary * _uniform(0.0, 0.03), 2),
        "household_expenses": round(household_size * _uniform(150, 270), 2),
        "other_expenses":     _uniform(25, 80),
    }


def gen_credits_list(segment: str,
                     has_coborrower: bool,
                     coborrower_credits_included: bool) -> dict:
    if segment == "fragile_customer":
        n_credits = _choice([2, 3, 4], [35, 45, 20])
    else:
        n_credits = _choice([1, 2, 3, 4], [25, 45, 22, 8])

    n_coborrower_credits = 0
    if has_coborrower and coborrower_credits_included:
        n_coborrower_credits = _choice([1, 2], [70, 30])

    total_n = n_credits + n_coborrower_credits
    credits = []
    total_crd = total_monthly = total_ins = 0.0
    has_mortgage = False
    mortgage_crd = 0.0
    used_banks   = []

    for i in range(total_n):
        is_cob = (i >= n_credits)
        ctype  = _choice(CREDIT_TYPES, CREDIT_WEIGHTS)

        if "immobilier" in ctype.lower() or "hypothecaire" in ctype.lower():
            crd  = _normal(70000, 28000, lo=15000, hi=250000)
            taeg = _uniform(0.010, 0.020)
            has_mortgage  = True
            mortgage_crd += crd
        elif ctype in ("LOA", "LLD"):
            crd  = _normal(9000, 3000, lo=4000, hi=22000)
            taeg = _uniform(0.032, 0.060)
        elif ctype == "Decouverte bancaire":
            crd  = _normal(3000, 800, lo=1500, hi=6000)
            taeg = _uniform(0.09, 0.14)
        elif ctype == "Credit renouvelable":
            crd  = _normal(5000, 1500, lo=2500, hi=10000)
            taeg = _uniform(0.09, 0.14)
        else:
            crd  = _normal(13000, 3500, lo=7000, hi=32000)
            taeg = _uniform(0.020, 0.050)

        duration = _int(36, 168)
        r = taeg / 12
        monthly = (crd * r / (1 - math.pow(1 + r, -duration))) if r > 0 else (crd / duration)
        monthly   = round(monthly, 2)
        insurance = round(crd * 0.0020 / 12, 2)
        action    = _choice(["A racheter", "A solder", "A conserver"], [70, 22, 8])

        available = [b for b in CREDITORS if b not in used_banks]
        creditor  = random.choice(available if available else CREDITORS)
        used_banks.append(creditor)

        start_year  = _int(2015, 2023)
        start_month = _int(1, 12)

        credits.append({
            "credit_id":            str(uuid.uuid4()),
            "creditor":             creditor,
            "reference":            f"FR-{start_year}-{_int(10000, 99999)}",
            "type":                 ctype,
            "initial_amount":       round(crd * _uniform(1.05, 1.5), 2),
            "outstanding_capital":  round(crd, 2),
            "monthly_payment":      monthly,
            "insurance_cost":       insurance,
            "taeg":                 round(taeg, 4),
            "duration_months":      duration,
            "start_date":           f"{start_year}-{start_month:02d}",
            "action":               action,
            "is_coborrower_credit": is_cob,
        })

        total_crd += crd
        if action == "A racheter":
            total_monthly += monthly
            total_ins     += insurance

    # Garantir capital minimum 6000€
    if total_crd < 6000:
        extra_crd = _normal(15000, 3000, lo=8000, hi=28000)
        r = 0.035 / 12
        extra_monthly = round(extra_crd * r / (1 - math.pow(1 + r, -120)), 2)
        extra_ins     = round(extra_crd * 0.0020 / 12, 2)
        credits.append({
            "credit_id":            str(uuid.uuid4()),
            "creditor":             random.choice(CREDITORS),
            "reference":            f"FR-2022-{_int(10000, 99999)}",
            "type":                 "Credit conso",
            "initial_amount":       round(extra_crd * 1.3, 2),
            "outstanding_capital":  round(extra_crd, 2),
            "monthly_payment":      extra_monthly,
            "insurance_cost":       extra_ins,
            "taeg":                 0.035,
            "duration_months":      120,
            "start_date":           "2022-01",
            "action":               "A racheter",
            "is_coborrower_credit": False,
        })
        total_crd     += extra_crd
        total_monthly += extra_monthly
        total_ins     += extra_ins

    mortgage_ratio = round(mortgage_crd / total_crd, 2) if total_crd > 0 else 0.0

    return {
        "credits_list":           credits,
        "current_credits_count":  len(credits),
        "total_outstanding_capital": round(total_crd, 2),
        "sum_current_payments_with_insurance": round(total_monthly + total_ins, 2),
        "credit_insurance_cost":  round(total_ins, 2),
        "has_mortgage_credit":    has_mortgage,
        "mortgage_ratio":         mortgage_ratio,
        "eligible_credits_count": max(1, len([c for c in credits if c["action"] == "A racheter"])),
        "nb_overdue_credits":     _choice([0, 1, 2], [90, 8, 2]),
        "disputed_loans":         _bool(0.02),
    }


def gen_bank_accounts(salary: float, has_coborrower: bool) -> dict:
    n_accounts = _choice([1, 2, 3], [55, 35, 10])
    accounts   = []
    used_banks = []

    for i in range(n_accounts):
        available = [b for b in CREDITORS if b not in used_banks]
        bank      = random.choice(available if available else CREDITORS)
        used_banks.append(bank)
        accounts.append({
            "account_id":          str(uuid.uuid4()),
            "bank":                bank,
            "is_main":             (i == 0),
            "monthly_balance_avg": round(
                _normal(salary * 0.9, salary * 0.25, lo=100, hi=salary * 3), 2
            ),
            "is_coborrower": False,
        })

    if has_coborrower:
        accounts.append({
            "account_id":          str(uuid.uuid4()),
            "bank":                random.choice(CREDITORS),
            "is_main":             False,
            "monthly_balance_avg": round(
                _normal(salary * 0.7, salary * 0.2, lo=100), 2
            ),
            "is_coborrower": True,
        })

    return {
        "bank_accounts":    accounts,
        "nb_bank_accounts": len(accounts),
        "main_bank":        accounts[0]["bank"] if accounts else "INCONNUE",
    }


def gen_banking(segment: str) -> dict:
    risky     = segment in ("fragile_customer", "independent_risky")
    incidents = _choice(
        [0, 1, 2, 3],
        [0.78, 0.16, 0.05, 0.01] if risky else [0.97, 0.022, 0.006, 0.002]
    )
    return {
        "banking_records":        _choice([0, 1, 2], [99.6, 0.3, 0.1]),
        "banking_suspension":     _bool(0.001),
        "excessive_debt_file":    _bool(0.001),
        "overdue_bailiff":        _bool(0.001),
        "overdue_bailiff_amount": _uniform(500, 3000) if _bool(0.001) else 0.0,
        "nb_incidents_3m":        incidents,
        "recidivous":             _bool(0.03),
        "consolidation_date": (
            (date.today() - timedelta(days=_int(365, 1825))).isoformat()
            if _bool(0.15) else None
        ),
        "overdue_tax_returns":    _bool(0.02),
    }


def gen_rdc(segment: str, salary: float) -> dict:
    risky      = segment in ("fragile_customer", "independent_risky")
    income_3m  = round(salary * 3 * _uniform(0.95, 1.05), 2)
    exp_factor = _uniform(0.68, 0.92) if risky else _uniform(0.52, 0.76)
    return {
        "rdc_count":                      3 if _bool(0.999) else _int(1, 2),
        "rdc_payment_rejections_3m":      _choice([0, 1, 2], [87, 11, 2]),
        "rdc_undeclared_credit_payments": _bool(0.04),
        "rdc_negative_balance_days_max":  _int(0, 5) if risky else _int(0, 2),
        "rdc_rent_discrepancy_pct":       _uniform(0, 10),
        "rdc_total_income_3m":            income_3m,
        "rdc_total_expenses_3m":          round(income_3m * exp_factor, 2),
        "rdc_monthly_cash_deposits_avg":  _uniform(0, 350),
        "rdc_gambling_detected":          _bool(0.02),
        "rdc_salary_advance_detected":    _bool(0.03),
        "rdc_monthly_bank_fees_avg":      _uniform(6, 50),
        "rdc_intervention_fees_per_month": _uniform(0, 3),
    }


def gen_loan_params(capital: float, age: int = 40) -> dict:
    max_duration = max(84, (75 - age) * 12)
    available    = [d for d in [84, 120, 144, 180, 240] if d <= max_duration]
    if not available:
        available = [84]
    dur_weights  = [20, 30, 20, 20, 10][:len(available)]
    duration     = _choice(available, dur_weights)

    annual_rate = _uniform(0.020, 0.035)
    ins_rate    = _uniform(0.0010, 0.0020)

    r           = annual_rate / 12
    payment_ht  = capital * r / (1 - math.pow(1 + r, -duration))
    ins_monthly = capital * ins_rate / 12
    payment_ttc = payment_ht + ins_monthly

    cash     = _uniform(400, 3000) if _bool(0.22) else 0.0
    warranty = _uniform(150, 700)
    ira      = round(capital * _uniform(0.001, 0.008), 2)
    total    = round(capital + cash + warranty + ira, 2)

    return {
        "loan_duration_months":                 duration,
        "annual_rate":                          annual_rate,
        "insurance_annual_rate":                ins_rate,
        "cash_request":                         cash,
        "warranty_fees":                        warranty,
        "ira_fees":                             ira,
        "total_amount_to_buyback":              total,
        "all_credits_have_amortization":        _bool(0.999),
        "crd_consistent_with_amortization":     _bool(0.997),
        "total_crd_matches_transmitted":        _bool(0.997),
        "consolidation_payment_excl_insurance": round(payment_ht, 2),
        "monthly_insurance_premium":            round(ins_monthly, 2),
        "consolidation_payment_with_insurance": round(payment_ttc, 2),
    }


def compute_financials(d: dict) -> dict:
    salary_total = d["monthly_salary"] + d.get("coborrower_monthly_salary", 0.0)
    rent  = d["monthly_rent"] if d["housing_status"] == "TENANT" else 0.0
    alim  = d["alimony_paid"]
    loa   = d["loa_lld_monthly"]
    ttc   = d["consolidation_payment_with_insurance"]
    curr  = d["sum_current_payments_with_insurance"]

    teav  = (curr + alim + rent + loa) / max(salary_total, 1) * 100
    taeap = (ttc  + alim + rent + loa) / max(salary_total, 1) * 100

    rav = (salary_total
           - ttc - alim - rent - loa
           - d["housing_tax_monthly"]
           - d["property_tax_monthly"]
           - d["household_expenses"]
           - d["other_expenses"])

    rav_per_person = rav / max(1, d["household_size"])
    gain_monthly   = curr - ttc
    age_end        = d["age"] + math.ceil(d["loan_duration_months"] / 12)

    return {
        "total_household_salary": round(salary_total, 2),
        "teav":             round(teav, 2),
        "taeap":            round(taeap, 2),
        "rav":              round(rav, 2),
        "rav_per_person":   round(rav_per_person, 2),
        "monthly_net_gain": round(gain_monthly, 2),
        "annual_net_gain":  round(gain_monthly * 12, 2),
        "age_at_end_of_loan": age_end,
        "total_loan_cost":  round(
            ttc * d["loan_duration_months"] - d["total_amount_to_buyback"], 2
        ),
    }


def label_file(d: dict) -> tuple[str, str]:
    if not d["id_valid"]:
        return "REJECTED", "Piece identite invalide (VAL-ID-01)"
    if not d["address_complete"]:
        return "REJECTED", "Adresse incomplete (VAL-ID-05)"
    if d["country"] != "France":
        return "REJECTED", "Hors perimetre geographique (VAL-ID-06)"
    if d["age"] < 18:
        return "REJECTED", "Client mineur (VAL-ID-03)"
    if d["age_at_end_of_loan"] > 75:
        return "REJECTED", "Age fin de pret > 75 ans (VAL-ID-04)"
    if d["monthly_salary"] < SMIC:
        return "REJECTED", "Salaire < SMIC (VAL-REV-03)"
    if d["rdc_count"] != 3:
        return "REJECTED", "RDC manquants (VAL-RDC-01)"
    if not d["salary_rdc_consistent"]:
        return "REJECTED", "Incoherence salaire/RDC (VAL-RDC-02)"
    if not d["all_credits_have_amortization"]:
        return "REJECTED", "Tableau amortissement manquant (VAL-TA-01)"
    if d["total_outstanding_capital"] < 5000:
        return "REJECTED", "Capital < 5000e (VAL-CRD-02)"
    if d["banking_records"] > 0:
        return "REJECTED", "Fichage Banque de France (ELIG-02)"
    if d["banking_suspension"]:
        return "REJECTED", "Interdiction bancaire (ELIG-12)"
    if d["excessive_debt_file"]:
        return "REJECTED", "Dossier surendettement (ELIG-13)"
    if d["overdue_bailiff"]:
        return "REJECTED", "Saisie huissier (ELIG-08)"
    if d["nb_incidents_3m"] > 2:
        return "REJECTED", "Plus de 2 incidents bancaires (ELIG-14)"
    if d["taeap"] > MAX_TAEAP:
        return "REJECTED", f"TAEAP {d['taeap']:.1f}% > 35% (ELIG-03)"
    if d["rav_per_person"] < MIN_RAV:
        return "REJECTED", f"RAV/pers {d['rav_per_person']:.0f}e < 700e (ELIG-04)"
    if d["rdc_total_expenses_3m"] > d["rdc_total_income_3m"]:
        return "REJECTED", "Depenses > Revenus 3 mois (ANOM-RDC-05)"
    if d["employment_contract"] == "CDI" and d["tenure_months"] < 6:
        return "REJECTED", "CDI < 6 mois (ELIG-10)"
    if d["employment_contract"] == "INDEPENDANT" and d["tenure_months"] < 24:
        return "REJECTED", "Independant < 24 mois (ELIG-11)"

    if d.get("has_coborrower"):
        if d.get("coborrower_rdc_count") != 3:
            return "REJECTED", "RDC co-emprunteur manquants (VAL-RDC-01)"
        if (d.get("coborrower_rdc_total_expenses_3m", 0)
                > d.get("coborrower_rdc_total_income_3m", 1)):
            return "REJECTED", "Co-emprunteur depenses > revenus (ANOM-RDC-05)"
        if d.get("coborrower_rdc_undeclared_credit_payments"):
            return "PENDING", "Co-emprunteur credit non declare"
        if d.get("coborrower_rdc_payment_rejections_3m", 0) > 1:
            return "PENDING", "Co-emprunteur rejets prelevement"

    if d["divorcing"]:
        return "PENDING", "Divorce en cours (ELIG-09)"
    if d["on_maternity_leave"]:
        return "PENDING", "Conge maternite (ELIG-09)"
    if d["parental_leave"]:
        return "PENDING", "Conge parental (ELIG-09)"
    if 33 <= d["taeap"] <= MAX_TAEAP:
        return "PENDING", f"TAEAP {d['taeap']:.1f}% zone grise 33-35%"
    if MIN_RAV <= d["rav_per_person"] <= 720:
        return "PENDING", f"RAV/pers {d['rav_per_person']:.0f}e limite"
    if d["recidivous"]:
        return "PENDING", "Profil recidiviste"
    if d["rdc_undeclared_credit_payments"]:
        return "PENDING", "Credit non declare dans RDC"

    return "ACCEPTED", "Dossier eligible - toutes les regles validees"


def generate_one_file() -> tuple[dict, str, str]:
    segment = random.choices(SEGMENTS, weights=WEIGHTS, k=1)[0]
    emp  = gen_employment(segment)
    idt  = gen_identity(segment)
    cob  = gen_coborrower(idt["marital_status"], segment)
    hous = gen_housing(segment, emp["monthly_salary"])
    chg  = gen_charges(idt["household_size"], emp["monthly_salary"])
    cred = gen_credits_list(
        segment, cob["has_coborrower"],
        cob.get("coborrower_credits_included", False)
    )
    bank = gen_bank_accounts(emp["monthly_salary"], cob["has_coborrower"])
    bnk  = gen_banking(segment)
    rdc  = gen_rdc(segment, emp["monthly_salary"])
    loan = gen_loan_params(cred["total_outstanding_capital"], age=idt["age"])

    d = {}
    d.update(idt); d.update(emp); d.update(cob); d.update(hous); d.update(chg)
    d.update(cred); d.update(bank); d.update(bnk); d.update(rdc); d.update(loan)
    d.update(compute_financials(d))

    label, motif = label_file(d)
    return d, label, motif


def seed_synthetic_files(db: Session, n: int = N_FILES) -> None:
    print("=" * 70)
    print(f"SEED SYNTHETIC FILES — Generation de {n} dossiers")
    print("=" * 70)

    existing = db.query(ClientFile).filter(
        ClientFile.source == ClientFileSource.SYNTHETIC
    ).count()
    if existing > 0:
        print(f"  {existing} synthetiques deja en BDD -> suppression")
        db.query(ClientFile).filter(
            ClientFile.source == ClientFileSource.SYNTHETIC
        ).delete()
        db.commit()

    counts = {"ACCEPTED": 0, "PENDING": 0, "REJECTED": 0}
    BATCH  = 500

    for i in range(n):
        data, label, motif = generate_one_file()
        counts[label] += 1
        cf = ClientFile(
            client_external_id=str(uuid.uuid4()),
            source=ClientFileSource.SYNTHETIC,
            label=ClientFileLabel[label],
            label_motif=motif,
            data=data,
            processed=False,
        )
        db.add(cf)
        if (i + 1) % BATCH == 0:
            db.commit()
            t = i + 1
            print(f"  [{t:5d}/{n}]  ACC={counts['ACCEPTED']/t*100:.0f}%  "
                  f"PEND={counts['PENDING']/t*100:.0f}%  "
                  f"REJ={counts['REJECTED']/t*100:.0f}%")

    db.commit()
    total = sum(counts.values())
    print()
    print("=" * 70)
    print("  DISTRIBUTION FINALE :")
    print(f"  -> ACCEPTED : {counts['ACCEPTED']:5d}  ({counts['ACCEPTED']/total*100:.1f}%)")
    print(f"  -> PENDING  : {counts['PENDING']:5d}  ({counts['PENDING']/total*100:.1f}%)")
    print(f"  -> REJECTED : {counts['REJECTED']:5d}  ({counts['REJECTED']/total*100:.1f}%)")
    print(f"  -> TOTAL    : {total:5d}")
    print("=" * 70)


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_synthetic_files(db)
    finally:
        db.close()