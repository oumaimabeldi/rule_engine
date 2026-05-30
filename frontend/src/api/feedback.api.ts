import { apiClient } from './client'
import type {
  AdvisorFeedbackCreate,
  AdvisorFeedback,
} from '../types'

export const feedbackApi = {

  // POST /api/v1/advisor-feedbacks
  create: async (data: AdvisorFeedbackCreate): Promise<AdvisorFeedback> => {
    const response = await apiClient.post<AdvisorFeedback>(
      '/api/v1/advisor-feedbacks',
      data
    )
    return response.data
  },

  // GET /api/v1/advisor-feedbacks
  getAll: async (params?: {
    override_type?: string
    only_reliable?: boolean
  }): Promise<AdvisorFeedback[]> => {
    const response = await apiClient.get<AdvisorFeedback[]>(
      '/api/v1/advisor-feedbacks',
      { params }
    )
    return response.data
  },
}