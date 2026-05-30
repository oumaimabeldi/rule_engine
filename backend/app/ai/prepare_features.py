"""
CRISP-DM — Étape : Préparation des données
==========================================

Ce module transforme les dossiers bruts (JSON BDD) en DataFrame
prêt pour XGBoost.

Transformations appliquées :
  1. Chargement depuis PostgreSQL
  2. Encoding des variables catégorielles (CDI, OWNER, MARIE...)
  3. Encoding des booléens (True/False → 1/0)
  4. Gestion des valeurs manquantes (co-emprunteur absent → 0)
  5. Création de features dérivées (ratios, indicateurs)
  6. Exclusion des colonnes non pertinentes (JSON imbriqué, segment)

Usage :
    from app.ai.prepare_features import prepare_dataset
    X, y, feature_names = prepare_dataset()
"""
import json
import numpy as np
import pandas as pd
from typing import Tuple, List

from app.core.database import SessionLocal
from app.models.client_file import ClientFile, ClientFileSource

# ============================================================
# CONSTANTES — MAPPING DES LABELS
# ============================================================
LABEL_MAP = {
    "ACCEPTED": 2,
    "PENDING":  1,
    "REJECTED": 0,
}
LABEL_REVERSE = {v: k for k, v in LABEL_MAP.items()}

# ============================================================
# COLONNES À EXCLURE COMPLÈTEMENT
# ============================================================
# Raisons d'exclusion :
#   - JSON imbriqué     : credits_list, bank_accounts
#   - Data leakage      : segment (inconnu en production)
#   - Non prédictif     : main_bank, client_external_id
#   - Dates brutes      : consolidation_date (à encoder si besoin futur)
#   - Remplacé          : par features dérivées ci-dessous
COLS_TO_DROP = [
    "segment",                     # data leakage
    "credits_list",                # JSON imbriqué
    "bank_accounts",               # JSON imbriqué
    "main_bank",                   # 21 valeurs, peu prédictif
    "consolidation_date",          # date brute
    "client_external_id",          # identifiant technique
    "country",                     # remplacé par is_france
    "marital_status",              # remplacé par is_marie, is_divorce...
    "employment_contract",         # remplacé par is_cdi, is_cdd...
    "professional_category",       # remplacé par is_cadre, is_employe...
    "housing_status",              # remplacé par is_owner, is_tenant
    "coborrower_employment_contract",   # remplacé par cob_is_cdi...
    "coborrower_professional_category", # peu prédictif
    # Méta-données non disponibles en production
    "nb_bank_accounts",            # déjà capturé par has_coborrower
    "housing_status_since_months", # peu prédictif
    "property_purchase_year",      # peu prédictif
    "down_payment",                # corrélé à property_value
]


# ============================================================
# ÉTAPE 1 — CHARGEMENT DEPUIS POSTGRESQL
# ============================================================
def load_raw_data() -> pd.DataFrame:
    """
    Charge les dossiers synthétiques depuis PostgreSQL.
    Retourne un DataFrame brut avec toutes les colonnes JSON aplaties.
    """
    db = SessionLocal()
    rows = db.query(ClientFile).filter(
        ClientFile.source == ClientFileSource.SYNTHETIC
    ).all()
    db.close()

    records = []
    for r in rows:
        d = dict(r.data)
        # Récupérer le label
        label_str = r.label.value if hasattr(r.label, "value") else str(r.label)
        label_str = label_str.replace("ClientFileLabel.", "")
        d["label"]     = LABEL_MAP.get(label_str, 0)
        d["label_str"] = label_str
        records.append(d)

    df = pd.DataFrame(records)
    print(f"  Données brutes : {df.shape[0]} dossiers × {df.shape[1]} colonnes")
    return df


