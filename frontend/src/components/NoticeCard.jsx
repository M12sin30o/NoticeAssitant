import { Clock, Plus, Check } from 'lucide-react'

const CATEGORY_COLORS = {
  '教务': 'text-blue-700 border-blue-300 bg-blue-50/70',
  '讲座': 'text-purple-700 border-purple-300 bg-purple-50/70',
  '学工': 'text-orange-700 border-orange-300 bg-orange-50/70',
  '活动': 'text-pink-700 border-pink-300 bg-pink-50/70',
  '生活': 'text-green-700 border-green-300 bg-green-50/70',
  '其他': 'text-gray-500 border-gray-300 bg-gray-50/70',
}

export default function NoticeCard({ notice, onAddTodo, isAdded, onClick }) {
  const urgency = notice.analysis?.urgency || '一般'
  const category = notice.analysis?.category || '其他'
  const summary = notice.analysis?.summary || ''
  const catColor = CATEGORY_COLORS[category] || CATEGORY_COLORS['其他']

  return (
    <article
      onClick={onClick}
      className="card-paper p-4 flex gap-4 cursor-pointer active:scale-[0.98] transition-transform duration-150"
    >
      {/* Left strip */}
      <div
        className={`w-1 rounded-full flex-shrink-0 ${
          urgency === '紧急' ? 'bg-bupt-red' : 'bg-cream-300'
        }`}
      />

      <div className="flex-1 min-w-0">
        {/* Meta row */}
        <div className="flex items-center gap-2 mb-1.5 flex-wrap">
          {urgency === '紧急' && (
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full border text-bupt-red border-bupt-red/30 bg-red-50/70">
              紧急
            </span>
          )}
          <span className={`text-[11px] px-2 py-0.5 rounded-full border ${catColor}`}>
            {category}
          </span>
          <span className="text-[11px] text-gray-400 ml-auto">{notice.date || ''}</span>
        </div>

        {/* Title */}
        <h3 className="text-[15px] font-semibold text-gray-800 leading-snug mb-1">
          {notice.title}
        </h3>

        {summary && (
          <p className="text-[13px] text-gray-500 leading-relaxed line-clamp-2">
            {summary}
          </p>
        )}

        {/* Bottom row */}
        <div className="flex items-center justify-between mt-3 pt-2 border-t border-cream-200/30">
          {notice.analysis?.deadlines?.[0] && (
            <span className="text-[12px] text-bupt-red font-medium flex items-center gap-1">
              <Clock strokeWidth={1.5} className="w-3.5 h-3.5" />
              {notice.analysis.deadlines[0].label}: {notice.analysis.deadlines[0].date}
            </span>
          )}

          <button
            onClick={(e) => { e.stopPropagation(); if (!isAdded) onAddTodo(notice); }}
            disabled={isAdded}
            className={`ml-auto text-[12px] font-medium flex items-center gap-1 px-3 py-1.5 rounded-lg transition-all duration-150 ${
              isAdded
                ? 'text-gray-300 cursor-not-allowed'
                : 'btn-bupt-outline text-[11px]'
            }`}
          >
            {isAdded ? (
              <>
                <Check strokeWidth={2} className="w-3.5 h-3.5" />
                已加入
              </>
            ) : (
              <>
                <Plus strokeWidth={1.5} className="w-3.5 h-3.5" />
                加入待办
              </>
            )}
          </button>
        </div>
      </div>
    </article>
  )
}
