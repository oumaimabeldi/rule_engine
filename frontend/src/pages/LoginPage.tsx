import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth.store'
import { authApi } from '../api/auth.api'

export default function LoginPage() {
  // ── État local du formulaire ───────────────────────────
  const [email, setEmail]       = useState('')
  const [password, setPassword] = useState('')
  const [error, setError]       = useState('')
  const [loading, setLoading]   = useState(false)

  // ── Hooks ──────────────────────────────────────────────
  const navigate   = useNavigate()     // pour rediriger après login
  const { setToken } = useAuthStore()  // pour stocker le token

  // ── Soumission du formulaire ───────────────────────────
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()   // empêche le rechargement de la page
    setError('')
    setLoading(true)

    try {
      // Appel API login
      const response = await authApi.login({ email, password })
      // Stocker le token JWT
      setToken(response.access_token)
      // Rediriger vers le dashboard
      navigate('/dashboard')
    } catch {
      setError('Email ou mot de passe incorrect')
    } finally {
      setLoading(false)
    }
  }

  // ── Rendu ──────────────────────────────────────────────
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900
                    via-primary-900 to-slate-900
                    flex items-center justify-center p-4">

      <div className="w-full max-w-md">

        {/* ── Logo + Titre ── */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center
                          w-16 h-16 rounded-2xl mb-4
                          bg-gradient-to-br from-primary-400 to-accent-500
                          shadow-lg shadow-primary-500/30">
            <span className="text-white font-bold text-2xl">BC</span>
          </div>
          <h1 className="text-3xl font-bold text-white">
            Bourse des Crédits
          </h1>
          <p className="text-slate-400 mt-2 text-sm">
            Moteur IA — Rachat de Crédit
          </p>
        </div>

        {/* ── Carte formulaire ── */}
        <div className="bg-white/10 backdrop-blur-sm border border-white/20
                        rounded-2xl p-8 shadow-2xl">

          <h2 className="text-xl font-semibold text-white mb-6">
            Connexion
          </h2>

          <form onSubmit={handleSubmit} className="space-y-5">

            {/* Email */}
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">
                Adresse email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@boursedescrédits.com"
                required
                className="w-full px-4 py-3 rounded-xl text-sm
                           bg-white/10 border border-white/20
                           text-white placeholder:text-slate-500
                           focus:outline-none focus:ring-2
                           focus:ring-primary-400 focus:border-transparent
                           transition-all duration-200"
              />
            </div>

            {/* Mot de passe */}
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">
                Mot de passe
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                required
                className="w-full px-4 py-3 rounded-xl text-sm
                           bg-white/10 border border-white/20
                           text-white placeholder:text-slate-500
                           focus:outline-none focus:ring-2
                           focus:ring-primary-400 focus:border-transparent
                           transition-all duration-200"
              />
            </div>

            {/* Message d'erreur */}
            {error && (
              <div className="flex items-center gap-2 bg-red-500/20
                              border border-red-500/30 rounded-xl
                              px-4 py-3">
                <span className="text-red-400 text-sm">{error}</span>
              </div>
            )}

            {/* Bouton connexion */}
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 rounded-xl font-semibold
                         text-white text-sm
                         bg-gradient-to-r from-primary-500 to-accent-600
                         hover:from-primary-600 hover:to-accent-700
                         focus:outline-none focus:ring-2
                         focus:ring-primary-400 focus:ring-offset-2
                         focus:ring-offset-transparent
                         disabled:opacity-50 disabled:cursor-not-allowed
                         transition-all duration-200
                         shadow-lg shadow-primary-500/30"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10"
                            stroke="currentColor" strokeWidth="4"
                            fill="none"/>
                    <path className="opacity-75" fill="currentColor"
                          d="M4 12a8 8 0 018-8v8z"/>
                  </svg>
                  Connexion...
                </span>
              ) : (
                'Se connecter →'
              )}
            </button>

          </form>
        </div>

        {/* Footer */}
        <p className="text-center text-slate-500 text-xs mt-6">
          Moteur IA v1.0
        </p>

      </div>
    </div>
  )
}