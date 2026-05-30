import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useAuthStore } from './store/auth.store'
import Layout from './components/layout/Layout'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import RulesPage from './pages/RulesPage'
import ScoringPage from './pages/ScoringPage'
import SuggestionsPage from './pages/SuggestionsPage'
import FeedbackPage from './pages/FeedbackPage'
import MLOpsPage from './pages/MLOpsPage'
import CRMSimulationPage from './pages/CRMSimulationPage'
// Client React Query — gère le cache des appels API
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,           // 1 seul retry si erreur
      staleTime: 30_000,  // données fraîches pendant 30 secondes
    },
  },
})

// ── Route protégée ────────────────────────────────────────
// Si non connecté → redirige vers /login
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuthStore()
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

// ── App principale ────────────────────────────────────────
export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>

          {/* Route publique — accessible sans connexion */}
          <Route path="/login" element={<LoginPage />} />

          {/* Routes protégées — nécessitent connexion */}
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            {/* / → redirige vers /dashboard */}
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard"   element={<DashboardPage />} />
            <Route path="rules"       element={<RulesPage />} />
            <Route path="scoring"     element={<ScoringPage />} />
            <Route path="suggestions" element={<SuggestionsPage />} />
            <Route path="feedback/:dossierId" element={<FeedbackPage />} />
            <Route path="mlops" element={<MLOpsPage />} />
            <Route path="/crm-reception" element={<CRMSimulationPage />} />

          </Route>

          {/* URL inconnue → dashboard */}
          <Route path="*" element={<Navigate to="/dashboard" replace />} />

        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}