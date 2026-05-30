import { useState } from 'react'
import {
  User, Briefcase, Home, CreditCard, Building2,
  ChevronDown, ChevronUp, FileText, AlertCircle,
} from 'lucide-react'
import type { ClientFileDetail } from '../api/crm.api'


// ────────────────────────────────────────────────────────
// Helpers de formatage
// ────────────────────────────────────────────────────────
const fmtEUR = (val: number | null | undefined): string => {
  if (val === null || val === undefined) return '—'
  return new Intl.NumberFormat('fr-FR', {
    style: 'currency',
    currency: 'EUR',
    maximumFractionDigits: 0,
  }).format(val)
}

const fmtPct = (val: number | null | undefined, decimals = 2): string => {
  if (val === null || val === undefined) return '—'
  return `${val.toFixed(decimals)} %`
}

const fmtBool = (val: boolean | null | undefined): string => {
  if (val === null || val === undefined) return '—'
  return val ? '✓ Oui' : '✗ Non'
}

const fmtNum = (val: number | null | undefined): string => {
  if (val === null || val === undefined) return '—'
  return String(val)
}

const fmtStr = (val: string | null | undefined): string => {
  if (!val) return '—'
  return val
}


// ────────────────────────────────────────────────────────
// Composant : Ligne d'info (label + valeur)
// ────────────────────────────────────────────────────────
function InfoRow({
  label, value, highlight = false,
}: {
  label: string
  value: string
  highlight?: boolean
}) {
  return (
    <div className="flex items-center justify-between py-1.5 text-sm
                    border-b border-slate-100 last:border-0">
      <span className="text-slate-500">{label}</span>
      <span className={`font-medium text-right
                        ${highlight ? 'text-primary-700' : 'text-slate-800'}`}>
        {value}
      </span>
    </div>
  )
}


// ────────────────────────────────────────────────────────
// Composant : Section dépliable
// ────────────────────────────────────────────────────────
function Section({
  icon: Icon,
  title,
  defaultOpen = false,
  children,
}: {
  icon: any
  title: string
  defaultOpen?: boolean
  children: React.ReactNode
}) {
  const [open, setOpen] = useState(defaultOpen)

  return (
    <div className="border border-slate-200 rounded-xl overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between
                   px-4 py-3 bg-slate-50 hover:bg-slate-100
                   transition-colors"
      >
        <div className="flex items-center gap-3">
          <Icon size={18} className="text-primary-600" />
          <span className="text-sm font-semibold text-slate-800">
            {title}
          </span>
        </div>
        {open ? (
          <ChevronUp size={16} className="text-slate-400" />
        ) : (
          <ChevronDown size={16} className="text-slate-400" />
        )}
      </button>
      {open && (
        <div className="p-4 bg-white">
          {children}
        </div>
      )}
    </div>
  )
}


