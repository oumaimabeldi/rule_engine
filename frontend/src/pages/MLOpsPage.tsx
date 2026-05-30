import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Rocket, Brain, TrendingUp, AlertCircle, CheckCircle,
  Clock, Archive, RotateCcw, ShieldAlert, Sparkles,
  Activity, Calendar, Loader2, XCircle, Clock4,
} from 'lucide-react'
import { mlopsApi } from '../api/mlops.api'
import type { ModelVersion, MLOpsRunResponse } from '../types'

// ─────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────
function formatDate(iso: string): string {
  return new Date(iso).toLocaleString('fr-FR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

function getStatusStyle(status: string) {
  switch (status) {
    case 'APPROVED':
      return { bg: 'bg-emerald-50', text: 'text-emerald-700',
               border: 'border-emerald-200', icon: CheckCircle }
    case 'PENDING':
      return { bg: 'bg-amber-50', text: 'text-amber-700',
               border: 'border-amber-200', icon: Clock }
    case 'ARCHIVED':
      return { bg: 'bg-slate-50', text: 'text-slate-600',
               border: 'border-slate-200', icon: Archive }
    case 'REJECTED':
      return { bg: 'bg-red-50', text: 'text-red-600',
               border: 'border-red-200', icon: XCircle }
    default:
      return { bg: 'bg-slate-50', text: 'text-slate-600',
               border: 'border-slate-200', icon: AlertCircle }
  }
}

// ─────────────────────────────────────────────────────────
// Composant : Carte KPI
// ─────────────────────────────────────────────────────────
function KPICard({
  icon: Icon, label, value, subValue, color = 'primary',
}: {
  icon: any
  label: string
  value: string | number
  subValue?: string
  color?: 'primary' | 'amber' | 'emerald' | 'red'
}) {
  const colors = {
    primary: { bg: 'bg-primary-50',  text: 'text-primary-600',  ring: 'ring-primary-100'  },
    amber:   { bg: 'bg-amber-50',    text: 'text-amber-600',    ring: 'ring-amber-100'    },
    emerald: { bg: 'bg-emerald-50',  text: 'text-emerald-600',  ring: 'ring-emerald-100'  },
    red:     { bg: 'bg-red-50',      text: 'text-red-600',      ring: 'ring-red-100'      },
  }
  const c = colors[color]
  return (
    <div className="card">
      <div className={`w-10 h-10 rounded-xl ${c.bg} ring-4 ${c.ring}
                       flex items-center justify-center mb-3`}>
        <Icon size={20} className={c.text} />
      </div>
      <p className="text-xs text-slate-500 uppercase font-medium">{label}</p>
      <p className="text-2xl font-bold text-slate-900 mt-1">{value}</p>
      {subValue && (
        <p className="text-xs text-slate-400 mt-1">{subValue}</p>
      )}
    </div>
  )
}

// ─────────────────────────────────────────────────────────
// Composant : Ligne d'une version
// ─────────────────────────────────────────────────────────
function VersionRow({
  version,
  onRollback,
  onApprove,
  onReject,
}: {
  version: ModelVersion
  onRollback: (id: number) => void
  onApprove: (id: number) => void
  onReject: (id: number) => void
}) {
  const style = getStatusStyle(version.status)
  const StatusIcon = style.icon
  const acc = version.metrics?.accuracy ?? 0

  return (
    <div className={`card ${version.is_active ? 'ring-2 ring-primary-300' : ''}`}>
      <div className="flex items-center justify-between gap-4">

        {/* Gauche : version + status */}
        <div className="flex items-center gap-4 flex-1 min-w-0">
          <div className="flex flex-col items-center">
            <p className="text-2xl font-bold text-slate-900">
              v{version.version.replace('v', '')}
            </p>
            {version.is_active && (
              <span className="text-xs font-medium text-primary-600
                               mt-0.5 px-2 py-0.5 rounded-full
                               bg-primary-50">
                Active
              </span>
            )}
          </div>

          <div className={`px-3 py-1.5 rounded-lg border ${style.bg}
                          ${style.border} flex items-center gap-1.5`}>
            <StatusIcon size={14} className={style.text} />
            <span className={`text-xs font-semibold ${style.text}`}>
              {version.status}
            </span>
          </div>

          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold text-slate-700">
              {(acc * 100).toFixed(2)}% accuracy
            </p>
            <p className="text-xs text-slate-400 truncate">
              {formatDate(version.trained_at)}
              {version.description && ` — ${version.description}`}
            </p>
          </div>
        </div>

        {/* Droite : actions */}
        <div className="flex gap-2">
          {version.status === 'PENDING' && (
            <>
              <button
                onClick={() => onApprove(version.id)}
                className="btn-primary text-xs px-3 py-1.5"
              >
                <CheckCircle size={14} />
                Approuver
              </button>
              <button
                onClick={() => onReject(version.id)}
                className="px-3 py-1.5 rounded-lg text-xs font-medium
                           text-red-600 bg-red-50 hover:bg-red-100
                           transition-colors"
              >
                Rejeter
              </button>
            </>
          )}
          {!version.is_active && version.status !== 'REJECTED' && (
            <button
              onClick={() => onRollback(version.id)}
              className="px-3 py-1.5 rounded-lg text-xs font-medium
                         text-slate-600 bg-slate-100 hover:bg-slate-200
                         transition-colors flex items-center gap-1.5"
            >
              <RotateCcw size={14} />
              Restaurer
            </button>
          )}
        </div>
      </div>

      {/* Détail des métriques */}
      {version.metrics?.f1_macro !== undefined && (
        <div className="mt-3 pt-3 border-t border-slate-100 grid
                        grid-cols-2 md:grid-cols-4 gap-2 text-center">
          <div>
            <p className="text-xs text-slate-400">F1 macro</p>
            <p className="text-sm font-semibold text-slate-700">
              {(version.metrics.f1_macro * 100).toFixed(2)}%
            </p>
          </div>
          {version.metrics.precision !== undefined && (
            <div>
              <p className="text-xs text-slate-400">Précision</p>
              <p className="text-sm font-semibold text-slate-700">
                {(version.metrics.precision * 100).toFixed(2)}%
              </p>
            </div>
          )}
          {version.metrics.recall !== undefined && (
            <div>
              <p className="text-xs text-slate-400">Rappel</p>
              <p className="text-sm font-semibold text-slate-700">
                {(version.metrics.recall * 100).toFixed(2)}%
              </p>
            </div>
          )}
          {version.training_dataset_size !== undefined && (
            <div>
              <p className="text-xs text-slate-400">Dataset</p>
              <p className="text-sm font-semibold text-slate-700">
                {version.training_dataset_size.toLocaleString()} samples
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

// ─────────────────────────────────────────────────────────
// Composant : Modale Résultat MLOps Run
// ─────────────────────────────────────────────────────────
function MLOpsResultModal({
  result,
  onClose,
}: {
  result: MLOpsRunResponse
  onClose: () => void
}) {
  const isSuccess = result.overall_status === 'success'
  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex
                    items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[90vh]
                      overflow-y-auto">
        <div className="p-6">
          <div className="flex items-center gap-3 mb-4">
            {isSuccess
              ? <CheckCircle size={28} className="text-emerald-600" />
              : <ShieldAlert size={28} className="text-amber-600" />}
            <div>
              <h2 className="text-xl font-bold text-slate-800">
                MLOps Run {isSuccess ? 'réussi' : 'partiel'}
              </h2>
              <p className="text-xs text-slate-500">
                Durée : {result.duration_seconds}s
              </p>
            </div>
          </div>

          {/* XGBoost */}
          {result.xgboost && result.xgboost.status === 'success' && (
            <div className="card mb-3 bg-emerald-50 border-emerald-200">
              <div className="flex items-center gap-2 mb-2">
                <Brain size={16} className="text-emerald-600" />
                <h3 className="font-semibold text-slate-800">XGBoost</h3>
              </div>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <div>
                  <p className="text-xs text-slate-500">Nouvelle version</p>
                  <p className="font-semibold">v{result.xgboost.version}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Accuracy</p>
                  <p className="font-semibold">
                    {(result.xgboost.metrics.accuracy * 100).toFixed(2)}%
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Statut</p>
                  <p className="font-semibold">{result.xgboost.model_status}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Auto-approuvé</p>
                  <p className="font-semibold">
                    {result.xgboost.auto_approved ? '✅ Oui' : '⏸️ Non (PENDING)'}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Rule Learning */}
          {result.rule_learning && result.rule_learning.status !== 'skipped' && (
            <div className="card mb-3 bg-primary-50 border-primary-200">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles size={16} className="text-primary-600" />
                <h3 className="font-semibold text-slate-800">Rule Learning</h3>
              </div>
              <p className="text-sm text-slate-700">
                {result.rule_learning.total_suggestions} nouvelles
                suggestions créées
              </p>
            </div>
          )}

          {/* Erreurs */}
          {result.errors && result.errors.length > 0 && (
            <div className="card bg-red-50 border-red-200 mb-3">
              <p className="text-xs font-semibold text-red-700 mb-1">
                Erreurs détectées :
              </p>
              {result.errors.map((err, i) => (
                <p key={i} className="text-xs text-red-600">{err}</p>
              ))}
            </div>
          )}

          <button onClick={onClose} className="btn-primary w-full mt-2">
            Fermer
          </button>
        </div>
      </div>
    </div>
  )
}

// ─────────────────────────────────────────────────────────
// PAGE PRINCIPALE
// ─────────────────────────────────────────────────────────
export default function MLOpsPage() {
  const queryClient = useQueryClient()
  const [runResult, setRunResult] = useState<MLOpsRunResponse | null>(null)
  const [runRuleLearning, setRunRuleLearning] = useState(true)

  // ── Queries ────────────────────────────────────────────
  const statusQuery = useQuery({
    queryKey: ['mlops-status'],
    queryFn:  mlopsApi.getStatus,
    refetchInterval: 30_000,
  })

  const versionsQuery = useQuery({
    queryKey: ['model-versions'],
    queryFn:  () => mlopsApi.getVersions(),
  })

  const schedulerQuery = useQuery({
    queryKey: ['scheduler-jobs'],
    queryFn:  mlopsApi.getSchedulerJobs,
  })

  // ── Mutations ──────────────────────────────────────────
  const runMutation = useMutation({
    mutationFn: () => mlopsApi.runAll({
      description: 'MLOps run manuel via interface',
      run_xgboost: true,
      run_rule_learning: runRuleLearning,
      rule_learning_min_confidence: 0.70,
      rule_learning_min_support: 3,
    }),
    onSuccess: (data) => {
      setRunResult(data)
      queryClient.invalidateQueries({ queryKey: ['mlops-status']     })
      queryClient.invalidateQueries({ queryKey: ['model-versions']  })
    },
  })

  const approveMutation = useMutation({
    mutationFn: (id: number) => mlopsApi.approveVersion(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['mlops-status']     })
      queryClient.invalidateQueries({ queryKey: ['model-versions']  })
    },
  })

  const rejectMutation = useMutation({
    mutationFn: (id: number) => mlopsApi.rejectVersion(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['mlops-status']     })
      queryClient.invalidateQueries({ queryKey: ['model-versions']  })
    },
  })

  const rollbackMutation = useMutation({
    mutationFn: (id: number) => mlopsApi.rollbackVersion(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['mlops-status']     })
      queryClient.invalidateQueries({ queryKey: ['model-versions']  })
    },
  })

  // ── Render ─────────────────────────────────────────────
  return (
    <div className="space-y-6">

      {/* ── Header ──────────────────────────────────────── */}
      <div>
        <h1 className="text-2xl font-bold text-slate-800 mb-1
                       flex items-center gap-2">
          <Activity size={26} className="text-primary-600" />
          Centre MLOps
        </h1>
        <p className="text-sm text-slate-500">
          Versioning, retrain et orchestration du modèle IA
        </p>
      </div>

      {/* ── Bandeau d'attention ─────────────────────────── */}
      {statusQuery.data?.needs_attention && (
        <div className="card bg-gradient-to-r from-amber-50 to-orange-50
                        border-amber-200">
          <div className="flex items-center gap-3">
            <ShieldAlert size={24} className="text-amber-600" />
            <div className="flex-1">
              <p className="font-semibold text-amber-900">
                Action requise
              </p>
              <p className="text-sm text-amber-700">
                {statusQuery.data.model_versions.pending > 0 && (
                  <>{statusQuery.data.model_versions.pending} version(s) du
                  modèle en attente d'approbation. </>
                )}
                {statusQuery.data.rule_suggestions.pending > 0 && (
                  <>{statusQuery.data.rule_suggestions.pending} suggestion(s)
                  de règles en attente. </>
                )}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ── KPI Cards ───────────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          icon={Brain}
          label="Modèle actif"
          value={statusQuery.data?.active_model
            ? `v${statusQuery.data.active_model.version.replace('v', '')}`
            : '—'}
          subValue={statusQuery.data?.active_model
            ? `${(statusQuery.data.active_model.accuracy * 100).toFixed(2)}% accuracy`
            : 'Aucun modèle'}
          color="primary"
        />
        <KPICard
          icon={TrendingUp}
          label="Versions"
          value={statusQuery.data?.model_versions.total ?? 0}
          subValue={`${statusQuery.data?.model_versions.pending ?? 0} en attente`}
          color={statusQuery.data?.model_versions.pending ? 'amber' : 'emerald'}
        />
        <KPICard
          icon={Sparkles}
          label="Suggestions règles"
          value={statusQuery.data?.rule_suggestions.total ?? 0}
          subValue={`${statusQuery.data?.rule_suggestions.pending ?? 0} en attente`}
          color={statusQuery.data?.rule_suggestions.pending ? 'amber' : 'emerald'}
        />
        <KPICard
          icon={Calendar}
          label="Feedbacks à intégrer"
          value={statusQuery.data?.feedbacks.unused_for_training ?? 0}
          subValue="Non utilisés au training"
          color={statusQuery.data?.feedbacks.unused_for_training ? 'amber' : 'emerald'}
        />
      </div>

      {/* ── Bouton Run MLOps ──────────────────────────────── */}
      <div className="card bg-gradient-to-r from-primary-50 to-accent-50
                      border-primary-200">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <h2 className="font-semibold text-slate-800 mb-1
                           flex items-center gap-2">
              <Rocket size={18} className="text-primary-600" />
              Lancer un MLOps complet
            </h2>
            <p className="text-xs text-slate-500 mb-3">
              Réentraîne XGBoost + extrait de nouvelles règles via
              Decision Tree + LLM Qwen
            </p>
            <label className="flex items-center gap-2 text-sm
                              text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={runRuleLearning}
                onChange={(e) => setRunRuleLearning(e.target.checked)}
                className="rounded text-primary-600 focus:ring-primary-500"
              />
              Inclure le Rule Learning (Decision Tree + LLM)
            </label>
          </div>
          <button
            onClick={() => runMutation.mutate()}
            disabled={runMutation.isPending}
            className="btn-primary whitespace-nowrap"
          >
            {runMutation.isPending
              ? <><Loader2 size={16} className="animate-spin" /> En cours...</>
              : <><Rocket size={16} /> Lancer MLOps</>}
          </button>
        </div>
        {runMutation.isPending && (
          <div className="mt-3 text-xs text-slate-500 italic">
            ⏱️ Ce processus prend entre 30 et 120 secondes selon la
            configuration. Vous pouvez patienter sur cette page.
          </div>
        )}
      </div>

      {/* ── Scheduler automatique ─────────────────────── */}
      {schedulerQuery.data && (
        <div className="card bg-gradient-to-r from-slate-50 to-slate-100
                        border-slate-200">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-100
                              flex items-center justify-center">
                <Clock4 size={20} className="text-emerald-600" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-800 text-sm
                               flex items-center gap-2">
                  Cron MLOps automatique
                  <span className={`inline-flex items-center gap-1 text-xs
                                    px-2 py-0.5 rounded-full
                                    ${schedulerQuery.data.running
                                      ? 'bg-emerald-100 text-emerald-700'
                                      : 'bg-red-100 text-red-700'}`}>
                    <span className={`w-1.5 h-1.5 rounded-full
                                      ${schedulerQuery.data.running
                                        ? 'bg-emerald-500 animate-pulse'
                                        : 'bg-red-500'}`} />
                    {schedulerQuery.data.running ? 'Actif' : 'Arrêté'}
                  </span>
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  {schedulerQuery.data.jobs.length} job(s) programmé(s)
                </p>
              </div>
            </div>
            <div className="text-right">
              {schedulerQuery.data.jobs.map((job) => (
                <div key={job.id} className="text-xs">
                  <p className="text-slate-500">Prochaine exécution :</p>
                  <p className="font-semibold text-slate-700">
                    {job.next_run_time
                      ? new Date(job.next_run_time).toLocaleString('fr-FR', {
                          weekday: 'long',
                          day:     '2-digit',
                          month:   '2-digit',
                          hour:    '2-digit',
                          minute:  '2-digit',
                        })
                      : '—'}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── Historique des versions ─────────────────────── */}
      <div>
        <h2 className="font-semibold text-slate-800 mb-3
                       flex items-center gap-2">
          <Archive size={18} className="text-slate-600" />
          Historique des versions XGBoost
          <span className="text-xs text-slate-400 ml-2">
            ({versionsQuery.data?.length ?? 0})
          </span>
        </h2>

        {versionsQuery.isLoading && (
          <div className="card text-center py-8">
            <Loader2 size={24} className="animate-spin text-primary-600
                                          mx-auto mb-2" />
            <p className="text-sm text-slate-500">Chargement...</p>
          </div>
        )}

        {versionsQuery.data && versionsQuery.data.length === 0 && (
          <div className="card text-center py-8">
            <p className="text-sm text-slate-500">
              Aucune version. Lancez un retrain pour commencer.
            </p>
          </div>
        )}

        <div className="space-y-3">
          {versionsQuery.data?.map((v) => (
            <VersionRow
              key={v.id}
              version={v}
              onRollback={(id) => rollbackMutation.mutate(id)}
              onApprove={(id) => approveMutation.mutate(id)}
              onReject={(id) => rejectMutation.mutate(id)}
            />
          ))}
        </div>
      </div>

      {/* ── Modale résultat ─────────────────────────────── */}
      {runResult && (
        <MLOpsResultModal
          result={runResult}
          onClose={() => setRunResult(null)}
        />
      )}

    </div>
  )
}