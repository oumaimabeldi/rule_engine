import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Lightbulb, CheckCircle, XCircle,
  AlertCircle, Clock, Sparkles,
} from 'lucide-react'
import { suggestionsApi } from '../api/suggestions.api'
import type { RuleSuggestion, SuggestionStatus } from '../types'

// ── Helpers ───────────────────────────────────────────────
function getStatusStyle(status: SuggestionStatus) {
  switch (status) {
    case 'PENDING':  return {
      badge: 'badge-pending',
      icon: Clock,
      label: 'En attente',
    }
    case 'APPROVED': return {
      badge: 'badge-safe',
      icon: CheckCircle,
      label: 'Approuvée',
    }
    case 'REJECTED': return {
      badge: 'badge-unsafe',
      icon: XCircle,
      label: 'Rejetée',
    }
    default: return {
      badge: 'badge-gray',
      icon: AlertCircle,
      label: 'Modifiée',
    }
  }
}

// ── Composant carte suggestion ────────────────────────────
function SuggestionCard({
  suggestion,
  onApprove,
  onReject,
}: {
  suggestion: RuleSuggestion
  onApprove: (id: number) => void
  onReject:  (id: number) => void
}) {
  const [comment,  setComment]  = useState('')
  const [showForm, setShowForm] = useState<'approve' | 'reject' | null>(null)
  const style = getStatusStyle(suggestion.status)
  const StatusIcon = style.icon

  return (
    <div className="card hover:border-primary-200
                    hover:shadow-card-hover transition-all duration-200">

      {/* ── Header ── */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-start gap-3">
          <div className="w-9 h-9 rounded-xl bg-primary-100
                          flex items-center justify-center flex-shrink-0 mt-0.5">
            <Sparkles size={16} className="text-primary-600" />
          </div>
          <div>
            <h3 className="font-semibold text-slate-800 text-sm">
              {suggestion.name}
            </h3>
            <div className="flex items-center gap-2 mt-1">
              <span className="badge-primary">{suggestion.category}</span>
              <span className={style.badge}>
                <StatusIcon size={10} />
                {style.label}
              </span>
            </div>
          </div>
        </div>
        <span className="text-xs text-slate-400 flex-shrink-0">
          #{suggestion.id}
        </span>
      </div>

      {/* ── Description ── */}
      {suggestion.description && (
        <p className="text-sm text-slate-600 mb-3 leading-relaxed">
          {suggestion.description}
        </p>
      )}

      {/* ── Explication LLM ── */}
      {suggestion.llm_explanation && (
        <div className="bg-primary-50 border border-primary-100
                        rounded-lg p-3 mb-3">
          <p className="text-xs font-semibold text-primary-700 mb-1">
            💡 Explication IA
          </p>
          <p className="text-xs text-primary-600 leading-relaxed">
            {suggestion.llm_explanation}
          </p>
        </div>
      )}

      {/* ── Métriques ── */}
      <div className="grid grid-cols-3 gap-2 mb-4">
        <div className="text-center p-2 bg-slate-50 rounded-lg">
          <p className="text-sm font-bold text-slate-800">
            {(suggestion.confidence * 100).toFixed(0)}%
          </p>
          <p className="text-xs text-slate-400">Confiance</p>
        </div>
        <div className="text-center p-2 bg-slate-50 rounded-lg">
          <p className="text-sm font-bold text-slate-800">
            {suggestion.support}
          </p>
          <p className="text-xs text-slate-400">Support</p>
        </div>
        <div className="text-center p-2 bg-slate-50 rounded-lg">
          <p className="text-sm font-bold text-slate-800">
            {new Date(suggestion.created_at).toLocaleDateString('fr-FR')}
          </p>
          <p className="text-xs text-slate-400">Date</p>
        </div>
      </div>

      {/* ── Actions (seulement si PENDING) ── */}
      {suggestion.status === 'PENDING' && (
        <>
          {showForm === null && (
            <div className="flex gap-2">
              <button
                onClick={() => setShowForm('approve')}
                className="btn-primary flex-1 text-xs py-2"
              >
                <CheckCircle size={14} />
                Approuver
              </button>
              <button
                onClick={() => setShowForm('reject')}
                className="btn-danger flex-1 text-xs py-2"
              >
                <XCircle size={14} />
                Rejeter
              </button>
            </div>
          )}

          {showForm !== null && (
            <div className="space-y-2">
              <textarea
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder={
                  showForm === 'approve'
                    ? 'Commentaire d\'approbation (optionnel)...'
                    : 'Raison du rejet (recommandé)...'
                }
                className="input text-xs resize-none h-20"
              />
              <div className="flex gap-2">
                <button
                  onClick={() => {
                    if (showForm === 'approve') onApprove(suggestion.id)
                    else onReject(suggestion.id)
                    setShowForm(null)
                    setComment('')
                  }}
                  className={showForm === 'approve'
                    ? 'btn-primary flex-1 text-xs py-2'
                    : 'btn-danger flex-1 text-xs py-2'
                  }
                >
                  Confirmer {showForm === 'approve' ? 'approbation' : 'rejet'}
                </button>
                <button
                  onClick={() => setShowForm(null)}
                  className="btn-secondary text-xs py-2"
                >
                  Annuler
                </button>
              </div>
            </div>
          )}
        </>
      )}

      {/* ── Commentaire review ── */}
      {suggestion.review_comment && (
        <div className="mt-3 pt-3 border-t border-slate-100">
          <p className="text-xs text-slate-400">
            💬 {suggestion.review_comment}
          </p>
        </div>
      )}

    </div>
  )
}

// ── Page principale ───────────────────────────────────────
export default function SuggestionsPage() {
  const queryClient = useQueryClient()
  const [filter, setFilter] = useState<SuggestionStatus | 'ALL'>('ALL')

  // Chargement
  const { data: suggestions = [], isLoading } = useQuery({
    queryKey: ['suggestions', filter],
    queryFn:  () => suggestionsApi.getAll(
      filter === 'ALL' ? undefined : filter
    ),
  })

  // Mutations
  const approveMutation = useMutation({
    mutationFn: (id: number) => suggestionsApi.approve(id),
    onSuccess:  () => queryClient.invalidateQueries({
      queryKey: ['suggestions']
    }),
  })

  const rejectMutation = useMutation({
    mutationFn: (id: number) => suggestionsApi.reject(id),
    onSuccess:  () => queryClient.invalidateQueries({
      queryKey: ['suggestions']
    }),
  })

  const FILTERS: { value: SuggestionStatus | 'ALL'; label: string }[] = [
    { value: 'ALL',      label: 'Toutes'      },
    { value: 'PENDING',  label: 'En attente'  },
    { value: 'APPROVED', label: 'Approuvées'  },
    { value: 'REJECTED', label: 'Rejetées'    },
  ]

  return (
    <div className="space-y-6">

      {/* ── Header info ── */}
      <div className="card bg-gradient-to-r from-primary-50 to-accent-50
                      border-primary-200">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-primary-100
                          flex items-center justify-center">
            <Lightbulb size={20} className="text-primary-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">
              Règles suggérées par le moteur IA
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Le modèle XGBoost analyse les patterns et propose
              des nouvelles règles métier. Vous validez ou rejetez
              chaque suggestion.
            </p>
          </div>
        </div>
      </div>

      {/* ── Filtres ── */}
      <div className="flex gap-2">
        {FILTERS.map(({ value, label }) => (
          <button
            key={value}
            onClick={() => setFilter(value)}
            className={`px-4 py-2 rounded-lg text-sm font-medium
                        transition-all duration-150
                        ${filter === value
                          ? 'bg-primary-600 text-white shadow-sm'
                          : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                        }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* ── Contenu ── */}
      {isLoading ? (
        <div className="text-center py-16 text-slate-400">
          Chargement des suggestions...
        </div>
      ) : suggestions.length === 0 ? (
        <div className="text-center py-16">
          <Lightbulb size={40} className="text-slate-300 mx-auto mb-3" />
          <p className="text-slate-500 font-medium">
            Aucune suggestion disponible
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Les suggestions apparaîtront après le premier
            retrain du modèle (Sprint 3)
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {suggestions.map((suggestion) => (
            <SuggestionCard
              key={suggestion.id}
              suggestion={suggestion}
              onApprove={(id) => approveMutation.mutate(id)}
              onReject={(id)  => rejectMutation.mutate(id)}
            />
          ))}
        </div>
      )}

    </div>
  )
}