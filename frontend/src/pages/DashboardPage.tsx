import { useQuery } from '@tanstack/react-query'
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts'
import {
  FileText, BookOpen, Brain, TrendingUp,
  CheckCircle, AlertCircle, Sparkles, MessageSquare,
  Loader2,
} from 'lucide-react'
import { scoringApi } from '../api/scoring.api'
import { dashboardApi } from '../api/dashboard.api'

// ── Composant KPI Card ────────────────────────────────────
function KpiCard({
  icon: Icon, label, value, sub, color,
}: {
  icon: React.ElementType
  label: string
  value: string
  sub?: string
  color: string
}) {
  return (
    <div className="card flex items-center gap-4">
      <div className={`w-12 h-12 rounded-xl flex items-center
                       justify-center flex-shrink-0 ${color}`}>
        <Icon size={22} className="text-white" />
      </div>
      <div>
        <p className="text-2xl font-bold text-slate-900">{value}</p>
        <p className="text-sm font-medium text-slate-600">{label}</p>
        {sub && <p className="text-xs text-slate-400 mt-0.5">{sub}</p>}
      </div>
    </div>
  )
}

// ── Page Dashboard ────────────────────────────────────────
export default function DashboardPage() {
  // Health check du moteur IA
  const { data: health, isError: healthError } = useQuery({
    queryKey: ['ai-health'],
    queryFn:  scoringApi.health,
    refetchInterval: 30_000,
  })

  // Statistiques dynamiques du dashboard
  const { data: stats, isLoading, isError } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn:  dashboardApi.getStats,
    refetchInterval: 60_000, // refresh toutes les 60s
  })

  // ─── Loading ─────────────────────────────────────────
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader2 size={32} className="animate-spin text-primary-600" />
      </div>
    )
  }

  // ─── Erreur ──────────────────────────────────────────
  if (isError || !stats) {
    return (
      <div className="card bg-red-50 border-red-200">
        <div className="flex items-center gap-3">
          <AlertCircle size={24} className="text-red-600" />
          <div>
            <p className="font-semibold text-red-900">
              Erreur de chargement
            </p>
            <p className="text-sm text-red-700">
              Impossible de récupérer les statistiques du dashboard
            </p>
          </div>
        </div>
      </div>
    )
  }

  const totalDossiers = stats.distribution.reduce(
    (sum, d) => sum + d.value, 0
  )

  return (
    <div className="space-y-6">

      {/* ── Header ────────────────────────────────────── */}
      <div>
        <h1 className="text-2xl font-bold text-slate-800 mb-1">
          Dashboard
        </h1>
        <p className="text-sm text-slate-500">
          Vue d'ensemble du moteur IA — temps réel
        </p>
      </div>

      {/* ── KPI Cards principaux ───────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          icon={FileText}
          label="Dossiers traités"
          value={stats.kpis.n_dossiers.toLocaleString('fr-FR')}
          sub="Dataset complet"
          color="bg-primary-600"
        />
        <KpiCard
          icon={BookOpen}
          label="Règles métier actives"
          value={`${stats.kpis.n_rules_active}/${stats.kpis.n_rules_total}`}
          sub="5 catégories HCSF"
          color="bg-accent-600"
        />
        <KpiCard
          icon={Brain}
          label={`Accuracy v${stats.model_metrics.version}`}
          value={`${(stats.kpis.accuracy * 100).toFixed(2)}%`}
          sub={`${stats.kpis.n_features} features actives`}
          color="bg-emerald-600"
        />
        <KpiCard
          icon={TrendingUp}
          label="Top feature SHAP"
          value={stats.top_features[0]?.feature.slice(0, 14) ?? 'N/A'}
          sub={`Importance ${stats.top_features[0]?.importance.toFixed(2) ?? '—'}`}
          color="bg-violet-600"
        />
      </div>

      {/* ── Activité récente ──────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card bg-gradient-to-br from-amber-50 to-orange-50
                        border-amber-200">
          <div className="flex items-center gap-3">
            <Sparkles size={20} className="text-amber-600" />
            <div>
              <p className="text-2xl font-bold text-slate-900">
                {stats.activity.suggestions_pending}
              </p>
              <p className="text-xs text-slate-600">
                Suggestions de règles en attente
              </p>
            </div>
          </div>
        </div>

        <div className="card bg-gradient-to-br from-blue-50 to-cyan-50
                        border-blue-200">
          <div className="flex items-center gap-3">
            <MessageSquare size={20} className="text-blue-600" />
            <div>
              <p className="text-2xl font-bold text-slate-900">
                {stats.activity.feedbacks_total}
              </p>
              <p className="text-xs text-slate-600">
                Feedbacks conseillers total
              </p>
            </div>
          </div>
        </div>

        <div className="card bg-gradient-to-br from-violet-50 to-purple-50
                        border-violet-200">
          <div className="flex items-center gap-3">
            <Brain size={20} className="text-violet-600" />
            <div>
              <p className="text-2xl font-bold text-slate-900">
                {stats.activity.feedbacks_unused}
              </p>
              <p className="text-xs text-slate-600">
                Non utilisés au training
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* ── Statut moteur IA ──────────────────────────── */}
      <div className={`flex items-center gap-3 px-5 py-3 rounded-xl
                       border text-sm font-medium
                       ${healthError
                         ? 'bg-red-50 border-red-200 text-red-700'
                         : 'bg-emerald-50 border-emerald-200 text-emerald-700'
                       }`}>
        {healthError ? (
          <>
            <AlertCircle size={18} />
            <span>Moteur IA inaccessible — vérifiez le backend</span>
          </>
        ) : (
          <>
            <CheckCircle size={18} />
            <span>
              Moteur IA opérationnel —
              XGBoost v{stats.model_metrics.version} {health?.model_loaded ? 'chargé' : 'en cours...'} —
              {stats.kpis.n_features} features actives
            </span>
          </>
        )}
      </div>

      {/* ── Graphiques ────────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* Distribution des labels */}
        <div className="card">
          <h3 className="text-base font-semibold text-slate-800 mb-1">
            Distribution des dossiers
          </h3>
          <p className="text-xs text-slate-400 mb-4">
            Répartition par décision sur {totalDossiers.toLocaleString('fr-FR')} dossiers labellisés
          </p>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={stats.distribution}
                cx="50%" cy="50%"
                innerRadius={60} outerRadius={90}
                paddingAngle={3} dataKey="value"
              >
                {stats.distribution.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip
                formatter={(value: unknown, name: unknown) => [
                  `${Number(value).toLocaleString('fr-FR')} dossiers (${(Number(value)/totalDossiers*100).toFixed(1)}%)`,
                  String(name),
                ]}
              />
            </PieChart>
          </ResponsiveContainer>
          {/* Légende */}
          <div className="flex justify-center gap-4 mt-2 flex-wrap">
            {stats.distribution.map((item) => (
              <div key={item.name} className="flex items-center gap-1.5">
                <div className="w-3 h-3 rounded-full"
                     style={{ backgroundColor: item.color }} />
                <span className="text-xs text-slate-600">
                  {item.name} ({item.value.toLocaleString('fr-FR')})
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Top features SHAP */}
        <div className="card">
          <h3 className="text-base font-semibold text-slate-800 mb-1">
            Top features SHAP
          </h3>
          <p className="text-xs text-slate-400 mb-4">
            Features les plus influentes sur la décision IA
          </p>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart
              data={stats.top_features}
              layout="vertical"
              margin={{ left: 8, right: 16 }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false}
                             stroke="#f1f5f9" />
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="feature"
                     tick={{ fontSize: 10 }} width={160} />
              <Tooltip
                formatter={(v: unknown) => [
                  Number(v).toFixed(3), 'Importance SHAP'
                ]}
              />
              <Bar dataKey="importance" fill="#7c3aed"
                   radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

      </div>

      {/* ── Métriques XGBoost ─────────────────────────── */}
      <div className="card">
        <h3 className="text-base font-semibold text-slate-800 mb-1">
          Métriques du modèle XGBoost v{stats.model_metrics.version}
        </h3>
        <p className="text-xs text-slate-400 mb-4">
          Évaluation sur le test set ({stats.model_metrics.test_samples.toLocaleString('fr-FR')} dossiers)
        </p>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Accuracy',  value: stats.model_metrics.accuracy,  color: 'text-emerald-600' },
            { label: 'F1 Macro',  value: stats.model_metrics.f1_macro,  color: 'text-primary-600' },
            { label: 'Précision', value: stats.model_metrics.precision, color: 'text-violet-600'  },
            { label: 'Rappel',    value: stats.model_metrics.recall,    color: 'text-amber-600'   },
          ].map(({ label, value, color }) => (
            <div key={label}
                 className="text-center p-4 bg-slate-50 rounded-xl">
              <p className={`text-2xl font-bold ${color}`}>
                {(value * 100).toFixed(2)}%
              </p>
              <p className="text-xs text-slate-500 mt-1">{label}</p>
            </div>
          ))}
        </div>
      </div>

    </div>
  )
}