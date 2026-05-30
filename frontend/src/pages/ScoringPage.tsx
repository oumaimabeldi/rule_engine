import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import {
  Brain, Search, TrendingUp, TrendingDown,
  CheckCircle, AlertTriangle, XCircle,
  MessageSquare, ShieldCheck, ShieldAlert,
  ArrowRight, Loader2,
  FileCheck, Calculator, Info,
} from 'lucide-react'
import { scoringApi } from '../api/scoring.api'
import { crmApi } from '../api/crm.api'
import ClientFileDetails from '../components/ClientFileDetails'
import type { EvaluateFullResponse } from '../types'


// ────────────────────────────────────────────────────────
// Helpers de style
// ────────────────────────────────────────────────────────
function getDecisionStyle(decision: string | null) {
  switch (decision) {
    case 'ACCEPTED':
      return {
        bg: 'bg-emerald-50', border: 'border-emerald-300',
        text: 'text-emerald-700', icon: CheckCircle,
        label: 'ACCEPTED — Recommandation positive',
        gradient: 'from-emerald-400 to-emerald-500',
      }
    case 'PENDING':
      return {
        bg: 'bg-amber-50', border: 'border-amber-300',
        text: 'text-amber-700', icon: AlertTriangle,
        label: 'PENDING — Revue manuelle requise',
        gradient: 'from-amber-400 to-amber-500',
      }
    case 'REJECTED':
      return {
        bg: 'bg-red-50', border: 'border-red-300',
        text: 'text-red-700', icon: XCircle,
        label: 'REJECTED — Dossier non recommandé',
        gradient: 'from-red-400 to-red-500',
      }
    default:
      return {
        bg: 'bg-slate-50', border: 'border-slate-200',
        text: 'text-slate-600', icon: AlertTriangle,
        label: 'En cours...',
        gradient: 'from-slate-400 to-slate-500',
      }
  }
}


