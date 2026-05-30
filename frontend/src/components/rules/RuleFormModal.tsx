import { useState, useEffect } from 'react'
import { X, Loader2, AlertCircle, Code } from 'lucide-react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { rulesApi } from '../../api/rules.api'
import type { Rule, RuleCreate, RuleCategory, RuleStatus } from '../../types'


// ─── Constantes ─────────────────────────────────────────
const CATEGORIES: RuleCategory[] = [
  'VALIDATION', 'ELIGIBILITY', 'CALCULATION', 'ANOMALY', 'SCORING',
]

const STATUSES: RuleStatus[] = [
  'Active', 'Inactive', 'Draft', 'Archived',
]

// ─── Exemples par défaut pour aider l'utilisateur ───────
const DEFAULT_CONDITION = JSON.stringify({
  ">": [{ "var": "rdc" }, 35],
}, null, 2)

const DEFAULT_ACTION = JSON.stringify({
  decision: "REJECTED",
  message:  "RDC supérieur au seuil autorisé",
}, null, 2)


interface RuleFormModalProps {
  rule:  Rule | null      // null = mode création, sinon mode édition
  onClose: () => void
}


export default function RuleFormModal({ rule, onClose }: RuleFormModalProps) {
  const queryClient = useQueryClient()
  const isEdit = rule !== null

  // ─── Form state ─────────────────────────────────────
  const [name,        setName]        = useState('')
  const [description, setDescription] = useState('')
  const [category,    setCategory]    = useState<RuleCategory>('VALIDATION')
  const [status,      setStatus]      = useState<RuleStatus>('Draft')
  const [priority,    setPriority]    = useState(0)
  const [conditionStr,setConditionStr]= useState(DEFAULT_CONDITION)
  const [actionStr,   setActionStr]   = useState(DEFAULT_ACTION)
  const [errors,      setErrors]      = useState<string[]>([])

  // ─── Préremplir en mode édition ─────────────────────
  useEffect(() => {
    if (rule) {
      setName(rule.name)
      setDescription(rule.description ?? '')
      setCategory(rule.category)
      setStatus(rule.status)
      setPriority(rule.priority)
      setConditionStr(JSON.stringify(rule.condition, null, 2))
      setActionStr(JSON.stringify(rule.action, null, 2))
    }
  }, [rule])

  // ─── Mutations ──────────────────────────────────────
  const createMutation = useMutation({
    mutationFn: (data: RuleCreate) => rulesApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] })
      onClose()
    },
    onError: (err: any) => {
      setErrors([err?.response?.data?.detail || 'Erreur lors de la création'])
    },
  })

  const updateMutation = useMutation({
    mutationFn: (data: RuleCreate) =>
      rulesApi.update(rule!.id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] })
      onClose()
    },
    onError: (err: any) => {
      setErrors([err?.response?.data?.detail || 'Erreur lors de la modification'])
    },
  })

  const isPending = createMutation.isPending || updateMutation.isPending

  // ─── Validation + submit ────────────────────────────
  const handleSubmit = () => {
    const errs: string[] = []

    if (!name.trim() || name.length < 3) {
      errs.push('Le nom doit faire au moins 3 caractères')
    }

    // Validation JSON
    let conditionJson: Record<string, unknown> = {}
    let actionJson:    Record<string, unknown> = {}
    try {
      conditionJson = JSON.parse(conditionStr)
    } catch {
      errs.push('Le champ "Condition" n\'est pas un JSON valide')
    }
    try {
      actionJson = JSON.parse(actionStr)
    } catch {
      errs.push('Le champ "Action" n\'est pas un JSON valide')
    }

    if (errs.length > 0) {
      setErrors(errs)
      return
    }
    setErrors([])

    const payload: RuleCreate = {
      name:        name.trim(),
      description: description.trim() || undefined,
      condition:   conditionJson,
      action:      actionJson,
      category,
      priority,
      status,
    }

    if (isEdit) {
      updateMutation.mutate(payload)
    } else {
      createMutation.mutate(payload)
    }
  }

  // ─── Render ─────────────────────────────────────────
  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex
                    items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-3xl w-full max-h-[90vh]
                      overflow-y-auto shadow-2xl">

        {/* ── Header ──────────────────────────────── */}
        <div className="flex items-center justify-between p-6
                        border-b border-slate-100 sticky top-0
                        bg-white z-10">
          <div>
            <h2 className="text-xl font-bold text-slate-800">
              {isEdit ? 'Modifier la règle' : 'Nouvelle règle métier'}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              {isEdit
                ? `Édition de "${rule!.name}"`
                : 'Créer une règle JSON Logic'}
            </p>
          </div>
          <button onClick={onClose} className="btn-ghost p-1.5">
            <X size={20} className="text-slate-400" />
          </button>
        </div>

        {/* ── Form ──────────────────────────────────── */}
        <div className="p-6 space-y-4">

          {/* Erreurs */}
          {errors.length > 0 && (
            <div className="card bg-red-50 border-red-200 py-3">
              {errors.map((e, i) => (
                <div key={i} className="flex items-center gap-2 text-sm
                                        text-red-700">
                  <AlertCircle size={14} />
                  <span>{e}</span>
                </div>
              ))}
            </div>
          )}

          {/* Nom */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Nom de la règle <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Ex : RDC plafond 35%"
              className="input"
              maxLength={255}
            />
          </div>

          {/* Description */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Description
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="À quoi sert cette règle ?"
              rows={2}
              className="input resize-none"
              maxLength={1024}
            />
          </div>

          {/* Catégorie + Statut + Priorité */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Catégorie
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as RuleCategory)}
                className="input"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Statut
              </label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as RuleStatus)}
                className="input"
              >
                {STATUSES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Priorité
              </label>
              <input
                type="number"
                min={0}
                value={priority}
                onChange={(e) => setPriority(Number(e.target.value))}
                className="input"
              />
            </div>
          </div>

          {/* Condition JSON */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1
                              flex items-center gap-1.5">
              <Code size={14} className="text-primary-500" />
              Condition (JSON Logic) <span className="text-red-500">*</span>
            </label>
            <textarea
              value={conditionStr}
              onChange={(e) => setConditionStr(e.target.value)}
              rows={5}
              className="input font-mono text-xs resize-none"
              spellCheck={false}
            />
            <p className="text-xs text-slate-400 mt-1">
              Format JSON Logic — ex : <code className="text-primary-600">
              {`{">":[{"var":"rdc"},35]}`}</code>
            </p>
          </div>

          {/* Action JSON */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1
                              flex items-center gap-1.5">
              <Code size={14} className="text-accent-500" />
              Action <span className="text-red-500">*</span>
            </label>
            <textarea
              value={actionStr}
              onChange={(e) => setActionStr(e.target.value)}
              rows={4}
              className="input font-mono text-xs resize-none"
              spellCheck={false}
            />
            <p className="text-xs text-slate-400 mt-1">
              Action déclenchée si la condition est vraie
            </p>
          </div>
        </div>

        {/* ── Footer ──────────────────────────────── */}
        <div className="flex justify-end gap-2 px-6 py-4
                        border-t border-slate-100 sticky bottom-0
                        bg-white">
          <button
            onClick={onClose}
            disabled={isPending}
            className="px-4 py-2 rounded-lg text-sm font-medium
                       text-slate-600 hover:bg-slate-100
                       transition-colors disabled:opacity-50"
          >
            Annuler
          </button>
          <button
            onClick={handleSubmit}
            disabled={isPending}
            className="btn-primary"
          >
            {isPending && <Loader2 size={16} className="animate-spin" />}
            {isEdit ? 'Enregistrer' : 'Créer la règle'}
          </button>
        </div>

      </div>
    </div>
  )
}