import { useEffect, useState } from 'react'
import { XCircle, Clock, Paperclip, Download } from 'lucide-react'

export default function DetailModal({ notice, onClose }) {
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!notice) return
    setLoading(true)
    fetch(`/api/notice-detail?url=${encodeURIComponent(notice.url)}`)
      .then((r) => r.json())
      .then((data) => setDetail(data))
      .catch(() => setDetail({ content: notice.content, content_html: '', attachments: [] }))
      .finally(() => setLoading(false))
    document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = '' }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [notice?.url])

  if (!notice) return null

  const category = notice.analysis?.category || '其他'
  const urgency = notice.analysis?.urgency || '一般'
  const attachments = detail?.attachments || []

  // 附件下载链接转为代理地址
  const proxyUrl = (url) => `/api/download?url=${encodeURIComponent(url)}`

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-cream-100 animate-fade-in">
      {/* Header — 红底 + 大号关闭按钮 */}
      <div className="sticky top-0 z-10 bg-gradient-to-r from-bupt-red to-bupt-red-dark px-5 py-4">
        <div className="flex items-start gap-3">
          <div className="flex-1 min-w-0">
            <h2 className="text-[16px] font-bold text-white leading-relaxed mb-2">
              {notice.title}
            </h2>
            <div className="flex items-center gap-2 flex-wrap">
              {urgency === '紧急' ? (
                <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full border border-white/30 bg-white/15 text-white">
                  紧急
                </span>
              ) : (
                <span className="text-[11px] px-2.5 py-0.5 rounded-full border border-white/20 bg-white/10 text-white/70">
                  一般
                </span>
              )}
              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-white/15 text-white/80 border border-white/20">
                {category}
              </span>
            </div>
            {/* 截止时间 */}
            {notice.analysis?.deadlines?.map((dl, i) => (
              <div
                key={i}
                className="mt-2.5 inline-flex items-center gap-1.5 text-[13px] text-white font-medium
                           bg-white/15 border border-white/25 rounded-lg px-3 py-1.5"
              >
                <Clock strokeWidth={1.5} className="w-4 h-4" />
                <span>{dl.label}: {dl.date}</span>
              </div>
            ))}
          </div>
          <button
            onClick={onClose}
            className="w-11 h-11 flex items-center justify-center rounded-full
                       bg-white/10 hover:bg-white/20 active:bg-white/30 transition-colors
                       flex-shrink-0 -mr-1 -mt-1"
          >
            <XCircle strokeWidth={1.5} className="w-7 h-7 text-white" />
          </button>
        </div>
      </div>

      {/* Attachments */}
      {attachments.length > 0 && (
        <div className="mx-5 mt-4 p-4 rounded-2xl border-2 border-bupt-red/20 bg-red-50/30">
          <p className="text-[12px] font-semibold text-bupt-red mb-3 flex items-center gap-1.5">
            <Paperclip strokeWidth={1.5} className="w-4 h-4" />
            附件 ({attachments.length})
          </p>
          <div className="flex flex-wrap gap-2">
            {attachments.map((att, i) => (
              <a
                key={i}
                href={proxyUrl(att.url)}
                download={att.name}
                className="text-[13px] px-3.5 py-2.5 rounded-xl bg-white border border-bupt-red/25
                           text-bupt-red font-medium hover:bg-red-50 active:bg-red-100
                           transition-colors flex items-center gap-2 shadow-sm"
              >
                <Download strokeWidth={1.5} className="w-4 h-4" />
                <span className="max-w-[200px] truncate">{att.name}</span>
              </a>
            ))}
          </div>
        </div>
      )}

      {/* Content */}
      <div className="flex-1 overflow-y-auto px-5 py-5">
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-6 h-6 border-2 border-bupt-red/30 border-t-bupt-red rounded-full animate-spin" />
          </div>
        ) : detail?.content_html ? (
          <div
            className="notice-body text-[15px] text-gray-700 leading-relaxed"
            dangerouslySetInnerHTML={{ __html: detail.content_html }}
          />
        ) : (
          <div className="text-[15px] text-gray-700 leading-relaxed whitespace-pre-wrap">
            {detail?.content || '(无正文)'}
          </div>
        )}
      </div>
    </div>
  )
}