// ────────────────────────────────────────────────────────
// Composant : Résultat complet
// ────────────────────────────────────────────────────────
function EvaluationResult({
  result, onConfirm, onDisagree, isConfirming,
}: {
  result: EvaluateFullResponse
  onConfirm: () => void
  onDisagree: () => void
  isConfirming: boolean
}) {
  // ✅ Mode édition pour modifier un dossier déjà décidé
  const [editMode, setEditMode] = useState(false)

  const style = getDecisionStyle(result.decision_recommended)
  const DecisionIcon = style.icon

  // Un dossier est "déjà décidé" uniquement si label = ACCEPTED ou REJECTED.
  // Si label = PENDING, il est arrivé via l'API métier mais attend
  // encore la décision finale du conseiller.
  const alreadyLabeled =
    result.client_label_in_db !== null &&
    result.client_label_in_db !== 'PENDING'

  return (
    <div className="space-y-4">

      {/* ── Recommandation principale ── */}
      <div className={`rounded-2xl border-2 p-6 ${style.bg} ${style.border}`}>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <DecisionIcon size={28} className={style.text} />
            <span className={`font-bold text-xl ${style.text}`}>
              {style.label}
            </span>
          </div>
        </div>

        {/* Score */}
        <div className="flex items-end gap-3 mb-3">
          <span className="text-6xl font-bold text-slate-900">
            {result.score_final.toFixed(1)}
          </span>
          <span className="text-slate-400 mb-2 text-lg">/ 100</span>
        </div>

        {/* Barre de progression */}
        <div className="w-full bg-white/60 rounded-full h-3 mb-2">
          <div
            className={`h-3 rounded-full bg-gradient-to-r
                        transition-all duration-700 ${style.gradient}`}
            style={{ width: `${result.score_final}%` }}
          />
        </div>

        {/* Mention si stoppé (REJECTED) */}
        {result.blocking_reason && (
          <div className="mt-4 p-3 rounded-lg bg-white/70
                          border border-red-200">
            <p className="text-xs font-semibold text-red-700 mb-1">
              🛑 Pipeline arrêté à l'étape {result.stopped_at_step}
            </p>
            <p className="text-sm text-slate-700">
              {result.blocking_reason}
            </p>
          </div>
        )}

        {/* Motif de la revue manuelle (PENDING) */}
        {result.pending_reason && (
          <div className="mt-4 p-4 rounded-lg bg-white/80
                          border border-amber-300">
            <div className="flex items-start gap-2">
              <Info size={18} className="text-amber-600 mt-0.5 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-xs font-semibold text-amber-800 mb-1">
                  ⚠️ Motif de la revue manuelle
                </p>
                <p className="text-sm text-slate-700">
                  {result.pending_reason}
                </p>
                <p className="text-xs text-amber-600 mt-2 italic">
                  Le dossier nécessite une vérification par un conseiller avant décision.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Comparaison score IA vs final */}
        {result.score_final !== result.ai_score && result.ai_score > 0 && (
          <p className="text-xs text-slate-500 mt-2">
            Score IA brut : {result.ai_score.toFixed(1)} →
            ajusté à {result.score_final.toFixed(1)} via règles SCORING
          </p>
        )}
      </div>

      {/* ── Pipeline étapes ── */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">

        {/* Étape 1 : Validation */}
        <div className={`card text-center py-4
                         ${result.validation.passed
                           ? 'bg-emerald-50 border-emerald-200'
                           : 'bg-red-50 border-red-200'}`}>
          <FileCheck size={20}
                     className={`mx-auto mb-2
                                 ${result.validation.passed
                                   ? 'text-emerald-500'
                                   : 'text-red-500'}`} />
          <p className="text-xs font-semibold text-slate-700">
            Validation
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {result.validation.details.length} règles vérifiées
          </p>
        </div>

        {/* Étape 2 : Eligibility */}
        <div className={`card text-center py-4
                         ${result.eligibility.passed
                           ? 'bg-emerald-50 border-emerald-200'
                           : 'bg-red-50 border-red-200'}`}>
          <ShieldCheck size={20}
                       className={`mx-auto mb-2
                                   ${result.eligibility.passed
                                     ? 'text-emerald-500'
                                     : 'text-red-500'}`} />
          <p className="text-xs font-semibold text-slate-700">
            Eligibilité HCSF
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {result.eligibility.details.length} règles vérifiées
          </p>
        </div>

        {/* Étape 3 : Anomalies */}
        <div className={`card text-center py-4
                         ${result.anomalies.length > 0
                           ? 'bg-amber-50 border-amber-200'
                           : 'bg-slate-50 border-slate-200'}`}>
          <ShieldAlert size={20}
                       className={`mx-auto mb-2
                                   ${result.anomalies.length > 0
                                     ? 'text-amber-500'
                                     : 'text-slate-400'}`} />
          <p className="text-xs font-semibold text-slate-700">
            Anomalies
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {result.anomalies.length} détectée(s)
          </p>
        </div>

        {/* Étape 4 : Scoring */}
        <div className="card text-center py-4 bg-violet-50 border-violet-200">
          <Calculator size={20} className="mx-auto mb-2 text-violet-500" />
          <p className="text-xs font-semibold text-slate-700">
            Ajustements
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {result.scoring_adjustments.length} appliqués
          </p>
        </div>
      </div>

      {/* ── Anomalies détaillées (si présentes) ── */}
      {result.anomalies.length > 0 && (
        <div className="card bg-amber-50 border-amber-200">
          <div className="flex items-center gap-2 mb-3">
            <ShieldAlert size={18} className="text-amber-600" />
            <h3 className="text-sm font-semibold text-slate-700">
              Anomalies détectées ({result.anomalies.length})
            </h3>
          </div>
          <div className="space-y-2">
            {result.anomalies.map((anom) => (
              <div key={anom.rule_id}
                   className="p-3 bg-white/70 rounded-lg border border-amber-100">
                <p className="text-sm font-medium text-slate-800">
                  {anom.name}
                </p>
                {anom.description && (
                  <p className="text-xs text-slate-500 mt-0.5">
                    {anom.description}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Ajustements scoring (si présents) ── */}
      {result.scoring_adjustments.length > 0 && (
        <div className="card bg-violet-50 border-violet-200">
          <div className="flex items-center gap-2 mb-3">
            <Calculator size={18} className="text-violet-600" />
            <h3 className="text-sm font-semibold text-slate-700">
              Ajustements scoring
            </h3>
          </div>
          <div className="space-y-2">
            {result.scoring_adjustments.map((adj) => (
              <div key={adj.rule_id}
                   className="flex items-center justify-between
                              p-2.5 bg-white/70 rounded-lg">
                <div>
                  <p className="text-sm font-medium text-slate-800">
                    {adj.name}
                  </p>
                  {adj.description && (
                    <p className="text-xs text-slate-500">
                      {adj.description}
                    </p>
                  )}
                </div>
                <span className={`text-sm font-bold
                                  ${adj.delta > 0
                                    ? 'text-emerald-600'
                                    : 'text-red-600'}`}>
                  {adj.delta > 0 ? '+' : ''}{adj.delta}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Probabilités XGBoost ── */}
      {result.probabilities && (
        <div className="card">
          <h3 className="text-sm font-semibold text-slate-700 mb-3">
            Probabilités XGBoost
          </h3>
          <div className="grid grid-cols-3 gap-3">
            <div className="text-center p-3 rounded-xl
                            bg-emerald-50 border border-emerald-100">
              <p className="text-xl font-bold text-emerald-600">
                {(result.probabilities.ACCEPTED * 100).toFixed(1)}%
              </p>
              <p className="text-xs font-medium text-emerald-500 mt-0.5">
                ACCEPTED
              </p>
            </div>
            <div className="text-center p-3 rounded-xl
                            bg-amber-50 border border-amber-100">
              <p className="text-xl font-bold text-amber-600">
                {(result.probabilities.PENDING * 100).toFixed(1)}%
              </p>
              <p className="text-xs font-medium text-amber-500 mt-0.5">
                PENDING
              </p>
            </div>
            <div className="text-center p-3 rounded-xl
                            bg-red-50 border border-red-100">
              <p className="text-xl font-bold text-red-600">
                {(result.probabilities.REJECTED * 100).toFixed(1)}%
              </p>
              <p className="text-xs font-medium text-red-500 mt-0.5">
                REJECTED
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ── Explications SHAP ── */}
      {result.shap_explanations && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="card">
            <div className="flex items-center gap-2 mb-3">
              <TrendingUp size={18} className="text-emerald-500" />
              <h3 className="text-sm font-semibold text-slate-700">
                Facteurs favorables
              </h3>
            </div>
            <div className="space-y-2">
              {result.shap_explanations.top_positive.map((feat) => (
                <div key={feat.feature}
                     className="flex items-center justify-between
                                p-2.5 bg-emerald-50 rounded-lg">
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-slate-700 truncate">
                      {feat.feature.replace(/_/g, ' ')}
                    </p>
                    <p className="text-xs text-slate-400">
                      valeur : {feat.value.toFixed(2)}
                    </p>
                  </div>
                  <span className="text-xs font-bold text-emerald-600 ml-2">
                    +{feat.shap_value.toFixed(3)}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <div className="flex items-center gap-2 mb-3">
              <TrendingDown size={18} className="text-red-400" />
              <h3 className="text-sm font-semibold text-slate-700">
                Points de vigilance
              </h3>
            </div>
            <div className="space-y-2">
              {result.shap_explanations.top_negative.map((feat) => (
                <div key={feat.feature}
                     className="flex items-center justify-between
                                p-2.5 bg-red-50 rounded-lg">
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-slate-700 truncate">
                      {feat.feature.replace(/_/g, ' ')}
                    </p>
                    <p className="text-xs text-slate-400">
                      valeur : {feat.value.toFixed(2)}
                    </p>
                  </div>
                  <span className="text-xs font-bold text-red-500 ml-2">
                    {feat.shap_value.toFixed(3)}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── BOUTONS DÉCISION CONSEILLER ── */}
      {alreadyLabeled && !editMode ? (
        // ━━━ Dossier déjà décidé (mode lecture) ━━━
        <div className="card bg-blue-50 border-blue-200">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <CheckCircle size={20} className="text-blue-600 flex-shrink-0" />
              <div>
                <p className="text-sm font-semibold text-slate-800">
                  Dossier déjà décidé
                </p>
                <p className="text-xs text-slate-600 mt-0.5">
                  Label actuel : <strong className={
                    result.client_label_in_db === 'ACCEPTED' ? 'text-emerald-700' :
                    result.client_label_in_db === 'REJECTED' ? 'text-red-700' :
                    'text-amber-700'
                  }>
                    {result.client_label_in_db}
                  </strong>
                </p>
              </div>
            </div>
            <button
              onClick={() => setEditMode(true)}
              className="px-4 py-2 rounded-xl bg-white border-2 border-blue-300
                         text-blue-700 text-sm font-semibold
                         hover:bg-blue-100 hover:border-blue-400
                         transition-all flex items-center gap-2 flex-shrink-0"
            >
              🔄 Modifier la décision
            </button>
          </div>
        </div>
      ) : (
        // ━━━ Mode édition : boutons Confirmer / Pas d'accord ━━━
        <>
          {/* Banner si on est en train de modifier un dossier déjà décidé */}
          {alreadyLabeled && editMode && (
            <div className="card bg-amber-50 border-amber-200">
              <div className="flex items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <AlertTriangle size={18} className="text-amber-600 flex-shrink-0" />
                  <div>
                    <p className="text-sm font-semibold text-amber-800">
                      Modification de décision en cours
                    </p>
                    <p className="text-xs text-amber-700 mt-0.5">
                      Label actuel : <strong>{result.client_label_in_db}</strong>
                      {' '} → Vous pouvez maintenant changer la décision.
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setEditMode(false)}
                  className="text-xs text-amber-700 hover:text-amber-900 underline
                             flex-shrink-0"
                >
                  Annuler
                </button>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {/* ✅ Confirmer */}
            <button
              onClick={onConfirm}
              disabled={isConfirming || !result.decision_recommended}
              className="card bg-gradient-to-r from-emerald-50 to-green-50
                         border-emerald-200 hover:border-emerald-400
                         hover:shadow-card-hover transition-all
                         text-left disabled:opacity-50"
            >
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-xl bg-emerald-100
                                flex items-center justify-center">
                  {isConfirming
                    ? <Loader2 size={20} className="text-emerald-600 animate-spin" />
                    : <CheckCircle size={20} className="text-emerald-600" />}
                </div>
                <div className="flex-1">
                  <p className="font-semibold text-slate-800">
                    ✅ Confirmer la décision IA
                  </p>
                  <p className="text-xs text-slate-600 mt-0.5">
                    J'approuve : {result.decision_recommended}
                  </p>
                </div>
                <ArrowRight size={18} className="text-emerald-500" />
              </div>
            </button>

            {/* ❌ Pas d'accord */}
            <button
              onClick={onDisagree}
              className="card bg-gradient-to-r from-amber-50 to-orange-50
                         border-amber-200 hover:border-amber-400
                         hover:shadow-card-hover transition-all
                         text-left"
            >
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-xl bg-amber-100
                                flex items-center justify-center">
                  <MessageSquare size={20} className="text-amber-600" />
                </div>
                <div className="flex-1">
                  <p className="font-semibold text-slate-800">
                    ❌ Pas d'accord
                  </p>
                  <p className="text-xs text-slate-600 mt-0.5">
                    Je donne un feedback détaillé
                  </p>
                </div>
                <ArrowRight size={18} className="text-amber-500" />
              </div>
            </button>
          </div>
        </>
      )}

    </div>
  )
}


// ────────────────────────────────────────────────────────
// Page principale
// ────────────────────────────────────────────────────────
export default function ScoringPage() {
  const [fileId, setFileId] = useState('')
  const [submittedId, setSubmittedId] = useState<number | null>(null)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  // ─── Evaluation complete ──────────────────────────────
  const evalMutation = useMutation({
    mutationFn: (id: number) => scoringApi.evaluateFull(id),
  })

  // ─── Récupération des détails du dossier (en parallèle) ─
  const fileQuery = useQuery({
    queryKey: ['client-file', submittedId],
    queryFn: () => crmApi.getClientFile(submittedId!),
    enabled: submittedId !== null,
  })

  // ─── Confirmation décision ────────────────────────────
  const confirmMutation = useMutation({
    mutationFn: () => {
      if (!evalMutation.data || !evalMutation.data.client_file_id) {
        throw new Error('Pas de dossier à confirmer')
      }
      return scoringApi.confirmDecision({
        clientFileId:      evalMutation.data.client_file_id,
        confirmedDecision: evalMutation.data.decision_recommended!,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] })
      if (evalMutation.data?.client_file_id) {
        evalMutation.mutate(evalMutation.data.client_file_id)
      }
      alert('✅ Décision confirmée avec succès')
    },
    onError: (err: any) => {
      alert('Erreur : ' + (err?.response?.data?.detail || err.message))
    },
  })

  // ─── Lancer évaluation + fetch dossier ───────────────
  const triggerEvaluation = (id: number) => {
    setSubmittedId(id)
    evalMutation.mutate(id)
  }

  // ─── Handlers ─────────────────────────────────────────
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const id = parseInt(fileId)
    if (!isNaN(id) && id > 0) {
      triggerEvaluation(id)
    }
  }

  const handleDisagree = () => {
    if (evalMutation.data && evalMutation.data.client_file_id) {
      const data = evalMutation.data

      const finalDecision = data.decision_recommended || 'PENDING'

      const decisionForFeedback =
        finalDecision === 'ACCEPTED' ? 'SAFE' :
        finalDecision === 'REJECTED' ? 'NOT_SAFE' : 'REVIEW'

      const scoringResult = {
        client_file_id:     data.client_file_id,
        model_prediction:   finalDecision,
        decision:           decisionForFeedback,
        score:              data.score_final,
        category:           data.ai_category || 'B',
        probabilities:      data.probabilities || {},
        explanations:       data.shap_explanations || {
          top_positive: [], top_negative: [],
        },
        client_segment:     null,
        client_label_in_db: data.client_label_in_db,
        model_version:      'v1.0',
      }
      sessionStorage.setItem('scoring_result', JSON.stringify(scoringResult))
      navigate(`/feedback/${data.client_file_id}`)
    }
  }

  return (
    <div className="space-y-6 max-w-5xl">

      {/* ── Header + Formulaire ID ── */}
      <div className="card">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-xl bg-primary-100
                          flex items-center justify-center">
            <Brain size={20} className="text-primary-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">
              Évaluation hybride IA + Règles
            </h2>
            <p className="text-xs text-slate-400">
              Pipeline : Validation → Calculs → Eligibilité → XGBoost →
              Anomalies → Scoring
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="flex gap-3">
          <input
            type="number"
            value={fileId}
            onChange={(e) => setFileId(e.target.value)}
            placeholder="ID du dossier (ex: 1, 42, 500...)"
            min={1}
            className="input flex-1 max-w-xs"
          />
          <button
            type="submit"
            disabled={evalMutation.isPending || !fileId}
            className="btn-primary"
          >
            {evalMutation.isPending ? (
              <><Loader2 size={16} className="animate-spin" /> Évaluation...</>
            ) : (
              <><Search size={16} /> Évaluer</>
            )}
          </button>
        </form>

        {/* Suggestions rapides */}
        <div className="flex gap-2 mt-3">
          <p className="text-xs text-slate-400 self-center">Essayez :</p>
          {[1, 10, 50, 100].map((id) => (
            <button
              key={id}
              onClick={() => {
                setFileId(String(id))
                triggerEvaluation(id)
              }}
              className="text-xs px-2.5 py-1 rounded-lg
                         bg-primary-50 text-primary-600
                         hover:bg-primary-100 transition-colors"
            >
              ID {id}
            </button>
          ))}
        </div>
      </div>

      {/* ── Erreur ── */}
      {evalMutation.isError && (
        <div className="flex items-center gap-3 px-4 py-3
                        bg-red-50 border border-red-200 rounded-xl">
          <XCircle size={18} className="text-red-500" />
          <p className="text-sm text-red-600">
            Erreur d'évaluation. Vérifiez l'ID et réessayez.
          </p>
        </div>
      )}

      {/* ── Carte d'informations du dossier ── */}
      {fileQuery.data && (
        <ClientFileDetails file={fileQuery.data} />
      )}

      {/* ── Résultats du scoring ── */}
      {evalMutation.data && (
        <EvaluationResult
          result={evalMutation.data}
          onConfirm={() => confirmMutation.mutate()}
          onDisagree={handleDisagree}
          isConfirming={confirmMutation.isPending}
        />
      )}

    </div>
  )
}