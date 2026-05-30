import { apiClient } from './client'
import type {
  ScoreResponse,
  EvaluateFullResponse,
  ConfirmDecisionResponse,
} from '../types'

export const scoringApi = {

  // POST /api/v1/ai/score-by-id (XGBoost seul - LEGACY)
  scoreById: async (clientFileId: number): Promise<ScoreResponse> => {
    const response = await apiClient.post<ScoreResponse>(
      '/api/v1/ai/score-by-id',
      { client_file_id: clientFileId }
    )
    return response.data
  },

  // GET /api/v1/ai/health
  health: async (): Promise<{ status: string; model_loaded: boolean }> => {
    const response = await apiClient.get('/api/v1/ai/health')
    return response.data
  },

  // ⭐ POST /api/v1/ai/evaluate-full (Architecture C complète)
  evaluateFull: async (clientFileId: number): Promise<EvaluateFullResponse> => {
    const response = await apiClient.post<EvaluateFullResponse>(
      '/api/v1/ai/evaluate-full',
      { client_file_id: clientFileId }
    )
    return response.data
  },

  // ⭐ POST /api/v1/ai/confirm-decision (conseiller confirme)
  confirmDecision: async (params: {
    clientFileId:      number
    confirmedDecision: 'ACCEPTED' | 'PENDING' | 'REJECTED'
    advisorComment?:   string
  }): Promise<ConfirmDecisionResponse> => {
    const response = await apiClient.post<ConfirmDecisionResponse>(
      '/api/v1/ai/confirm-decision',
      {
        client_file_id:     params.clientFileId,
        confirmed_decision: params.confirmedDecision,
        advisor_comment:    params.advisorComment,
      }
    )
    return response.data
  },
}