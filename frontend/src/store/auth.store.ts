import { create } from 'zustand'
import { persist } from 'zustand/middleware'

// ── Type de l'état ────────────────────────────────────────
interface AuthState {
  token: string | null        // le token JWT
  isAuthenticated: boolean    // est-ce que l'utilisateur est connecté ?

  // Actions
  setToken: (token: string) => void
  logout: () => void
}

// ── Création du store ─────────────────────────────────────
// persist → sauvegarde automatiquement dans localStorage
// donc si on recharge la page, on reste connecté
export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      // État initial
      token: null,
      isAuthenticated: false,

      // Action login : stocke le token
      setToken: (token: string) => {
        localStorage.setItem('access_token', token)
        set({ token, isAuthenticated: true })
      },

      // Action logout : efface tout
      logout: () => {
        localStorage.removeItem('access_token')
        set({ token: null, isAuthenticated: false })
      },
    }),
    {
      name: 'auth-storage', // clé dans localStorage
    }
  )
)