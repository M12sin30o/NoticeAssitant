import { CheckCircle, Circle, Clock, FileText, Bell, LogOut } from 'lucide-react'

export default function UserCenter({ todos, notices }) {
  const pending = todos.filter((t) => !t.completed).length
  const completed = todos.filter((t) => t.completed).length
  const urgentCount = notices.filter((n) => (n.analysis?.urgency) === '紧急').length

  // 推送权限状态
  const pushSupported = 'serviceWorker' in navigator && 'PushManager' in window
  const pushGranted = typeof Notification !== 'undefined' && Notification.permission === 'granted'

  return (
    <div className="space-y-4">
      {/* Profile card */}
      <div className="card-paper p-5 flex items-center gap-4">
        <div className="w-14 h-14 rounded-full bg-bupt-red flex items-center justify-center flex-shrink-0">
          <span className="text-white text-lg font-bold">
            {String.fromCodePoint(0x1F393)}
          </span>
        </div>
        <div className="min-w-0">
          <p className="text-[16px] font-bold text-gray-800">北邮通知助手</p>
          <p className="text-[12px] text-gray-400 mt-0.5">BUPT · 信息门户</p>
          <p className="text-[11px] text-gray-500 mt-1">数据更新: {notices.length > 0 ? '已同步' : '待同步'}</p>
        </div>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 gap-3">
        <StatBox
          icon={<FileText strokeWidth={1.5} className="w-5 h-5" />}
          value={notices.length}
          label="通知总数"
          color="text-blue-600 bg-blue-50"
        />
        <StatBox
          icon={<Clock strokeWidth={1.5} className="w-5 h-5" />}
          value={urgentCount}
          label="紧急通知"
          color="text-bupt-red bg-red-50"
        />
        <StatBox
          icon={<Circle strokeWidth={1.5} className="w-5 h-5" />}
          value={pending}
          label="待完成"
          color="text-orange-600 bg-orange-50"
        />
        <StatBox
          icon={<CheckCircle strokeWidth={1.5} className="w-5 h-5" />}
          value={completed}
          label="已完成"
          color="text-green-600 bg-green-50"
        />
      </div>

      {/* Push status */}
      <div className="card-paper p-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Bell strokeWidth={1.5} className={`w-5 h-5 ${pushGranted ? 'text-bupt-red' : 'text-gray-400'}`} />
          <div>
            <p className="text-[14px] font-medium text-gray-700">推送通知</p>
            <p className="text-[12px] text-gray-400">
              {!pushSupported ? '当前浏览器不支持推送'
                : pushGranted ? '已开启' : '未开启'}
            </p>
          </div>
        </div>
        {pushSupported && !pushGranted && (
          <button
            onClick={() => Notification.requestPermission()}
            className="text-[12px] font-medium text-bupt-red px-3 py-1.5 rounded-lg border border-bupt-red/30 active:bg-red-50"
          >
            开启
          </button>
        )}
      </div>

      {/* Action buttons */}
      <div className="space-y-2">
        <button className="w-full card-paper p-4 flex items-center gap-3 text-[14px] text-gray-600 hover:text-bupt-red transition-colors">
          <LogOut strokeWidth={1.5} className="w-5 h-5" />
          <span>退出登录</span>
        </button>
      </div>

      <p className="text-center text-[11px] text-gray-400 pt-4">
        北京邮电大学 · 通知助手 v1.0
      </p>
    </div>
  )
}

function StatBox({ icon, value, label, color }) {
  return (
    <div className="card-paper p-4 flex items-center gap-3">
      <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color}`}>
        {icon}
      </div>
      <div>
        <p className="text-[20px] font-bold text-gray-800 leading-none">{value}</p>
        <p className="text-[11px] text-gray-400 mt-1">{label}</p>
      </div>
    </div>
  )
}
