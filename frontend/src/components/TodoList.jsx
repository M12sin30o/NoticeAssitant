import { Check, Clock, X } from 'lucide-react'

export default function TodoList({ todos, onToggle, onRemove }) {
  const pending = todos.filter((t) => !t.completed)
  const completed = todos.filter((t) => t.completed)

  if (!todos.length) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-gray-400">
        <Check strokeWidth={1.5} className="w-16 h-16 mb-4" />
        <p className="text-sm">待办清单为空</p>
        <p className="text-xs mt-1">在「通知总览」中将通知加入待办</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {pending.length > 0 && (
        <section>
          <h2 className="text-xs font-semibold text-bupt-red uppercase tracking-wider mb-3 px-1">
            待完成 ({pending.length})
          </h2>
          <div className="space-y-2">
            {pending.map((todo) => (
              <TodoItem key={todo.id} todo={todo} onToggle={onToggle} onRemove={onRemove} />
            ))}
          </div>
        </section>
      )}

      {completed.length > 0 && (
        <section>
          <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3 px-1">
            已完成 ({completed.length})
          </h2>
          <div className="space-y-2 opacity-60">
            {completed.map((todo) => (
              <TodoItem key={todo.id} todo={todo} onToggle={onToggle} onRemove={onRemove} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}

function TodoItem({ todo, onToggle, onRemove }) {
  return (
    <div
      className={`card-paper px-4 py-3 flex items-start gap-3 transition-all duration-200 ${
        todo.completed ? 'bg-cream-50' : ''
      }`}
    >
      {/* Checkbox circle */}
      <button
        onClick={() => onToggle(todo.id)}
        className={`mt-0.5 w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0 transition-all duration-150 ${
          todo.completed
            ? 'bg-bupt-red border-bupt-red'
            : 'border-gray-300 hover:border-bupt-red'
        }`}
      >
        {todo.completed && (
          <Check strokeWidth={2.5} className="w-3 h-3 text-white" />
        )}
      </button>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <p
          className={`text-[14px] leading-snug transition-all duration-200 ${
            todo.completed ? 'line-through text-gray-400' : 'text-gray-800 font-medium'
          }`}
        >
          {todo.summary || todo.title}
        </p>
        {todo.deadline && (
          <p className={`text-[12px] mt-1 flex items-center gap-1 ${
            todo.completed ? 'text-gray-400' : 'text-bupt-red'
          }`}>
            <Clock strokeWidth={1.5} className="w-3 h-3" />
            {todo.deadline}
          </p>
        )}
      </div>

      {/* Delete */}
      <button
        onClick={() => onRemove(todo.id)}
        className="text-gray-300 hover:text-bupt-red transition-colors duration-150 flex-shrink-0 mt-0.5"
      >
        <X strokeWidth={1.5} className="w-4 h-4" />
      </button>
    </div>
  )
}
