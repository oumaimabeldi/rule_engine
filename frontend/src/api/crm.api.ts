import { apiClient } from './client'

// ============================================================
// Types
// ============================================================
export interface ClientFileFromCRMResponse {
  id: number
  client_external_id: string
  label: string
  label_motif: string
  source: string
  message: string
}

export interface CRMConflictError {
  existing_id: number
  existing_label: string
  client_external_id: string
  detail: string
}

// Type pour les détails complets d'un dossier
export interface ClientFileDetail {
  id: number
  client_external_id: string | null
  source: string
  label: string
  label_motif: string | null
  processed: boolean
  data: Record<string, any>     // les 105 champs métier
  created_at: string
  updated_at: string | null
}

// ============================================================
// API Client
// ============================================================
export const crmApi = {

  /**
   * Simule la réception d'un dossier depuis le CRM Bourse des Crédits.
   * Le dossier est créé en BDD avec label=PENDING et source=REAL.
   */
  submitFromCRM: async (
    payload: Record<string, any>
  ): Promise<ClientFileFromCRMResponse> => {
    const response = await apiClient.post<ClientFileFromCRMResponse>(
      '/api/v1/client-files/from-crm',
      payload
    )
    return response.data
  },

  /**
   * Récupère les informations complètes d'un dossier client.
   * Utilisé pour afficher la carte "Informations du dossier" sur la page Scoring.
   */
  getClientFile: async (id: number): Promise<ClientFileDetail> => {
    const response = await apiClient.get<ClientFileDetail>(
      `/api/v1/client-files/${id}`
    )
    return response.data
  },
}