import { Bell, CheckSquare, User } from 'lucide-react'

const TABS = { notices: 'notice', todos: 'todo', user: 'user' }

export default function BottomNav({ active, onChange, todoCount }) {
  const activeColor = '#A3262A'
  const inactiveColor = '#9CA3AF'

  const items = [
    { key: TABS.notices, label: '通知总览', Icon: Bell },
    { key: TABS.todos, label: '待办清单', Icon: CheckSquare, badge: todoCount },
    { key: TABS.user, label: '我的', Icon: User },
  ]

  return (
    <nav className="fixed bottom-0 inset-x-0 z-30 bg-cream-50/95 backdrop-blur-sm border-t border-cream-200/60">
      <div className="max-w-lg mx-auto flex">
        {items.map(({ key, label, Icon, badge }) => (
          <button
            key={key}
            onClick={() => onChange(key)}
            className="flex-1 flex flex-col items-center py-2.5 transition-colors duration-150 relative"
          >
            <Icon
              strokeWidth={1.5}
              color={active === key ? activeColor : inactiveColor}
              className="w-6 h-6"
            />
            <span
              className="text-[11px] mt-1 font-medium"
              style={{ color: active === key ? activeColor : inactiveColor }}
            >
              {label}
            </span>
            {badge > 0 && (
              <span className="absolute top-1 right-1/4 bg-bupt-red text-white text-[10px] font-bold w-5 h-5 rounded-full flex items-center justify-center leading-none">
                {badge > 9 ? '9+' : badge}
              </span>
            )}
          </button>
        ))}
      </div>
    </nav>
  )
}
