import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import {
  Radio, Send, CheckCircle, AlertTriangle, XCircle,
  Loader2, ArrowRight, Building2, User, Briefcase,
  AlertCircle, Sparkles,
} from 'lucide-react'
import { crmApi, type ClientFileFromCRMResponse } from '../api/crm.api'
import { CRM_TEMPLATES, generateCRMId, type CRMTemplate } from '../data/crmTemplates'


// ────────────────────────────────────────────────────────
// Helpers
// ────────────────────────────────────────────────────────
const colorClasses = {
  emerald: {
    badge: 'bg-emerald-100 text-emerald-700 border-emerald-200',
    icon: 'text-emerald-600',
    button: 'from-emerald-500 to-green-600',
    border: 'border-emerald-200 hover:border-emerald-400',
    bg: 'bg-emerald-50',
  },
  red: {
    badge: 'bg-red-100 text-red-700 border-red-200',
    icon: 'text-red-600',
    button: 'from-red-500 to-rose-600',
    border: 'border-red-200 hover:border-red-400',
    bg: 'bg-red-50',
  },
  amber: {
    badge: 'bg-amber-100 text-amber-700 border-amber-200',
    icon: 'text-amber-600',
    button: 'from-amber-500 to-orange-600',
    border: 'border-amber-200 hover:border-amber-400',
    bg: 'bg-amber-50',
  },
}

const decisionIcons = {
  ACCEPTED: CheckCircle,
  REJECTED: XCircle,
  PENDING:  AlertTriangle,
}


// ────────────────────────────────────────────────────────
// Composant : Carte d'un template
// ────────────────────────────────────────────────────────
function TemplateCard({
  template,
  onSubmit,
  isSubmitting,
  isCurrent,
}: {
  template: CRMTemplate
  onSubmit: (t: CRMTemplate) => void
  isSubmitting: boolean
  isCurrent: boolean
}) {
  const colors = colorClasses[template.expectedColor]
  const DecisionIcon = decisionIcons[template.expectedDecision]

  return (
    <div className={`card transition-all ${colors.border}
                     ${isCurrent ? 'ring-2 ring-primary-400' : ''}`}>

      {/* Header avec icône + nom + âge */}
      <div className="flex items-start gap-3 mb-3">
        <div className={`w-12 h-12 rounded-xl ${colors.bg}
                         flex items-center justify-center`}>
          <User size={22} className={colors.icon} />
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-bold text-slate-800 text-lg leading-tight">
            {template.name}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            {template.age} ans
          </p>
        </div>
      </div>

      {/* Description */}
      <p className="text-sm text-slate-600 mb-3 leading-relaxed">
        {template.description}
      </p>

      {/* Highlights */}
      <ul className="space-y-1.5 mb-4">
        {template.highlights.map((h, idx) => (
          <li key={idx} className="text-xs text-slate-600 flex items-start gap-2">
            <span className={colors.icon}>•</span>
            <span>{h}</span>
          </li>
        ))}
      </ul>

      {/* Badge décision attendue */}
      <div className={`flex items-center gap-2 px-3 py-2 rounded-lg
                       border ${colors.badge} mb-4`}>
        <DecisionIcon size={16} />
        <span className="text-xs font-semibold uppercase tracking-wider">
          Attendu : {template.expectedDecision}
        </span>
      </div>

      {/* Bouton envoi */}
      <button
        onClick={() => onSubmit(template)}
        disabled={isSubmitting}
        className={`w-full py-2.5 px-4 rounded-xl text-white font-semibold
                    text-sm bg-gradient-to-r ${colors.button}
                    hover:opacity-90 transition-all
                    flex items-center justify-center gap-2
                    disabled:opacity-50 disabled:cursor-not-allowed`}
      >
        {isSubmitting ? (
          <>
            <Loader2 size={16} className="animate-spin" />
            Envoi vers le moteur...
          </>
        ) : (
          <>
            <Send size={16} />
            Simuler la réception
          </>
        )}
      </button>
    </div>
  )
}