// ────────────────────────────────────────────────────────
// Composant principal
// ────────────────────────────────────────────────────────
export default function ClientFileDetails({
  file,
}: {
  file: ClientFileDetail
}) {
  const [expanded, setExpanded] = useState(false)
  const d = file.data  // raccourci pour data

  return (
    <div className="card bg-gradient-to-br from-slate-50 to-white
                    border-slate-200">

      {/* ── HEADER ──────────────────────────────────────── */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-start gap-3">
          <div className="w-11 h-11 rounded-xl bg-gradient-to-br
                          from-primary-500 to-accent-500
                          flex items-center justify-center flex-shrink-0">
            <FileText size={20} className="text-white" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-800">
              Informations du dossier
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              ID #{file.id}
              {file.client_external_id && (
                <span className="ml-2 font-mono">
                  · {file.client_external_id}
                </span>
              )}
              <span className="ml-2 px-2 py-0.5 rounded text-xs
                               bg-slate-100 text-slate-600">
                {file.source}
              </span>
            </p>
          </div>
        </div>

        <button
          onClick={() => setExpanded(!expanded)}
          className="px-3 py-1.5 rounded-lg bg-primary-50 hover:bg-primary-100
                     text-primary-600 text-xs font-medium transition-colors
                     flex items-center gap-1.5"
        >
          {expanded ? (
            <>
              <ChevronUp size={14} />
              Réduire
            </>
          ) : (
            <>
              <ChevronDown size={14} />
              Voir tous les détails
            </>
          )}
        </button>
      </div>

      {/* ── RÉSUMÉ COMPACT (toujours visible) ───────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 mb-4">
        <div className="p-3 bg-white rounded-lg border border-slate-100">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">
            👤 Identité
          </p>
          <p className="text-sm font-semibold text-slate-800">
            {fmtNum(d.age)} ans · {fmtStr(d.marital_status)}
          </p>
          <p className="text-xs text-slate-500 mt-0.5">
            Foyer : {fmtNum(d.household_size)} pers.
          </p>
        </div>

        <div className="p-3 bg-white rounded-lg border border-slate-100">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">
            💼 Emploi
          </p>
          <p className="text-sm font-semibold text-slate-800">
            {fmtStr(d.employment_contract)} · {fmtStr(d.professional_category)}
          </p>
          <p className="text-xs text-slate-500 mt-0.5">
            Salaire : {fmtEUR(d.monthly_salary)} / mois
          </p>
        </div>

        <div className="p-3 bg-white rounded-lg border border-slate-100">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">
            🏠 Logement
          </p>
          <p className="text-sm font-semibold text-slate-800">
            {fmtStr(d.housing_status)}
            {d.has_property && d.property_value > 0 && (
              <span> · {fmtEUR(d.property_value)}</span>
            )}
          </p>
          <p className="text-xs text-slate-500 mt-0.5">
            {d.monthly_rent > 0
              ? `Loyer : ${fmtEUR(d.monthly_rent)}`
              : 'Pas de loyer'}
          </p>
        </div>

        <div className="p-3 bg-white rounded-lg border border-slate-100">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">
            💳 Crédits
          </p>
          <p className="text-sm font-semibold text-slate-800">
            {fmtNum(d.current_credits_count)} crédit(s)
          </p>
          <p className="text-xs text-slate-500 mt-0.5">
            Total CRD : {fmtEUR(d.total_outstanding_capital)}
          </p>
        </div>

        <div className="p-3 bg-white rounded-lg border border-slate-100">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">
            🏦 Banque
          </p>
          <p className="text-sm font-semibold text-slate-800">
            {fmtStr(d.main_bank)}
          </p>
          <p className="text-xs text-slate-500 mt-0.5">
            {fmtNum(d.nb_bank_accounts)} compte(s)
          </p>
        </div>

        <div className="p-3 bg-white rounded-lg border border-slate-100">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">
            ⚠️ Cas particulier
          </p>
          {(d.divorce_in_progress || d.on_maternity_leave) ? (
            <>
              <p className="text-sm font-semibold text-amber-700">
                {d.divorce_in_progress && 'Divorce en cours'}
                {d.divorce_in_progress && d.on_maternity_leave && ' · '}
                {d.on_maternity_leave && 'Congé maternité'}
              </p>
              <p className="text-xs text-amber-500 mt-0.5">
                Revue manuelle requise
              </p>
            </>
          ) : (
            <>
              <p className="text-sm font-semibold text-emerald-700">
                Aucun
              </p>
              <p className="text-xs text-slate-500 mt-0.5">
                Pas de situation atypique
              </p>
            </>
          )}
        </div>
      </div>

      {/* ── VUE DÉPLIÉE — 5 SECTIONS ────────────────────── */}
      {expanded && (
        <div className="space-y-3 mt-4 animate-fade-in">

          {/* ── Section 1 : Identité & Foyer ── */}
          <Section icon={User} title="👤 Identité & Foyer" defaultOpen>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6">
              <div>
                <InfoRow label="Âge" value={fmtNum(d.age) + ' ans'} />
                <InfoRow label="Pays" value={fmtStr(d.country)} />
                <InfoRow label="Statut marital" value={fmtStr(d.marital_status)} />
                <InfoRow label="Adresse complète" value={fmtBool(d.address_complete)} />
                <InfoRow label="Pièce d'identité valide" value={fmtBool(d.id_valid)} />
              </div>
              <div>
                <InfoRow label="Taille du foyer" value={fmtNum(d.household_size) + ' pers.'} />
                <InfoRow label="Charges foyer" value={fmtEUR(d.household_expenses) + ' / mois'} />
                <InfoRow label="Salaire foyer" value={fmtEUR(d.total_household_salary) + ' / mois'} />
                <InfoRow label="Divorce en cours" value={fmtBool(d.divorce_in_progress)} />
                <InfoRow label="Congé maternité" value={fmtBool(d.on_maternity_leave)} />
                <InfoRow label="Congé parental" value={fmtBool(d.parental_leave)} />
              </div>
            </div>

            {/* Co-emprunteur si présent */}
            {d.has_coborrower && (
              <div className="mt-4 p-3 bg-primary-50 rounded-lg border border-primary-100">
                <p className="text-xs font-semibold text-primary-700 mb-2">
                  👥 Co-emprunteur
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6">
                  <InfoRow label="Âge co-emprunteur" value={fmtNum(d.coborrower_age) + ' ans'} />
                  <InfoRow label="Contrat" value={fmtStr(d.coborrower_employment_contract)} />
                  <InfoRow label="Catégorie pro" value={fmtStr(d.coborrower_professional_category)} />
                  <InfoRow label="Salaire" value={fmtEUR(d.coborrower_monthly_salary)} />
                  <InfoRow label="Ancienneté" value={fmtNum(d.coborrower_tenure_months) + ' mois'} />
                </div>
              </div>
            )}
          </Section>

          {/* ── Section 2 : Emploi & Revenus ── */}
          <Section icon={Briefcase} title="💼 Emploi & Revenus">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6">
              <div>
                <InfoRow label="Type de contrat" value={fmtStr(d.employment_contract)} highlight />
                <InfoRow label="Catégorie pro" value={fmtStr(d.professional_category)} />
                <InfoRow label="Ancienneté" value={fmtNum(d.tenure_months) + ' mois'} />
                <InfoRow label="Salaire mensuel" value={fmtEUR(d.monthly_salary)} highlight />
              </div>
              <div>
                <InfoRow label="Cohérence salaire/bulletin" value={fmtBool(d.salary_payslip_consistent)} />
                <InfoRow label="Cohérence salaire/RDC" value={fmtBool(d.salary_rdc_consistent)} />
                <InfoRow label="Nb mois cohérent" value={fmtBool(d.nb_months_consistent)} />
                <InfoRow label="Récidiviste rachat" value={fmtBool(d.recidivous)} />
              </div>
            </div>
          </Section>

          {/* ── Section 3 : Logement & Charges ── */}
          <Section icon={Home} title="🏠 Logement & Charges">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6">
              <div>
                <InfoRow label="Statut logement" value={fmtStr(d.housing_status)} highlight />
                <InfoRow label="Depuis (mois)" value={fmtNum(d.housing_status_since_months)} />
                <InfoRow label="Loyer mensuel" value={fmtEUR(d.monthly_rent)} />
                <InfoRow label="Propriétaire" value={fmtBool(d.has_property)} />
                <InfoRow label="Valeur du bien" value={fmtEUR(d.property_value)} />
                <InfoRow label="Année d'achat" value={fmtNum(d.property_purchase_year)} />
              </div>
              <div>
                <InfoRow label="Revenus locatifs" value={fmtEUR(d.property_income_net)} />
                <InfoRow label="Taxe foncière" value={fmtEUR(d.property_tax_monthly) + ' / mois'} />
                <InfoRow label="Taxe d'habitation" value={fmtEUR(d.housing_tax_monthly) + ' / mois'} />
                <InfoRow label="Impôt revenu" value={fmtEUR(d.income_tax_monthly) + ' / mois'} />
                <InfoRow label="Pension alimentaire versée" value={fmtEUR(d.alimony_paid)} />
                <InfoRow label="Pension alimentaire reçue" value={fmtEUR(d.alimony_received)} />
                <InfoRow label="Autres charges" value={fmtEUR(d.other_expenses)} />
                <InfoRow label="LOA / LLD" value={fmtEUR(d.loa_lld_monthly)} />
              </div>
            </div>
          </Section>

          {/* ── Section 4 : Crédits actuels ── */}
          <Section icon={CreditCard} title="💳 Crédits actuels & Rachat demandé">
            {/* Synthèse */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 mb-4">
              <div>
                <InfoRow label="Nb crédits en cours" value={fmtNum(d.current_credits_count)} />
                <InfoRow label="Nb crédits éligibles" value={fmtNum(d.eligible_credits_count)} highlight />
                <InfoRow label="Nb crédits en retard" value={fmtNum(d.nb_overdue_credits)} />
                <InfoRow label="Capital restant dû total" value={fmtEUR(d.total_outstanding_capital)} highlight />
              </div>
              <div>
                <InfoRow label="Mensualités actuelles TTC" value={fmtEUR(d.sum_current_payments_with_insurance)} />
                <InfoRow label="Crédit immobilier" value={fmtBool(d.has_mortgage_credit)} />
                <InfoRow label="Trésorerie demandée" value={fmtEUR(d.cash_request)} />
                <InfoRow label="Frais garantie" value={fmtEUR(d.warranty_fees)} />
                <InfoRow label="Frais IRA" value={fmtEUR(d.ira_fees)} />
                <InfoRow label="Taux annuel proposé" value={fmtPct(d.annual_rate * 100)} />
                <InfoRow label="Durée du rachat" value={fmtNum(d.loan_duration_months) + ' mois'} />
              </div>
            </div>

            {/* Liste des crédits */}
            {Array.isArray(d.credits_list) && d.credits_list.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-slate-700 mb-2">
                  📋 Détail des {d.credits_list.length} crédit(s) :
                </p>
                <div className="space-y-2">
                  {d.credits_list.map((credit: any, idx: number) => (
                    <div key={idx} className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                      <div className="flex items-start justify-between mb-2">
                        <div>
                          <p className="text-sm font-semibold text-slate-800">
                            {credit.type} · {credit.creditor}
                          </p>
                          <p className="text-xs text-slate-500">
                            {credit.reference} · Depuis {credit.start_date}
                          </p>
                        </div>
                        <span className={`text-xs px-2 py-1 rounded-full font-medium
                          ${credit.action === 'A racheter'
                            ? 'bg-amber-100 text-amber-700'
                            : 'bg-slate-100 text-slate-600'}`}>
                          {credit.action}
                        </span>
                      </div>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
                        <div>
                          <span className="text-slate-400">Capital initial : </span>
                          <span className="font-medium text-slate-700">
                            {fmtEUR(credit.initial_amount)}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-400">CRD : </span>
                          <span className="font-medium text-slate-700">
                            {fmtEUR(credit.outstanding_capital)}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-400">Mensualité : </span>
                          <span className="font-medium text-slate-700">
                            {fmtEUR(credit.monthly_payment)}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-400">TAEG : </span>
                          <span className="font-medium text-slate-700">
                            {fmtPct(credit.taeg * 100)}
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Section>

          {/* ── Section 5 : Comportement bancaire ── */}
          <Section icon={Building2} title="🏦 Comportement bancaire & RDC">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6">
              <div>
                <p className="text-xs font-semibold text-slate-700 mb-2 mt-0">
                  Banque principale
                </p>
                <InfoRow label="Banque" value={fmtStr(d.main_bank)} />
                <InfoRow label="Nb comptes" value={fmtNum(d.nb_bank_accounts)} />
                <InfoRow label="Fichages bancaires" value={fmtNum(d.banking_records)} />
                <InfoRow label="Suspension bancaire" value={fmtBool(d.banking_suspension)} />
                <InfoRow label="Surendettement" value={fmtBool(d.excessive_debt_file)} />
                <InfoRow label="Saisie huissier" value={fmtBool(d.overdue_bailiff)} />
                <InfoRow label="Crédit litigieux" value={fmtBool(d.disputed_loans)} />
              </div>
              <div>
                <p className="text-xs font-semibold text-slate-700 mb-2 mt-0">
                  Relevés de compte (3 derniers mois)
                </p>
                <InfoRow label="Nb RDC fournis" value={fmtNum(d.rdc_count)} />
                <InfoRow label="Entrées 3m" value={fmtEUR(d.rdc_total_income_3m)} />
                <InfoRow label="Sorties 3m" value={fmtEUR(d.rdc_total_expenses_3m)} />
                <InfoRow label="Incidents 3m" value={fmtNum(d.nb_incidents_3m)} />
                <InfoRow label="Rejets paiement 3m" value={fmtNum(d.rdc_payment_rejections_3m)} />
                <InfoRow label="Jours négatifs max" value={fmtNum(d.rdc_negative_balance_days_max)} />
                <InfoRow label="Frais bancaires/mois" value={fmtEUR(d.rdc_monthly_bank_fees_avg)} />
                <InfoRow label="Jeux d'argent" value={fmtBool(d.rdc_gambling_detected)} />
              </div>
            </div>
          </Section>

          {/* ── Petite note ── */}
          <div className="text-xs text-slate-400 italic text-center pt-2">
            <AlertCircle size={12} className="inline mr-1" />
            Données reçues du CRM Bourse des Crédits. Les champs calculés
            (TAEAP, RAV...) seront générés par le pipeline.
          </div>

        </div>
      )}

    </div>
  )
}