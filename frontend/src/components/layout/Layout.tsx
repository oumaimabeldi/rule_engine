import { Outlet, useLocation } from 'react-router-dom'
import Sidebar from './Sidebar'

// Titre de chaque page selon l'URL
const pageTitles: Record<string, { title: string; subtitle: string }> = {
  '/dashboard':   {
    title: 'Dashboard',
    subtitle: 'Vue d\'ensemble du moteur IA',
  },
  '/rules':       {
    title: 'Règles Métier',
    subtitle: '64 règles HCSF actives',
  },
  '/scoring':     {
    title: 'Scoring IA',
    subtitle: 'Analyser un dossier client',
  },
  '/suggestions': {
    title: 'Suggestions IA',
    subtitle: 'Règles proposées par le moteur',
  },
}

export default function Layout() {
  const location = useLocation()
  const page     = pageTitles[location.pathname] ?? {
    title: 'Admin',
    subtitle: '',
  }

  return (
    <div className="min-h-screen bg-slate-50 flex">

      {/* Sidebar fixe à gauche */}
      <Sidebar />

      {/* Contenu principal */}
      <div className="flex-1 ml-64 flex flex-col min-h-screen">

        {/* Header de la page */}
        <header className="bg-white border-b border-slate-200
                           px-8 py-4 sticky top-0 z-30">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-xl font-bold text-slate-900">
                {page.title}
              </h1>
              <p className="text-sm text-slate-500 mt-0.5">
                {page.subtitle}
              </p>
            </div>

            {/* Badge statut IA */}
            <div className="flex items-center gap-2 px-3 py-1.5
                            bg-emerald-50 border border-emerald-200
                            rounded-full">
              <div className="w-2 h-2 rounded-full bg-emerald-500
                              animate-pulse" />
              <span className="text-xs font-semibold text-emerald-700">
                Moteur IA actif
              </span>
            </div>
          </div>
        </header>

        {/* Contenu de la page */}
        <main className="flex-1 p-8">
          <Outlet />
        </main>

      </div>
    </div>
  )
}