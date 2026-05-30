import { apiClient } from './client'
import type { Rule, RuleCreate, RuleUpdate, RuleStatus } from '../types'

export const rulesApi = {

  // GET /api/v1/rules
  getAll: async (limit = 100, offset = 0): Promise<Rule[]> => {
    const response = await apiClient.get<Rule[]>('/api/v1/rules', {
      params: { limit, offset },
    })
    return response.data
  },

  // GET /api/v1/rules/:id
  getById: async (id: number): Promise<Rule> => {
    const response = await apiClient.get<Rule>(`/api/v1/rules/${id}`)
    return response.data
  },

  // POST /api/v1/rules
  create: async (data: RuleCreate): Promise<Rule> => {
    const response = await apiClient.post<Rule>('/api/v1/rules', data)
    return response.data
  },

  // PUT /api/v1/rules/:id
  update: async (id: number, data: RuleUpdate): Promise<Rule> => {
    const response = await apiClient.put<Rule>(
      `/api/v1/rules/${id}`,
      data
    )
    return response.data
  },

  // Helper : toggle Active <-> Inactive
  toggleStatus: async (id: number, current: RuleStatus): Promise<Rule> => {
    const newStatus: RuleStatus = current === 'Active' ? 'Inactive' : 'Active'
    const response = await apiClient.put<Rule>(
      `/api/v1/rules/${id}`,
      { status: newStatus }
    )
    return response.data
  },

  // DELETE /api/v1/rules/:id
  delete: async (id: number): Promise<void> => {
    await apiClient.delete(`/api/v1/rules/${id}`)
  },
}