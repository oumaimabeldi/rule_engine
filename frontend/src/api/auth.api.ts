import { apiClient } from './client'
import type { LoginRequest, LoginResponse } from '../types'

export const authApi = {

  // POST /api/v1/auth/login
  login: async (data: LoginRequest): Promise<LoginResponse> => {
    const response = await apiClient.post<LoginResponse>(
      '/api/v1/auth/login',
      data
    )
    return response.data
  },

  // POST /api/v1/auth/logout
  logout: async (): Promise<void> => {
    await apiClient.post('/api/v1/auth/logout')
  },
}