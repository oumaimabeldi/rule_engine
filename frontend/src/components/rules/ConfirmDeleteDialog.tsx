import { AlertTriangle, Loader2, X } from 'lucide-react'


interface ConfirmDeleteDialogProps {
  title:       string
  message:     string
  itemName?:   string
  isLoading?:  boolean
  onConfirm:   () => void
  onCancel:    () => void
}


export default function ConfirmDeleteDialog({
  title,
  message,
  itemName,
  isLoading = false,
  onConfirm,
  onCancel,
}: ConfirmDeleteDialogProps) {
  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex
                    items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-md w-full
                      shadow-2xl overflow-hidden">

        {/* ── Header ──────────────────────────────── */}
        <div className="px-6 pt-6 pb-4">
          <div className="flex items-start gap-4">
            <div className="w-11 h-11 rounded-full bg-red-100
                            flex items-center justify-center flex-shrink-0">
              <AlertTriangle size={22} className="text-red-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="text-lg font-bold text-slate-800">
                {title}
              </h3>
              <p className="text-sm text-slate-600 mt-1">
                {message}
              </p>
              {itemName && (
                <p className="mt-2 px-3 py-1.5 rounded-lg
                              bg-slate-50 text-sm font-mono
                              text-slate-700 truncate">
                  {itemName}
                </p>
              )}
            </div>
            <button
              onClick={onCancel}
              disabled={isLoading}
              className="btn-ghost p-1.5"
            >
              <X size={18} className="text-slate-400" />
            </button>
          </div>
        </div>

        {/* ── Footer ──────────────────────────────── */}
        <div className="flex justify-end gap-2 px-6 py-4
                        bg-slate-50 border-t border-slate-100">
          <button
            onClick={onCancel}
            disabled={isLoading}
            className="px-4 py-2 rounded-lg text-sm font-medium
                       text-slate-600 hover:bg-slate-200
                       transition-colors disabled:opacity-50"
          >
            Annuler
          </button>
          <button
            onClick={onConfirm}
            disabled={isLoading}
            className="px-4 py-2 rounded-lg text-sm font-medium
                       text-white bg-red-600 hover:bg-red-700
                       transition-colors disabled:opacity-50
                       flex items-center gap-2"
          >
            {isLoading && <Loader2 size={14} className="animate-spin" />}
            Supprimer
          </button>
        </div>

      </div>
    </div>
  )
}