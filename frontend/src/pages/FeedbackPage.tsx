import { useState, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import {
  ArrowLeft, CheckCircle, AlertTriangle, XCircle,
  MessageSquare, Send, Brain, Sparkles, AlertCircle,
} from 'lucide-react'
import { feedbackApi } from '../api/feedback.api'
import type {
  ScoreResponse,
  AdvisorDecisionType,
  AdvisorFeedbackCreate,
  AdvisorFeedback,
} from '../types'

// ─────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────
function getModelDecision(decision: string): AdvisorDecisionType {
  if (decision === 'SAFE') return 'ACCEPTED'
  if (decision === 'REVIEW') return 'PENDING'
  return 'REJECTED'
}

function getOverridePreview(
  modelDecision: AdvisorDecisionType,
  advisorDecision: AdvisorDecisionType | null,
): { type: string; color: string; description: string } | null {
  if (!advisorDecision) return null

  // Accord total entre moteur et conseiller
  if (modelDecision === advisorDecision) {
    return {
      type: 'CONFIRM',
      color: 'bg-blue-50 border-blue-200 text-blue-700',
      description: 'Vous confirmez la decision du moteur IA.',
    }
  }

  // POSITIVE : le conseiller adoucit la decision du moteur
  //   REJECTED → ACCEPTED ou PENDING
  //   PENDING  → ACCEPTED
  if (
    (modelDecision === 'REJECTED' && (advisorDecision === 'ACCEPTED' || advisorDecision === 'PENDING')) ||
    (modelDecision === 'PENDING' && advisorDecision === 'ACCEPTED')
  ) {
    return {
      type: 'POSITIVE',
      color: 'bg-emerald-50 border-emerald-200 text-emerald-700',
      description: 'Override POSITIF : vous acceptez un dossier que le moteur rejetait ou hesitait.',
    }
  }

  // NEGATIVE : le conseiller durcit la decision du moteur
  //   ACCEPTED → REJECTED ou PENDING
  //   PENDING  → REJECTED
  if (
    (modelDecision === 'ACCEPTED' && (advisorDecision === 'REJECTED' || advisorDecision === 'PENDING')) ||
    (modelDecision === 'PENDING' && advisorDecision === 'REJECTED')
  ) {
    return {
      type: 'NEGATIVE',
      color: 'bg-red-50 border-red-200 text-red-700',
      description: 'Override NEGATIF : vous rejetez un dossier que le moteur acceptait ou hesitait.',
    }
  }

  // Cas non prevu (ne devrait pas arriver avec 3 valeurs possibles)
  return {
    type: 'CONFIRM',
    color: 'bg-slate-50 border-slate-200 text-slate-700',
    description: 'Decisions partiellement alignees.',
  }
}

// ─────────────────────────────────────────────────────────
// Composant principal
// ─────────────────────────────────────────────────────────
export default function FeedbackPage() {
  const { dossierId } = useParams<{ dossierId: string }>()
  const navigate = useNavigate()

  const [scoringResult, setScoringResult] = useState<ScoreResponse | null>(null)
  const [advisorDecision, setAdvisorDecision] = useState<AdvisorDecisionType | null>(null)
  const [reason, setReason] = useState('')
  const [submitted, setSubmitted] = useState<AdvisorFeedback | null>(null)

  // Récupérer le scoring depuis sessionStorage
  useEffect(() => {
    const stored = sessionStorage.getItem('scoring_result')
    if (stored) {
      try {
        const parsed = JSON.parse(stored) as ScoreResponse
        if (parsed.client_file_id === Number(dossierId)) {
          setScoringResult(parsed)
        }
      } catch (e) {
        console.error('Erreur parsing scoring_result:', e)
      }
    }
  }, [dossierId])

  // Mutation pour envoyer le feedback
  const mutation = useMutation({
    mutationFn: (data: AdvisorFeedbackCreate) => feedbackApi.create(data),
    onSuccess: (data) => {
      setSubmitted(data)
      sessionStorage.removeItem('scoring_result')
    },
  })

  const handleSubmit = () => {
    if (!scoringResult || !advisorDecision || reason.length < 20) return

    const payload: AdvisorFeedbackCreate = {
      client_file_id:  scoringResult.client_file_id!,
      model_score:     scoringResult.score,
      model_decision:  getModelDecision(scoringResult.decision),
      model_top_features: [
        ...scoringResult.explanations.top_positive,
        ...scoringResult.explanations.top_negative,
      ].slice(0, 5),
      advisor_decision: advisorDecision,
      advisor_reason:   reason,
      model_version:    scoringResult.model_version,
    }

    mutation.mutate(payload)
  }

  // ── Cas 1 : Pas de scoring en mémoire ──────────────────
  if (!scoringResult) {
    return (
      <div className="max-w-2xl">
        <div className="card text-center py-10">
          <AlertCircle size={40} className="text-amber-500 mx-auto mb-4" />
          <h2 className="font-semibold text-slate-700 mb-2">
            Aucun scoring disponible
          </h2>
          <p className="text-sm text-slate-500 mb-5">
            Vous devez d'abord analyser un dossier dans la page Scoring.
          </p>
          <button
            onClick={() => navigate('/scoring')}
            className="btn-primary mx-auto"
          >
            <ArrowLeft size={16} />
            Aller au Scoring
          </button>
        </div>
      </div>
    )
  }

  // ── Cas 2 : Feedback envoyé avec succès ────────────────
  if (submitted) {
    const llm = submitted.llm_analysis
    return (
      <div className="max-w-3xl space-y-4">

        <div className="card bg-gradient-to-r from-emerald-50 to-emerald-100
                        border-emerald-200">
          <div className="flex items-center gap-3 mb-2">
            <CheckCircle size={28} className="text-emerald-600" />
            <h2 className="text-lg font-bold text-emerald-800">
              Feedback enregistré !
            </h2>
          </div>
          <p className="text-sm text-emerald-700">
            Votre retour sur le dossier #{submitted.client_file_id} a été
            analysé par l'IA et stocké pour améliorer le moteur.
          </p>
        </div>

        {/* Analyse LLM */}
        {llm && (
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <Sparkles size={18} className="text-primary-600" />
              <h3 className="font-semibold text-slate-800">
                Analyse IA de votre feedback
              </h3>
            </div>

            <div className="space-y-3">
              {/* Fiabilité */}
              <div className="flex items-center justify-between p-3
                              bg-slate-50 rounded-lg">
                <span className="text-sm text-slate-600">Feedback fiable</span>
                <span className={`text-sm font-semibold ${
                  llm.is_reliable ? 'text-emerald-600' : 'text-red-600'
                }`}>
                  {llm.is_reliable ? '✓ Oui' : '✗ Non'}
                </span>
              </div>

              {/* Quality score */}
              <div className="p-3 bg-slate-50 rounded-lg">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm text-slate-600">Qualité du feedback</span>
                  <span className="text-sm font-semibold text-slate-800">
                    {(llm.quality_score * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="w-full bg-slate-200 rounded-full h-2">
                  <div
                    className="h-2 rounded-full bg-gradient-to-r
                               from-primary-400 to-primary-600 transition-all"
                    style={{ width: `${llm.quality_score * 100}%` }}
                  />
                </div>
              </div>

              {/* Catégorie */}
              <div className="flex items-center justify-between p-3
                              bg-slate-50 rounded-lg">
                <span className="text-sm text-slate-600">Catégorie</span>
                <span className="text-sm font-semibold text-primary-700
                                 px-2 py-1 bg-primary-50 rounded">
                  {llm.reason_category}
                </span>
              </div>

              {/* Features manquantes */}
              {llm.mentions_missing_features?.length > 0 && (
                <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg">
                  <p className="text-sm font-semibold text-amber-800 mb-2">
                    💡 Features manquantes au modèle
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {llm.mentions_missing_features.map((f) => (
                      <span key={f} className="text-xs px-2 py-1
                                                bg-white text-amber-700
                                                border border-amber-300 rounded">
                        {f}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Résumé */}
              <div className="p-3 bg-primary-50 border border-primary-100 rounded-lg">
                <p className="text-xs text-primary-600 font-medium mb-1">
                  Résumé IA
                </p>
                <p className="text-sm text-primary-800">{llm.summary}</p>
              </div>
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-3">
          <button
            onClick={() => navigate('/scoring')}
            className="btn-primary flex-1"
          >
            Analyser un autre dossier
          </button>
          <button
            onClick={() => navigate('/dashboard')}
            className="btn-secondary flex-1"
          >
            Retour Dashboard
          </button>
        </div>
      </div>
    )
  }

  // ── Cas 3 : Formulaire de saisie ────────────────────────
  const modelDecision = getModelDecision(scoringResult.decision)
  const overridePreview = getOverridePreview(modelDecision, advisorDecision)

  return (
    <div className="max-w-3xl space-y-4">

      {/* Header */}
      <button
        onClick={() => navigate('/scoring')}
        className="flex items-center gap-2 text-sm text-slate-500
                   hover:text-primary-600 transition-colors"
      >
        <ArrowLeft size={16} />
        Retour au Scoring
      </button>

      <div className="card">
        <div className="flex items-center gap-3 mb-2">
          <div className="w-10 h-10 rounded-xl bg-primary-100
                          flex items-center justify-center">
            <MessageSquare size={20} className="text-primary-600" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-800">
              Feedback sur Dossier #{scoringResult.client_file_id}
            </h1>
            <p className="text-xs text-slate-500">
              Votre retour sera analysé par l'IA puis utilisé pour le rule learning
            </p>
          </div>
        </div>
      </div>

      {/* Rappel décision modèle */}
      <div className="card bg-slate-50">
        <div className="flex items-center gap-2 mb-3">
          <Brain size={16} className="text-slate-500" />
          <h3 className="text-sm font-semibold text-slate-700">
            Décision du moteur IA
          </h3>
        </div>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-3xl font-bold text-slate-900">
              {scoringResult.score.toFixed(1)}
              <span className="text-base text-slate-400 font-normal">/100</span>
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Modèle : {modelDecision} — Catégorie {scoringResult.category}
            </p>
          </div>
          <div className="text-right">
            <p className="text-xs text-slate-500 mb-1">Top features SHAP</p>
            <div className="space-y-0.5">
              {scoringResult.explanations.top_positive.slice(0, 3).map((f) => (
                <p key={f.feature} className="text-xs text-emerald-600">
                  ↑ {f.feature.replace(/_/g, ' ')}
                </p>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Votre décision */}
      <div className="card">
        <h3 className="font-semibold text-slate-800 mb-3">
          1. Votre décision
        </h3>
        <div className="grid grid-cols-3 gap-3">
          {[
            { val: 'ACCEPTED', label: 'Accepter', icon: CheckCircle,
              color: 'emerald' },
            { val: 'PENDING',  label: 'En attente', icon: AlertTriangle,
              color: 'amber' },
            { val: 'REJECTED', label: 'Rejeter', icon: XCircle,
              color: 'red' },
          ].map(({ val, label, icon: Icon, color }) => {
            const selected = advisorDecision === val
            return (
              <button
                key={val}
                onClick={() => setAdvisorDecision(val as AdvisorDecisionType)}
                className={`p-4 rounded-xl border-2 transition-all
                  ${selected
                    ? `bg-${color}-100 border-${color}-400 shadow-md`
                    : `bg-white border-slate-200 hover:border-${color}-200`}`}
              >
                <Icon size={24} className={`mx-auto mb-2 text-${color}-500`} />
                <p className={`text-sm font-semibold text-${color}-700`}>
                  {label}
                </p>
              </button>
            )
          })}
        </div>
      </div>

      {/* Preview override type */}
      {overridePreview && (
        <div className={`card border-2 ${overridePreview.color}`}>
          <p className="text-xs font-semibold mb-1">
            Type d'override : {overridePreview.type}
          </p>
          <p className="text-sm">{overridePreview.description}</p>
        </div>
      )}

      {/* Raison */}
      <div className="card">
        <h3 className="font-semibold text-slate-800 mb-3">
          2. Pourquoi ? (minimum 20 caractères)
        </h3>
        <textarea
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          placeholder="Expliquez votre décision en détail. Exemple : Client fonctionnaire titulaire avec 12 ans d'ancienneté, patrimoine immobilier de 450k€ et garant familial..."
          rows={6}
          maxLength={2000}
          className="input w-full resize-none"
        />
        <div className="flex items-center justify-between mt-2">
          <p className={`text-xs ${
            reason.length < 20 ? 'text-red-500' : 'text-slate-400'
          }`}>
            {reason.length} / 2000 caractères
            {reason.length < 20 && ' (minimum 20)'}
          </p>
          <p className="text-xs text-primary-600 flex items-center gap-1">
            <Sparkles size={12} />
            Sera analysé par Qwen 2.5
          </p>
        </div>
      </div>

      {/* Erreur API */}
      {mutation.isError && (
        <div className="card bg-red-50 border-red-200">
          <p className="text-sm text-red-600">
            Erreur lors de l'envoi du feedback. Réessayez.
          </p>
        </div>
      )}

      {/* Bouton envoi */}
      <button
        onClick={handleSubmit}
        disabled={
          !advisorDecision ||
          reason.length < 20 ||
          mutation.isPending
        }
        className="btn-primary w-full py-3"
      >
        <Send size={18} />
        {mutation.isPending ? 'Envoi en cours...' : 'Envoyer le feedback'}
      </button>

    </div>
  )
}