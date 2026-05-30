/**
 * Templates de dossiers clients pour simuler des réceptions CRM.
 * Chaque template représente un profil métier réaliste.
 *
 * Le client_external_id est généré dynamiquement à chaque envoi
 * pour éviter les conflits 409 et permettre des démos répétables.
 */

export interface CRMTemplate {
  key: string
  name: string
  age: number
  description: string
  expectedDecision: 'ACCEPTED' | 'REJECTED' | 'PENDING'
  expectedColor: 'emerald' | 'red' | 'amber'
  highlights: string[]
  data: Record<string, any>
}

// ─── Générateur d'ID unique CRM-YYYYMMDD-XXXXXX ────────────
export function generateCRMId(prefix: string = 'CRM'): string {
  const now = new Date()
  const yyyy = now.getFullYear()
  const mm = String(now.getMonth() + 1).padStart(2, '0')
  const dd = String(now.getDate()).padStart(2, '0')
  const rand = Math.random().toString(36).substring(2, 8).toUpperCase()
  return `${prefix}-${yyyy}${mm}${dd}-${rand}`
}

// ============================================================
// TEMPLATE 1 — Léa Martin (Cadre stable → ACCEPTED)
// ============================================================
const LEA_DATA = {
  age: 36, country: 'France', id_valid: true, address_complete: true, marital_status: 'MARIE',
  employment_contract: 'CDI', professional_category: 'CADRE', tenure_months: 96, monthly_salary: 4500.0,
  salary_payslip_consistent: true, salary_rdc_consistent: true, nb_months_consistent: true,
  household_size: 2, household_expenses: 580.0, housing_status: 'OWNER', housing_status_since_months: 72,
  has_property: true, property_value: 340000.0, property_purchase_year: 2018, property_income_net: 0.0,
  property_tax_monthly: 130.0, housing_tax_monthly: 90.0, income_tax_monthly: 310.0, monthly_rent: 0.0,
  alimony_paid: 0.0, alimony_received: 0.0, other_expenses: 140.0, loa_lld_monthly: 0.0,
  total_outstanding_capital: 13500.0, sum_current_payments_with_insurance: 360.0,
  current_credits_count: 2, eligible_credits_count: 2, nb_overdue_credits: 0,
  has_mortgage_credit: false, mortgage_ratio: 0.0,
  credits_list: [
    {
      credit_id: 'lea-cred-1', reference: 'FR-2022-12001', type: 'Pret personnel',
      creditor: 'Crédit Agricole', action: 'A racheter', start_date: '2022-04',
      initial_amount: 11000.0, outstanding_capital: 8000.0, duration_months: 60,
      monthly_payment: 210.0, taeg: 0.043, insurance_cost: 5.0, is_coborrower_credit: false,
    },
    {
      credit_id: 'lea-cred-2', reference: 'FR-2023-23550', type: 'Credit conso',
      creditor: 'Sofinco', action: 'A racheter', start_date: '2023-07',
      initial_amount: 7500.0, outstanding_capital: 5500.0, duration_months: 48,
      monthly_payment: 150.0, taeg: 0.050, insurance_cost: 0.0, is_coborrower_credit: false,
    },
  ],
  all_credits_have_amortization: true, crd_consistent_with_amortization: true, total_crd_matches_transmitted: true,
  cash_request: 0.0, down_payment: 0.0, warranty_fees: 270.0, ira_fees: 135.0,
  annual_rate: 0.045, loan_duration_months: 72, insurance_annual_rate: 0.0030,
  credit_insurance_cost: 0.0, consolidation_date: null,
  main_bank: 'Crédit Agricole', nb_bank_accounts: 1,
  bank_accounts: [{ bank: 'Crédit Agricole', account_id: 'lea-acc-1', is_main: true, is_coborrower: false, monthly_balance_avg: 3800.0 }],
  banking_records: 0, banking_suspension: false, excessive_debt_file: false,
  nb_incidents_3m: 0, overdue_bailiff: false, overdue_bailiff_amount: 0.0,
  disputed_loans: false, overdue_tax_returns: false,
  rdc_count: 3, rdc_total_income_3m: 13500.0, rdc_total_expenses_3m: 8800.0,
  rdc_negative_balance_days_max: 0, rdc_payment_rejections_3m: 0,
  rdc_monthly_bank_fees_avg: 7.0, rdc_monthly_cash_deposits_avg: 45.0,
  rdc_intervention_fees_per_month: 0.0, rdc_undeclared_credit_payments: false,
  rdc_salary_advance_detected: false, rdc_gambling_detected: false,
  rdc_rent_discrepancy_pct: 0.0, recidivous: false,
  divorce_in_progress: false, divorcing: false, on_maternity_leave: false, parental_leave: false,
  has_coborrower: false, coborrower_age: null, coborrower_employment_contract: null,
  coborrower_professional_category: null, coborrower_tenure_months: null, coborrower_monthly_salary: 0.0,
  coborrower_credits_included: false, coborrower_nb_overdue_credits: 0,
  coborrower_rdc_count: null, coborrower_rdc_total_income_3m: null, coborrower_rdc_total_expenses_3m: null,
  coborrower_rdc_negative_balance_days_max: null, coborrower_rdc_payment_rejections_3m: null,
  coborrower_rdc_salary_advance_detected: null, coborrower_rdc_undeclared_credit_payments: null,
  total_household_salary: 4500.0,
  teav: 0.0, taeap: 0.0, rav: 0.0, rav_per_person: 0.0,
  monthly_net_gain: 0.0, annual_net_gain: 0.0, age_at_end_of_loan: 0,
  total_amount_to_buyback: 0.0, total_loan_cost: 0.0, monthly_insurance_premium: 0.0,
  consolidation_payment_excl_insurance: 0.0, consolidation_payment_with_insurance: 0.0,
  segment: 'stable_owner',
}

