import { NavLink, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  LayoutDashboard,
  BookOpen,
  Brain,
  Lightbulb,
  RefreshCw,
  Inbox,
  LogOut,
  ChevronRight,
} from 'lucide-react'
import { useAuthStore } from '../../store/auth.store'
import { authApi } from '../../api/auth.api'
import { mlopsApi } from '../../api/mlops.api'

// ── Logo Bourse des Crédits ───────────────────────────────
import bdcLogo from '../../assets/bdc-logo.png'


// ── Liens de navigation ───────────────────────────────────
const navLinks = [
  { to: '/dashboard',       label: 'Dashboard',       icon: LayoutDashboard },
  { to: '/crm-reception',   label: 'Réception CRM',   icon: Inbox           },
  { to: '/rules',           label: 'Règles Métier',   icon: BookOpen        },
  { to: '/scoring',         label: 'Scoring IA',      icon: Brain           },
  { to: '/suggestions',     label: 'Suggestions IA',  icon: Lightbulb       },
  { to: '/mlops',           label: 'Retrain Models',  icon: RefreshCw       },
]

export default function Sidebar() {
  const { logout } = useAuthStore()
  const navigate   = useNavigate()

  // Récupère la version active du modèle dynamiquement
  const statusQuery = useQuery({
    queryKey: ['mlops-status-sidebar'],
    queryFn:  mlopsApi.getStatus,
    refetchInterval: 60_000,   // refresh toutes les 60s
  })

  const handleLogout = async () => {
    try {
      await authApi.logout()
    } catch {
      // logout côté serveur peut échouer, on déconnecte quand même
    } finally {
      logout()
      navigate('/login')
    }
  }

  const activeModel = statusQuery.data?.active_model
  const accuracy    = activeModel
    ? (activeModel.accuracy * 100).toFixed(2)
    : null

  return (
    <aside className="w-64 min-h-screen bg-white border-r border-slate-200
                      flex flex-col fixed left-0 top-0 z-40">

      {/* ── Logo ── */}
      <div className="px-6 py-5 border-b border-slate-100">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-white
                          flex items-center justify-center
                          flex-shrink-0 overflow-hidden
                          ring-1 ring-slate-100">
            <img
              src={bdcLogo}
              alt="Bourse des Crédits"
              className="w-full h-full object-contain p-0.5"
            />
          </div>
          <div className="min-w-0">
            <p className="font-bold text-slate-900 text-sm leading-tight truncate">
              Bourse des Crédits
            </p>
            <p className="text-xs text-slate-400">
              Moteur IA Admin
            </p>
          </div>
        </div>
      </div>

      {/* ── Navigation ── */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        <p className="px-3 mb-2 text-xs font-semibold text-slate-400
                      uppercase tracking-wider">
          Navigation
        </p>

        {navLinks.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              isActive ? 'sidebar-link-active' : 'sidebar-link'
            }
          >
            <Icon size={18} className="flex-shrink-0" />
            <span className="flex-1">{label}</span>
            <ChevronRight size={14} className="opacity-40" />
          </NavLink>
        ))}
      </nav>

      {/* ── Footer Sidebar ── */}
      <div className="px-3 py-4 border-t border-slate-100">
        {/* Badge modèle IA — DYNAMIQUE */}
        <div className="mx-3 mb-3 px-3 py-2 rounded-lg bg-primary-50
                        border border-primary-100">
          {statusQuery.isLoading ? (
            <>
              <p className="text-xs font-semibold text-primary-700">
                XGBoost ...
              </p>
              <p className="text-xs text-primary-500">
                Chargement...
              </p>
            </>
          ) : activeModel ? (
            <>
              <p className="text-xs font-semibold text-primary-700">
                XGBoost {activeModel.version}
              </p>
              <p className="text-xs text-primary-500">
                Accuracy : {accuracy}%
              </p>
            </>
          ) : (
            <>
              <p className="text-xs font-semibold text-slate-500">
                Aucun modèle actif
              </p>
            </>
          )}
        </div>

        {/* Bouton déconnexion */}
        <button
          onClick={handleLogout}
          className="sidebar-link w-full text-red-500
                     hover:bg-red-50 hover:text-red-600"
        >
          <LogOut size={18} className="flex-shrink-0" />
          <span>Se déconnecter</span>
        </button>
      </div>

    </aside>
  )
}