// ────────────────────────────────────────────────────────
// Composant : Carte résultat (après ingestion)
// ────────────────────────────────────────────────────────
function ReceptionResult({
  response,
  templateName,
  onScoreNow,
}: {
  response: ClientFileFromCRMResponse
  templateName: string
  onScoreNow: () => void
}) {
  return (
    <div className="card bg-gradient-to-br from-violet-50 to-purple-50
                    border-2 border-violet-200 animate-slide-up">

      <div className="flex items-start gap-3 mb-4">
        <div className="w-12 h-12 rounded-xl bg-violet-100
                        flex items-center justify-center flex-shrink-0">
          <CheckCircle size={24} className="text-violet-600" />
        </div>
        <div className="flex-1">
          <h3 className="font-bold text-slate-800 text-lg">
            ✅ Dossier reçu avec succès
          </h3>
          <p className="text-sm text-slate-600 mt-1">
            Le CRM a transmis le dossier de <strong>{templateName}</strong>.
            Le moteur l'a enregistré et attend la décision du conseiller.
          </p>
        </div>
      </div>

      {/* Détails */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-5">
        <div className="bg-white/70 rounded-lg p-3 border border-violet-100">
          <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">
            ID Interne
          </p>
          <p className="text-2xl font-bold text-violet-700">
            #{response.id}
          </p>
        </div>
        <div className="bg-white/70 rounded-lg p-3 border border-violet-100">
          <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">
            ID Externe (CRM)
          </p>
          <p className="text-sm font-mono font-bold text-slate-700 mt-1">
            {response.client_external_id}
          </p>
        </div>
      </div>

      {/* Label */}
      <div className="bg-white/70 rounded-lg p-3 border border-amber-200 mb-5">
        <div className="flex items-center gap-2 mb-1">
          <AlertTriangle size={14} className="text-amber-600" />
          <p className="text-xs font-semibold text-amber-800 uppercase tracking-wider">
            Label initial : {response.label}
          </p>
        </div>
        <p className="text-sm text-slate-700">
          {response.label_motif}
        </p>
      </div>

      {/* Action : scorer maintenant */}
      <button
        onClick={onScoreNow}
        className="w-full py-3 px-4 rounded-xl text-white font-semibold
                   bg-gradient-to-r from-violet-600 to-purple-600
                   hover:from-violet-700 hover:to-purple-700
                   transition-all flex items-center justify-center gap-2
                   shadow-md"
      >
        <Sparkles size={18} />
        🎯 Scorer ce dossier maintenant
        <ArrowRight size={18} />
      </button>
    </div>
  )
}


// ────────────────────────────────────────────────────────
// Page principale
// ────────────────────────────────────────────────────────
export default function CRMSimulationPage() {
  const navigate = useNavigate()
  const [lastResponse, setLastResponse] = useState<ClientFileFromCRMResponse | null>(null)
  const [lastTemplateName, setLastTemplateName] = useState<string>('')
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  // Mutation pour envoyer le payload au backend
  const mutation = useMutation({
    mutationFn: (payload: Record<string, any>) => crmApi.submitFromCRM(payload),
    onSuccess: (data, variables) => {
      setLastResponse(data)
      setErrorMsg(null)
      // Scroll vers le résultat
      setTimeout(() => {
        document.getElementById('reception-result')?.scrollIntoView({
          behavior: 'smooth',
          block: 'center',
        })
      }, 100)
    },
    onError: (err: any) => {
      const detail = err?.response?.data?.detail
      if (typeof detail === 'string') {
        setErrorMsg(detail)
      } else if (detail?.detail) {
        setErrorMsg(detail.detail)
      } else {
        setErrorMsg(err.message || 'Erreur inconnue lors de l\'envoi')
      }
      setLastResponse(null)
    },
  })

  const handleSubmit = (template: CRMTemplate) => {
    const payload = {
      client_external_id: generateCRMId('CRM'),
      ...template.data,
    }
    setLastTemplateName(template.name)
    mutation.mutate(payload)
  }

  const handleScoreNow = () => {
    if (lastResponse) {
      navigate(`/scoring?id=${lastResponse.id}`)
    }
  }

  return (
    <div className="space-y-6 max-w-6xl">

      {/* ── Header ───────────────────────────────────────── */}
      <div className="card bg-gradient-to-r from-violet-50 to-purple-50
                      border-violet-200">
        <div className="flex items-start gap-4">
          <div className="w-14 h-14 rounded-2xl bg-gradient-to-br
                          from-violet-500 to-purple-600
                          flex items-center justify-center flex-shrink-0">
            <Radio size={28} className="text-white" />
          </div>
          <div className="flex-1">
            <h1 className="text-2xl font-bold text-slate-800 mb-1">
              Simulation API CRM
            </h1>
            <p className="text-sm text-slate-600 leading-relaxed">
              Simule la réception d'un dossier client envoyé par le CRM
              <strong> Bourse des Crédits</strong> via l'API
              <code className="px-1.5 py-0.5 mx-1 rounded bg-violet-100
                                text-violet-700 text-xs font-mono">
                POST /api/v1/client-files/from-crm
              </code>.
              Le dossier est enregistré avec le label <strong>PENDING</strong>
              en attendant la décision finale du conseiller.
            </p>
          </div>
        </div>
      </div>

      {/* ── Info workflow ────────────────────────────────── */}
      <div className="card bg-slate-50 border-slate-200">
        <div className="flex items-center gap-3 mb-3">
          <Building2 size={18} className="text-slate-500" />
          <h3 className="text-sm font-semibold text-slate-700">
            Workflow B2B simulé
          </h3>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-600 flex-wrap">
          <span className="px-2.5 py-1 bg-white rounded-lg border border-slate-200">
            1. CRM Bourse des Crédits
          </span>
          <ArrowRight size={14} className="text-slate-400" />
          <span className="px-2.5 py-1 bg-white rounded-lg border border-slate-200">
            2. POST /client-files/from-crm
          </span>
          <ArrowRight size={14} className="text-slate-400" />
          <span className="px-2.5 py-1 bg-white rounded-lg border border-slate-200">
            3. Stockage BDD (label=PENDING)
          </span>
          <ArrowRight size={14} className="text-slate-400" />
          <span className="px-2.5 py-1 bg-violet-100 rounded-lg border
                            border-violet-300 text-violet-700 font-semibold">
            4. Conseiller score le dossier
          </span>
        </div>
      </div>

      {/* ── 3 templates ──────────────────────────────────── */}
      <div>
        <div className="flex items-center gap-2 mb-4">
          <Briefcase size={18} className="text-slate-500" />
          <h2 className="text-lg font-semibold text-slate-800">
            Choisir un dossier à simuler
          </h2>
        </div>
        <p className="text-sm text-slate-500 mb-4">
          Chaque clic génère un nouvel <code className="text-xs px-1
          bg-slate-100 rounded">client_external_id</code> unique
          pour permettre des démos répétables.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {CRM_TEMPLATES.map((template) => (
            <TemplateCard
              key={template.key}
              template={template}
              onSubmit={handleSubmit}
              isSubmitting={
                mutation.isPending && lastTemplateName === template.name
              }
              isCurrent={lastTemplateName === template.name && !!lastResponse}
            />
          ))}
        </div>
      </div>

      {/* ── Erreur ───────────────────────────────────────── */}
      {errorMsg && (
        <div className="card bg-red-50 border-red-200">
          <div className="flex items-start gap-3">
            <AlertCircle size={20} className="text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-red-700 mb-1">
                Erreur lors de l'envoi
              </p>
              <p className="text-sm text-red-600">{errorMsg}</p>
            </div>
          </div>
        </div>
      )}

      {/* ── Résultat de l'ingestion ──────────────────────── */}
      {lastResponse && (
        <div id="reception-result">
          <ReceptionResult
            response={lastResponse}
            templateName={lastTemplateName}
            onScoreNow={handleScoreNow}
          />
        </div>
      )}

    </div>
  )
}