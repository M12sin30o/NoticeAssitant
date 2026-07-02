import { RefreshCw } from 'lucide-react'

export default function SyncButton({ onClick, loading }) {
  return (
    <button
      onClick={onClick}
      disabled={loading}
      className="btn-bupt px-4 py-2 text-sm flex items-center gap-2 shadow-sm"
    >
      <RefreshCw
        className={`w-4 h-4 ${loading ? 'animate-spin-slow' : ''}`}
        strokeWidth={1.5}
      />
      <span>{loading ? '同步中...' : '同步数据'}</span>
    </button>
  )
}
