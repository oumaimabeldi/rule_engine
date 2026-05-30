"""
Schemas Pydantic pour l'ingestion de dossiers depuis le CRM
============================================================

Définit la structure attendue d'un dossier client envoyé par le CRM
de Bourse des Crédits via l'API POST /api/v1/client-files/from-crm.

STRICT : les 105 champs sont OBLIGATOIRES.
Le CRM est responsable de la qualité des données qu'il envoie.
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any


# ============================================================
# Sous-modèle : un crédit dans la liste credits_list
# ============================================================
class CreditItem(BaseModel):
    """Un crédit en cours du client (à racheter ou non)."""
    credit_id: str = Field(..., description="Identifiant unique du crédit")
    reference: str = Field(..., description="Référence interne CRM du crédit")
    type: str = Field(..., description="Type : Pret personnel, Credit conso, Credit auto, Pret immobilier, Pret travaux, Credit revolving, etc.")
    creditor: str = Field(..., description="Organisme prêteur (BNP, Cetelem, etc.)")
    action: str = Field(..., description="A racheter / A conserver")
    start_date: str = Field(..., description="Date début du crédit (format YYYY-MM)")
    initial_amount: float = Field(..., ge=0, description="Montant initial emprunté (€)")
    outstanding_capital: float = Field(..., ge=0, description="Capital restant dû (€)")
    duration_months: int = Field(..., ge=1, description="Durée totale du crédit (mois)")
    monthly_payment: float = Field(..., ge=0, description="Mensualité actuelle (€)")
    taeg: float = Field(..., ge=0, description="TAEG (taux annuel effectif global)")
    insurance_cost: float = Field(..., ge=0, description="Coût mensuel de l'assurance (€)")
    is_coborrower_credit: bool = Field(..., description="Crédit au nom du co-emprunteur ?")


# ============================================================
# Sous-modèle : un compte bancaire dans bank_accounts
# ============================================================
class BankAccount(BaseModel):
    """Un compte bancaire du client."""
    bank: str = Field(..., description="Nom de la banque")
    account_id: str = Field(..., description="Identifiant interne du compte")
    is_main: bool = Field(..., description="Est-ce le compte principal ?")
    is_coborrower: bool = Field(..., description="Compte appartenant au co-emprunteur ?")
    monthly_balance_avg: float = Field(..., description="Solde moyen mensuel (€)")


# ============================================================
# SCHÉMA PRINCIPAL : Dossier client venant du CRM
# ============================================================
class ClientFileFromCRMRequest(BaseModel):
    """
    Payload reçu du CRM Bourse des Crédits pour ingestion d'un dossier.

    Tous les champs sont OBLIGATOIRES — le CRM est responsable
    de la qualité et de la complétude des données.

    L'API moteur retourne un ID interne et applique automatiquement
    le label "PENDING" en attendant la décision finale du conseiller.
    """

    # ── Identification CRM ─────────────────────────────────
    client_external_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Identifiant unique du dossier côté CRM (clé d'idempotence)",
    )

    # ── Identité ───────────────────────────────────────────
    age: int = Field(..., ge=18, le=100, description="Âge du client en années")
    country: str = Field(..., description="Pays (ex: France)")
    id_valid: bool = Field(..., description="Pièce d'identité valide ?")
    address_complete: bool = Field(..., description="Adresse complète renseignée ?")
    marital_status: str = Field(..., description="Statut marital : CELIBATAIRE, MARIE, PACS, DIVORCE, VEUF")

    # ── Emploi ─────────────────────────────────────────────
    employment_contract: str = Field(..., description="Type de contrat : CDI, CDD, INDEPENDANT, FONCTIONNAIRE, RETRAITE")
    professional_category: str = Field(..., description="Catégorie : CADRE, EMPLOYE, OUVRIER, etc.")
    tenure_months: int = Field(..., ge=0, description="Ancienneté dans l'emploi (mois)")
    monthly_salary: float = Field(..., ge=0, description="Salaire net mensuel (€)")
    salary_payslip_consistent: bool = Field(..., description="Salaire bulletin == salaire déclaré ?")
    salary_rdc_consistent: bool = Field(..., description="Salaire RDC == salaire déclaré ?")
    nb_months_consistent: bool = Field(..., description="Nb de mois cohérent avec le contrat ?")

    # ── Foyer ──────────────────────────────────────────────
    household_size: int = Field(..., ge=1, description="Taille du foyer (personnes)")
    household_expenses: float = Field(..., ge=0, description="Charges du foyer (€/mois)")
    housing_status: str = Field(..., description="Statut logement : OWNER, RENT, HOSTED")
    housing_status_since_months: int = Field(..., ge=0, description="Depuis combien de mois dans ce logement")
    has_property: bool = Field(..., description="Possède un bien immobilier ?")
    property_value: float = Field(..., ge=0, description="Valeur du bien immobilier (€)")
    property_purchase_year: int = Field(..., ge=0, description="Année d'achat du bien (0 si n'a pas)")
    property_income_net: float = Field(..., description="Revenus locatifs nets (€/mois)")
    property_tax_monthly: float = Field(..., ge=0, description="Taxe foncière mensualisée (€)")
    housing_tax_monthly: float = Field(..., ge=0, description="Taxe d'habitation mensualisée (€)")
    income_tax_monthly: float = Field(..., ge=0, description="Impôt sur le revenu mensuel (€)")
    monthly_rent: float = Field(..., ge=0, description="Loyer mensuel si locataire (€)")

    # ── Charges ────────────────────────────────────────────
    alimony_paid: float = Field(..., ge=0, description="Pension alimentaire versée (€/mois)")
    alimony_received: float = Field(..., ge=0, description="Pension alimentaire reçue (€/mois)")
    other_expenses: float = Field(..., ge=0, description="Autres charges (€/mois)")
    loa_lld_monthly: float = Field(..., ge=0, description="LOA/LLD mensualité (€)")

    # ── Crédits actuels ────────────────────────────────────
    total_outstanding_capital: float = Field(..., ge=0, description="Capital restant dû total (€)")
    sum_current_payments_with_insurance: float = Field(..., ge=0, description="Somme mensualités actuelles TTC (€)")
    current_credits_count: int = Field(..., ge=0, description="Nombre de crédits en cours")
    eligible_credits_count: int = Field(..., ge=0, description="Nombre de crédits éligibles au rachat")
    nb_overdue_credits: int = Field(..., ge=0, description="Nombre de crédits en retard")
    has_mortgage_credit: bool = Field(..., description="A un crédit immobilier dans le rachat ?")
    mortgage_ratio: float = Field(..., ge=0, le=1, description="Part immobilière du rachat (0–1)")
    credits_list: List[CreditItem] = Field(..., description="Liste détaillée des crédits")
    all_credits_have_amortization: bool = Field(..., description="Tableau d'amortissement présent pour tous les crédits ?")
    crd_consistent_with_amortization: bool = Field(..., description="CRD cohérent avec amortissement ?")
    total_crd_matches_transmitted: bool = Field(..., description="Somme CRD == montant transmis banque ?")

    # ── Rachat demandé ─────────────────────────────────────
    cash_request: float = Field(..., ge=0, description="Trésorerie additionnelle demandée (€)")
    down_payment: float = Field(..., ge=0, description="Apport personnel (€)")
    warranty_fees: float = Field(..., ge=0, description="Frais de garantie (€)")
    ira_fees: float = Field(..., ge=0, description="Indemnités de remboursement anticipé (€)")
    annual_rate: float = Field(..., ge=0, description="Taux annuel proposé (ex: 0.045 pour 4.5%)")
    loan_duration_months: int = Field(..., ge=1, description="Durée du rachat (mois)")
    insurance_annual_rate: float = Field(..., ge=0, description="Taux annuel assurance (ex: 0.003)")
    credit_insurance_cost: float = Field(..., ge=0, description="Coût assurance crédit (€)")
    consolidation_date: Optional[str] = Field(None, description="Date du rachat si déjà fait (sinon null)")

    # ── Banque ─────────────────────────────────────────────
    main_bank: str = Field(..., description="Banque principale")
    nb_bank_accounts: int = Field(..., ge=0, description="Nombre de comptes bancaires")
    bank_accounts: List[BankAccount] = Field(..., description="Liste des comptes bancaires")
    banking_records: int = Field(..., ge=0, description="Nombre de fichages bancaires (FCC/FICP)")
    banking_suspension: bool = Field(..., description="Interdiction bancaire active ?")
    excessive_debt_file: bool = Field(..., description="Dossier de surendettement actif ?")
    nb_incidents_3m: int = Field(..., ge=0, description="Nombre d'incidents bancaires sur 3 mois")
    overdue_bailiff: bool = Field(..., description="Saisie huissier en cours ?")
    overdue_bailiff_amount: float = Field(..., ge=0, description="Montant saisie huissier (€)")
    disputed_loans: bool = Field(..., description="Crédits en litige juridique ?")
    overdue_tax_returns: bool = Field(..., description="Déclarations fiscales en retard ?")

    # ── Relevés de compte (RDC) ────────────────────────────
    rdc_count: int = Field(..., ge=0, description="Nombre de RDC fournis")
    rdc_total_income_3m: float = Field(..., ge=0, description="Total des entrées sur 3 mois (€)")
    rdc_total_expenses_3m: float = Field(..., ge=0, description="Total des sorties sur 3 mois (€)")
    rdc_negative_balance_days_max: int = Field(..., ge=0, description="Nombre max de jours en solde négatif")
    rdc_payment_rejections_3m: int = Field(..., ge=0, description="Nombre de rejets de paiement sur 3 mois")
    rdc_monthly_bank_fees_avg: float = Field(..., ge=0, description="Frais bancaires mensuels moyens (€)")
    rdc_monthly_cash_deposits_avg: float = Field(..., ge=0, description="Dépôts cash mensuels moyens (€)")
    rdc_intervention_fees_per_month: float = Field(..., ge=0, description="Commissions d'intervention mensuelles (€)")
    rdc_undeclared_credit_payments: bool = Field(..., description="Paiements crédits non déclarés détectés ?")
    rdc_salary_advance_detected: bool = Field(..., description="Avance sur salaire détectée ?")
    rdc_gambling_detected: bool = Field(..., description="Virements vers jeux d'argent ?")
    rdc_rent_discrepancy_pct: float = Field(..., description="Écart loyer déclaré vs constaté (%)")
    recidivous: bool = Field(..., description="Client récidiviste (déjà racheté) ?")

    # ── Cas particulier ────────────────────────────────────
    divorce_in_progress: bool = Field(..., description="Divorce en cours ?")
    divorcing: bool = Field(..., description="Procédure de divorce engagée ?")
    on_maternity_leave: bool = Field(..., description="En congé maternité ?")
    parental_leave: bool = Field(..., description="En congé parental ?")

    # ── Co-emprunteur ──────────────────────────────────────
    has_coborrower: bool = Field(..., description="Y a-t-il un co-emprunteur ?")
    coborrower_age: Optional[int] = Field(None, description="Âge du co-emprunteur (null si pas)")
    coborrower_employment_contract: Optional[str] = Field(None, description="Contrat du co-emprunteur")
    coborrower_professional_category: Optional[str] = Field(None, description="Catégorie pro du co-emprunteur")
    coborrower_tenure_months: Optional[int] = Field(None, description="Ancienneté du co-emprunteur (mois)")
    coborrower_monthly_salary: float = Field(..., ge=0, description="Salaire du co-emprunteur (0 si pas)")
    coborrower_credits_included: bool = Field(..., description="Crédits du co-emprunteur inclus ?")
    coborrower_nb_overdue_credits: int = Field(..., ge=0, description="Nb crédits en retard du co-emprunteur")
    coborrower_rdc_count: Optional[int] = Field(None, description="Nb RDC du co-emprunteur")
    coborrower_rdc_total_income_3m: Optional[float] = Field(None, description="Total entrées 3m du co-emprunteur")
    coborrower_rdc_total_expenses_3m: Optional[float] = Field(None, description="Total sorties 3m du co-emprunteur")
    coborrower_rdc_negative_balance_days_max: Optional[int] = Field(None, description="Jours négatifs max co-emprunteur")
    coborrower_rdc_payment_rejections_3m: Optional[int] = Field(None, description="Rejets paiement co-emprunteur")
    coborrower_rdc_salary_advance_detected: Optional[bool] = Field(None, description="Avance salaire co-emprunteur")
    coborrower_rdc_undeclared_credit_payments: Optional[bool] = Field(None, description="Crédits non déclarés co-emprunteur")
    total_household_salary: float = Field(..., ge=0, description="Salaire total du foyer (€)")

    # ── Champs calculés (envoyés par le CRM, recalculés par notre moteur) ──
    # Le CRM envoie 0.0 (ils seront recalculés par le pipeline CALCULATION)
    teav: float = Field(..., description="TEAV — sera recalculé")
    taeap: float = Field(..., description="TAEAP — sera recalculé")
    rav: float = Field(..., description="RAV — sera recalculé")
    rav_per_person: float = Field(..., description="RAV/personne — sera recalculé")
    monthly_net_gain: float = Field(..., description="Gain mensuel — sera recalculé")
    annual_net_gain: float = Field(..., description="Gain annuel — sera recalculé")
    age_at_end_of_loan: int = Field(..., description="Âge fin prêt — sera recalculé")
    total_amount_to_buyback: float = Field(..., description="Total racheté — sera recalculé")
    total_loan_cost: float = Field(..., description="Coût total — sera recalculé")
    monthly_insurance_premium: float = Field(..., description="Prime mensuelle assurance — sera recalculé")
    consolidation_payment_excl_insurance: float = Field(..., description="Mensualité HT — sera recalculé")
    consolidation_payment_with_insurance: float = Field(..., description="Mensualité TTC — sera recalculé")

    # ── Segment ────────────────────────────────────────────
    segment: str = Field(..., description="Segment client : stable_owner, fragile_customer, tenant_family, etc.")

    # ── Configuration Pydantic ─────────────────────────────
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "client_external_id": "CRM-2026-00001",
                "age": 36,
                "country": "France",
                "id_valid": True,
                "address_complete": True,
                "marital_status": "MARIE",
                "employment_contract": "CDI",
                "professional_category": "CADRE",
                "tenure_months": 96,
                "monthly_salary": 4500.0,
                "salary_payslip_consistent": True,
                "salary_rdc_consistent": True,
                "nb_months_consistent": True,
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
                "alimony_paid": 0.0,
                "alimony_received": 0.0,
                "other_expenses": 140.0,
                "loa_lld_monthly": 0.0,
                "total_outstanding_capital": 13500.0,
                "sum_current_payments_with_insurance": 360.0,
                "current_credits_count": 2,
                "eligible_credits_count": 2,
                "nb_overdue_credits": 0,
                "has_mortgage_credit": False,
                "mortgage_ratio": 0.0,
                "credits_list": [
                    {
                        "credit_id": "crm-cred-1",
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
                    }
                ],
                "all_credits_have_amortization": True,
                "crd_consistent_with_amortization": True,
                "total_crd_matches_transmitted": True,
                "cash_request": 0.0,
                "down_payment": 0.0,
                "warranty_fees": 270.0,
                "ira_fees": 135.0,
                "annual_rate": 0.045,
                "loan_duration_months": 72,
                "insurance_annual_rate": 0.0030,
                "credit_insurance_cost": 0.0,
                "consolidation_date": None,
                "main_bank": "Crédit Agricole",
                "nb_bank_accounts": 1,
                "bank_accounts": [
                    {
                        "bank": "Crédit Agricole",
                        "account_id": "crm-acc-1",
                        "is_main": True,
                        "is_coborrower": False,
                        "monthly_balance_avg": 3800.0
                    }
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
                "total_household_salary": 4500.0,
                "teav": 0.0,
                "taeap": 0.0,
                "rav": 0.0,
                "rav_per_person": 0.0,
                "monthly_net_gain": 0.0,
                "annual_net_gain": 0.0,
                "age_at_end_of_loan": 0,
                "total_amount_to_buyback": 0.0,
                "total_loan_cost": 0.0,
                "monthly_insurance_premium": 0.0,
                "consolidation_payment_excl_insurance": 0.0,
                "consolidation_payment_with_insurance": 0.0,
                "segment": "stable_owner"
            }
        }
    )


# ============================================================
# RÉPONSE de l'endpoint
# ============================================================
class ClientFileFromCRMResponse(BaseModel):
    """Réponse de l'API après ingestion d'un dossier CRM."""
    id: int = Field(..., description="Identifiant interne du dossier dans le moteur")
    client_external_id: str = Field(..., description="ID externe transmis par le CRM")
    label: str = Field(..., description="Label initial appliqué (PENDING)")
    label_motif: str = Field(..., description="Motif du label initial")
    source: str = Field(..., description="Source du dossier (REAL)")
    message: str = Field(..., description="Message de confirmation")


# ============================================================
# RÉPONSE de conflit (409) — Dossier déjà existant
# ============================================================
class ClientFileConflictResponse(BaseModel):
    """Réponse 409 quand le client_external_id existe déjà."""
    detail: str
    existing_id: int = Field(..., description="ID interne du dossier existant")
    existing_label: str = Field(..., description="Label actuel du dossier existant")
    client_external_id: str