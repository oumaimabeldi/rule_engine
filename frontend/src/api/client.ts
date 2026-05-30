import axios from 'axios'

// URL de base de l'API FastAPI
// En dev local : http://localhost:8000
// En Docker    : défini par VITE_API_URL
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// ── Intercepteur REQUÊTE ──────────────────────────────────
// Ajoute automatiquement le token JWT à chaque requête
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// ── Intercepteur RÉPONSE ──────────────────────────────────
// Si le backend retourne 401 → token expiré → retour au login
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)