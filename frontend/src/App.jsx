import { useState, useEffect, useCallback, useMemo } from 'react'
import { Search, XCircle } from 'lucide-react'
import BottomNav from './components/BottomNav'
import NoticeOverview from './components/NoticeOverview'
import TodoList from './components/TodoList'
import SyncButton from './components/SyncButton'
import DetailModal from './components/DetailModal'
import TodoModal from './components/TodoModal'
import UserCenter from './components/UserCenter'
import { loadNotices, loadTodos, saveTodos } from './store'

const TABS = { notices: 'notice', todos: 'todo', user: 'user' }

export default function App() {
  const [tab, setTab] = useState(TABS.notices)
  const [notices, setNotices] = useState([])
  const [todos, setTodos] = useState([])
  const [syncing, setSyncing] = useState(false)
  const [search, setSearch] = useState('')
  const [detailNotice, setDetailNotice] = useState(null)
  const [todoFormNotice, setTodoFormNotice] = useState(null)

  useEffect(() => {
    fetchNotices()
    setTodos(loadTodos())
  }, [])

  const fetchNotices = useCallback(async () => {
    try { const data = await loadNotices(); setNotices(data) } catch { setNotices([]) }
  }, [])

  const handleSync = async () => {
    setSyncing(true)
    try { const r = await fetch('/api/sync', { method: 'POST' }); if (r.ok) await fetchNotices() }
    catch (e) { console.warn('Sync failed:', e) }
    finally { setSyncing(false) }
  }

  // 加入待办
  const handleAddTodo = (notice) => setTodoFormNotice(notice)

  const confirmAddTodo = (todoData) => {
    setTodos((prev) => {
      if (prev.some((t) => t.id === todoData.id)) return prev
      const next = [...prev, todoData]
      saveTodos(next)
      return next
    })
    setTodoFormNotice(null)
  }

  // 完成/取消
  const toggleTodo = (id) => {
    setTodos((prev) => {
      const next = prev.map((t) => (t.id === id ? { ...t, completed: !t.completed } : t))
      saveTodos(next)
      return next
    })
  }

  // 删除待办 → 同步清除通知页的"已加入"标记
  const removeTodo = (id) => {
    setTodos((prev) => {
      const next = prev.filter((t) => t.id !== id)
      saveTodos(next)
      return next
    })
  }

  // todoIds 实时从 todos 派生
  const todoIds = useMemo(() => todos.map((t) => t.id), [todos])

  // 搜索
  const filteredNotices = useMemo(() => {
    if (!search.trim()) return notices
    const q = search.toLowerCase()
    return notices.filter(
      (n) => n.title.toLowerCase().includes(q) || (n.analysis?.summary || '').toLowerCase().includes(q)
    )
  }, [notices, search])

  const filteredTodos = useMemo(() => {
    if (!search.trim()) return todos
    const q = search.toLowerCase()
    return todos.filter(
      (t) => (t.title || '').toLowerCase().includes(q) || (t.summary || '').toLowerCase().includes(q)
    )
  }, [todos, search])

  const pendingCount = todos.filter((t) => !t.completed).length

  return (
    <div className="min-h-screen bg-cream-100 pb-20">
      {/* Header — 北邮红渐变 */}
      <header className="sticky top-0 z-20 bg-gradient-to-r from-bupt-red to-bupt-red-dark shadow-sm">
        <div className="max-w-lg mx-auto px-5 py-3">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h1 className="text-xl font-bold text-white tracking-tight">北邮通知助手</h1>
              <p className="text-[11px] text-white/60">BUPT Notice Assistant</p>
            </div>
            <SyncButton onClick={handleSync} loading={syncing} />
          </div>
          {/* Search bar */}
          {tab !== TABS.user && (
            <div className="relative">
              <Search strokeWidth={1.5} className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/50" />
              <input
                type="text"
                placeholder={tab === TABS.notices ? '搜索通知...' : '搜索待办...'}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full text-[13px] pl-9 pr-8 py-2.5 rounded-xl bg-white/15 border border-white/20
                           text-white placeholder-white/40 focus:outline-none focus:bg-white/20 focus:border-white/30
                           transition-all"
              />
              {search && (
                <button onClick={() => setSearch('')} className="absolute right-3 top-1/2 -translate-y-1/2">
                  <XCircle strokeWidth={1.5} className="w-4 h-4 text-white/60" />
                </button>
              )}
            </div>
          )}
        </div>
      </header>

      {/* Content */}
      <main className="max-w-lg mx-auto px-4 pt-4">
        {tab === TABS.notices && (
          <NoticeOverview
            notices={filteredNotices}
            onAddTodo={handleAddTodo}
            todoIds={todoIds}
            onOpenDetail={setDetailNotice}
          />
        )}
        {tab === TABS.todos && (
          <TodoList todos={filteredTodos} onToggle={toggleTodo} onRemove={removeTodo} />
        )}
        {tab === TABS.user && <UserCenter todos={todos} notices={notices} />}
      </main>

      <BottomNav active={tab} onChange={setTab} todoCount={pendingCount} />

      {detailNotice && (
        <DetailModal notice={detailNotice} onClose={() => setDetailNotice(null)} />
      )}

      {todoFormNotice && (
        <TodoModal notice={todoFormNotice} onConfirm={confirmAddTodo} onClose={() => setTodoFormNotice(null)} />
      )}
    </div>
  )
}
