import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Search, Plus, Pencil, Trash2,
  ToggleLeft, ToggleRight, BookOpen, Loader2,
} from 'lucide-react'
import { rulesApi } from '../api/rules.api'
import type { Rule, RuleCategory, RuleStatus } from '../types'
import RuleFormModal from '../components/rules/RuleFormModal'
import ConfirmDeleteDialog from '../components/rules/ConfirmDeleteDialog'

// ── Couleurs par catégorie ────────────────────────────────
const CATEGORY_COLORS: Record<RuleCategory, string> = {
  VALIDATION:  'badge-primary',
  ELIGIBILITY: 'badge-safe',
  CALCULATION: 'badge-pending',
  ANOMALY:     'badge-unsafe',
  SCORING:     'badge-gray',
}

const CATEGORIES: RuleCategory[] = [
  'VALIDATION', 'ELIGIBILITY', 'CALCULATION', 'ANOMALY', 'SCORING'
]

// ── Styles statut ─────────────────────────────────────────
function getStatusBadge(status: RuleStatus) {
  switch (status) {
    case 'Active':   return 'badge-safe'
    case 'Inactive': return 'badge-gray'
    case 'Draft':    return 'badge-pending'
    case 'Archived': return 'badge-unsafe'
  }
}

// ── Composant ligne tableau ───────────────────────────────
function RuleRow({
  rule, onEdit, onDelete, onToggle,
}: {
  rule:     Rule
  onEdit:   (rule: Rule) => void
  onDelete: (rule: Rule) => void
  onToggle: (rule: Rule) => void
}) {
  const isActive = rule.status === 'Active'

  return (
    <tr>
      <td>
        <span className="font-mono text-xs text-slate-400">
          #{rule.id}
        </span>
      </td>
      <td>
        <div>
          <p className="font-medium text-slate-800 text-sm">
            {rule.name}
          </p>
          {rule.description && (
            <p className="text-xs text-slate-400 mt-0.5 truncate max-w-xs">
              {rule.description}
            </p>
          )}
        </div>
      </td>
      <td>
        <span className={CATEGORY_COLORS[rule.category]}>
          {rule.category}
        </span>
      </td>
      <td>
        <span className="font-mono text-xs text-slate-500">
          {rule.priority}
        </span>
      </td>
      <td>
        <span className={getStatusBadge(rule.status)}>
          {rule.status === 'Active'   && '● '}
          {rule.status === 'Inactive' && '○ '}
          {rule.status}
        </span>
      </td>
      <td>
        <div className="flex items-center gap-1">
          {/* Toggle Active <-> Inactive */}
          <button
            onClick={() => onToggle(rule)}
            className="btn-ghost p-1.5"
            title={isActive ? 'Désactiver' : 'Activer'}
            disabled={rule.status === 'Archived' || rule.status === 'Draft'}
          >
            {isActive
              ? <ToggleRight size={18} className="text-emerald-500" />
              : <ToggleLeft size={18} className="text-slate-400" />
            }
          </button>
          {/* Éditer */}
          <button
            onClick={() => onEdit(rule)}
            className="btn-ghost p-1.5"
            title="Modifier"
          >
            <Pencil size={15} className="text-primary-500" />
          </button>
          {/* Supprimer */}
          <button
            onClick={() => onDelete(rule)}
            className="btn-ghost p-1.5"
            title="Supprimer"
          >
            <Trash2 size={15} className="text-red-400" />
          </button>
        </div>
      </td>
    </tr>
  )
}