// ============================================================
// TEMPLATE 2 — Mehdi Brahim (Charges lourdes → REJECTED)
// ============================================================
const MEHDI_DATA = {
  age: 48, country: 'France', id_valid: true, address_complete: true, marital_status: 'MARIE',
  employment_contract: 'CDI', professional_category: 'EMPLOYE', tenure_months: 42, monthly_salary: 2050.0,
  salary_payslip_consistent: true, salary_rdc_consistent: true, nb_months_consistent: true,
  household_size: 5, household_expenses: 1080.0, housing_status: 'RENT', housing_status_since_months: 96,
  has_property: false, property_value: 0.0, property_purchase_year: 0, property_income_net: 0.0,
  property_tax_monthly: 0.0, housing_tax_monthly: 0.0, income_tax_monthly: 75.0, monthly_rent: 870.0,
  alimony_paid: 0.0, alimony_received: 0.0, other_expenses: 290.0, loa_lld_monthly: 0.0,
  total_outstanding_capital: 62000.0, sum_current_payments_with_insurance: 1180.0,
  current_credits_count: 4, eligible_credits_count: 4, nb_overdue_credits: 0,
  has_mortgage_credit: false, mortgage_ratio: 0.0,
  credits_list: [
    {
      credit_id: 'mehdi-cred-1', reference: 'FR-2020-34001', type: 'Credit conso',
      creditor: 'Cofidis', action: 'A racheter', start_date: '2020-02',
      initial_amount: 22000.0, outstanding_capital: 19000.0, duration_months: 84,
      monthly_payment: 350.0, taeg: 0.068, insurance_cost: 9.0, is_coborrower_credit: false,
    },
    {
      credit_id: 'mehdi-cred-2', reference: 'FR-2021-45009', type: 'Credit auto',
      creditor: 'BNP Personal Finance', action: 'A racheter', start_date: '2021-06',
      initial_amount: 19000.0, outstanding_capital: 16500.0, duration_months: 60,
      monthly_payment: 370.0, taeg: 0.060, insurance_cost: 6.0, is_coborrower_credit: false,
    },
    {
      credit_id: 'mehdi-cred-3', reference: 'FR-2022-56440', type: 'Credit revolving',
      creditor: 'Cetelem', action: 'A racheter', start_date: '2022-10',
      initial_amount: 13000.0, outstanding_capital: 12500.0, duration_months: 60,
      monthly_payment: 250.0, taeg: 0.102, insurance_cost: 0.0, is_coborrower_credit: false,
    },
    {
      credit_id: 'mehdi-cred-4', reference: 'FR-2023-67775', type: 'Pret travaux',
      creditor: 'Banque Postale', action: 'A racheter', start_date: '2023-03',
      initial_amount: 16000.0, outstanding_capital: 14000.0, duration_months: 60,
      monthly_payment: 310.0, taeg: 0.055, insurance_cost: 7.0, is_coborrower_credit: false,
    },
  ],
  all_credits_have_amortization: true, crd_consistent_with_amortization: true, total_crd_matches_transmitted: true,
  cash_request: 3500.0, down_payment: 0.0, warranty_fees: 1240.0, ira_fees: 620.0,
  annual_rate: 0.060, loan_duration_months: 84, insurance_annual_rate: 0.0035,
  credit_insurance_cost: 0.0, consolidation_date: null,
  main_bank: 'Banque Populaire', nb_bank_accounts: 1,
  bank_accounts: [{ bank: 'Banque Populaire', account_id: 'mehdi-acc-1', is_main: true, is_coborrower: false, monthly_balance_avg: 280.0 }],
  banking_records: 0, banking_suspension: false, excessive_debt_file: false,
  nb_incidents_3m: 1, overdue_bailiff: false, overdue_bailiff_amount: 0.0,
  disputed_loans: false, overdue_tax_returns: false,
  rdc_count: 3, rdc_total_income_3m: 6150.0, rdc_total_expenses_3m: 6020.0,
  rdc_negative_balance_days_max: 4, rdc_payment_rejections_3m: 1,
  rdc_monthly_bank_fees_avg: 24.0, rdc_monthly_cash_deposits_avg: 90.0,
  rdc_intervention_fees_per_month: 17.0, rdc_undeclared_credit_payments: false,
  rdc_salary_advance_detected: false, rdc_gambling_detected: false,
  rdc_rent_discrepancy_pct: 0.0, recidivous: false,
  divorce_in_progress: false, divorcing: false, on_maternity_leave: false, parental_leave: false,
  has_coborrower: false, coborrower_age: null, coborrower_employment_contract: null,
  coborrower_professional_category: null, coborrower_tenure_months: null, coborrower_monthly_salary: 0.0,
  coborrower_credits_included: false, coborrower_nb_overdue_credits: 0,
  coborrower_rdc_count: null, coborrower_rdc_total_income_3m: null, coborrower_rdc_total_expenses_3m: null,
  coborrower_rdc_negative_balance_days_max: null, coborrower_rdc_payment_rejections_3m: null,
  coborrower_rdc_salary_advance_detected: null, coborrower_rdc_undeclared_credit_payments: null,
  total_household_salary: 2050.0,
  teav: 0.0, taeap: 0.0, rav: 0.0, rav_per_person: 0.0,
  monthly_net_gain: 0.0, annual_net_gain: 0.0, age_at_end_of_loan: 0,
  total_amount_to_buyback: 0.0, total_loan_cost: 0.0, monthly_insurance_premium: 0.0,
  consolidation_payment_excl_insurance: 0.0, consolidation_payment_with_insurance: 0.0,
  segment: 'fragile_customer',
}

