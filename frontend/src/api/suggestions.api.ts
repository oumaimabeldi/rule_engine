import { apiClient } from './client'
import type { RuleSuggestion } from '../types'

export const suggestionsApi = {

  // GET /api/v1/rule-suggestions
  getAll: async (status?: string): Promise<RuleSuggestion[]> => {
    const response = await apiClient.get<RuleSuggestion[]>(
      '/api/v1/rule-suggestions',
      { params: status ? { status } : {} }
    )
    return response.data
  },

  // POST /api/v1/rule-suggestions/:id/approve
  approve: async (
    id: number,
    comment?: string
  ): Promise<RuleSuggestion> => {
    const response = await apiClient.post<RuleSuggestion>(
      `/api/v1/rule-suggestions/${id}/approve`,
      { comment }
    )
    return response.data
  },

  // POST /api/v1/rule-suggestions/:id/reject
  reject: async (
    id: number,
    comment?: string
  ): Promise<RuleSuggestion> => {
    const response = await apiClient.post<RuleSuggestion>(
      `/api/v1/rule-suggestions/${id}/reject`,
      { comment }
    )
    return response.data
  },
}