// ── Page principale ───────────────────────────────────────
export default function RulesPage() {
  const queryClient = useQueryClient()

  // Filtres
  const [search,    setSearch]    = useState('')
  const [category,  setCategory]  = useState<RuleCategory | 'ALL'>('ALL')
  const [status,    setStatus]    = useState<RuleStatus | 'ALL'>('ALL')

  // Modale création / édition
  const [editingRule,  setEditingRule]  = useState<Rule | null>(null)
  const [showFormModal,setShowFormModal]= useState(false)

  // Modale suppression
  const [ruleToDelete, setRuleToDelete] = useState<Rule | null>(null)

  // ─── Queries ───────────────────────────────────────
  const { data: rules = [], isLoading } = useQuery({
    queryKey: ['rules'],
    queryFn: () => rulesApi.getAll(500),
  })

  // ─── Mutations ─────────────────────────────────────
  const deleteMutation = useMutation({
    mutationFn: (id: number) => rulesApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] })
      setRuleToDelete(null)
    },
  })

  const toggleMutation = useMutation({
    mutationFn: (rule: Rule) =>
      rulesApi.toggleStatus(rule.id, rule.status),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['rules'] }),
  })

  // ─── Handlers ──────────────────────────────────────
  const handleCreate = () => {
    setEditingRule(null)
    setShowFormModal(true)
  }

  const handleEdit = (rule: Rule) => {
    setEditingRule(rule)
    setShowFormModal(true)
  }

  const handleCloseModal = () => {
    setShowFormModal(false)
    setEditingRule(null)
  }

  const handleConfirmDelete = () => {
    if (ruleToDelete) {
      deleteMutation.mutate(ruleToDelete.id)
    }
  }

  // ─── Filtrage ──────────────────────────────────────
  const filtered = rules.filter((rule) => {
    const matchSearch = rule.name.toLowerCase()
                          .includes(search.toLowerCase())
    const matchCategory = category === 'ALL' || rule.category === category
    const matchStatus   = status === 'ALL'   || rule.status === status
    return matchSearch && matchCategory && matchStatus
  })

  // ─── Stats par catégorie ───────────────────────────
  const stats = CATEGORIES.map((cat) => ({
    cat,
    count: rules.filter((r) => r.category === cat).length,
  }))

  // ─── Render ────────────────────────────────────────
  return (
    <div className="space-y-6">

      {/* ── Header ────────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-800 mb-1
                         flex items-center gap-2">
            <BookOpen size={26} className="text-primary-600" />
            Règles métier
          </h1>
          <p className="text-sm text-slate-500">
            Gestion des règles JSON Logic — {rules.length} règle(s)
          </p>
        </div>
      </div>

      {/* ── Stats par catégorie ── */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {stats.map(({ cat, count }) => (
          <button
            key={cat}
            onClick={() => setCategory(cat === category ? 'ALL' : cat)}
            className={`card text-center py-3 transition-all duration-200
                        hover:border-primary-300 hover:shadow-card-hover
                        ${category === cat
                          ? 'border-primary-400 bg-primary-50'
                          : ''
                        }`}
          >
            <p className="text-xl font-bold text-primary-600">{count}</p>
            <p className="text-xs text-slate-500 mt-0.5">{cat}</p>
          </button>
        ))}
      </div>

      {/* ── Filtres + Actions ── */}
      <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center">

        {/* Recherche */}
        <div className="relative flex-1 max-w-xs">
          <Search size={16}
                  className="absolute left-3 top-1/2 -translate-y-1/2
                             text-slate-400" />
          <input
            type="text"
            placeholder="Rechercher une règle..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="input pl-9"
          />
        </div>

        {/* Filtre statut */}
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value as typeof status)}
          className="input w-auto"
        >
          <option value="ALL">Tous les statuts</option>
          <option value="Active">Active</option>
          <option value="Inactive">Inactive</option>
          <option value="Draft">Draft</option>
          <option value="Archived">Archived</option>
        </select>

        {/* Bouton nouvelle règle */}
        <button onClick={handleCreate} className="btn-primary ml-auto">
          <Plus size={16} />
          Nouvelle règle
        </button>
      </div>

      {/* ── Tableau ── */}
      <div className="table-container">
        {isLoading ? (
          <div className="text-center py-12 text-slate-400">
            <Loader2 size={24} className="animate-spin mx-auto mb-2" />
            Chargement des règles...
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-12 text-slate-400">
            <BookOpen size={32} className="mx-auto mb-2 opacity-30" />
            <p>Aucune règle trouvée</p>
            {rules.length === 0 && (
              <button
                onClick={handleCreate}
                className="btn-primary mt-3"
              >
                <Plus size={16} />
                Créer la première règle
              </button>
            )}
          </div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Nom</th>
                <th>Catégorie</th>
                <th>Priorité</th>
                <th>Statut</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((rule) => (
                <RuleRow
                  key={rule.id}
                  rule={rule}
                  onEdit={handleEdit}
                  onDelete={(r) => setRuleToDelete(r)}
                  onToggle={(r) => toggleMutation.mutate(r)}
                />
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* ── Footer ── */}
      <p className="text-xs text-slate-400 text-right">
        {filtered.length} règle(s) affichée(s) sur {rules.length} au total
      </p>

      {/* ── Modale création / édition ── */}
      {showFormModal && (
        <RuleFormModal
          rule={editingRule}
          onClose={handleCloseModal}
        />
      )}

      {/* ── Modale suppression ── */}
      {ruleToDelete && (
        <ConfirmDeleteDialog
          title="Supprimer la règle ?"
          message="Cette action est irréversible. La règle sera définitivement supprimée."
          itemName={`#${ruleToDelete.id} — ${ruleToDelete.name}`}
          isLoading={deleteMutation.isPending}
          onConfirm={handleConfirmDelete}
          onCancel={() => setRuleToDelete(null)}
        />
      )}

    </div>
  )
}