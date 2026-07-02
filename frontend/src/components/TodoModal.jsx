import { useState } from 'react'

export default function TodoModal({ notice, onConfirm, onClose }) {
  const deadline0 = notice?.analysis?.deadlines?.[0]
  const [deadlineLabel, setDeadlineLabel] = useState(deadline0?.label || '截止日期')
  const [deadlineDate, setDeadlineDate] = useState(deadline0?.date || '')
  const [summary, setSummary] = useState(notice?.analysis?.summary || '')

  if (!notice) return null

  const handleConfirm = () => {
    onConfirm({
      id: notice.id || notice.url,
      title: notice.title,
      deadline: deadlineDate ? `${deadlineLabel}: ${deadlineDate}` : '',
      summary: summary || notice.title,
      completed: false,
      createdAt: new Date().toISOString(),
    })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/30 animate-fade-in"
         onClick={onClose}>
      <div className="bg-white rounded-t-2xl w-full max-w-lg p-5 pb-8 animate-slide-up"
           onClick={(e) => e.stopPropagation()}>
        {/* Handle */}
        <div className="w-10 h-1 bg-gray-300 rounded-full mx-auto mb-4" />

        <h3 className="text-lg font-bold text-gray-800 mb-4">加入待办</h3>
        <p className="text-[14px] text-gray-600 mb-4 leading-snug">{notice.title}</p>

        {/* Deadline label */}
        <label className="text-[12px] font-medium text-gray-500 mb-1 block">
          截止描述
        </label>
        <input
          type="text"
          value={deadlineLabel}
          onChange={(e) => setDeadlineLabel(e.target.value)}
          className="w-full text-[14px] px-3 py-2.5 rounded-xl border border-gray-200 mb-3
                     focus:outline-none focus:border-bupt-red/50 bg-cream-50"
          placeholder="如：报名截止、活动时间"
        />

        {/* Deadline date */}
        <label className="text-[12px] font-medium text-gray-500 mb-1 block">
          截止日期
        </label>
        <input
          type="text"
          value={deadlineDate}
          onChange={(e) => setDeadlineDate(e.target.value)}
          className="w-full text-[14px] px-3 py-2.5 rounded-xl border border-gray-200 mb-4
                     focus:outline-none focus:border-bupt-red/50 bg-cream-50"
          placeholder="YYYY-MM-DD 或 YYYY-MM-DD HH:MM"
        />

        {/* Summary */}
        <label className="text-[12px] font-medium text-gray-500 mb-1 block">
          任务摘要
        </label>
        <input
          type="text"
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
          className="w-full text-[14px] px-3 py-2.5 rounded-xl border border-gray-200 mb-5
                     focus:outline-none focus:border-bupt-red/50 bg-cream-50"
        />

        {/* Buttons */}
        <div className="flex gap-3">
          <button
            onClick={onClose}
            className="flex-1 py-2.5 text-[14px] font-medium text-gray-500 border border-gray-200 rounded-xl
                       hover:bg-gray-50 transition-colors"
          >
            取消
          </button>
          <button
            onClick={handleConfirm}
            className="flex-1 py-2.5 text-[14px] font-medium text-white bg-bupt-red rounded-xl
                       active:bg-bupt-red-dark transition-colors"
          >
            确认加入
          </button>
        </div>
      </div>
    </div>
  )
}
