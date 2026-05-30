import { apiClient } from './client'

// ─── Types ─────────────────────────────────────────────
export interface DashboardKPIs {
  n_dossiers:     number
  n_rules_active: number
  n_rules_total:  number
  accuracy:       number
  n_features:     number
}

export interface LabelDistribution {
  name:  string
  value: number
  color: string
}

export interface TopFeature {
  feature:    string
  importance: number
}

export interface ModelMetrics {
  accuracy:     number
  f1_macro:     number
  precision:    number
  recall:       number
  version:      string
  test_samples: number
}

export interface ActivityStats {
  suggestions_pending: number
  feedbacks_total:     number
  feedbacks_unused:    number
}

export interface DashboardStats {
  kpis:           DashboardKPIs
  distribution:   LabelDistribution[]
  top_features:   TopFeature[]
  model_metrics:  ModelMetrics
  activity:       ActivityStats
}

// ─── API ───────────────────────────────────────────────
export const dashboardApi = {
  // GET /api/v1/dashboard/stats
  getStats: async (): Promise<DashboardStats> => {
    const response = await apiClient.get<DashboardStats>(
      '/api/v1/dashboard/stats'
    )
    return response.data
  },
}