// ============================================================
// TEMPLATE 3 — Camille Rousseau (Maternité → PENDING)
// ============================================================
const CAMILLE_DATA = {
  age: 31, country: 'France', id_valid: true, address_complete: true, marital_status: 'MARIE',
  employment_contract: 'CDI', professional_category: 'CADRE', tenure_months: 54, monthly_salary: 3600.0,
  salary_payslip_consistent: true, salary_rdc_consistent: true, nb_months_consistent: true,
  household_size: 3, household_expenses: 680.0, housing_status: 'OWNER', housing_status_since_months: 36,
  has_property: true, property_value: 295000.0, property_purchase_year: 2022, property_income_net: 0.0,
  property_tax_monthly: 100.0, housing_tax_monthly: 75.0, income_tax_monthly: 215.0, monthly_rent: 0.0,
  alimony_paid: 0.0, alimony_received: 0.0, other_expenses: 195.0, loa_lld_monthly: 0.0,
  total_outstanding_capital: 20500.0, sum_current_payments_with_insurance: 490.0,
  current_credits_count: 2, eligible_credits_count: 2, nb_overdue_credits: 0,
  has_mortgage_credit: false, mortgage_ratio: 0.0,
  credits_list: [
    {
      credit_id: 'camille-cred-1', reference: 'FR-2022-78100', type: 'Pret personnel',
      creditor: 'LCL', action: 'A racheter', start_date: '2022-05',
      initial_amount: 15000.0, outstanding_capital: 12000.0, duration_months: 60,
      monthly_payment: 280.0, taeg: 0.050, insurance_cost: 7.0, is_coborrower_credit: false,
    },
    {
      credit_id: 'camille-cred-2', reference: 'FR-2023-89220', type: 'Credit conso',
      creditor: 'Cofidis', action: 'A racheter', start_date: '2023-10',
      initial_amount: 11000.0, outstanding_capital: 8500.0, duration_months: 48,
      monthly_payment: 210.0, taeg: 0.056, insurance_cost: 0.0, is_coborrower_credit: false,
    },
  ],
  all_credits_have_amortization: true, crd_consistent_with_amortization: true, total_crd_matches_transmitted: true,
  cash_request: 0.0, down_payment: 0.0, warranty_fees: 410.0, ira_fees: 205.0,
  annual_rate: 0.050, loan_duration_months: 60, insurance_annual_rate: 0.0030,
  credit_insurance_cost: 0.0, consolidation_date: null,
  main_bank: 'LCL', nb_bank_accounts: 1,
  bank_accounts: [{ bank: 'LCL', account_id: 'camille-acc-1', is_main: true, is_coborrower: false, monthly_balance_avg: 2400.0 }],
  banking_records: 0, banking_suspension: false, excessive_debt_file: false,
  nb_incidents_3m: 0, overdue_bailiff: false, overdue_bailiff_amount: 0.0,
  disputed_loans: false, overdue_tax_returns: false,
  rdc_count: 3, rdc_total_income_3m: 10800.0, rdc_total_expenses_3m: 8100.0,
  rdc_negative_balance_days_max: 0, rdc_payment_rejections_3m: 0,
  rdc_monthly_bank_fees_avg: 5.0, rdc_monthly_cash_deposits_avg: 25.0,
  rdc_intervention_fees_per_month: 0.0, rdc_undeclared_credit_payments: false,
  rdc_salary_advance_detected: false, rdc_gambling_detected: false,
  rdc_rent_discrepancy_pct: 0.0, recidivous: false,
  divorce_in_progress: false, divorcing: false,
  on_maternity_leave: true,  // ← DÉCLENCHE ELIG-09
  parental_leave: false,
  has_coborrower: false, coborrower_age: null, coborrower_employment_contract: null,
  coborrower_professional_category: null, coborrower_tenure_months: null, coborrower_monthly_salary: 0.0,
  coborrower_credits_included: false, coborrower_nb_overdue_credits: 0,
  coborrower_rdc_count: null, coborrower_rdc_total_income_3m: null, coborrower_rdc_total_expenses_3m: null,
  coborrower_rdc_negative_balance_days_max: null, coborrower_rdc_payment_rejections_3m: null,
  coborrower_rdc_salary_advance_detected: null, coborrower_rdc_undeclared_credit_payments: null,
  total_household_salary: 3600.0,
  teav: 0.0, taeap: 0.0, rav: 0.0, rav_per_person: 0.0,
  monthly_net_gain: 0.0, annual_net_gain: 0.0, age_at_end_of_loan: 0,
  total_amount_to_buyback: 0.0, total_loan_cost: 0.0, monthly_insurance_premium: 0.0,
  consolidation_payment_excl_insurance: 0.0, consolidation_payment_with_insurance: 0.0,
  segment: 'tenant_family',
}

