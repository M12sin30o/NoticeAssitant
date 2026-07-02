import { useState } from 'react'
import { FileText, Layers, BookOpen, Mic, Users, Trophy, Home, AlertCircle } from 'lucide-react'
import NoticeCard from './NoticeCard'

const CATEGORIES = [
  { key: 'all', label: '全部', Icon: Layers },
  { key: '教务', label: '教务', Icon: BookOpen },
  { key: '讲座', label: '讲座', Icon: Mic },
  { key: '学工', label: '学工', Icon: Users },
  { key: '活动', label: '活动', Icon: Trophy },
  { key: '生活', label: '生活', Icon: Home },
  { key: 'urgent', label: '紧急', Icon: AlertCircle },
]

export default function NoticeOverview({ notices, onAddTodo, todoIds, onOpenDetail }) {
  const [filter, setFilter] = useState('all')

  if (!notices.length) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-gray-400">
        <FileText strokeWidth={1.2} className="w-16 h-16 mb-4" />
        <p className="text-sm">暂无通知</p>
        <p className="text-xs mt-1">点击右上角「同步数据」获取最新通知</p>
      </div>
    )
  }

  // 排序：紧急优先
  const sorted = [...notices].sort((a, b) => {
    const ua = (a.analysis?.urgency) === '紧急' ? 0 : 1
    const ub = (b.analysis?.urgency) === '紧急' ? 0 : 1
    return ua - ub
  })

  // 筛选
  const filtered = sorted.filter((n) => {
    if (filter === 'all') return true
    if (filter === 'urgent') return (n.analysis?.urgency) === '紧急'
    return (n.analysis?.category) === filter
  })

  return (
    <div className="space-y-3">
      {/* Filter chips - horizontal scroll */}
      <div className="flex gap-2 overflow-x-auto pb-1 no-scrollbar">
        {CATEGORIES.map(({ key, label, Icon }) => (
          <button
            key={key}
            onClick={() => setFilter(key)}
            className={`flex-shrink-0 text-[12px] px-3 py-1.5 rounded-full border font-medium transition-all duration-150 flex items-center gap-1.5 ${
              filter === key
                ? 'bg-bupt-red text-white border-bupt-red shadow-sm'
                : 'bg-white text-gray-500 border-gray-200 hover:border-bupt-red/30 active:bg-cream-50'
            }`}
          >
            <Icon strokeWidth={1.5} className="w-3.5 h-3.5" />
            {label}
          </button>
        ))}
      </div>

      {/* Count */}
      <div className="flex items-center gap-2 px-1">
        <span className="text-xs text-gray-400">
          {filter === 'all' ? `共 ${notices.length} 条` : `${filtered.length} 条`}
        </span>
        <span className="flex-1 h-px bg-cream-300" />
      </div>

      {/* Cards */}
      {filtered.length === 0 ? (
        <div className="text-center py-16 text-gray-400 text-sm">该分类下暂无通知</div>
      ) : (
        filtered.map((notice) => (
          <NoticeCard
            key={notice.id || notice.url}
            notice={notice}
            onAddTodo={onAddTodo}
            isAdded={todoIds.includes(notice.id)}
            onClick={() => onOpenDetail(notice)}
          />
        ))
      )}
    </div>
  )
}