# ============================================================
# ÉTAPE 2 — ENCODING VARIABLES CATÉGORIELLES
# ============================================================
def encode_categorical(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transforme les variables texte en colonnes binaires 0/1.

    Pourquoi OneHot et pas LabelEncoder ?
    LabelEncoder (CDI=0, CDD=1, FONCTIONNAIRE=2) laisserait entendre
    que FONCTIONNAIRE > CDD > CDI, ce qui est faux.
    OneHot crée une colonne par valeur → pas de hiérarchie implicite.
    """
    df = df.copy()

    # ── Pays ─────────────────────────────────────────────────
    df["is_france"] = (df["country"] == "France").astype(int)

    # ── Statut marital ────────────────────────────────────────
    df["is_marie"]      = (df["marital_status"] == "MARIE").astype(int)
    df["is_celibataire"] = (df["marital_status"] == "CELIBATAIRE").astype(int)
    df["is_divorce"]    = (df["marital_status"] == "DIVORCE").astype(int)
    df["is_veuf"]       = (df["marital_status"] == "VEUF").astype(int)

    # ── Contrat de travail ────────────────────────────────────
    # Très important pour les règles ELIG-10 (CDI ≥ 6 mois)
    # et ELIG-11 (Indépendant ≥ 24 mois)
    df["is_cdi"]          = (df["employment_contract"] == "CDI").astype(int)
    df["is_cdd"]          = (df["employment_contract"] == "CDD").astype(int)
    df["is_independant"]  = (df["employment_contract"] == "INDEPENDANT").astype(int)
    df["is_fonctionnaire"] = (df["employment_contract"] == "FONCTIONNAIRE").astype(int)
    df["is_retraite"]     = (df["employment_contract"] == "RETRAITE").astype(int)

    # ── Catégorie professionnelle ─────────────────────────────
    df["is_cadre"]   = (df["professional_category"] == "CADRE").astype(int)
    df["is_employe"] = (df["professional_category"] == "EMPLOYE").astype(int)
    df["is_ouvrier"] = (df["professional_category"] == "OUVRIER").astype(int)
    df["is_liberal"] = (df["professional_category"] == "LIBERAL").astype(int)

    # ── Statut logement ───────────────────────────────────────
    # Important : is_tenant signifie que le loyer entre dans le TAEAP
    df["is_owner"]  = (df["housing_status"] == "OWNER").astype(int)
    df["is_tenant"] = (df["housing_status"] == "TENANT").astype(int)
    df["is_hosted"] = (df["housing_status"] == "HOSTED").astype(int)

    # ── Co-emprunteur : contrat ───────────────────────────────
    # Fillna car absent si pas de co-emprunteur
    cob_contract = df["coborrower_employment_contract"].fillna("NONE")
    df["cob_is_cdi"]          = (cob_contract == "CDI").astype(int)
    df["cob_is_fonctionnaire"] = (cob_contract == "FONCTIONNAIRE").astype(int)
    df["cob_is_retraite"]     = (cob_contract == "RETRAITE").astype(int)
    df["cob_is_independant"]  = (cob_contract == "INDEPENDANT").astype(int)

    print(f"  Encoding catégoriel : +{20} colonnes binaires créées")
    return df


# ============================================================
# ÉTAPE 3 — ENCODING DES BOOLÉENS
# ============================================================
def encode_booleans(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convertit True/False en 1/0 pour toutes les colonnes booléennes.
    Inclut les anomalies comportementales importantes.
    """
    df = df.copy()

    bool_cols = [
        # Validité dossier
        "address_complete", "id_valid",
        # Cohérence financière
        "nb_months_consistent", "salary_payslip_consistent",
        "salary_rdc_consistent",
        "all_credits_have_amortization",
        "crd_consistent_with_amortization",
        "total_crd_matches_transmitted",
        # Logement
        "has_property",
        # Crédits
        "has_mortgage_credit", "disputed_loans",
        # ── ANOMALIES COMPORTEMENTALES (importantes) ──
        "divorcing",                    # PENDING → instabilité situation
        "on_maternity_leave",           # PENDING → revenu temporairement réduit
        "parental_leave",               # PENDING → même raison
        "recidivous",                   # PENDING → rachat précédent
        "overdue_tax_returns",          # signal fiscal négatif
        # Bancaire
        "banking_suspension",
        "excessive_debt_file",
        "overdue_bailiff",
        # ── ANOMALIES RDC (très importantes) ──
        "rdc_undeclared_credit_payments",  # crédit caché → signal fraude
        "rdc_gambling_detected",           # jeux d'argent → comportement risqué
        "rdc_salary_advance_detected",     # avance salaire → difficulté financière
        # Co-emprunteur
        "has_coborrower",
        "coborrower_credits_included",
        "coborrower_rdc_salary_advance_detected",
        "coborrower_rdc_undeclared_credit_payments",
    ]

    for col in bool_cols:
        if col in df.columns:
            df[col] = df[col].map(
                {True: 1, False: 0, 1: 1, 0: 0}
            ).fillna(0).astype(int)

    print(f"  Encoding booléens : {len(bool_cols)} colonnes converties en 0/1")
    return df


# ============================================================
# ÉTAPE 4 — GESTION DES VALEURS MANQUANTES
# ============================================================
def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Gère les None/NaN principalement causés par l'absence de co-emprunteur.

    Stratégie :
    - Co-emprunteur absent → toutes ses colonnes = 0
      (pas de salaire conjoint = 0€, pas de RDC = 0 rejets)
    - Autres colonnes numériques → médiane de la colonne
    """
    df = df.copy()

    # Colonnes co-emprunteur : 0 si pas de conjoint
    cob_cols = [
        "coborrower_age",
        "coborrower_monthly_salary",
        "coborrower_tenure_months",
        "coborrower_nb_overdue_credits",
        "coborrower_rdc_count",
        "coborrower_rdc_payment_rejections_3m",
        "coborrower_rdc_total_income_3m",
        "coborrower_rdc_total_expenses_3m",
        "coborrower_rdc_negative_balance_days_max",
    ]
    for col in cob_cols:
        if col in df.columns:
            df[col] = df[col].fillna(0)

    # Autres colonnes numériques → médiane
    num_cols = df.select_dtypes(include=["float64", "int64"]).columns
    for col in num_cols:
        if df[col].isnull().sum() > 0:
            df[col] = df[col].fillna(df[col].median())

    missing_total = df.isnull().sum().sum()
    print(f"  Valeurs manquantes restantes : {missing_total}")
    return df


# ============================================================
# ÉTAPE 5 — FEATURES DÉRIVÉES
# ============================================================
def create_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Crée de nouvelles features à partir des colonnes existantes.
    Ces ratios capturent des relations importantes non linéaires.
    """
    df = df.copy()

    # ── Ratio dépenses/revenus sur RDC ───────────────────────
    # Si > 1.0 → dépenses > revenus → signal fort de rejet
    # Capture la règle ANOM-RDC-05
    df["rdc_expense_ratio"] = (
        df["rdc_total_expenses_3m"] /
        df["rdc_total_income_3m"].replace(0, np.nan)
    ).fillna(1.0).clip(0, 3)

    # ── Ratio capital / revenus annuels ──────────────────────
    # Plus c'est élevé, plus le client est endetté par rapport à ses revenus
    # Capture la règle ELIG-15
    df["capital_to_income_ratio"] = (
        df["total_outstanding_capital"] /
        (df["monthly_salary"] * 12).replace(0, np.nan)
    ).fillna(0).clip(0, 50)

    # ── Ratio RDC co-emprunteur ───────────────────────────────
    # 0 si pas de co-emprunteur, sinon ratio dépenses/revenus conjoint
    df["cob_rdc_expense_ratio"] = np.where(
        df["has_coborrower"] == 1,
        (df["coborrower_rdc_total_expenses_3m"] /
         df["coborrower_rdc_total_income_3m"].replace(0, np.nan)
        ).fillna(1.0).clip(0, 3),
        0
    )

    # ── Gain relatif (%) ──────────────────────────────────────
    # monthly_net_gain / mensualités actuelles
    # Un gain de 30% est plus significatif qu'un gain de 5%
    df["gain_ratio"] = (
        df["monthly_net_gain"] /
        df["sum_current_payments_with_insurance"].replace(0, np.nan)
    ).fillna(0).clip(-2, 2)

    # ── Indicateur CDI senior ─────────────────────────────────
    # CDI avec plus de 24 mois d'ancienneté = profil très stable
    df["is_cdi_senior"] = (
        (df["is_cdi"] == 1) & (df["tenure_months"] >= 24)
    ).astype(int)

    # ── Indicateur client fragile ─────────────────────────────
    # Combine plusieurs signaux de fragilité
    df["fragility_score"] = (
        df["banking_records"] +
        df["nb_incidents_3m"] +
        df["rdc_undeclared_credit_payments"] +
        df["rdc_gambling_detected"] +
        df["rdc_salary_advance_detected"] +
        df["overdue_bailiff"].astype(int) +
        df["excessive_debt_file"].astype(int)
    )

    # ── Cas particuliers PENDING regroupés ────────────────────
    # Divorce + maternité + congé parental → tous basculer en PENDING
    df["has_special_case"] = (
        (df["divorcing"] == 1) |
        (df["on_maternity_leave"] == 1) |
        (df["parental_leave"] == 1)
    ).astype(int)

    print(f"  Features dérivées : +7 colonnes créées")
    print(f"    → rdc_expense_ratio, capital_to_income_ratio,")
    print(f"       cob_rdc_expense_ratio, gain_ratio,")
    print(f"       is_cdi_senior, fragility_score, has_special_case")
    return df


# ============================================================
# ÉTAPE 6 — SUPPRESSION DES COLONNES EXCLUES
# ============================================================
def drop_unused_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Supprime les colonnes non pertinentes pour XGBoost."""
    df = df.copy()
    cols_to_drop = [c for c in COLS_TO_DROP if c in df.columns]
    # Aussi supprimer les colonnes object restantes
    object_cols = df.select_dtypes(include=["object"]).columns.tolist()
    extra_drop  = [c for c in object_cols if c not in ["label_str"]]
    all_drop    = list(set(cols_to_drop + extra_drop))
    df = df.drop(columns=all_drop, errors="ignore")
    print(f"  Colonnes supprimées : {len(all_drop)}")
    return df


# ============================================================
# PIPELINE COMPLET
# ============================================================
def prepare_dataset(verbose: bool = True) -> Tuple[pd.DataFrame, pd.Series, List[str]]:
    """
    Pipeline complet de préparation des données.

    Retourne :
        X            : DataFrame des features (prêt pour XGBoost)
        y            : Series des labels (0=REJECTED, 1=PENDING, 2=ACCEPTED)
        feature_names: Liste des noms de colonnes dans X
    """
    if verbose:
        print("=" * 60)
        print("  PRÉPARATION DES DONNÉES — CRISP-DM")
        print("=" * 60)

    # Pipeline
    df = load_raw_data()
    df = encode_categorical(df)
    df = encode_booleans(df)
    df = handle_missing_values(df)
    df = create_derived_features(df)
    df = drop_unused_columns(df)

    # Séparer features et labels
    y = df["label"].astype(int)
    X = df.drop(columns=["label", "label_str"], errors="ignore")

    # Convertir tout en float
    X = X.astype(float)

    feature_names = X.columns.tolist()

    if verbose:
        print(f"\n  RÉSUMÉ FINAL :")
        print(f"  → {len(df)} dossiers")
        print(f"  → {len(feature_names)} features pour XGBoost")
        print(f"  → Distribution labels : "
              f"{dict(df['label_str'].value_counts())}")
        print(f"\n  Aperçu des features :")
        groups = {
            "Identité/Situation" : [f for f in feature_names if f in
                ["age","household_size","is_france","is_marie","is_divorce",
                 "divorcing","on_maternity_leave","parental_leave","has_special_case"]],
            "Emploi/Revenus"     : [f for f in feature_names if f in
                ["monthly_salary","tenure_months","is_cdi","is_cdd",
                 "is_independant","is_fonctionnaire","is_retraite","is_cdi_senior"]],
            "Logement/Charges"   : [f for f in feature_names if f in
                ["is_owner","is_tenant","monthly_rent","household_expenses",
                 "loa_lld_monthly","alimony_paid","income_tax_monthly"]],
            "Crédits"            : [f for f in feature_names if f in
                ["total_outstanding_capital","current_credits_count",
                 "nb_overdue_credits","has_mortgage_credit","capital_to_income_ratio"]],
            "Bancaire/Anomalies" : [f for f in feature_names if f in
                ["banking_records","nb_incidents_3m","banking_suspension",
                 "rdc_gambling_detected","rdc_undeclared_credit_payments",
                 "rdc_salary_advance_detected","fragility_score"]],
            "Métriques HCSF"     : [f for f in feature_names if f in
                ["taeap","teav","rav_per_person","monthly_net_gain",
                 "age_at_end_of_loan","total_household_salary","rdc_expense_ratio"]],
            "Co-emprunteur"      : [f for f in feature_names if
                f.startswith("cob") or f == "has_coborrower"],
        }
        for group, cols in groups.items():
            if cols:
                print(f"\n    [{group}] ({len(cols)} features)")
                print(f"    {cols}")

    return X, y, feature_names


# ============================================================
# TEST DIRECT
# ============================================================
if __name__ == "__main__":
    X, y, features = prepare_dataset(verbose=True)

    print(f"\n  Vérification valeurs manquantes : "
          f"{X.isnull().sum().sum()} nulls")
    print(f"  Types colonnes : "
          f"{dict(X.dtypes.value_counts())}")
    print(f"\n  Exemple — 5 premières features du 1er dossier :")
    print(f"  {dict(list(zip(features[:5], X.iloc[0,:5].values)))}")
    print("\n✅ Données prêtes pour XGBoost !")