// ============================================================
// EXPORT des 3 templates
// ============================================================
export const CRM_TEMPLATES: CRMTemplate[] = [
  {
    key: 'lea',
    name: 'Léa Martin',
    age: 36,
    description: 'Cadre Crédit Agricole, CDI 8 ans, propriétaire — Profil stable',
    expectedDecision: 'ACCEPTED',
    expectedColor: 'emerald',
    highlights: [
      'Salaire 4500€/mois — CDI 8 ans',
      'Propriétaire, 2 crédits seulement',
      'Aucun incident bancaire',
    ],
    data: LEA_DATA,
  },
  {
    key: 'mehdi',
    name: 'Mehdi Brahim',
    age: 48,
    description: 'Employé, famille de 5, locataire avec gros loyer — Charges lourdes',
    expectedDecision: 'REJECTED',
    expectedColor: 'red',
    highlights: [
      'Salaire 2050€ — 4 crédits en cours',
      'Loyer 870€ + 5 personnes au foyer',
      'TAEAP élevé, RAV insuffisant',
    ],
    data: MEHDI_DATA,
  },
  {
    key: 'camille',
    name: 'Camille Rousseau',
    age: 31,
    description: 'Ingénieure CDI, propriétaire — Actuellement en congé maternité',
    expectedDecision: 'PENDING',
    expectedColor: 'amber',
    highlights: [
      'Salaire 3600€ — Bon profil',
      'CDI Cadre 4.5 ans',
      '⚠️ En congé maternité → cas particulier',
    ],
    data: CAMILLE_DATA,
  },
]