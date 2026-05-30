import { apiClient } from './client'
import type {
  ModelVersion,
  MLOpsStatus,
  MLOpsRunRequest,
  MLOpsRunResponse,
} from '../types'

export const mlopsApi = {

  // GET /api/v1/mlops/status
  getStatus: async (): Promise<MLOpsStatus> => {
    const response = await apiClient.get<MLOpsStatus>('/api/v1/mlops/status')
    return response.data
  },

  // POST /api/v1/mlops/run-all
  runAll: async (data: MLOpsRunRequest): Promise<MLOpsRunResponse> => {
    const response = await apiClient.post<MLOpsRunResponse>(
      '/api/v1/mlops/run-all',
      data
    )
    return response.data
  },

  // GET /api/v1/model-versions
  getVersions: async (status?: string): Promise<ModelVersion[]> => {
    const response = await apiClient.get<ModelVersion[]>(
      '/api/v1/model-versions',
      { params: status ? { status } : {} }
    )
    return response.data
  },

  // POST /api/v1/model-versions/{id}/approve
  approveVersion: async (id: number, comment?: string): Promise<ModelVersion> => {
    const response = await apiClient.post<ModelVersion>(
      `/api/v1/model-versions/${id}/approve`,
      { comment }
    )
    return response.data
  },

  // POST /api/v1/model-versions/{id}/reject
  rejectVersion: async (id: number): Promise<ModelVersion> => {
    const response = await apiClient.post<ModelVersion>(
      `/api/v1/model-versions/${id}/reject`
    )
    return response.data
  },

  // POST /api/v1/model-versions/{id}/rollback
  rollbackVersion: async (id: number): Promise<ModelVersion> => {
    const response = await apiClient.post<ModelVersion>(
      `/api/v1/model-versions/${id}/rollback`
    )
    return response.data
  },
  // GET /api/v1/mlops/scheduler/jobs
  getSchedulerJobs: async (): Promise<SchedulerStatus> => {
    const response = await apiClient.get<SchedulerStatus>(
      '/api/v1/mlops/scheduler/jobs'
    )
    return response.data
  },
}
// ============================================================
// SCHEDULER
// ============================================================
export interface SchedulerJob {
  id: string
  name: string
  next_run_time: string | null
  trigger: string
}

export interface SchedulerStatus {
  jobs: SchedulerJob[]
  running: boolean
}

// Et dans l'objet mlopsApi, ajoutez :